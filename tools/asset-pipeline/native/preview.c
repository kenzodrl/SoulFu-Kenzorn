// Asset preview of the toolkit. It is compiled into a separate copy of the
// game by build.py and never into a release: the models are loaded, posed and
// drawn by the game's own code, following OPCODE_WINDOW3DMODEL in runsrc.c.
//
// Orders are read from the file in SFPIPE_JOB, one per line:
//   size W H                         picture size
//   clear                            forget the object and the camera points
//   byte OFFSET VALUE                a byte of the character
//   setup SCRIPT                     run ModelSetup of a script
//   slot PART DDD TEX TEX TEX TEX COLOUR   fill a model slot by hand, - is none
//   frames BASE LEFT RIGHT EYES MOUTH      frames to draw
//   forget                           forget only the camera points
//   bounds FILE                      write the box around those points
//   point X Y Z                      add a point for the camera
//   measure                          pose, and keep the points for the camera
//   aim YAW PITCH ZOOM               look at the points kept; yaw 0 is the front
//   shot FILE                        FILE.raw: RGBA at half the drawn size
//   dump FILE                        slots and posed vertices as text
// Rooms (.SRF) go through room_uncompress and MAPGEN.TextureSet of the game:
//   room SRF WALLSET TURN GROUP SEED FLAGS AREA LEVEL DOORS   load; DOORS is
//                                    "all" or five wall numbers, 255 is none
//   tick N                           let N steps of the game pass
//   eye X Y Z X Y Z                  camera and target, turned with the room
//   view FILE                        FILE.raw: the room as the game shows it
//   state FILE                       doors, objects, routes and water as text
//   worlds FILE                      32 campaigns of qa/maps.h, checked
//   heights FILE                     the collision map, 1024x1024 int16
static unsigned char sf_object[CHARACTER_SIZE];
static int sf_frames[5];
static float *sf_points;
static int sf_point_count, sf_point_room;
static float sf_camera[3], sf_target[3];
static const int sf_order[15]={0,1,2,3,4,5,6,7,9,8,10,11,12,13,14};

static void sf_fail(const char *what,const char *name) {
    fprintf(stderr,"SFPIPE ERROR %s %s\n",what,name);
    fflush(NULL);
    _exit(3);
}

static unsigned char *sf_find(char *name,int kind) {
    if(!strcmp(name,"-")) return NULL;
    unsigned char *entry=sdf_find_filetype(name,kind);
    if(!entry || !sdf_index_get_data(entry)) sf_fail("not in the data file:",name);
    return sdf_index_get_data(entry);
}

// Vertices of the shape that render_rdy has just posed.
static float *sf_posed(unsigned char *rdy,int frame,int *count) {
    unsigned char *data=rdy+3;
    int bases=*data++;
    int frames=*(unsigned short*)data; data+=2;
    data+=(ACTION_MAX<<1)+MAX_DDD_SHADOW_TEXTURE;
    if(frame>=frames) frame=0;
    unsigned char *pose=*(unsigned char**)(data+bases*20*DETAIL_LEVEL_MAX+frame*BONE_FRAME_ENTRY_SIZE);
    unsigned char *shape=rdy_read_ptr(data+pose[2]*20,rdy);
    *count=*(unsigned short*)shape;
    return (float*)(shape+8);
}

static float *sf_new_points(int count) {
    if(sf_point_count+count>sf_point_room) {
        sf_point_room=2*(sf_point_count+count);
        sf_points=realloc(sf_points,sf_point_room*3*sizeof(float));
        if(!sf_points) sf_fail("out of memory","");
    }
    sf_point_count+=count;
    return sf_points+3*(sf_point_count-count);
}

static void sf_box(float *low,float *high) {
    for(int k=0;k<3;k++) { low[k]=sf_point_count?1e9f:0; high[k]=sf_point_count?-1e9f:0; }
    for(int i=0;i<sf_point_count;i++) for(int k=0;k<3;k++) {
        float v=sf_points[3*i+k];
        if(v<low[k]) low[k]=v;
        if(v>high[k]) high[k]=v;
    }
}

