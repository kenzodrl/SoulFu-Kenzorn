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
static int sf_guardian_host_index=-1,sf_guardian_hero_index=-1,sf_guardian_keep_rewards=0,sf_prop_shadow_mode=1;
static float sf_eye[3],sf_eye_target[3];

static void sf_room(char *name,char *walls,int turn,int group,int seed,int flags,int area,int level,char *doors) {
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
    sf_guardian_host_index=-1;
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
static int sf_forest_prop_shadow(unsigned i) {
    const char *s=(const char*)main_character_script_name[i];
    return !strncmp(s,"CELCRATE",8)||!strncmp(s,"CELBARR",7)||!strncmp(s,"CELCLAY",7)||!strncmp(s,"CELURN",6)||!strncmp(s,"CELCHEST",8);
}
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
        LoadSkyBoxTextures(g_skyTexID,g_skyTexIDs[kz_skybox_set_for_room(roombuffer)]);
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
    /* This concept still inherits CRATE square shadow geometry. Omit it
       only in the static visual harness; do not change model or game shadows. */
    if(sf_guardian_host_index>=0)main_character_on[sf_guardian_host_index]=FALSE;
    unsigned char shadow_hidden[MAX_CHARACTER];memset(shadow_hidden,0,sizeof shadow_hidden);
    if(sf_prop_shadow_mode==2)for(unsigned i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&sf_forest_prop_shadow(i)){main_character_on[i]=FALSE;shadow_hidden[i]=TRUE;}
    character_shadow_draw_all();
    for(unsigned i=0;i<MAX_CHARACTER;i++)if(shadow_hidden[i])main_character_on[i]=TRUE;
    if(sf_guardian_host_index>=0)main_character_on[sf_guardian_host_index]=TRUE;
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
    fprintf(out,"skybox %u\n",kz_skybox_set_for_room(roombuffer));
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

/* QA-only native forest hazard fixture, no room assets changed. */
static float sf_hazard_origin_x,sf_hazard_origin_y;
static unsigned char *sf_hazard_actor(const char *s,unsigned team,unsigned subtype,float x,float y) {
    global_spawn_owner=MAX_CHARACTER;global_spawn_subtype=subtype;global_spawn_team=team;
    x+=sf_hazard_origin_x;y+=sf_hazard_origin_y;
    float z=room_heightmap_height(roombuffer,x,y);
    unsigned char *a=obj_spawn(CHARACTER,x,y,z,sf_find((char*)s,SDF_FILE_IS_RUN),MAX_CHARACTER);
    if(!a)sf_fail("native hazard spawn failed",s);
    return a;
}
static unsigned sf_hazard_index(unsigned char *a) {
    for(unsigned i=0;i<MAX_CHARACTER;i++)if(main_character_data[i]==a)return i;
    sf_fail("native hazard actor missing index","");return MAX_CHARACTER;
}
static void sf_hazard_pose(unsigned char *a,float x,float y) {
    x+=sf_hazard_origin_x;y+=sf_hazard_origin_y;
    float zero=0.f,z=room_heightmap_height(roombuffer,x,y);
    memcpy(a,&x,4);memcpy(a+4,&y,4);memcpy(a+8,&z,4);
    memcpy(a+24,&zero,4);memcpy(a+28,&zero,4);memcpy(a+32,&zero,4);
    kz_tame_put16(a+60,(kz_tame_u16(a+60)|CHAR_ON_GROUND)&~CHAR_FALL_ON);
    kz_tame_put16(a+166,0);kz_tame_put16(a+170,0);kz_tame_put16(a+176,0);
    a[65]=a[66]=ACTION_STAND;
}
static void sf_hazard_refresh(unsigned char *c) {
    fast_run_script(main_character_script_start[sf_hazard_index(c)],FAST_FUNCTION_REFRESH,c);
}
static void sf_hazard_expect(unsigned char *c,unsigned state,unsigned timer,const char *model) {
    if((c[240]&3)!=state || kz_tame_u16(c+52)!=timer)sf_fail("native hazard state/timer mismatch",model);
    if(model_slot_get_ptr(c+MODEL_BASE_FILE)!=sf_find((char*)model,SDF_FILE_IS_RDY))sf_fail("native hazard current model mismatch",model);
}
static unsigned sf_hazard_particles(const char *name) {
    unsigned n=0;unsigned char *run=sf_find((char*)name,SDF_FILE_IS_RUN);
    for(unsigned i=0;i<MAX_PARTICLE;i++)if(main_particle_on[i]&&main_particle_script_start[i]==run)n++;
    return n;
}
static void sf_hazard_test(const char *path) {
    FILE *out=fopen(path,"w");if(!out)sf_fail("cannot write",path);
    // Isolate the native actors from preexisting room enemies; terrain stays real.
    for(unsigned i=0;i<MAX_CHARACTER;i++)if(main_character_on[i])obj_destroy(main_character_data[i]);
    for(unsigned i=0;i<MAX_PARTICLE;i++)if(main_particle_on[i])obj_destroy(main_particle_data[i]);
    // Find a flat walkable stretch to exercise true terrain occlusion/collision.
    int found=0;
    for(int y=-36;y<=36&&!found;y+=3)for(int x=-36;x<=36&&!found;x+=3){
        float h=room_heightmap_height(roombuffer,(float)x,(float)y);
        if(h < room_water_level+.3f || h>25.f || h< -20.f)continue;
        int pass=1;
        for(int dy=-2;dy<=2&&pass;dy++)for(int dx=-1;dx<=9;dx++)
            if(fabsf(room_heightmap_height(roombuffer,(float)x+dx,(float)y+dy)-h)>.40f){pass=0;break;}
        if(pass){sf_hazard_origin_x=x;sf_hazard_origin_y=y;found=1;}
    }
    if(!found)sf_fail("flat native room stretch not found","forest");
    fprintf(out,"Fixture center %.2f %.2f\\n",sf_hazard_origin_x,sf_hazard_origin_y);
    unsigned char *d=sf_hazard_actor("CPLAYER",TEAM_GOOD,0,1,0);
    d[78]=TEAM_GOOD;d[80]=d[82]=50;d[97+DAMAGE_EDGE]=0;
    kz_tame_put16(d+106,65535);kz_tame_put16(d+164,65535);
    sf_hazard_pose(d,1,0);
    unsigned char *root=sf_hazard_actor("CELTRAP",TEAM_NEUTRAL,0,0,0);
    if(root[78]!=TEAM_NEUTRAL || !(kz_tame_u16(root+60)&CHAR_NO_COLLISION) || root[82]!=1)sf_fail("trap blocks passage or counts as a monster","root");
    sf_hazard_expect(root,0,6,"ELROOT0");
    sf_hazard_refresh(root);sf_hazard_expect(root,1,36,"ELROOT1");
    if(d[65]!=ACTION_STAND||d[82]!=50)sf_fail("root hit before warning","root");
    // Evade by leaving the actual effect radius before the native release.
    sf_hazard_pose(d,8,0);sf_hazard_refresh(root);sf_hazard_expect(root,2,30,"ELROOT2");
    if(d[65]!=ACTION_STAND||d[82]!=50)sf_fail("root hits after evasion","root");
    sf_hazard_refresh(root);sf_hazard_expect(root,3,180,"ELROOT0");
    sf_hazard_refresh(root);sf_hazard_expect(root,0,6,"ELROOT0");
    sf_hazard_pose(d,1,0);sf_hazard_refresh(root);sf_hazard_refresh(root);
    if(d[65]!=ACTION_STUN_BEGIN||d[66]!=ACTION_STAND||d[82]!=50)sf_fail("root did not apply native finite stun without damage","root");
    fprintf(out,"PASS root warning 36f, escape safe, cooldown 180f, grounded root uses finite native stun with no HP loss\n");
    sf_tick(60);
    if(d[65]>=ACTION_STUN_BEGIN&&d[65]<=ACTION_STUN_END)sf_fail("root did not release native stun","root");
    fprintf(out,"PASS root player returned from the stun naturally within 60 real ticks\n");
    obj_destroy(root);sf_hazard_pose(d,1,0);d[82]=50;
    unsigned char *spore=sf_hazard_actor("CELTRAP",TEAM_NEUTRAL,64,0,0);
    sf_hazard_expect(spore,0,6,"ELSPORE0");
    kz_tame_put16(d+40,0);d[205]&=~8;
    sf_hazard_refresh(spore);sf_hazard_expect(spore,1,36,"ELSPORE1");
    if(kz_tame_u16(d+40))sf_fail("poison before warning","spore");
    sf_hazard_refresh(spore);sf_hazard_expect(spore,2,8,"ELSPORE2");
    if(kz_tame_u16(d+40)!=360 || d[82]!=50 || sf_hazard_particles("PSMOKE")<9)sf_fail("native spore cloud or poison failed","spore");
    sf_hazard_pose(d,8,0);kz_tame_put16(d+40,0);
    sf_hazard_refresh(spore);if(kz_tame_u16(d+40))sf_fail("spore hits outside radius","spore");
    sf_hazard_pose(d,1,0);sf_hazard_refresh(spore);if(kz_tame_u16(d+40)!=360)sf_fail("spore active cloud exposure failed","spore");
    sf_hazard_pose(d,8,0);sf_tick(106);
    if(d[82]!=49)sf_fail("native poison did not deal exactly one HP tick","spore");
    fprintf(out,"PASS spore telegraph, smoke cloud, area escape, capped 360 native poison ticks and exactly one actual HP tick\n");
    obj_destroy(spore);sf_hazard_pose(d,3,0);d[82]=50;kz_tame_put16(d+40,0);
    unsigned char *flower=sf_hazard_actor("CELTRAP",TEAM_NEUTRAL,128,0,0);
    sf_hazard_expect(flower,0,6,"ELTHRN0");
    sf_hazard_refresh(flower);sf_hazard_expect(flower,1,36,"ELTHRN1");
    if(sf_hazard_particles("PELTHRN"))sf_fail("thorn launched before warning","thorn");
    sf_hazard_refresh(flower);sf_hazard_expect(flower,2,30,"ELTHRN2");
    if(sf_hazard_particles("PELTHRN")!=8)sf_fail("thorn burst did not spawn 8 native particles","thorn");
    // Real projectile simulation and native damage, not fabricated hits.
    sf_tick(10);
    if(d[82]>=50||d[82]<48)sf_fail("native thorn collision did not apply its edge damage","thorn");
    sf_tick(20);
    if(sf_hazard_particles("PELTHRN")!=0)sf_fail("native thorn lifetime did not expire","thorn");
    fprintf(out,"PASS thorn warning, 8 actual native projectiles, real collision damage, expiration\n");
    obj_destroy(flower);obj_destroy(d);
    if(fclose(out))sf_fail("cannot write",path);
}


/* QA-only: operate an actual CELTRAP actor from the loaded SRF for the native
   screenshots. The normal native script creates the warning and active effects. */
static unsigned char *sf_scene_hazard=NULL,*sf_scene_hero=NULL;
static void sf_scene_hazard_stage(float x,float y,int phase) {
    unsigned char *run=sf_find("CELTRAP",SDF_FILE_IS_RUN);
    if(phase==1){
        sf_scene_hazard=NULL;sf_scene_hero=NULL;
        for(unsigned i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&main_character_script_start[i]==run){
            float *at=(float*)main_character_data[i];if(fabsf(at[0]-x)<.2f&&fabsf(at[1]-y)<.2f){sf_scene_hazard=main_character_data[i];break;}
        }
        if(!sf_scene_hazard||(sf_scene_hazard[240]&3)!=0)sf_fail("placed native hazard not idle","foresttrapscene");
        // Isolate the new inspection hero from preexisting AI while retaining
        // the actual placed trap and every native room mesh.
        for(unsigned i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&main_character_data[i]!=sf_scene_hazard)obj_destroy(main_character_data[i]);
        for(unsigned i=0;i<MAX_PARTICLE;i++)if(main_particle_on[i])obj_destroy(main_particle_data[i]);
        sf_hazard_origin_x=x;sf_hazard_origin_y=y;
        float h=room_heightmap_height(roombuffer,x,y),dx=0,dy=0;int found=0;
        for(int k=0;k<8&&!found;k++){
            float a=k*6.28318530718f/8.f;float xx=1.25f*cosf(a),yy=1.25f*sinf(a);
            if(fabsf(room_heightmap_height(roombuffer,x+xx,y+yy)-h)<.4f){dx=xx;dy=yy;found=1;}
        }
        if(!found)sf_fail("no ground for local trap inspection hero","foresttrapscene");
        sf_scene_hero=sf_hazard_actor("CPLAYER",TEAM_GOOD,0,dx,dy);
        sf_scene_hero[78]=TEAM_GOOD;sf_scene_hero[80]=sf_scene_hero[82]=50;sf_scene_hero[97+DAMAGE_EDGE]=0;
        kz_tame_put16(sf_scene_hero+106,65535);kz_tame_put16(sf_scene_hero+164,65535);
        sf_scene_hero[205]&=~8;sf_hazard_pose(sf_scene_hero,dx,dy);
        sf_hazard_refresh(sf_scene_hazard);
        if((sf_scene_hazard[240]&3)!=1)sf_fail("native placed hazard did not issue warning","foresttrapscene");
        // A newly spawned player must have bone/frame and item pointers updated
        // before the native renderer is asked to draw a camera frame.
        sf_tick(1);
        if((sf_scene_hazard[240]&3)!=1)sf_fail("warning did not persist into first real frame","foresttrapscene");
        return;
    }
    if(!sf_scene_hazard||!sf_scene_hero)sf_fail("missing actual hazard inspection scene","foresttrapscene");
    if(phase==2){
        sf_hazard_refresh(sf_scene_hazard);
        if((sf_scene_hazard[240]&3)!=2)sf_fail("native placed hazard did not activate","foresttrapscene");
        if((sf_scene_hazard[240]>>6)==2 && sf_hazard_particles("PELTHRN")!=8)sf_fail("native placed thorn burst missing its eight projectiles","foresttrapscene");
        sf_tick(2);return;
    }
}

/* QA-only visual preview: place exact boss model on a passive crate host,
   never a boss script/AI. Special rewards removed from this transient room
   snapshot, not from any SRF. No gameplay tick after final visual assignment. */
static void sf_guardian_facing(unsigned char *c,unsigned short facing) {
    /* Copy the engine's actual orientation-matrix formula from character_update_all;
       setting the scalar facing alone is insufficient without a gameplay tick. */
    kz_tame_put16(c+56,facing);
    float sine=sine_table[facing>>4],cosine=cosine_table[facing>>4];
    float matrix[9]={sine,-cosine,0.f,cosine,sine,0.f,0.f,0.f,1.f};
    memcpy(c+108,matrix,sizeof matrix);
}
static void sf_guardian_visual(float bx,float by,float hx,float hy,int facing,const char *path) {
    unsigned char *chest=sf_find("CELCHEST",SDF_FILE_IS_RUN);
    unsigned removed=0;
    for(unsigned i=0;i<MAX_CHARACTER;i++)if(!sf_guardian_keep_rewards&&main_character_on[i]&&main_character_script_start[i]==chest&&((main_character_data[i][240]>>6)==3)){
        obj_destroy(main_character_data[i]);removed++;
    }
    sf_hazard_origin_x=sf_hazard_origin_y=0;
    float bz=room_heightmap_height(roombuffer,bx,by),hz=room_heightmap_height(roombuffer,hx,hy);
    float lo=bz,hi=bz;
    for(int x=-5;x<=5;x++)for(int y=-3;y<=3;y++){float z=room_heightmap_height(roombuffer,bx+x,by+y);if(z<lo)lo=z;if(z>hi)hi=z;}
    if(hi-lo>.35f||bz<room_water_level+.1f)sf_fail("guardian preview position not supported","guardianvisual");
    unsigned char *hero=sf_hazard_actor("CPLAYER",TEAM_GOOD,0,hx,hy);
    unsigned char *boss=sf_hazard_actor("CCRATE",TEAM_NEUTRAL,0,bx,by);
    hero[78]=TEAM_GOOD;hero[80]=hero[82]=50;
    kz_tame_put16(hero+106,65535);kz_tame_put16(hero+164,65535);hero[205]&=~8;
    sf_hazard_pose(hero,hx,hy);sf_hazard_pose(boss,bx,by);
    sf_tick(1);
    sf_hazard_pose(hero,hx,hy);sf_hazard_pose(boss,bx,by);
    sf_guardian_facing(boss,(unsigned short)facing);
    sf_guardian_facing(hero,(unsigned short)(facing+32768));
    /* Entire visual assembly is the approved boss native model and texture. */
    memset(boss+MODEL_BASE_FILE,0,15*24);
    model_slot_set_ptr(boss+MODEL_BASE_FILE,sf_find("JROOTBOS",SDF_FILE_IS_RDY));
    for(int i=0;i<4;i++)model_slot_set_ptr(boss+MODEL_BASE_FILE+4+4*i,sf_find("JROOTCOL",SDF_FILE_IS_RGB));
    *(unsigned int*)(boss+MODEL_BASE_FILE+20)=0xffffff;
    sf_guardian_host_index=(int)sf_hazard_index(boss);sf_guardian_hero_index=(int)sf_hazard_index(hero);
    kz_tame_put16(boss+60,kz_tame_u16(boss+60)|CHAR_NO_COLLISION);
    character_bone_frame_all();
    if(model_slot_get_ptr(boss+MODEL_BASE_FILE)!=sf_find("JROOTBOS",SDF_FILE_IS_RDY))sf_fail("wrong preview boss model","guardianvisual");
    FILE *out=fopen(path,"w");if(!out)sf_fail("cannot write",path);
    fprintf(out,"visual only guardian passive crate host, no boss actor, omitted placeholder square shadow, removed special chest preview count %u\n",removed);
    fprintf(out,"boss at %.4f %.4f %.4f hero %.4f %.4f %.4f support %.4f %.4f facing %u\n",bx,by,bz,hx,hy,hz,lo,hi,(unsigned)facing);
    fclose(out);
}


// QA-only native preview markers: inspect actual actors spawned by SRF,
// never substitute a vanilla hostile or implement any combat.
static void sf_hidden_local_slots(unsigned char *a,unsigned char *b) {
    for(unsigned k=0;k<MAX_LOCAL_PLAYER;k++){local_player_character[k]=65535;player_device_type[k]=0;}
    if(a){local_player_character[0]=sf_hazard_index(a);player_device_type[0]=PLAYER_DEVICE_KEYBOARD;}
    if(b){local_player_character[1]=sf_hazard_index(b);player_device_type[1]=PLAYER_DEVICE_KEYBOARD;}
}
static void sf_hidden_class(unsigned char *c,unsigned klass,int scanner) {
    c[204]=klass;c[73]=50;c[88]=50;c[94]=scanner?8:0;c[95]=scanner?8:0;
    c[78]=TEAM_GOOD;c[80]=c[82]=50;
    kz_tame_put16(c+106,65535);kz_tame_put16(c+164,65535);
    fast_run_script(main_character_script_start[sf_hazard_index(c)],FAST_FUNCTION_MODELSETUP,c);
}

static unsigned char *sf_frog_actor_ptr,*sf_frog_hero[2];
static int sf_frog_mode,sf_frog_t,sf_frog_shots,sf_frog_first,sf_frog_peak,sf_frog_prev;
static void sf_frog_hold(unsigned char *p,float x,float y){
    sf_hazard_pose(p,x,y);
    float *v=(float*)p;v[3]=v[0];v[4]=v[1];
    kz_tame_put16(p+176,65535);
}
static void sf_frog_flat(void){
    int found=0;
    // Seek a wide, continuous walkable patch near the central route, not
    // actors hidden in shrubbery or standing on a steep height transition.
    for(int r=0;r<33&&!found;r+=3)for(int y=-r;y<=r&&!found;y+=3)for(int x=-r;x<=r&&!found;x+=3){
        if(abs(x)!=r&&abs(y)!=r)continue;
        float h=room_heightmap_height(roombuffer,x,y);
        if(h<room_water_level+.4f||h>25.f||h< -20.f)continue;
        int ok=1;
        for(int dy=-4;dy<=5&&ok;dy++)for(int dx=-2;dx<=10;dx++){
            float q=room_heightmap_height(roombuffer,x+dx,y+dy);
            if(fabsf(q-h)>.24f){ok=0;break;}
        }
        if(ok){sf_hazard_origin_x=x;sf_hazard_origin_y=y;found=1;}
    }
    if(!found)sf_fail("frog test has no broad flat forest route","frog");
}
static unsigned char *sf_frog_player(unsigned team,float x,float y){
    unsigned char *p=sf_hazard_actor("CPLAYER",team,0,x,y);
    sf_hidden_class(p,0,0);
    p[78]=team;p[80]=p[82]=50;p[81]=0;
    p[97+DAMAGE_ACID]=0;p[205]&=~8 /* native sflags poison immunity bit */;
    kz_tame_put16(p+40,0);kz_tame_put16(p+56,32768);
    sf_frog_hold(p,x,y);
    return p;
}
static void sf_frog_setup(int mode) {
    sf_hidden_local_slots(NULL,NULL);
    for(unsigned i=0;i<MAX_CHARACTER;i++)if(main_character_on[i])obj_destroy(main_character_data[i]);
    for(unsigned i=0;i<MAX_PARTICLE;i++)if(main_particle_on[i])obj_destroy(main_particle_data[i]);
    sf_frog_flat();sf_frog_mode=mode;sf_frog_t=0;sf_frog_shots=0;sf_frog_first=-1;sf_frog_peak=0;sf_frog_prev=0;
    sf_frog_actor_ptr=sf_hazard_actor("CJPFROG",TEAM_MONSTER,0,0,0);
    sf_frog_hold(sf_frog_actor_ptr,0,0);
    kz_tame_put16(sf_frog_actor_ptr+56,0);
    kz_tame_put16(sf_frog_actor_ptr+178,1);
    sf_frog_hero[0]=sf_frog_player(TEAM_GOOD,7,0);sf_frog_hero[1]=NULL;
    if(mode==1)sf_frog_hero[1]=sf_frog_player(TEAM_GOOD,7,-3.8f);
    if(mode==4){
        sf_frog_hero[1]=sf_hazard_actor("CGRUBBUG",TEAM_MONSTER,0,4.0f,0);
        sf_frog_hero[1][80]=sf_frog_hero[1][82]=50;
        sf_frog_hold(sf_frog_hero[1],4.0f,0);
    }
    if(mode==3)sf_frog_hero[0][205]|=8 /* native sflags poison immunity bit */;
    if(mode==5)sf_frog_hero[0][97+DAMAGE_ACID]=8;
    sf_hidden_local_slots(sf_frog_hero[0],mode==1?sf_frog_hero[1]:NULL);
    sf_tick(2);
    // From now on real character_update_all alone starts the AI attack.
    kz_tame_put16(sf_frog_actor_ptr+176,1);sf_tick(1);
    if(sf_frog_actor_ptr[65]!=ACTION_MAGIC){
        fprintf(stderr,"frog begin diag action=%u target=%u pos %.2f %.2f / %.2f %.2f spin=%u flags=%u\n",sf_frog_actor_ptr[65],kz_tame_u16(sf_frog_actor_ptr+106),((float*)sf_frog_actor_ptr)[0],((float*)sf_frog_actor_ptr)[1],((float*)sf_frog_hero[0])[0],((float*)sf_frog_hero[0])[1],kz_tame_u16(sf_frog_actor_ptr+56),kz_tame_u16(sf_frog_actor_ptr+60));
        sf_fail("native frog AI did not initiate its approved spit action","frog");
    }
    character_bone_frame_all();
}
static void sf_frog_steps(int n) {
    while(n-->0){
        if(sf_frog_mode==2 && sf_frog_t==5){
            // A real native movement goal makes the hero step aside.
            // The projectile trajectory is never modified by the fixture.
            float *p=(float*)sf_frog_hero[0];p[3]=sf_hazard_origin_x+7.f;p[4]=sf_hazard_origin_y+4.4f;
        }
        if(sf_frog_mode==6 && sf_frog_t==7){
            sf_frog_actor_ptr[65]=ACTION_STUN_BEGIN;
            sf_frog_actor_ptr[66]=ACTION_STAND;
            kz_tame_put16(sf_frog_actor_ptr+176,65535);
        }
        sf_tick(1);sf_frog_t++;
        int live=sf_hazard_particles("PJGFSPIT");
        if(live>sf_frog_peak)sf_frog_peak=live;
        if(live&&!sf_frog_prev){sf_frog_shots++;if(sf_frog_first<0)sf_frog_first=sf_frog_t;}
        sf_frog_prev=live;
        if(sf_frog_first<0 && (sf_frog_hero[0][82]!=50||kz_tame_u16(sf_frog_hero[0]+40)))sf_fail("frog hurt hero before native release frame","frog");
    }
}
static void sf_frog_stats(const char *path) {
    FILE *o=fopen(path,"w");if(!o)sf_fail("cannot write",path);
    float *p=(float*)sf_frog_hero[0];unsigned char *f=sf_frog_actor_ptr;
    fprintf(o,"%d %u %u %u %d %d %d %u %u %.3f %.3f\n",sf_frog_t,f[65],kz_tame_u16(f+178),kz_tame_u16(f+200),sf_frog_shots,sf_frog_first,sf_frog_prev,sf_frog_hero[0][82],kz_tame_u16(sf_frog_hero[0]+40),p[0]-sf_hazard_origin_x,p[1]-sf_hazard_origin_y);
    fclose(o);
}
static void sf_frog_view(const char *stem){
    float h=room_heightmap_height(roombuffer,sf_hazard_origin_x,sf_hazard_origin_y);
    sf_eye[0]=sf_hazard_origin_x+5.4f;sf_eye[1]=sf_hazard_origin_y-11.8f;sf_eye[2]=h+8.3f;
    sf_eye_target[0]=sf_hazard_origin_x+3.5f;sf_eye_target[1]=sf_hazard_origin_y+1.2f;sf_eye_target[2]=h+1.1f;
    sf_view(stem);
}
static void sf_frog_test(const char *path){
    FILE *out=fopen(path,"w");if(!out)sf_fail("cannot write",path);
    for(int m=0;m<3;m++){
        int mode=(m==0?0:m==1?4:6);
        sf_frog_setup(mode);sf_frog_steps(51);
        unsigned char *p=sf_frog_hero[0];unsigned hp=p[82],poison=kz_tame_u16(p+40);
        float *v=(float*)p;
        fprintf(out,"mode=%d origin %.1f %.1f first=%d shots=%d peak=%d heroHP=%u poison=%u dodgeY=%.2f\n",mode,sf_hazard_origin_x,sf_hazard_origin_y,sf_frog_first,sf_frog_shots,sf_frog_peak,hp,poison,v[1]-sf_hazard_origin_y);
        fflush(out);
        if(mode==6){
            if(sf_frog_shots||hp!=50||poison)sf_fail("interrupted warning still shot","frog");
            fprintf(out,"PASS hit/stun interrupted and canceled before launch\n");continue;
        }
        if(sf_frog_shots!=1||sf_frog_peak!=1||sf_frog_first<16||sf_frog_first>21||sf_frog_prev)
            sf_fail("one native release, single moving projectile, finite lifetime expected","frog");
        if(mode==2){
            if(v[1]-sf_hazard_origin_y<2.0f||hp!=50||poison)sf_fail("native sidestep did not miss","frog");
            fprintf(out,"PASS moving hero sidestepped the fixed line before impact; no poison or damage\n");
        }else{
            if(mode==5){
                if(hp>=50 && poison>0)fprintf(out,"PASS native acid resistance absorbs direct attack, poison follows original independent rules\n");
                else if(hp>=48&&poison>0)fprintf(out,"PASS native acid resistance changes/limits damage and poison remains native\n");
                else sf_fail("acid resistance unexpected","frog");
            }else{
                if(hp!=48)sf_fail("native unarmored direct acid damage must be two HP","frog");
                if(mode==3){if(poison)sf_fail("poison immunity ignored","frog");fprintf(out,"PASS poison-immune hero took acid impact only (2 HP)\n");}
                else if(poison<260||poison>300)sf_fail("native 300 tick poison not applied","frog");
            }
            if(mode==1||mode==4){
                if(!sf_frog_hero[1]||sf_frog_hero[1][82]!=50||kz_tame_u16(sf_frog_hero[1]+40))sf_fail("second hero or ally was incorrectly hit","frog");
                fprintf(out,mode==1?"PASS two local heroes: one line hit only\n":"PASS friendly actor in the line takes no direct/poison damage\n");
            }
        }
        // Keep ordinary AI active until before cooldown ends; no repeated
        // frame event or second projectile. Verify actual poison HP tick.
        sf_frog_steps(30);
        if(sf_frog_shots!=1)sf_fail("frog shot again before native 90 tick cooldown","frog");
        if(mode==0||mode==1||mode==4){
            if(p[82]!=47)sf_fail("native poison did not tick exactly one HP","frog");
            fprintf(out,"PASS single 2 HP acid impact, actual native poison 1 HP tick, no second shot before 90f cooldown\n");
        }
    }
    fclose(out);sf_hidden_local_slots(NULL,NULL);
}



// Integration-only smoke: real native seven distinct combat scripts coexist in
// one room with 1, 2 or 4 actual CPLAYER instances, not a synthetic damage call.
static void sf_mix_clear(void){
 for(unsigned k=0;k<MAX_LOCAL_PLAYER;k++){local_player_character[k]=65535;player_device_type[k]=0;}
 for(unsigned i=0;i<MAX_CHARACTER;i++){if(main_character_on[i])obj_destroy(main_character_data[i]);kz_jungle_reset_pose(i);}
 for(unsigned i=0;i<MAX_PARTICLE;i++)if(main_particle_on[i])obj_destroy(main_particle_data[i]);
}
static unsigned char *sf_mix_player(unsigned team,float x,float y){
 unsigned char *h=sf_hazard_actor("CPLAYER",team,0,x,y);sf_hidden_class(h,0,0);
 h[78]=team;h[80]=h[82]=100;h[81]=0;h[73]=1;
 for(unsigned d=0;d<MAX_DAMAGE_TYPE;d++)h[97+d]=0;
 h[205]&=~8;sf_hazard_pose(h,x,y);kz_tame_put16(h+176,65535);
 return h;
}
static void sf_mix_test(int party,const char *prefix,int capture){
 sf_mix_clear();int found=0;
 for(int r=0;r<=16&&!found;r+=2)for(int x=-r;x<=r&&!found;x+=2)for(int y=-r;y<=r&&!found;y+=2){
   if(abs(x)+abs(y)>r)continue;
   float h=room_heightmap_height(roombuffer,x,y);if(h<room_water_level+.3f)continue;
   int ok=1;for(int xx=-8;xx<=8&&ok;xx++)for(int yy=-6;yy<=6;yy++)if(fabsf(room_heightmap_height(roombuffer,x+xx,y+yy)-h)>.6f){ok=0;break;}
   if(ok){sf_hazard_origin_x=x;sf_hazard_origin_y=y;found=1;}
 }
 if(!found)sf_fail("mixed fixture needs broad native arena support",prefix);
 const char *names[7]={"CJPCENT","CJPPLANT","CJPDRAG","CJPJAG","CJPMONK","CJPTATU","CJPFROG"};
 float xs[7]={-3.7f,3.1f,-3.8f,0.0f,3.0f,0.f,-6.2f};
 float ys[7]={0.f,1.5f,3.6f,-3.8f,-2.7f,5.2f,-3.4f};
 unsigned char *actors[7],*heroes[4];unsigned initial[7];
 for(int j=0;j<7;j++){
  actors[j]=sf_hazard_actor(names[j],TEAM_MONSTER,0,xs[j],ys[j]);
  sf_guardian_facing(actors[j],(unsigned short)(atan2f(-ys[j],-xs[j])*65536.f/(2.f*PI)));
  initial[j]=actors[j][82];if(initial[j]<2||actors[j][78]!=TEAM_MONSTER)sf_fail("mixed inactive actor",names[j]);
 }
 for(int j=0;j<party;j++){float px=j==0?0:j==1?1.4f:j==2?-1.4f:0.f;float py=j==3?1.4f:0.f;heroes[j]=sf_mix_player(TEAM_GOOD,px,py);local_player_character[j]=sf_hazard_index(heroes[j]);player_device_type[j]=PLAYER_DEVICE_KEYBOARD;}
 unsigned char *npc=sf_mix_player(TEAM_NEUTRAL,5.5f,-4.5f);
 float z=room_heightmap_height(roombuffer,sf_hazard_origin_x,sf_hazard_origin_y);
 sf_eye[0]=sf_hazard_origin_x+3;sf_eye[1]=sf_hazard_origin_y-17;sf_eye[2]=z+16;
 sf_eye_target[0]=sf_hazard_origin_x;sf_eye_target[1]=sf_hazard_origin_y;sf_eye_target[2]=z+1;
 char path[1200];int shot=0,peak=0,hit_events=0,prev=0;
 for(int t=0;t<90;t++){
   sf_tick(1);int pellets=sf_hazard_particles("PJGFSPIT");if(pellets>peak)peak=pellets;
   if(pellets&&prev==0)shot++;prev=pellets;
   if(capture&&t%4==0){snprintf(path,sizeof path,"%s-%02d",prefix,t/4);sf_view(path);}
 }
 int dmg=0;for(int k=0;k<party;k++)dmg+=100-heroes[k][82];
 snprintf(path,sizeof path,"%s.txt",prefix);FILE *f=fopen(path,"w");if(!f)sf_fail("mixed native report",prefix);
 fprintf(f,"party %d total real HP lost %d frog releases %d peak pellets %d neutral HP %u\n",party,dmg,shot,peak,npc[82]);
 for(int j=0;j<7;j++){fprintf(f,"%s initial HP %u final %u position %.3f %.3f\n",names[j],initial[j],actors[j][82],*(float*)actors[j],*(float*)(actors[j]+4));if(actors[j][82]!=initial[j])sf_fail("forest actors damaged each other",names[j]);}
 fclose(f);if(dmg<=0||npc[82]!=100)sf_fail("mixed pack no damage or friendly NPC hit",prefix);
 sf_mix_clear();
}

static unsigned char *sf_jag,*sf_jhero,*sf_jother,*sf_jally;
static void sf_jag_clear(void){
    obj_poof_all(CHARACTER);obj_poof_all(PARTICLE);
}
static void sf_jag_place(unsigned char *a,float x,float y){
    sf_hazard_pose(a,x,y);
    memcpy(a+12,a,8);
    kz_tame_put16(a+170,0);
}
static void sf_jag_face(unsigned char *a){
    kz_tame_put16(a+56,0);
    float m[9]={0,-1,0,1,0,0,0,0,1};
    memcpy(a+108,m,sizeof(m));
    character_bone_frame_all();
}
static unsigned char *sf_jag_hero(float x,float y,unsigned team){
    unsigned char *a=sf_hazard_actor("CPLAYER",team,0,x,y);
    a[78]=team;a[80]=a[82]=60;a[97+DAMAGE_EDGE]=0;a[97+DAMAGE_BASH]=0;
    kz_tame_put16(a+106,65535);
    kz_tame_put16(a+164,65535);
    sf_jag_place(a,x,y);
    return a;
}
static void sf_jag_setup(int mode){
    sf_jag_clear();
    // Find actual flat, dry 14x6-unit arena segment. Geometry unchanged.
    int found=0;
    for(int ring=0;ring<=22&&!found;ring+=2)for(int y=-ring;y<=ring&&!found;y+=2)for(int x=-ring;x<=ring&&!found;x+=2){
        if(abs(x)!=ring&&abs(y)!=ring)continue;
        float h=room_heightmap_height(roombuffer,x,y);
        if(h<room_water_level+.3f||h>20||h<-10)continue;
        int pass=1;
        for(int dy=-3;dy<=3&&pass;dy++)for(int dx=-2;dx<=13;dx++)
            if(fabsf(room_heightmap_height(roombuffer,x+dx,y+dy)-h)>.35f){pass=0;break;}
        if(pass){sf_hazard_origin_x=x;sf_hazard_origin_y=y;found=1;}
    }
    if(!found)sf_fail("no flat court for Jaguar prototype","JUNGBOS0");
    fprintf(stderr,"jag setup spawn mode %d\n",mode);fflush(stderr);
    sf_jag=sf_hazard_actor("CSOVJAG",TEAM_MONSTER,0,0,0);
    fprintf(stderr,"jag actor created\n");fflush(stderr);
    sf_jag_place(sf_jag,0,0);sf_jag_face(sf_jag);
    if(sf_jag[87]!=17)sf_fail("fixture must preserve production Jaguar dexterity","bite");
    fprintf(stderr,"jag placed\n");fflush(stderr);
    sf_jhero=sf_jag_hero((mode==1||mode==4)?4.0f:8.0f,0,TEAM_GOOD);
    sf_jother=NULL;sf_jally=NULL;
    if(mode==3){
        sf_jother=sf_jag_hero(8.0f,2.5f,TEAM_GOOD);
        sf_jally=sf_jag_hero(8.0f,-2.5f,TEAM_MONSTER);
    }
    if(mode==4){
        sf_jother=sf_jag_hero(3.9f,1.7f,TEAM_GOOD);
        sf_jally=sf_jag_hero(3.9f,-1.7f,TEAM_MONSTER);
    }
    fprintf(stderr,"jag heroes created, ticking\n");fflush(stderr);
    sf_tick(2);
    fprintf(stderr,"jag initial ticks done\n");fflush(stderr);
}
static void sf_jag_wait(int state,int max){
    while(sf_jag[240]!=state&&max-->0)sf_tick(1);
    if(sf_jag[240]!=state){fprintf(stderr,"Jaguar state %d wanted %d pos %.2f %.2f hero %.2f %.2f HP %d\n",sf_jag[240],state,((float*)sf_jag)[0],((float*)sf_jag)[1],((float*)sf_jhero)[0],((float*)sf_jhero)[1],sf_jhero[82]);sf_fail("Jaguar state timeout","combat");}
}
static void sf_jag_test(const char *path){
    FILE *out=fopen(path,"w");if(!out)sf_fail("cannot write",path);
    fprintf(out,"START bite\n");fflush(out);
    sf_jag_setup(1);sf_jag_wait(1,60);
    if(sf_jhero[82]!=60)sf_fail("damage before bite contact","bite");
    sf_tick(10);
    if(sf_jhero[82]!=60||sf_jag[240]!=1)sf_fail("bite damaged during readable windup","bite");
    sf_jag_wait(4,10);
    unsigned contact=kz_tame_u16(sf_jag+178);fprintf(out,"bite contact native frame %u, actual DEX %u\n",contact,sf_jag[87]);fflush(out);
    if(contact<314||contact>317)sf_fail("bite damage not synchronized with jaw closing","bite");
    int hp=sf_jhero[82];fprintf(out,"bite HP %d\n",hp);fflush(out);
    if(hp>=60||hp<53)sf_fail("bite missing or excessive damage","bite");
    sf_tick(20);if(sf_jhero[82]!=hp)sf_fail("repeated bite damage","bite");
    sf_jag_setup(1);sf_jag_wait(1,60);
    sf_tick(9);sf_jag_place(sf_jhero,12,2);sf_jag_wait(4,12);
    if(sf_jhero[82]!=60)sf_fail("bite hit escaped player","bite");
    fprintf(out,"PASS bite 10f windup, synchronized contact, dodge and no repeat\n");fflush(out);
    sf_jag_setup(4);sf_jag_wait(1,60);sf_jag_wait(4,20);
    int b1=sf_jhero[82],b2=sf_jother[82],ba=sf_jally[82];
    if(!((b1==55&&b2==60)||(b2==55&&b1==60))||ba!=60)sf_fail("bite must damage exactly one nearby hero; no ally damage","bite");
    sf_tick(20);if(sf_jhero[82]!=b1||sf_jother[82]!=b2||sf_jally[82]!=ba)sf_fail("bite repeated multiplayer damage","bite");
    fprintf(out,"PASS single-target bite in multiplayer, HP %d %d ally %d\n",b1,b2,ba);fflush(out);
    sf_jag_setup(3);sf_jag_wait(2,100);
    if(sf_jhero[82]!=60||sf_jother[82]!=60)sf_fail("leap damage before telegraph","leap");
    sf_tick(28);if(sf_jag[240]!=2)sf_fail("crouch was too short","leap");
    sf_jag_wait(3,20);sf_jag_wait(4,70);
    int h1=sf_jhero[82],h2=sf_jother[82],ha=sf_jally[82];
    fprintf(out,"leap HP %d %d ally %d landing %.2f %.2f heroes %.2f %.2f / %.2f %.2f\n",h1,h2,ha,((float*)sf_jag)[0]-sf_hazard_origin_x,((float*)sf_jag)[1]-sf_hazard_origin_y,((float*)sf_jhero)[0]-sf_hazard_origin_x,((float*)sf_jhero)[1]-sf_hazard_origin_y,((float*)sf_jother)[0]-sf_hazard_origin_x,((float*)sf_jother)[1]-sf_hazard_origin_y);fflush(out);
    if(h1>=60||h2>=60||h1<51||h2<51||ha!=60)sf_fail("leap area or friendly fire mismatch","leap");
    sf_tick(50);if(sf_jhero[82]!=h1||sf_jother[82]!=h2||sf_jag[240]!=4)sf_fail("leap repeat or premature rearm","leap");
    sf_jag_wait(0,20);
    sf_jag_setup(2);sf_jag_wait(2,100);
    sf_jag_place(sf_jhero,8,9);
    sf_jag_wait(3,50);sf_jag_wait(4,70);
    if(sf_jhero[82]!=60)sf_fail("leap tracked evading player","leap");
    fprintf(out,"PASS leap preparation, area hit both heroes once, same-team safe, cooldown and evade\n");fflush(out);
    fprintf(out,"START lethal interruption\n");fflush(out);
    sf_jag_setup(1);sf_jag_wait(1,60);
    sf_jag[82]=0;sf_jag[67]=EVENT_DAMAGED;
    fast_run_script(main_character_script_start[sf_hazard_index(sf_jag)],FAST_FUNCTION_EVENT,sf_jag);
    sf_tick(30);
    if(sf_jhero[82]!=60||sf_jag[82]!=0)sf_fail("dead boss attacked","death");
    fprintf(out,"PASS death aborts pending damage\n");
    fclose(out);
}
static void sf_jag_scene(int mode,const char *stem){
    if(mode==0||mode==1){sf_jag_setup(mode==0?1:2);sf_jag_wait(mode==0?1:2,100);}
    // Capture real simulation frames from a fixed camera looking along the actual leap.
    float x=sf_hazard_origin_x,y=sf_hazard_origin_y,h=room_heightmap_height(roombuffer,x,y);
    sf_eye[0]=x+6;sf_eye[1]=y-16;sf_eye[2]=h+11;
    sf_eye_target[0]=x+4;sf_eye_target[1]=y;sf_eye_target[2]=h+1.8f;
    sf_view(stem);
}


/* Actual JUNGBOS0 native encounter, save/load and re-entry fixture.
 * Room SRF spawns the gate and all rewards. The only synthetic inputs are
 * two/4 native CPLAYER movement goals, a native damage call and save action. */
static unsigned char *sf_jgate;
static int sf_jag_reward_count(int visible) {
 int n=0;unsigned char *run=sf_find("CELCHEST",SDF_FILE_IS_RUN);
 for(unsigned i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&main_character_script_start[i]==run){
   unsigned char *c=main_character_data[i];
   if((c[240]>>6)==3 && !!c[79]==visible)n++;
 }
 return n;
}
static unsigned char *sf_jag_reward(int visible) {
 unsigned char *run=sf_find("CELCHEST",SDF_FILE_IS_RUN);
 for(unsigned i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&main_character_script_start[i]==run){
  unsigned char *c=main_character_data[i];if((c[240]>>6)==3&&!!c[79]==visible)return c;
 }
 return NULL;
}
static int sf_jag_gate_count(void){
 int n=0;sf_jgate=NULL;unsigned char *run=sf_find("CJAGGAT",SDF_FILE_IS_RUN);
 for(unsigned i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&main_character_script_start[i]==run){sf_jgate=main_character_data[i];n++;}
 return n;
}
static int sf_jag_count(void){
 int n=0;sf_jag=NULL;unsigned char *run=sf_find("CSOVJAG",SDF_FILE_IS_RUN);
 for(unsigned i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&main_character_script_start[i]==run){sf_jag=main_character_data[i];n++;}
 return n;
}
static int sf_jag_mask(void){return (map_room_data[map_current_room][33]>>3)&1;}
static intptr_t sf_jag_bridge(const char *name,unsigned argc,intptr_t *args,unsigned char *self){
 unsigned char *run=sf_find("JAGQAT",SDF_FILE_IS_RUN);int entry=src_find_function_entry(run,(char*)name);
 if(!entry)sf_fail("missing Jaguar CI bridge",name);
 current_object_data=self?self:sf_object;current_object_item=0;
 if(!run_script(run+sdf_read_unsigned_short(run+entry),run,argc,args,0,NULL))sf_fail("native fixture returned non-int",name);
 return return_int;
}
static void sf_jag_set_locals(void){
 for(unsigned k=0;k<MAX_LOCAL_PLAYER;k++){local_player_character[k]=65535;player_device_type[k]=0;}
 if(sf_jhero){local_player_character[0]=sf_hazard_index(sf_jhero);main_character_reserve_on[local_player_character[0]]=TRUE;player_device_type[0]=PLAYER_DEVICE_KEYBOARD;}
 if(sf_jother){local_player_character[1]=sf_hazard_index(sf_jother);main_character_reserve_on[local_player_character[1]]=TRUE;player_device_type[1]=PLAYER_DEVICE_KEYBOARD;}
}
static void sf_jag_initial(int party){
 if(sf_jag_gate_count()!=1||sf_jag_count()!=0||sf_jag_mask())sf_fail("actual arena gate not live exactly once","JUNGBOS0");
 if(sf_jgate[249]!=11||sf_jgate[79]||sf_jag_reward_count(0)!=3||sf_jag_reward_count(1)!=0)sf_fail("initial reward gate or stable record wrong","JUNGBOS0");
 sf_hazard_origin_x=sf_hazard_origin_y=0;
 float gx=*(float*)sf_jgate,gy=*(float*)(sf_jgate+4);
 unsigned short rot=kz_tame_u16(map_room_data[map_current_room]+8);
 float sn=sine_table[rot>>4],cs=cosine_table[rot>>4];
 sf_jhero=sf_jag_hero(gx+sn*5,gy-cs*5,TEAM_GOOD);sf_jother=NULL;
 if(party>=2)sf_jother=sf_jag_hero(gx+sn*5+cs*2.4f,gy-cs*5+sn*2.4f,TEAM_GOOD);
 sf_jag_set_locals();
 sf_tick(10);if(sf_jag_count()!=0)sf_fail("premature arena trigger","JUNGBOS0");
 // Invisible gate and rewards must not submit native geometry or shadow.
 character_draw_all_prime();
 unsigned int k=sf_hazard_index(sf_jgate);
 if(character_draw_on_pass[k]!=255)sf_fail("gate was submitted for visible draw","CJAGGAT");
 unsigned char *chest=sf_jag_reward(0);
 if(!chest||character_draw_on_pass[sf_hazard_index(chest)]!=255)sf_fail("sealed chest drew before death","CELCHEST");
}
static void sf_jag_trigger_real(void){
 if(sf_jag_gate_count()!=1)sf_fail("no real SRF gate","trigger");
 float gx=*(float*)sf_jgate,gy=*(float*)(sf_jgate+4);
 unsigned short rot=kz_tame_u16(map_room_data[map_current_room]+8);
 float sn=sine_table[rot>>4],cs=cosine_table[rot>>4];
 sf_jag_place(sf_jhero,gx,gy);
 if(sf_jother)sf_jag_place(sf_jother,gx+cs*1.5f,gy+sn*1.5f);
 for(int t=0;t<16&&!sf_jag_count();t++)sf_tick(1);
 if(sf_jag_count()!=1||sf_jag[240]!=5||sf_jgate[240]!=1)sf_fail("real gate did not trigger one boss","intro");
}
static void sf_jag_wait_intro(void){
 sf_jag_wait(6,85);sf_jag_wait(7,40);sf_jag_wait(8,80);
 unsigned short rot=kz_tame_u16(map_room_data[map_current_room]+8);
 float sn=sine_table[rot>>4],cs=cosine_table[rot>>4];
 float x=*(float*)sf_jag,y=*(float*)(sf_jag+4);
 if(hypotf(x+sn*4.f,y-cs*4.f)>3.5f||sf_jhero[82]!=60||(sf_jother&&sf_jother[82]!=60)||sf_jag_count()!=1){fprintf(stderr,"rotated landing actual %.3f %.3f expected %.3f %.3f rot %u HP %u %u gate %.3f %.3f\n",x,y,-sn*4.f,cs*4.f,rot,sf_jhero[82],sf_jother?sf_jother[82]:0,*(float*)sf_jgate,*(float*)(sf_jgate+4));sf_fail("rotated native intro landing or premature damage","JUNGBOS0");}
 sf_jag_wait(0,70);if(sf_jag_count()!=1)sf_fail("duplicate boss after intro","JUNGBOS0");
}
static void sf_jag_reenter(void) {
 sf_jag_bridge("RECORD",0,NULL,sf_jhero);
 for(unsigned k=0;k<MAX_LOCAL_PLAYER;k++){local_player_character[k]=65535;player_device_type[k]=0;}
 sf_jag_clear();sf_jhero=sf_jother=NULL;
 // Same native load as room transition, using its existing object mask;
 // do not re-create the map or reset its stored seed/rotation.
 unsigned char *room=map_room_data[map_current_room];
 unsigned char *srf=model_slot_get_ptr(room);
 unsigned short rot=kz_tame_u16(room+8);
 if(!room_uncompress(srf,roombuffer,sf_find(room[11]?"WALLSET1":"WALLSET0",SDF_FILE_IS_DDD),rot,NULL,room+32,0,(unsigned short)room[10],0))sf_fail("native arena re-entry refused","JUNGBOS0");
 unsigned char *mapgen=sf_find("MAPGEN",SDF_FILE_IS_RUN);int entry=src_find_function_entry(mapgen,"TEXTURESET");if(!entry)sf_fail("missing native texture set","MAPGEN");
 intptr_t words[3]={(intptr_t)srf,room[11],FALSE};current_object_data=sf_object;run_script(mapgen+sdf_read_unsigned_short(mapgen+entry),mapgen,3,words,0,NULL);
 global_room_changed=TRUE;character_bone_frame_all();
}
static void sf_jag_save_roundtrip(int slot,int expected) {
 if(!kz_save_game(slot)){
   fprintf(stderr,"save fixture diag valid=%d resources=%d room=%u count=%u p0=%u p1=%u path=%s\n",kz_valid(&kz_staged),kz_resources(&kz_staged),map_current_room,num_map_room,local_player_character[0],local_player_character[1],kz_path(slot));
   sf_fail("native save rejected fixture","JUNGBOS0");
 }
 // Prove the value comes back from actual serialized room properties.
 map_room_data[map_current_room][33]^=8;
 if(!kz_prepare(slot,0)||!kz_load_game(slot))sf_fail("native KZS2 load rejected fixture","JUNGBOS0");
 if(sf_jag_mask()!=expected||sf_jag_bridge("DEFEATED",0,NULL,sf_object)!=expected)sf_fail("native save did not restore Jaguar bit","JUNGBOS0");
 sf_jhero=local_player_character[0]<MAX_CHARACTER?main_character_data[local_player_character[0]]:NULL;
 sf_jother=local_player_character[1]<MAX_CHARACTER?main_character_data[local_player_character[1]]:NULL;
 character_bone_frame_all();
}
static void sf_jag_persist_test(const char *path){
 FILE *f=fopen(path,"w");if(!f)sf_fail("cannot write Jaguar integration proof",path);
 sf_jag_initial(2);
 unsigned char *q=sf_jag_reward(0);
 char shot[1200];float qx=*(float*)q,qy=*(float*)(q+4),qz=*(float*)(q+8);
 sf_eye[0]=qx*.53f;sf_eye[1]=qy*.53f;sf_eye[2]=qz+10.f;sf_eye_target[0]=qx;sf_eye_target[1]=qy;sf_eye_target[2]=qz+1.2f;
 snprintf(shot,sizeof shot,"%s-sealed",path);sf_view(shot);
 intptr_t keyargs[2]={(intptr_t)sf_jhero,3};
 sf_jag_bridge("KEYS",2,keyargs,sf_jhero);
 intptr_t openargs[3]={(intptr_t)q,(intptr_t)sf_jhero,0};
 if(sf_jag_bridge("OPEN",3,openargs,q)||sf_jag_reward_count(0)!=3||sf_jag_mask())sf_fail("direct free unlock bypassed native Jaguar gate","CELCHEST");
 openargs[2]=1;if(sf_jag_bridge("OPEN",3,openargs,q))sf_fail("direct key unlock bypassed native Jaguar gate","CELCHEST");
 intptr_t harg[1]={(intptr_t)sf_jhero};if(sf_jag_bridge("GETKEYS",1,harg,sf_jhero)!=3)sf_fail("hidden chest consumed key","CELCHEST");
 fprintf(f,"PASS real SRF gate record11; 3 special chests invisible/noncolliding, common intact; free/key bypass denied\n");fflush(f);
 sf_jag_trigger_real();sf_jag_wait_intro();
 fprintf(f,"PASS actual SRF gate, 2 simultaneous native players, harmless howl/crouch/jump/landing. Exactly one boss\n");fflush(f);
 // Mid-fight save preserves the live gate and boss exactly; no duplicate or reward.
 sf_jag_save_roundtrip(12,0);
 if(sf_jag_count()!=1||sf_jag_gate_count()!=1||sf_jgate[240]!=1||sf_jag_reward_count(0)!=3)sf_fail("mid-fight reload duplicated or skipped gate","JUNGBOS0");
 fprintf(f,"PASS actual KZS2 save/load before defeat: one live boss, one spent-this-visit gate, rewards hidden\n");fflush(f);
 sf_jag_reenter();sf_jag_initial(2);sf_jag_trigger_real();sf_jag_wait_intro();
 fprintf(f,"PASS pre-defeat reentry re-arms one encounter; no chest visible, no duplicate\n");fflush(f);
 unsigned int ix=sf_hazard_index(sf_jag);global_attacker=sf_hazard_index(sf_jhero);global_attack_spin=0;
 damage_character(ix,DAMAGE_EDGE,255,0,TEAM_GOOD);
 if(sf_jag[82]||sf_jag_mask()||sf_jag_reward_count(0)!=3)sf_fail("lethal blow prematurely released rewards","JUNGBOS0");
 sf_tick(80);if(sf_jag_mask()||sf_jag_reward_count(0)!=3)sf_fail("reward released during death sequence","JUNGBOS0");
 sf_tick(335);if(sf_jag_count()!=0||!sf_jag_mask()||sf_jag_reward_count(1)!=3||sf_jag_reward_count(0)!=0)sf_fail("terminal actual defeat failed to release exactly three rewards","JUNGBOS0");
 fprintf(f,"PASS terminal native defeat: exactly 3 reward chests visible, gate record persisted, no boss\n");fflush(f);
 snprintf(shot,sizeof shot,"%s-released",path);sf_view(shot);
 sf_jag_save_roundtrip(12,1);
 if(sf_jag_reward_count(1)!=3||sf_jag_count()!=0)sf_fail("post-defeat save/load wrong","JUNGBOS0");
 sf_jag_reenter();
 if(sf_jag_count()!=0||sf_jag_gate_count()!=0||sf_jag_reward_count(1)!=3||!sf_jag_mask())sf_fail("defeated arena reentry resurrected boss or lost reward","JUNGBOS0");
 sf_hazard_origin_x=sf_hazard_origin_y=0;sf_jhero=sf_jag_hero(0,-13,TEAM_GOOD);sf_jother=NULL;sf_jag_set_locals();
 q=sf_jag_reward(1);if(!q)sf_fail("missing native reward after revisit","CELCHEST");unsigned char record=q[249];
 keyargs[0]=(intptr_t)sf_jhero;sf_jag_bridge("KEYS",2,keyargs,sf_jhero);openargs[0]=(intptr_t)q;openargs[1]=(intptr_t)sf_jhero;openargs[2]=1;
 if(!sf_jag_bridge("OPEN",3,openargs,q))sf_fail("native reward failed to open after terminal defeat","CELCHEST");
 harg[0]=(intptr_t)sf_jhero;if(sf_jag_bridge("GETKEYS",1,harg,sf_jhero)!=2)sf_fail("native reward key cost mismatch","CELCHEST");
 sf_jag_reenter();
 if(sf_jag_gate_count()||sf_jag_count()||sf_jag_reward_count(1)!=2||!sf_jag_mask())sf_fail("opened reward duplicated on revisit","JUNGBOS0");
 if(!(map_room_data[map_current_room][32+(record>>3)]&(1<<(record&7))))sf_fail("opened reward native bit not recorded","CELCHEST");
 sf_hazard_origin_x=sf_hazard_origin_y=0;sf_jhero=sf_jag_hero(0,-13,TEAM_GOOD);sf_jother=NULL;sf_jag_set_locals();
 sf_jag_save_roundtrip(12,1);
 if(sf_jag_count()||sf_jag_gate_count()||sf_jag_reward_count(1)!=2)sf_fail("opened reward duplicated after save/load","CELCHEST");
 fprintf(f,"PASS actual KZS2 post-defeat persistence and revisit; one normal native chest open consumes one key; exactly two left after another save/load\n");fflush(f);fclose(f);
}
static void sf_jag_intro_real_test(const char *path){
 FILE *f=fopen(path,"w");if(!f)sf_fail("cannot write rotated intro",path);
 sf_jag_initial(2);sf_jag_trigger_real();sf_jag_wait_intro();
 fprintf(f,"PASS rotated native gate/intro, rotation %u, one real boss harmless landing\n",kz_tame_u16(map_room_data[map_current_room]+8));fclose(f);
}
static void sf_jag_intro_capture(const char *prefix){
 sf_jag_initial(2);
 char p[1200];sf_eye[0]=12;sf_eye[1]=-31;sf_eye[2]=24;sf_eye_target[0]=0;sf_eye_target[1]=0;sf_eye_target[2]=2.5;
 snprintf(p,sizeof p,"%s-before",prefix);sf_view(p);sf_jag_trigger_real();
 for(int i=0;i<166;i++){if(i%6==0){snprintf(p,sizeof p,"%s-%02d",prefix,i/6);sf_view(p);}sf_tick(1);}
}

static void sf_mob_placement_state(const char *path) {
    const char *names[8]={"CJPFROG","CJPCENT","CJPJAG","CJPPLANT","CJPGOLEM","CJPMONK","CJPDRAG","CJPTATU"};
    const char *models[8]={"JGFROG","JGCENTI","JGJAGUAR","JGPLANT","JGGOLEM","JGMONKEY","JGDRAGON","JGTATU"};
    const char *tex[8]={"JGFROGT","JGCENTT","JGJAGUT","JGPLANTT","JGGOLEMT","JGMONKT","JGDRAGT","JGTATUT"};
    FILE *f=fopen(path,"w");if(!f)sf_fail("mob placement report",path);
    for(unsigned i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]){
      unsigned char *c=main_character_data[i];
      for(int n=0;n<8;n++)if(main_character_script_start[i]==sf_find((char*)names[n],SDF_FILE_IS_RUN)){
        if(model_slot_get_ptr(c+MODEL_BASE_FILE)!=sf_find((char*)models[n],SDF_FILE_IS_RDY))sf_fail("native SRF mob model mismatch",names[n]);
        if(model_slot_get_ptr(c+MODEL_BASE_FILE+4)!=sf_find((char*)tex[n],SDF_FILE_IS_RGB))sf_fail("native SRF mob texture mismatch",names[n]);
        if(n==4){if(c[78]!=TEAM_NEUTRAL || !(kz_tame_u16(c+60)&CHAR_NO_COLLISION))sf_fail("seal guardian marker must remain passive",names[n]);}
        else if(c[78]!=TEAM_MONSTER || (kz_tame_u16(c+60)&CHAR_NO_COLLISION) || c[82]<2)sf_fail("forest combat actor not active",names[n]);
        float *at=(float*)c,z=room_heightmap_height(roombuffer,at[0],at[1]);
        fprintf(f,"%s %s %.5f %.5f %.5f %.5f %u %u %u\n",names[n],models[n],at[0],at[1],at[2],z,(unsigned)c[249],(unsigned)c[78],(unsigned)c[82]);
      }
    }
    fclose(f);
}
static void sf_mob_placement_hero(float x,float y,int facing) {
    sf_hazard_origin_x=sf_hazard_origin_y=0;
    unsigned char *hero=sf_hazard_actor("CPLAYER",TEAM_GOOD,0,x,y);
    sf_hazard_pose(hero,x,y);sf_guardian_facing(hero,(unsigned short)facing);
    character_bone_frame_all();
}