static void sf_draw(FILE *dump,int measure) {
    script_matrix_clear();
    for(int n=0;n<15;n++) {
        int part=sf_order[n];
        unsigned char *slot=sf_object+MODEL_BASE_FILE+24*part;
        unsigned char *rdy=model_slot_get_ptr(slot);
        if(!rdy) continue;
        unsigned char *tex[5];
        model_slot_resolve_textures(slot,tex);
        int frame=part==0 || part==10?sf_frames[0]:part==8?sf_frames[3]:part==9?sf_frames[4]:
                  part>10?sf_frames[1+((part-11)&1)]:0;
        unsigned char *bones=mainbuffer;
        if(part==0) {
            render_generate_model_world_data(rdy,frame,script_matrix,mainbuffer);
        } else if(part>10) {
            script_matrix_clear();
            script_matrix_from_bone((unsigned char)(1+part-11));
            render_generate_model_world_data(rdy,frame,script_matrix,subbuffer);
            bones=subbuffer;
        }
        unsigned short kept=global_num_bone;
        unsigned char *kept_data=global_bone_data;
        render_rdy(rdy,frame,WIN_3D_MODEL,tex,255,bones,0,0);
        if(part>10) { global_num_bone=kept; global_bone_data=kept_data; }
        int count;
        float *vertex=sf_posed(rdy,frame,&count);
        if(measure) {
            float *to=sf_new_points(count);
            for(int i=0;i<count;i++) memcpy(to+3*i,(unsigned char*)vertex+64*i,12);
        }
        if(dump) {
            char name[16]; unsigned char kind;
            sdf_get_filename(sdf_find_index_by_data(rdy),name,&kind);
            fprintf(dump,"part %d %s %u",part,name,*(unsigned int*)(slot+20));
            for(int t=0;t<4;t++) {
                name[0]='-'; name[1]=0;
                if(tex[t]) sdf_get_filename(sdf_find_index_by_data(tex[t]),name,&kind);
                fprintf(dump," %s",name);
            }
            fprintf(dump," %d\n",count);
            for(int i=0;i<count;i++) {
                float *v=(float*)((unsigned char*)vertex+64*i);
                fprintf(dump,"%.5f %.5f %.5f\n",v[0],v[1],v[2]);
            }
        }
    }
}

static void sf_scene(float shade) {
    glClearColor(shade,shade,shade,1.0f);
    glDepthMask(GL_TRUE);
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    global_render_light_color_rgb[0]=global_render_light_color_rgb[1]=global_render_light_color_rgb[2]=255;
    global_render_light_offset_xy[X]=0.75f;
    global_render_light_offset_xy[Y]=0.60f;
    drawing_world=FALSE;
    onscreen_joint_active=FALSE;
    display_viewport(0,0,screen_x,screen_y);
    display_zbuffer_on();
    display_depth_scene();
    display_blend_trans();
    display_cull_on();
    display_texture_on();
    display_look_at(sf_camera,sf_target);
}

static unsigned char *sf_pixels(void) {
    unsigned char *pixels=malloc((size_t)screen_x*screen_y*3);
    if(!pixels) sf_fail("out of memory","");
    glPixelStorei(GL_PACK_ALIGNMENT,1);
    glReadPixels(0,0,screen_x,screen_y,GL_RGB,GL_UNSIGNED_BYTE,pixels);
    return pixels;
}

// Drawn over black and over white: the difference is what shows through.
static void sf_shot(const char *stem) {
    char path[1200];
    int w=(int)screen_x,h=(int)screen_y;
    snprintf(path,sizeof path,"%s.raw",stem);
    FILE *out=fopen(path,"wb");
    if(!out) sf_fail("cannot write",path);
    sf_scene(0); sf_draw(NULL,0);
    unsigned char *black=sf_pixels();
    sf_scene(1); sf_draw(NULL,0);
    unsigned char *white=sf_pixels();
    fprintf(out,"SFRGBA %d %d\n",w/2,h/2);
    for(int y=h/2-1;y>=0;y--) for(int x=0;x<w/2;x++) {
        int sum[4]={0,0,0,0};
        for(int i=0;i<4;i++) {
            unsigned char *b=black+3*((2*y+(i>>1))*w+2*x+(i&1)),*c=white+(b-black);
            int through=0;
            for(int k=0;k<3;k++) { sum[k]+=b[k]; if(c[k]-b[k]>through) through=c[k]-b[k]; }
            sum[3]+=255-through;
        }
        for(int k=0;k<3;k++) {
            int v=sum[3]?(sum[k]*255+sum[3]/2)/sum[3]:0;
            putc(v>255?255:v,out);
        }
        putc((sum[3]+2)/4,out);
    }
    free(black); free(white);
    if(fclose(out)) sf_fail("cannot write",path);
}

static void sf_aim(float yaw,float pitch,float zoom) {
    float low[3],high[3];
    sf_box(low,high);
    yaw*=PI/180; pitch*=PI/180;
    float back[3]={sinf(yaw)*cosf(pitch),cosf(yaw)*cosf(pitch),sinf(pitch)};
    float side[3]={back[1],-back[0],0},up[3],length=sqrtf(back[0]*back[0]+back[1]*back[1]);
    if(length<0.001f) { side[0]=1; side[1]=0; } else { side[0]/=length; side[1]/=length; }
    up[0]=side[1]*back[2]; up[1]=-side[0]*back[2]; up[2]=side[0]*back[1]-side[1]*back[0];
    float far=0.5f;
    for(int k=0;k<3;k++) sf_target[k]=(low[k]+high[k])/2;
    for(int i=0;i<sf_point_count;i++) {
        float d[3],x=0,y=0,z=0;
        for(int k=0;k<3;k++) d[k]=sf_points[3*i+k]-sf_target[k];
        for(int k=0;k<3;k++) { x+=d[k]*side[k]; y+=d[k]*up[k]; z+=d[k]*back[k]; }
        float need=fmaxf(fabsf(x)*ZNEAR/screen_frustum_x,fabsf(y)*ZNEAR/screen_frustum_y)+z;
        if(need>far) far=need;
    }
    // The game moves the camera back by the near plane and one more foot.
    far=far*1.08f/zoom-(ZNEAR+1);
    if(far<0.05f) far=0.05f;
    for(int k=0;k<3;k++) sf_camera[k]=sf_target[k]+back[k]*far;
}

// ---- rooms

static float sf_turn;
static float sf_eye[3],sf_eye_target[3];

static int sf_fly_host=-1;
static float sf_fly_x,sf_fly_y,sf_fly_z;
static void sf_room(char *name,char *walls,int turn,int group,int seed,int flags,int area,int level,char *doors) {
    sf_fly_host=-1;
    unsigned char *srf=sf_find(name,SDF_FILE_IS_SRF);
    unsigned char *mapgen=sf_find("MAPGEN",SDF_FILE_IS_RUN);
    unsigned char *list=NULL;
    unsigned char *room=map_room_data[0];
    next_random=1;
    map_clear();
    map_current_room=0;
    if(!map_add_room(srf,0,0,(unsigned short)turn,(unsigned char)seed,!strcmp(walls,"WALLSET1"),
                     (unsigned char)level,(unsigned char)flags,0,(unsigned char)area,65535,FALSE) && num_map_room!=1)
        sf_fail("the map refuses the room",name);
    if(strcmp(doors,"all")) {
        int d[5];
        if(sscanf(doors,"%d,%d,%d,%d,%d",d,d+1,d+2,d+3,d+4)!=5) sf_fail("five walls are needed:",doors);
        for(int i=0;i<5;i++) room[24+i]=(unsigned char)d[i];
        list=room+24;
    }
    for(int i=0;i<MAX_CHARACTER;i++) main_character_on[i]=FALSE;
    for(int i=0;i<MAX_PARTICLE;i++) main_particle_on[i]=FALSE;
    if(!room_uncompress(srf,roombuffer,sf_find(walls,SDF_FILE_IS_DDD),(unsigned short)turn,list,room+32,0,
                        (unsigned short)seed,(unsigned short)group)) sf_fail("room_uncompress refused",name);
    int entry=src_find_function_entry(mapgen,"TEXTURESET");
    if(!entry) sf_fail("no TextureSet function in","MAPGEN");
    intptr_t words[3]={(intptr_t)srf,room[11],FALSE};
    current_object_data=sf_object;
    run_script(mapgen+sdf_read_unsigned_short(mapgen+entry),mapgen,3,words,0,NULL);
    global_room_changed=TRUE;
    sf_turn=turn*(2.0f*PI/65536.0f);
    pause_active=FALSE;
    play_game_active=TRUE;
    character_bone_frame_all();
}

static void sf_tick(int count) {
    while(count-->0) {
        character_update_all();
        character_collide_all();
        particle_update_all();
        character_bone_frame_all();
        character_refresh_items_all();
        main_game_frame++;
        main_frame_skip=1;
    }
}

// The new size only counts once the driver draws into the far corner too.
static void sf_resize(int w,int h) {
    unsigned char far_corner[4]={0,0,0,0};
    SDL_SetWindowFullscreen(main_window,0);
    SDL_SetWindowSize(main_window,w,h);
    for(int i=0;i<200;i++) {
        SDL_PumpEvents();
        SDL_GL_SwapWindow(main_window);
        display_handle_resize(w,h);
        glDisable(GL_SCISSOR_TEST);
        glClearColor(1,0,1,1);
        glClear(GL_COLOR_BUFFER_BIT);
        glPixelStorei(GL_PACK_ALIGNMENT,1);
        glReadPixels(w-1,h-1,1,1,GL_RGB,GL_UNSIGNED_BYTE,far_corner);
        if(far_corner[0]==255 && far_corner[1]==0 && far_corner[2]==255) {
            glGetError();
            return;
        }
        SDL_Delay(10);
    }
    sf_fail("the window did not take the size","of the picture");
}