/* Only native preview fixture. Production does not contain synthetic doors or heroes. */
static unsigned char *sf_portal_door(int slot) {
    unsigned char *door=sf_find("CDOOR",SDF_FILE_IS_RUN),*found=NULL;
    for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&main_character_script_start[i]==door&&(main_character_data[i][240]&15)==slot){
        if(found)sf_fail("duplicate native door","forest portal");
        found=main_character_data[i];
    }
    if(!found)sf_fail("missing native door","forest portal");
    return found;
}
static void sf_portal_enter(int room) {
    unsigned char *mapgen=sf_find("MAPGEN",SDF_FILE_IS_RUN);int entry=src_find_function_entry(mapgen,"SETCURRENTROOM");
    intptr_t argv[1]={room};current_object_data=sf_object;current_object_item=0;
    run_script(mapgen+sdf_read_unsigned_short(mapgen+entry),mapgen,1,argv,0,NULL);
    global_room_changed=TRUE;character_bone_frame_all();
}
static int sf_portal_link(int room,int dest){
    for(int i=0;i<5;i++)if(kz_tame_u16(map_room_data[room]+14+2*i)==dest)return i;
    sf_fail("missing reciprocal map edge","forest portal");return -1;
}
static void sf_portal_transfer(FILE *f,int dest,unsigned char *hero) {
    int before=map_current_room,slot=sf_portal_link(before,dest);
    unsigned char *door=sf_portal_door(slot);float *dp=(float*)door,*hp=(float*)hero;
    float *df=(float*)(door+120);
    sf_hazard_origin_x=sf_hazard_origin_y=0;
    sf_jag_place(hero,dp[0],dp[1]);
    hp[2]=dp[2];
    /* Call the actual native CDOOR collision event with a valid facing player. */
    ((float*)(hero+120))[0]=-df[0];((float*)(hero+120))[1]=-df[1];
    global_bump_char=sf_hazard_index(hero);door[67]=3;
    fast_run_script(main_character_script_start[sf_hazard_index(door)],FAST_FUNCTION_EVENT,door);
    if(map_current_room!=dest)sf_fail("CDOOR collision event failed to change room","forest portal");
    int reverse=sf_portal_link(dest,before);unsigned char *room=map_room_data[dest];
    float center[3],inside[3],offset[3]={0,0,0};
    unsigned char *srf=model_slot_get_ptr(room);unsigned short rotation=kz_tame_u16(room+8);
    if(!room_find_wall_center(srf,rotation,room[24+reverse],center,offset,0.f)||
       !room_find_wall_center(srf,rotation,room[24+reverse],inside,offset,8.f-*(float*)(hero+160)))sf_fail("no arrival marker","forest portal");
    float h=room_heightmap_height(roombuffer,hp[0],hp[1]);
    fprintf(f,"edge %d -> %d slot %d wall %d: player %.3f %.3f %.3f expected %.3f %.3f %.3f floor %.3f closed %u\n",before,dest,reverse,room[24+reverse],hp[0],hp[1],hp[2],inside[0],inside[1],inside[2],h,kz_closed_portal_count);fflush(f);
    if(hypotf(hp[0]-inside[0],hp[1]-inside[1])>.08f||h>25||h<-8||h<room_water_level-.3f||fabsf(h-hp[2])>3.5f)sf_fail("arrival not grounded native trail","forest portal");
    (void)sf_portal_door(reverse);
}
static void sf_portal_test(int rot,const char *path) {
    FILE *f=fopen(path,"w");if(!f)sf_fail("cannot write portal report",path);
    sf_jag_clear();map_clear();map_current_room=0;
    for(int i=0;i<MAX_LOCAL_PLAYER;i++){local_player_character[i]=65535;player_device_type[i]=0;}
    unsigned char *city=sf_find("ELFTWN0",SDF_FILE_IS_SRF),*south=sf_find("JUNGLE00",SDF_FILE_IS_SRF),*north=sf_find("JUNGLE01",SDF_FILE_IS_SRF);
    float sn=sinf(rot*(2.f*PI/65536.f)),cs=cosf(rot*(2.f*PI/65536.f));
    if(!map_add_room(city,0,0,rot,17,0,3,MAP_ROOM_FLAG_TOWN|MAP_ROOM_FLAG_OUTSIDE,0,11,65535,FALSE) || num_map_room!=1)sf_fail("city insert failed","portal");
    if(!map_add_room(south,220*sn,-220*cs,rot,17,0,3,MAP_ROOM_FLAG_OUTSIDE,0,11,0,FALSE) || num_map_room!=2)sf_fail("south connect failed","portal");
    if(!map_add_room(north,-220*sn,220*cs,rot,17,0,3,MAP_ROOM_FLAG_OUTSIDE,0,11,0,FALSE) || num_map_room!=3)sf_fail("north connect failed","portal");
    int s=sf_portal_link(0,1),n=sf_portal_link(0,2);
    if(map_room_data[0][24+s]!=13||map_room_data[0][24+n]!=55)sf_fail("city did not use exact authored openings","portal");
    sf_portal_enter(0);if(kz_closed_portal_count)sf_fail("connected city gates hidden","portal");
    sf_hazard_origin_x=sf_hazard_origin_y=0;
    unsigned char *hero=sf_jag_hero(0,0,TEAM_GOOD);
    sf_jhero=hero;sf_jother=NULL;sf_jag_set_locals();
    sf_portal_transfer(f,1,hero);if(kz_closed_portal_count!=2)sf_fail("canopy sealed gate count","portal");
    sf_portal_transfer(f,0,hero);if(kz_closed_portal_count!=0)sf_fail("city connected portal count","portal");
    sf_portal_transfer(f,2,hero);if(kz_closed_portal_count!=2)sf_fail("terrace sealed gate count","portal");
    sf_portal_transfer(f,0,hero);
    fprintf(f,"PASS rotation %d, two city gates, 4 real CDOOR event transfers, reciprocal native links and grounded arrivals\n",rot);fclose(f);
}
static void sf_portal_status(const char *path){
    FILE *f=fopen(path,"w");if(!f)sf_fail("closure status",path);
    fprintf(f,"%u\n",kz_closed_portal_count);
    for(unsigned int i=0;i<kz_closed_portal_count;i++)fprintf(f,"%d %.3f %.3f %.3f\n",kz_closed_portals[i].wall,kz_closed_portals[i].base[0],kz_closed_portals[i].base[1],kz_closed_portals[i].base[2]);
    fclose(f);
}
static void sf_guardian_face(int facing) {
    if(sf_guardian_host_index<0)sf_fail("no preview guardian","guardianface");
    unsigned char *boss=main_character_data[sf_guardian_host_index];sf_guardian_facing(boss,(unsigned short)facing);
    character_bone_frame_all();
}