static void sf_with_room(const float *in,float *out) {
    float s=sinf(sf_turn),c=cosf(sf_turn);
    out[0]=c*in[0]-s*in[1]; out[1]=s*in[0]+c*in[1]; out[2]=in[2];
}

// The same order as the main loop in soulfu.c.
static void sf_view(const char *stem) {
    char path[1200];
    int w=(int)screen_x,h=(int)screen_y,outside=map_room_data[0][13]&4;
    sf_with_room(sf_eye,camera_xyz);
    sf_with_room(sf_eye_target,target_xyz);
    float d[3]; for(int k=0;k<3;k++) d[k]=target_xyz[k]-camera_xyz[k];
    camera_distance=vector_length(d);
    color_temp[0]=color_temp[1]=outside?64:0; color_temp[2]=outside?255:0;
    glDepthMask(GL_TRUE);
    display_viewport(0,0,screen_x,screen_y);
    display_clear_buffers();
    display_zbuffer_on();
    display_depth_scene();
    display_blend_off();
    display_cull_on();
    display_texture_on();
    color_temp[0]=color_temp[1]=color_temp[2]=255;
    display_color(color_temp);
    display_look_at(camera_xyz,target_xyz);
    if(outside) {
        LoadSkyBoxTextures(g_skyTexID,g_skyTexIDs[1]);
        DrawSkyBox(g_skyTexID);
    }
    drawing_world=TRUE;
#ifdef SF_KENZORN
    char name[16]; unsigned char kind;
    sdf_get_filename(sdf_find_index_by_data(model_slot_get_ptr(map_room_data[0])),name,&kind);
    kz_region=kz_room_region(map_room_data[0],4);
    kz_town_light=!strcmp(name,"TOWN000");
#endif
    room_draw(roombuffer);
    // The passive preview host must never contribute its original crate shadow.
    if(sf_fly_host>=0)main_character_on[sf_fly_host]=FALSE;
    character_shadow_draw_all();
    if(sf_fly_host>=0)main_character_on[sf_fly_host]=TRUE;
    character_draw_all_prime();
    character_draw_all(FALSE,FALSE);
    if(room_water_type==WATER_TYPE_WATER) particle_draw_below_water();
    water_draw_room(roombuffer);
    character_draw_all(TRUE,FALSE);
    if(room_water_type!=WATER_TYPE_WATER) particle_draw_below_water();
    particle_draw_above_water();
    character_draw_all(FALSE,TRUE);
    drawing_world=FALSE;
    unsigned char *pixels=sf_pixels();
    snprintf(path,sizeof path,"%s.raw",stem);
    FILE *out=fopen(path,"wb");
    if(!out) sf_fail("cannot write",path);
    fprintf(out,"SFRGBA %d %d\n",w/2,h/2);
    for(int y=h/2-1;y>=0;y--) for(int x=0;x<w/2;x++) {
        for(int k=0;k<3;k++) {
            unsigned char *p=pixels+3*(2*y*w+2*x)+k;
            putc((p[0]+p[3]+p[3*w]+p[3*w+3]+2)/4,out);
        }
        putc(255,out);
    }
    free(pixels);
    if(fclose(out)) sf_fail("cannot write",path);
}

static const char *sf_script_name(unsigned char *script) {
    static char name[16]; unsigned char kind;
    unsigned char *entry=script?sdf_find_index_by_data(script):NULL;
    if(!entry) return "?";
    sdf_get_filename(entry,name,&kind);
    return name;
}

static void sf_heights(const char *path) {
    FILE *out=fopen(path,"wb");
    if(!out) sf_fail("cannot write",path);
    fwrite(roombuffer+*(unsigned int*)(roombuffer+SRF_HEIGHTMAP_OFFSET),2,ROOM_HEIGHTMAP_SIZE*ROOM_HEIGHTMAP_SIZE,out);
    if(fclose(out)) sf_fail("cannot write",path);
}

static void sf_state(const char *path) {
    FILE *out=fopen(path,"w");
    if(!out) sf_fail("cannot write",path);
    unsigned char *way=roombuffer+*(unsigned int*)(roombuffer+SRF_WAYPOINT_OFFSET);
    unsigned long long hash=1469598103934665603ULL;
    unsigned char *map=roombuffer+*(unsigned int*)(roombuffer+SRF_HEIGHTMAP_OFFSET);
    for(int i=0;i<ROOM_HEIGHTMAP_SIZE*ROOM_HEIGHTMAP_SIZE*2;i++) hash=(hash^map[i])*1099511628211ULL;
    fprintf(out,"collision %016llx\n",hash);
    fprintf(out,"water %d %.4f\nbox %d\n",room_water_type,room_water_level,(int)room_metal_box_item);
    fprintf(out,"monsters %d %d %d %d\n",roombuffer[36],roombuffer[37],roombuffer[38],roombuffer[39]);
    int count=way[0];
    for(int i=0;i<count;i++) {
        float *at=(float*)(way+2+8*i);
        fprintf(out,"waypoint %d %.4f %.4f to",i,at[0],at[1]);
        for(int j=0;j<count;j++) fprintf(out," %d",way[2+8*count+i*count+j]);
        fprintf(out,"\n");
    }
    for(int i=0;i<MAX_CHARACTER;i++) if(main_character_on[i]) {
        unsigned char *c=main_character_data[i];
        float *at=(float*)c;
        fprintf(out,"character %s at %.4f %.4f %.4f facing %u team %d subtype %d number %d\n",
                sf_script_name(main_character_script_start[i]),at[0],at[1],at[2],
                *(unsigned short*)(c+56),c[78],c[240],c[249]);
    }
    for(int i=0;i<MAX_PARTICLE;i++) if(main_particle_on[i]) {
        float *at=(float*)main_particle_data[i];
        fprintf(out,"particle %s at %.4f %.4f %.4f\n",sf_script_name(main_particle_script_start[i]),at[0],at[1],at[2]);
    }
    if(fclose(out)) sf_fail("cannot write",path);
}

/* Renderer-only original room staging, not an actual actor implementation. */
static void sf_fly_room_setup(void) {
    int found=0;
    for(int ring=0;ring<=26&&!found;ring+=2)
    for(int y=-ring;y<=ring&&!found;y+=2)for(int x=-ring;x<=ring&&!found;x+=2){
        if(abs(x)!=ring&&abs(y)!=ring)continue;
        float h=room_heightmap_height(roombuffer,x,y);
        if(h<room_water_level+.3f||h<-12||h>20)continue;
        int good=1;
        for(int dy=-4;dy<=4&&good;dy++)for(int dx=-3;dx<=3;dx++)
            if(fabsf(room_heightmap_height(roombuffer,x+dx,y+dy)-h)>.30f){good=0;break;}
        if(good){sf_fly_x=x;sf_fly_y=y;sf_fly_z=h;found=1;}
    }
    if(!found)sf_fail("No dry flat native floor for the Shadow Jaguar preview","flyroom");
    for(unsigned i=0;i<MAX_CHARACTER;i++)if(main_character_on[i])obj_destroy(main_character_data[i]);
    for(unsigned i=0;i<MAX_PARTICLE;i++)if(main_particle_on[i])obj_destroy(main_particle_data[i]);
    global_spawn_owner=MAX_CHARACTER;global_spawn_subtype=0;global_spawn_team=TEAM_NEUTRAL;
    unsigned char *host=obj_spawn(CHARACTER,sf_fly_x,sf_fly_y,sf_fly_z,sf_find("CCRATE",SDF_FILE_IS_RUN),MAX_CHARACTER);
    if(!host)sf_fail("Cannot stage passive Shadow Jaguar model","flyroom");
    for(int i=0;i<MAX_CHARACTER;i++)if(main_character_data[i]==host){sf_fly_host=i;break;}
    if(sf_fly_host<0)sf_fail("Preview host index","flyroom");
    memset(host+MODEL_BASE_FILE,0,15*24);
    model_slot_set_ptr(host+MODEL_BASE_FILE,sf_find("JGJAGUAR",SDF_FILE_IS_RDY));
    for(int i=0;i<4;i++)model_slot_set_ptr(host+MODEL_BASE_FILE+4+4*i,sf_find("JGJAGUT",SDF_FILE_IS_RGB));
    *(unsigned int*)(host+MODEL_BASE_FILE+20)=0xffffff;
    *(unsigned short*)(host+60)|=CHAR_NO_COLLISION;
    *(unsigned short*)(host+56)=16384;
    float m[9]={1,0,0,0,1,0,0,0,1};memcpy(host+108,m,sizeof(m));
    host[79]=255;
    sf_eye[0]=sf_fly_x+8;sf_eye[1]=sf_fly_y+12;sf_eye[2]=sf_fly_z+8;
    sf_eye_target[0]=sf_fly_x;sf_eye_target[1]=sf_fly_y;sf_eye_target[2]=sf_fly_z+1.15f;
}
static void sf_fly_room_pose(int frame,float advance,float lift,const char *stem) {
    if(sf_fly_host<0)sf_fail("No passive sample model","flypose");
    unsigned char *c=main_character_data[sf_fly_host];
    float y=sf_fly_y+advance,z=room_heightmap_height(roombuffer,sf_fly_x,y)+lift;
    memcpy(c,&sf_fly_x,4);memcpy(c+4,&y,4);memcpy(c+8,&z,4);
    *(unsigned short*)(c+178)=(unsigned short)frame;
    character_bone_frame_all();
    sf_view(stem);
}