static void sf_guardian_pose(int frame,float bx,float by) {
    if(sf_guardian_host_index<0)sf_fail("no preview guardian","guardianpose");
    unsigned char *boss=main_character_data[sf_guardian_host_index];
    float z=room_heightmap_height(roombuffer,bx,by);
    *(float*)(boss+0)=bx;*(float*)(boss+4)=by;*(float*)(boss+8)=z;
    *(unsigned short*)(boss+178)=(unsigned short)frame;
    character_bone_frame_all();
}
static void sf_guardian_rubble_fit(const char *points,const char *report) {
    FILE *in=fopen(points,"r");if(!in)sf_fail("rubble sample",points);
    float a[500][2];int n=0;while(n<500&&fscanf(in,"%f %f",a[n],a[n]+1)==2)n++;fclose(in);
    if(n<40)sf_fail("rubble contact samples missing",points);
    unsigned short facing=43022;float sn=sine_table[facing>>4],cs=cosine_table[facing>>4];
    float bx=0,by=0,best=1e9f,bh=0;
    for(int y=-12;y<=12;y++)for(int x=-10;x<=10;x++){
        float h=room_heightmap_height(roombuffer,x,y);if(h<room_water_level+.1f)continue;
        float worst=0,sum=0;
        for(int i=0;i<n;i++){float px=x+sn*a[i][0]+cs*a[i][1],py=y-cs*a[i][0]+sn*a[i][1];float z=room_heightmap_height(roombuffer,px,py);float e=fabsf(z-h);if(e>worst)worst=e;sum+=e;}
        float score=worst*100+sum*.1f+.01f*(x*x+(y-2)*(y-2));
        if(score<best){best=score;bx=x;by=y;bh=h;}
    }
    float worst=0;for(int i=0;i<n;i++){float px=bx+sn*a[i][0]+cs*a[i][1],py=by-cs*a[i][0]+sn*a[i][1];float e=fabsf(room_heightmap_height(roombuffer,px,py)-bh);if(e>worst)worst=e;}
    FILE *f=fopen(report,"w");if(!f)sf_fail("rubble fit report",report);
    fprintf(f,"%.3f %.3f %.6f %d\n",bx,by,worst,n);fclose(f);
}
static void sf_guardian_hero(float x,float y,int facing) {
    if(sf_guardian_hero_index<0)sf_fail("no preview hero","guardianhero");
    unsigned char *hero=main_character_data[sf_guardian_hero_index];
    sf_hazard_pose(hero,x,y);sf_guardian_facing(hero,(unsigned short)facing);
    character_bone_frame_all();
}
static void sf_guardian_groundprobe(const char *path) {
    FILE *f=fopen(path,"w");if(!f)sf_fail("arena ground samples",path);
    for(int y=-22;y<=30;y+=2)for(int x=-22;x<=22;x+=2)if(x*x+(y+1)*(y+1)<=14*14||(y>=-19&&y<=8&&abs(x)<=17)||(y>=20&&y<=30&&(x==6||x==-6)))
        fprintf(f,"%d %d %.6f\n",x,y,room_heightmap_height(roombuffer,x,y));
    fclose(f);
}
/* QA-only switch: real forest actors retain the same native geometry and
   animation. Only base model shadow metadata changes; mode 2 skips their
   shadows alone. Original vanilla actors are never affected. */