/* Test-only straight-line comparison: an actual regular CWUFF actor advances
   through the native update/physics loop to a fixed goal. Jaguar is only a
   passive visual model, so its pace is the verified contact-preserving
   authored motion (1.08 units/cycle, 20 poses), not an implemented AI speed. */
static unsigned char *sf_compare_wuff,*sf_compare_jag;
static float sf_compare_x,sf_compare_y,sf_compare_wstart,sf_compare_jstart;
static int sf_compare_ticks;
static void sf_compare_setup(const char *report) {
    int found=0;
    for(int ring=0;ring<=36&&!found;ring+=2)
    for(int y=-ring;y<=ring&&!found;y+=2)for(int x=-ring;x<=ring&&!found;x+=2){
        if(abs(x)!=ring&&abs(y)!=ring)continue;
        float h=room_heightmap_height(roombuffer,x,y);
        if(h<room_water_level+.3f||h<-12||h>20)continue;
        int good=1;
        for(int dy=-3;dy<=12&&good;dy++)for(int dx=-6;dx<=6;dx++)
            if(fabsf(room_heightmap_height(roombuffer,x+dx,y+dy)-h)>.15f){good=0;break;}
        if(good){sf_compare_x=x;sf_compare_y=y;found=1;}
    }
    if(!found)sf_fail("No dry flat native comparison lanes","comparewuff");
    for(unsigned i=0;i<MAX_CHARACTER;i++)if(main_character_on[i])obj_destroy(main_character_data[i]);
    for(unsigned i=0;i<MAX_PARTICLE;i++)if(main_particle_on[i])obj_destroy(main_particle_data[i]);
    global_spawn_owner=MAX_CHARACTER;global_spawn_subtype=0;global_spawn_team=TEAM_MONSTER;
    float wx=sf_compare_x-3.2f,jx=sf_compare_x+3.2f,y=sf_compare_y;
    float wz=room_heightmap_height(roombuffer,wx,y);
    sf_compare_wuff=obj_spawn(CHARACTER,wx,y,wz,sf_find("CWUFF",SDF_FILE_IS_RUN),MAX_CHARACTER);
    if(!sf_compare_wuff)sf_fail("Cannot spawn native regular Wuff","comparewuff");
    if((sf_compare_wuff[240]>>6)!=0)sf_fail("Wuff subtype not regular","comparewuff");
    global_spawn_owner=MAX_CHARACTER;global_spawn_subtype=0;global_spawn_team=TEAM_NEUTRAL;
    sf_compare_jag=obj_spawn(CHARACTER,jx,y,room_heightmap_height(roombuffer,jx,y),sf_find("CCRATE",SDF_FILE_IS_RUN),MAX_CHARACTER);
    if(!sf_compare_jag)sf_fail("Cannot stage Jaguar","comparewuff");
    memset(sf_compare_jag+MODEL_BASE_FILE,0,15*24);
    model_slot_set_ptr(sf_compare_jag+MODEL_BASE_FILE,sf_find("JGJAGUAR",SDF_FILE_IS_RDY));
    for(int i=0;i<4;i++)model_slot_set_ptr(sf_compare_jag+MODEL_BASE_FILE+4+4*i,sf_find("JGJAGUT",SDF_FILE_IS_RGB));
    *(unsigned int*)(sf_compare_jag+MODEL_BASE_FILE+20)=0xffffff;
    *(unsigned short*)(sf_compare_jag+60)|=CHAR_NO_COLLISION;
    *(unsigned short*)(sf_compare_jag+56)=16384;
    float matrix[9]={1,0,0,0,1,0,0,0,1};memcpy(sf_compare_jag+108,matrix,sizeof(matrix));
    sf_compare_jag[79]=255;
    *(unsigned short*)(sf_compare_jag+176)=0;
    // Native goal, current facing and initial walk pose; no change to Wuff's
    // real DEX, native animation offsets, velocity, script or collision flags.
    *(unsigned short*)(sf_compare_wuff+176)=0;
    *(unsigned short*)(sf_compare_wuff+56)=16384;
    memcpy(sf_compare_wuff+108,matrix,sizeof(matrix));
    *(float*)(sf_compare_wuff+12)=wx;*(float*)(sf_compare_wuff+16)=y+20;
    sf_compare_wuff[65]=ACTION_WALK;sf_compare_wuff[66]=ACTION_WALK;
    *(unsigned short*)(sf_compare_wuff+178)=2;
    *(unsigned short*)(sf_compare_jag+178)=21;
    sf_compare_wstart=*(float*)(sf_compare_wuff+4);sf_compare_jstart=y;sf_compare_ticks=0;
    sf_eye[0]=sf_compare_x+13;sf_eye[1]=sf_compare_y+13;sf_eye[2]=wz+10;
    sf_eye_target[0]=sf_compare_x;sf_eye_target[1]=sf_compare_y+3.6f;sf_eye_target[2]=wz+1.0f;
    character_bone_frame_all();
    FILE *f=fopen(report,"w");
    if(!f)sf_fail("comparison report",report);
    fprintf(f,"tick,wuffx,wuffy,wuffz,wuffdistance,wuffdx,wuffdy,wuffaction,wuffframe,wuffdex,jagx,jagy,jagz,jagdistance,jagframe\n");
    fclose(f);
}
static void sf_compare_step(int n,const char *report,const char *stem) {
    if(!sf_compare_wuff||!sf_compare_jag)sf_fail("comparison not initialized","comparestep");
    if(n<sf_compare_ticks)sf_fail("comparison cannot rewind","comparestep");
    while(sf_compare_ticks<n){
        // Solely suppress combat AI/target wandering: movement remains the
        // real native CWUFF animation, DEX and physics to the fixed waypoint.
        *(unsigned short*)(sf_compare_wuff+176)=0;
        *(float*)(sf_compare_wuff+12)=sf_compare_x-3.2f;
        *(float*)(sf_compare_wuff+16)=sf_compare_y+20;
        sf_tick(1);sf_compare_ticks++;
        float x=sf_compare_x+3.2f,y=sf_compare_jstart+.054f*sf_compare_ticks;
        *(float*)(sf_compare_jag+0)=x;*(float*)(sf_compare_jag+4)=y;*(float*)(sf_compare_jag+8)=room_heightmap_height(roombuffer,x,y);
        *(unsigned short*)(sf_compare_jag+56)=16384;
        float matrix[9]={1,0,0,0,1,0,0,0,1};memcpy(sf_compare_jag+108,matrix,sizeof(matrix));
        *(unsigned short*)(sf_compare_jag+178)=21+sf_compare_ticks%20;
        character_bone_frame_all();
    }
    FILE *f=fopen(report,"a");if(!f)sf_fail("comparison report",report);
    float *w=(float*)sf_compare_wuff,*j=(float*)sf_compare_jag;
    fprintf(f,"%d,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%u,%u,%u,%.6f,%.6f,%.6f,%.6f,%u\n",n,w[0],w[1],w[2],w[1]-sf_compare_wstart,w[6],w[7],sf_compare_wuff[65],*(unsigned short*)(sf_compare_wuff+178),sf_compare_wuff[87],j[0],j[1],j[2],j[1]-sf_compare_jstart,*(unsigned short*)(sf_compare_jag+178));
    fclose(f);
    sf_view(stem);
}
static void sf_preview(void) {
    const char *job=getenv("SFPIPE_JOB");
    FILE *in=job?fopen(job,"r"):NULL;
    if(!in) sf_fail("cannot open the job",job?job:"");
    line_mode|=1;   // cartoon outlines, an option of the game
    unsigned char *items=sf_find("ITEMREG",SDF_FILE_IS_RUN);
    int setup=src_find_function_entry(items,"SETUP");
    if(!setup) sf_fail("no Setup function in","ITEMREG");
    current_object_data=sf_object;
    run_script(items+sdf_read_unsigned_short(items+setup),items,0,NULL,0,NULL);
    char line[1200],word[6][1024];
    while(fgets(line,sizeof line,in)) {
        int a,b,c,d,e,f; float yaw,pitch,zoom; unsigned colour;
        if(sscanf(line,"size %d %d",&a,&b)==2) {
            sf_resize(a,b);
        } else if(!strncmp(line,"clear",5)) {
            memset(sf_object,0,sizeof sf_object);
            memset(sf_frames,0,sizeof sf_frames);
            sf_point_count=0;
        } else if(sscanf(line,"byte %d %d",&a,&b)==2) {
            if(a<0 || a>=CHARACTER_SIZE) sf_fail("no such byte",line);
            sf_object[a]=(unsigned char)b;
        } else if(sscanf(line,"setup %15s",word[0])==1) {
            // Scripts address the object by number, so it has to be a real one.
            memcpy(main_character_data[0],sf_object,CHARACTER_SIZE);
            main_character_on[0]=TRUE;
            main_character_script_start[0]=sf_find(word[0],SDF_FILE_IS_RUN);
            fast_run_script(main_character_script_start[0],FAST_FUNCTION_MODELSETUP,main_character_data[0]);
            memcpy(sf_object,main_character_data[0],CHARACTER_SIZE);
            main_character_on[0]=FALSE;
        } else if(sscanf(line,"slot %d %15s %15s %15s %15s %15s %u",&a,word[0],word[1],word[2],word[3],word[4],&colour)==7) {
            if(a<0 || a>14) sf_fail("no such part",line);
            unsigned char *slot=sf_object+MODEL_BASE_FILE+24*a;
            model_slot_set_ptr(slot,sf_find(word[0],SDF_FILE_IS_RDY));
            for(int t=0;t<4;t++) model_slot_set_ptr(slot+4+4*t,sf_find(word[1+t],SDF_FILE_IS_RGB));
            *(unsigned int*)(slot+20)=colour;
        } else if(sscanf(line,"frames %d %d %d %d %d",&a,&b,&c,&d,&e)==5) {
            sf_frames[0]=a; sf_frames[1]=b; sf_frames[2]=c; sf_frames[3]=d; sf_frames[4]=e;
        } else if(!strncmp(line,"forget",6)) {
            sf_point_count=0;
        } else if(sscanf(line,"point %f %f %f",&yaw,&pitch,&zoom)==3) {
            float *to=sf_new_points(1);
            to[0]=yaw; to[1]=pitch; to[2]=zoom;
        } else if(sscanf(line,"bounds %1023s",word[0])==1) {
            FILE *out=fopen(word[0],"w");
            float low[3],high[3];
            if(!out) sf_fail("cannot write",word[0]);
            sf_box(low,high);
            fprintf(out,"%.5f %.5f %.5f\n%.5f %.5f %.5f\n",low[0],low[1],low[2],high[0],high[1],high[2]);
            fclose(out);
        } else if(!strncmp(line,"measure",7)) {
            sf_scene(0); sf_draw(NULL,1);
        } else if(sscanf(line,"aim %f %f %f",&yaw,&pitch,&zoom)==3) {
            sf_aim(yaw,pitch,zoom);
        } else if(sscanf(line,"shot %1023s",word[0])==1) {
            sf_shot(word[0]);
        } else if(sscanf(line,"dump %1023s",word[0])==1) {
            FILE *out=fopen(word[0],"w");
            if(!out) sf_fail("cannot write",word[0]);
            sf_scene(0); sf_draw(out,0);
            fclose(out);
        } else if(sscanf(line,"room %15s %15s %d %d %d %d %d %d %63s",word[0],word[1],&a,&b,&c,&d,&e,&f,word[2])==9) {
            sf_room(word[0],word[1],a,b,c,d,e,f,word[2]);
        } else if(sscanf(line,"tick %d",&a)==1) {
            sf_tick(a);
        } else if(sscanf(line,"eye %f %f %f %f %f %f",sf_eye,sf_eye+1,sf_eye+2,sf_eye_target,sf_eye_target+1,sf_eye_target+2)==6) {
        } else if(sscanf(line,"comparewuff %1023s",word[0])==1) {
            sf_compare_setup(word[0]);
        } else if(sscanf(line,"comparestep %d %1023s %1023s",&a,word[0],word[1])==3) {
            sf_compare_step(a,word[0],word[1]);
        } else if(!strncmp(line,"flyoldroom",10)) {
            sf_fly_room_setup();
            model_slot_set_ptr(main_character_data[sf_fly_host]+MODEL_BASE_FILE,sf_find("JGJAGOLD",SDF_FILE_IS_RDY));
        } else if(!strncmp(line,"flyroom",7)) {
            sf_fly_room_setup();
        } else if(sscanf(line,"flypose %d %f %f %1023s",&a,&yaw,&pitch,word[0])==4) {
            sf_fly_room_pose(a,yaw,pitch,word[0]);
        } else if(sscanf(line,"view %1023s",word[0])==1) {
            sf_view(word[0]);
        } else if(sscanf(line,"state %1023s",word[0])==1) {
            sf_state(word[0]);
#ifdef SF_KENZORN
        } else if(sscanf(line,"worlds %1023s",word[0])==1) {
            // Links both ways, reachable rooms, and door walls of every room.
            FILE *trace=fopen(word[0],"w");
            if(!trace) sf_fail("cannot write",word[0]);
            qa_worlds(trace);
            fclose(trace);
#endif
        } else if(sscanf(line,"heights %1023s",word[0])==1) {
            sf_heights(word[0]);
        } else if(line[0]!='\n' && line[0]!='#') sf_fail("order not understood:",line);
    }
    fclose(in);
    GLenum error=glGetError();
    fprintf(stderr,"SFPIPE DONE gl=%u\n",error);
    fflush(NULL);
    _exit(0);
}