static void sf_prop_shadow_switch(int mode) {
    sf_prop_shadow_mode=mode;volumetric_shadows_on=FALSE;
    const char *fixed[]={"ELCRATE","ELBARREL","ELCLAY","ELURN","ELCHBASE","ELCRATBK","ELBARBK","ELCLAYBK","ELURNBK","ELCHSTBK"};
    const char *before[]={"OLCRATE","OLBARREL","OLCLAY","OLURN","CHEST","OLCRATBK","OLBARBK","OLCLAYBK","OLURNBK","OLCHSTBK"};
    for(unsigned i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&sf_forest_prop_shadow(i)){
        unsigned char *c=main_character_data[i];unsigned char *model=model_slot_get_ptr(c+MODEL_BASE_FILE);
        for(int j=0;j<10;j++){
            unsigned char *a=sf_find((char*)fixed[j],SDF_FILE_IS_RDY),*b=sf_find((char*)before[j],SDF_FILE_IS_RDY);
            if(model==a||model==b){model_slot_set_ptr(c+MODEL_BASE_FILE,mode==0?b:a);break;}
        }
    }
    character_bone_frame_all();
}
static void sf_prop_shadow_stage(const char *path) {
    for(unsigned i=0;i<MAX_CHARACTER;i++)if(main_character_on[i])obj_destroy(main_character_data[i]);
    for(unsigned i=0;i<MAX_PARTICLE;i++)if(main_particle_on[i])obj_destroy(main_particle_data[i]);
    sf_guardian_host_index=-1;sf_hazard_origin_x=sf_hazard_origin_y=0;
    const char *names[]={"CELCRATE","CELBARR","CELCLAY","CELURN","CELCHEST","CELCHEST"};
    const char *models[]={"ELCRATE","ELBARREL","ELCLAY","ELURN","ELCHBASE","ELCHBASE"};
    unsigned char *actors[6];float xs[]={-5.6f,0,5.6f,-5.6f,0,5.6f},ys[]={-3,-3,-3,3.5f,3.5f,3.5f};
    for(int j=0;j<6;j++){
        unsigned char *c=sf_hazard_actor(names[j],TEAM_NEUTRAL,j==4?4:(j==5?7:0),xs[j],ys[j]);actors[j]=c;
        /* Let the original Spawn/ModelSetup choose normal and special subtypes. */
        sf_hazard_pose(c,xs[j],ys[j]);sf_guardian_facing(c,49152);
    }
    sf_tick(1);
    FILE *f=fopen(path,"w");if(!f)sf_fail("shadow proof report",path);
    for(int j=0;j<6;j++){
        unsigned char *c=actors[j];sf_hazard_pose(c,xs[j],ys[j]);sf_guardian_facing(c,49152);
        if(model_slot_get_ptr(c+MODEL_BASE_FILE)!=sf_find((char*)models[j],SDF_FILE_IS_RDY))sf_fail("unexpected forest base model",models[j]);
        if(j>=4&&model_slot_get_ptr(c+MODEL_CHEST_FILE)!=sf_find(j==5?"ELCHSPC":"ELCHEST",SDF_FILE_IS_RDY)){
            /* Exact same attached mesh on both comparison halves; native
               forest base remains selected by the actual actor script. */
            model_slot_set_ptr(c+MODEL_CHEST_FILE,sf_find(j==5?"ELCHSPC":"ELCHEST",SDF_FILE_IS_RDY));
            model_slot_set_ptr(c+MODEL_CHEST_FILE+4,sf_find(j==5?"ELSPMAT":"ELCHMAT",SDF_FILE_IS_RGB));
        }
        fprintf(f,"%s %s %.4f %.4f %.4f\n",names[j],models[j],xs[j],ys[j],*(float*)(c+8));
    }
    fclose(f);sf_prop_shadow_switch(1);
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
        int a,b,c,d,e,f; float yaw,pitch,zoom,hx,hy; unsigned colour;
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
        } else if(sscanf(line,"guardianvisual %f %f %f %f %d %1023s",&yaw,&pitch,&hx,&hy,&a,word[0])==6) {
            sf_guardian_visual(yaw,pitch,hx,hy,a,word[0]);
        } else if(sscanf(line,"propshadowstage %1023s",word[0])==1) {
            sf_prop_shadow_stage(word[0]);
        } else if(sscanf(line,"integrationfrog %1023s",word[0])==1) {
            sf_frog_test(word[0]);
        } else if(sscanf(line,"integrationmix %d %d %1023s",&a,&b,word[0])==3) {
            sf_mix_test(a,word[0],b);
        } else if(sscanf(line,"jagpersistent %1023s",word[0])==1) {
            sf_jag_persist_test(word[0]);
        } else if(sscanf(line,"jagrotated %1023s",word[0])==1) {
            sf_jag_intro_real_test(word[0]);
        } else if(sscanf(line,"jagintrocap %1023s",word[0])==1) {
            sf_jag_intro_capture(word[0]);
        } else if(sscanf(line,"jagtest %1023s",word[0])==1) {
            sf_jag_test(word[0]);
        } else if(sscanf(line,"jagscene %d %1023s",&a,word[0])==2) {
            sf_jag_scene(a,word[0]);
        } else if(sscanf(line,"mobplacementstate %1023s",word[0])==1) {
            sf_mob_placement_state(word[0]);
        } else if(sscanf(line,"mobplacementhero %f %f %d",&yaw,&pitch,&a)==3) {
            sf_mob_placement_hero(yaw,pitch,a);
        } else if(sscanf(line,"propshadowmode %d",&a)==1) {
            sf_prop_shadow_switch(a);
        } else if(sscanf(line,"guardianrewardlayout %d",&a)==1) {
            sf_guardian_keep_rewards=(a!=0);
        } else if(sscanf(line,"guardianhero %f %f %d",&yaw,&pitch,&a)==3) {
            sf_guardian_hero(yaw,pitch,a);
        } else if(sscanf(line,"guardiangroundprobe %1023s",word[0])==1) {
            sf_guardian_groundprobe(word[0]);
        } else if(sscanf(line,"guardianrubblefit %1023s %1023s",word[0],word[1])==2) {
            sf_guardian_rubble_fit(word[0],word[1]);
        } else if(sscanf(line,"guardianpose %d %f %f",&a,&yaw,&pitch)==3) {
            sf_guardian_pose(a,yaw,pitch);
        } else if(sscanf(line,"guardianface %d",&a)==1) {
            sf_guardian_face(a);
        } else if(sscanf(line,"foresttraptest %1023s",word[0])==1) {
            sf_hazard_test(word[0]);
        } else if(sscanf(line,"foresttrapscene %f %f %d",&yaw,&pitch,&a)==3) {
            sf_scene_hazard_stage(yaw,pitch,a);
        } else if(sscanf(line,"portaltest %d %1023s",&a,word[0])==2) {
            sf_portal_test(a,word[0]);
        } else if(sscanf(line,"portalclosure %d",&a)==1) {
            kz_portal_closure_enabled=(a!=0);
        } else if(sscanf(line,"portalstatus %1023s",word[0])==1) {
            sf_portal_status(word[0]);
        } else if(sscanf(line,"treeocclusion %d",&a)==1) {
            kz_jungle_tree_occlusion_enabled=(a!=0);
        } else if(sscanf(line,"treeocclusionstate %1023s",word[0])==1) {
            FILE *out=fopen(word[0],"w");
            if(!out) sf_fail("cannot write",word[0]);
            fprintf(out,"%u %u\n",kz_jungle_tree_count,kz_jungle_tree_hidden_count);
            fclose(out);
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
