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
static int sf_shrine_show_ui;
static void sf_shrine_windows_draw(void);
static void sf_view(const char *stem) {
    char path[1200];
    int w=(int)screen_x,h=(int)screen_y,outside=map_room_data[map_current_room][13]&4;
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
    sdf_get_filename(sdf_find_index_by_data(model_slot_get_ptr(map_room_data[map_current_room])),name,&kind);
    kz_region=kz_room_region(map_room_data[map_current_room],4);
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
    if(sf_shrine_show_ui)sf_shrine_windows_draw();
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

static void sf_mix_dragon_chase(const char *path){
 sf_mix_clear();int found=0;float x0=0,y0=0;
 for(int r=0;r<=16&&!found;r+=2)for(int y=-r;y<=r&&!found;y+=2)for(int x=-r;x<=r&&!found;x+=2){
   float h=room_heightmap_height(roombuffer,x,y);if(h<room_water_level+.3f)continue;
   int ok=1;for(int xx=-2;xx<=12&&ok;xx++)for(int yy=-3;yy<=3;yy++)if(fabsf(room_heightmap_height(roombuffer,x+xx,y+yy)-h)>.45f){ok=0;break;}
   if(ok){x0=x;y0=y;found=1;}
 }
 if(!found)sf_fail("no broad flat long-flight path","dragon chase");
 sf_hazard_origin_x=x0;sf_hazard_origin_y=y0;
 unsigned char *d=sf_hazard_actor("CJPDRAG",TEAM_MONSTER,0,0,0),*h=sf_mix_player(TEAM_GOOD,9.2f,0);
 local_player_character[0]=sf_hazard_index(h);player_device_type[0]=PLAYER_DEVICE_KEYBOARD;
 sf_guardian_facing(d,0);sf_guardian_facing(h,32768);kz_tame_put16(d+176,1);
 float initial=hypotf(*(float*)h-*(float*)d,*(float*)(h+4)-*(float*)(d+4)),at=0,moved=0,hover=0;
 int wind=-1,impact=-1,damage=0;
 for(int t=0;t<150;t++){
   sf_tick(1);
   float *dp=(float*)d,*hp=(float*)h;
   if(wind<0){
      moved=fmaxf(moved,hypotf(dp[0]-x0,dp[1]-y0));
      hover=fmaxf(hover,dp[2]-room_heightmap_height(roombuffer,dp[0],dp[1]));
      if(d[65]==ACTION_SLASH_RIGHT){wind=t;at=hypotf(hp[0]-dp[0],hp[1]-dp[1]);}
   }
   if(h[82]<100){impact=t;damage=100-h[82];break;}
 }
 FILE *f=fopen(path,"w");if(!f)sf_fail("dragon chase report",path);
 fprintf(f,"initial distance %.3f pursuit movement %.3f hover %.3f dive tick %d distance %.3f impact tick %d HP damage %d\n",initial,moved,hover,wind,at,impact,damage);fflush(f);
 if(initial<8.f||moved<3.9f||hover<1.2f||wind<0||at>5.0f||impact<=wind||damage!=3)
   sf_fail("native long dragonfly chase/dive not verified","dragon chase");
 fprintf(f,"PASS native hover chase starts beyond 8u, closes range then attacks and hits once\n");fclose(f);sf_mix_clear();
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
 if(!kz_prepare(slot,0)||!kz_load_game(slot))sf_fail("native KZS3 load rejected fixture","JUNGBOS0");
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
 fprintf(f,"PASS actual KZS3 save/load before defeat: one live boss, one spent-this-visit gate, rewards hidden\n");fflush(f);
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
 fprintf(f,"PASS actual KZS3 post-defeat persistence and revisit; one normal native chest open consumes one key; exactly two left after another save/load\n");fflush(f);fclose(f);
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
        if(c[78]!=TEAM_MONSTER || (kz_tame_u16(c+60)&CHAR_NO_COLLISION) || c[82]<2)sf_fail("forest combat actor not active",names[n]);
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

// Native forest quest evidence: four real SRFs in a PRIVATE disconnected
// staging map. CDOOR.ChangeRoom's respawn path executes normal native
// MapObjectRecord, player carry, MAPGEN.SetCurrentRoom and room spawning.
static const char *sf_core_rooms[5]={"JUNGLE01","JUNGLE03","JUNGLE10","JUNGBOS1","JUNGBOS0"};
static int sf_core_players;
static unsigned char *sf_core_find(const char *name,int id){
    for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&!strncmp((const char*)main_character_script_name[i],name,8) &&
       (id<0||(main_character_data[i][240]>>6)==id))return main_character_data[i];
    return NULL;
}
static void sf_core_call(const char *name,const char *function,unsigned char *actor,int argc,intptr_t *arg){
    unsigned char *run=sf_find((char*)name,SDF_FILE_IS_RUN);
    int entry=src_find_function_entry(run,(char*)function);
    if(!entry)sf_fail("missing native quest function",function);
    unsigned char *old=current_object_data;unsigned short item=current_object_item;
    current_object_data=actor?actor:sf_object;
    run_script(run+sdf_read_unsigned_short(run+entry),run,argc,arg,0,NULL);
    current_object_data=old;current_object_item=item;
}
static void sf_core_pose(unsigned char *a,float x,float y){
    sf_hazard_origin_x=sf_hazard_origin_y=0;
    sf_hazard_pose(a,x,y);
    float *p=(float*)a;p[3]=p[0];p[4]=p[1];
    kz_tame_put16(a+176,0);kz_tame_put16(a+166,0);kz_tame_put16(a+170,0);
}
static unsigned char *sf_core_hero(int n){
    int i=local_player_character[n];
    if(i<0||i>=MAX_CHARACTER||!main_character_on[i]||!kz_forest_is_actor(i,"CPLAYER"))sf_fail("local hero not restored","jade core");
    return main_character_data[i];
}
static void sf_core_clear(void){
    for(int i=0;i<MAX_LOCAL_PLAYER;i++){local_player_character[i]=65535;player_device_type[i]=0;}
    for(int i=0;i<MAX_CHARACTER;i++){main_character_on[i]=FALSE;main_character_reserve_on[i]=FALSE;}
    for(int i=0;i<MAX_PARTICLE;i++)main_particle_on[i]=FALSE;
    main_unused_character_count=MAX_CHARACTER;main_unused_particle_count=MAX_PARTICLE;
}
static void sf_core_isolate_other_mobs(void){
    static const char *others[]={"CJPFROG","CJPCENT","CJPJAG","CJPPLANT","CJPMONK","CJPDRAG","CJPTATU"};
    for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i])
        for(unsigned n=0;n<sizeof others/sizeof *others;n++)if(!strncmp((const char*)main_character_script_name[i],others[n],8)){
            obj_destroy(main_character_data[i]);break;
        }
}
static void sf_core_room(int id){
    fprintf(stderr,"core transition begin %d -> %d\n",map_current_room,id);fflush(stderr);
    if(id<0||id>5)sf_fail("invalid fixture room","jade core");
    unsigned char *door=sf_core_find("CDOOR",-1);
    // The staging rooms deliberately have no campaign graph. Use the same
    // native ChangeRoom(respawn=TRUE) path as a genuine room transition,
    // avoiding a fabricated door connection.
    if(!door){
        global_spawn_team=TEAM_NEUTRAL;global_spawn_subtype=0;
        door=obj_spawn(CHARACTER,0,0,room_heightmap_height(roombuffer,0,0),sf_find("CDOOR",SDF_FILE_IS_RUN),MAX_CHARACTER);
    }
    if(!door)sf_fail("missing temporary native transition door","jade core");
    unsigned idx=sf_hazard_index(door);intptr_t args[2]={id,TRUE};
    sf_core_call("CDOOR","CHANGEROOM",door,2,args);
    fprintf(stderr,"core transition complete %d\n",id);fflush(stderr);
    if(main_character_on[idx]&&!strncmp((const char*)main_character_script_name[idx],"CDOOR",8))obj_destroy(main_character_data[idx]);
    if(map_current_room!=id || kz_forest_current_kind()!=(id>=4?-1:id))sf_fail("real native room transition failed","jade core");
    sf_core_isolate_other_mobs();
    sf_turn=(*((unsigned short*)(map_room_data[id]+8)))*(2.0f*PI/65536.0f);
    character_bone_frame_all();
    for(int n=0;n<sf_core_players;n++){
        unsigned char *h=sf_core_hero(n);sf_core_pose(h,(n-1)*1.3f,0);
    }
    character_bone_frame_all();
}
static void sf_core_init(int players){
    if(players<1||players>4)sf_fail("invalid party size","jade core");
    fprintf(stderr,"core init begin party %d\n",players);fflush(stderr);
    sf_core_clear();map_clear();map_current_room=0;sf_core_players=players;
    for(int i=0;i<5;i++){
        // Test second co-op party with the arena actually rotated.
        unsigned short turn=(players==2&&i==3)?16384:0;
        if(!map_add_room(sf_find((char*)sf_core_rooms[i],SDF_FILE_IS_SRF),i*1300.f,0,turn,17,0,3,
             MAP_ROOM_FLAG_OUTSIDE|(i>=3?MAP_ROOM_FLAG_BOSS:0),3,1,65535,FALSE))sf_fail("private quest room refused",sf_core_rooms[i]);
    }
    fprintf(stderr,"core staged map populated %u\n",num_map_room);fflush(stderr);
    intptr_t first[1]={0};sf_core_call("MAPGEN","SETCURRENTROOM",NULL,1,first);sf_turn=0;
    fprintf(stderr,"core room loaded\n");fflush(stderr);
    sf_core_isolate_other_mobs();
    for(int n=0;n<players;n++){
        global_spawn_class=0;global_spawn_team=TEAM_GOOD;global_spawn_subtype=0;
        unsigned char *h=obj_spawn(CHARACTER,0,0,room_heightmap_height(roombuffer,0,0),sf_find("CPLAYER",SDF_FILE_IS_RUN),MAX_CHARACTER);
        if(!h)sf_fail("native hero spawn refused","jade core");
        unsigned i=sf_hazard_index(h);h[204]=0;h[78]=TEAM_GOOD;h[80]=h[82]=50;h[81]=0;
        h[97+DAMAGE_BASH]=0;h[85]=15;
        fast_run_script(main_character_script_start[i],FAST_FUNCTION_MODELSETUP,h);
        main_character_reserve_on[i]=TRUE;local_player_character[n]=i;player_device_type[n]=PLAYER_DEVICE_KEYBOARD;
        sf_core_pose(h,(n-1)*1.4f,0);
    }
    fprintf(stderr,"core heroes spawned %d\n",players);fflush(stderr);
    global_room_changed=TRUE;pause_active=FALSE;play_game_active=TRUE;
    character_bone_frame_all();
    if(num_map_room!=5||kz_forest_quest.stage[0]||kz_forest_quest.stage[1]||kz_forest_quest.stage[2]||kz_forest_quest.awakened)
        sf_fail("new campaign did not reset forest quest","jade core");
}
static void sf_core_safe_heroes(float x,float y){
    for(int n=0;n<sf_core_players;n++)sf_core_pose(sf_core_hero(n),x+(n-1)*1.2f,y);
}
static void sf_core_kill(int id){
    fprintf(stderr,"core kill begin %d\n",id);fflush(stderr);
    if(kz_forest_current_kind()!=id||kz_forest_quest.stage[id]!=0)sf_fail("guardian must be alive in its room","jade core");
    unsigned char *g=sf_core_find("CJPGOLEM",id);
    if(!g||g[78]!=TEAM_MONSTER||g[82]!=(20*(100+15*(sf_core_players-1))+50)/100)sf_fail("mandatory hostile guardian missing","jade core");
    float *p=(float*)g;float x=p[0],y=p[1];
    // Keep the party away for an observable physical drop before pickup.
    sf_core_safe_heroes(x+8,y+3);
    unsigned gi=sf_hazard_index(g);global_attacker=local_player_character[0];
    damage_character(gi,DAMAGE_BASH,80,0,TEAM_GOOD);
    if(kz_forest_quest.stage[id]!=1||kz_forest_actor_count("CJCORE",id)!=1)sf_fail("actual native defeat did not create one core","jade core");
    // Repeated death notifications must never produce another core.
    if(main_character_on[gi]){g[67]=EVENT_DAMAGED;fast_run_script(main_character_script_start[gi],FAST_FUNCTION_EVENT,g);}
    if(kz_forest_actor_count("CJCORE",id)!=1)sf_fail("duplicate core from death callback","jade core");
    sf_tick(3);
    unsigned char *core=sf_core_find("CJCORE",id);
    float *cp=(float*)core;float dx=cp[0]-x,dy=cp[1]-y;
    if(dx*dx+dy*dy<6.25f)sf_fail("core overlapped the guardian corpse","jade core");
    character_bone_frame_all();
}
static void sf_core_pickup(int id){
    unsigned char *c=sf_core_find("CJCORE",id);
    if(!c||kz_forest_quest.stage[id]!=1)sf_fail("physical core absent","jade core");
    float *p=(float*)c;float x=p[0],y=p[1];
    unsigned char items[4][25],high[4][25];
    for(int n=0;n<sf_core_players;n++){
        unsigned char *h=sf_core_hero(n);
        memcpy(items[n],h+224,25);memcpy(high[n],h+KZ_ITEM_HIGH,25);
        sf_core_pose(h,x+(n%2?.35f:-.35f),y+(n/2?.35f:-.35f));
    }
    sf_tick(16);
    if(kz_forest_quest.stage[id]!=2||kz_forest_actor_count("CJCORE",id))sf_fail("shared pickup not unique","jade core");
    for(int n=0;n<sf_core_players;n++){
        unsigned char *h=sf_core_hero(n);
        if(memcmp(items[n],h+224,25)||memcmp(high[n],h+KZ_ITEM_HIGH,25))sf_fail("quest touched equipment or bag slots","jade core");
    }
}
static void sf_core_dormant(void){
    unsigned char *a=sf_core_find("CJROOTSL",-1);
    if(!a||kz_forest_actor_count("CJROOTSL",-1)!=1||kz_forest_actor_count("CJROOTBS",-1)||
       a[78]!=TEAM_NEUTRAL||!(kz_tame_u16(a+60)&CHAR_NO_COLLISION)||
       kz_tame_u16(a+178)!=305||model_slot_get_ptr(a+MODEL_BASE_FILE)!=sf_find("JROOTBOS",SDF_FILE_IS_RDY))
        sf_fail("one inert approved guardian pile not preserved","jade core");
}
static void sf_core_approach(int id){
    unsigned char *a=sf_core_find("CJALTAR",id);
    if(!a)sf_fail("authored altar absent","jade core");
    float *p=(float*)a;
    float rot=sf_turn,cx=sinf(rot),cy=-cosf(rot);
    float dx=cx-p[0],dy=cy-p[1],d=sqrtf(dx*dx+dy*dy);
    float x=p[0]+dx*3.5f/d,y=p[1]+dy*3.5f/d;
    for(int n=0;n<sf_core_players;n++)sf_core_pose(sf_core_hero(n),x+(n%2?.22f:-.22f),y+(n/2?.22f:-.22f));
    sf_tick(9);
}
static void sf_core_deposit(int id){
    if(kz_forest_quest.stage[id]!=2)sf_fail("deposit requires the matching carried core","jade core");
    sf_core_approach(id);
    unsigned char *a=sf_core_find("CJALTAR",id);
    if(kz_forest_quest.stage[id]!=3||!a||a[79]!=255)sf_fail("altar failed to activate","jade core");
    int all=kz_forest_complete(&kz_forest_quest);
    if(kz_forest_quest.awakened!=all||kz_forest_actor_count("CJROOTBS",-1)!=all||kz_forest_actor_count("CJROOTSL",-1)!=!all)sf_fail("early or missing guardian awakening/pile transition","jade core");
    if(!all)sf_core_dormant();
}
static void sf_core_chest_lock(void){
    unsigned char *c=sf_core_find("CELCHEST",-1),*h=sf_core_hero(0);
    if(!c||kz_forest_actor_count("CELCHEST",-1)!=6)sf_fail("authored sealed rewards absent","jade core");
    unsigned char inv[25],high[25];memcpy(inv,h+224,25);memcpy(high,h+KZ_ITEM_HIGH,25);
    unsigned hp=c[82];intptr_t args[3]={(intptr_t)c,(intptr_t)h,FALSE};
    // The native shared unlock path is also sealed, even without a key.
    sf_core_call("CCHEST","UNLOCKEFFECT",c,3,args);
    if(c[82]!=hp||memcmp(inv,h+224,25)||memcmp(high,h+KZ_ITEM_HIGH,25)||c[65]!=ACTION_STAND)
        sf_fail("premature chest reward bypass","jade core");
}
static void sf_core_save_restore(int slot){
    fprintf(stderr,"core save restore %d\n",slot);fflush(stderr);
    KzForestQuest before=kz_forest_quest;
    unsigned short room=map_current_room;
    if(!kz_save_game(slot))sf_fail("native KZS3 save failed in isolated HOME","jade core");
    const char *file=kz_path(slot);
    if(kz_version(file)!=3)sf_fail("wrong native on-disk format","jade core");
    memset(&kz_forest_quest,0,sizeof kz_forest_quest); // simulate empty process memory
    if(!kz_load_game(slot)||memcmp(&before,&kz_forest_quest,sizeof before)||map_current_room!=room)
        sf_fail("native KZS3 quest not restored","jade core");
    for(int n=0;n<sf_core_players;n++)sf_core_hero(n);
    character_bone_frame_all();
}
// End-to-end actual boss collapse: no injected pose, reward, damage event or state.
static void sf_core_terminal_gate(int slot,FILE *f){
    unsigned char *boss=sf_core_find("CJROOTBS",-1),*old=current_object_data;
    if(!boss||boss[78]!=TEAM_MONSTER||!boss[82])sf_fail("terminal gate actor not alive","jade core");
    int i=sf_hazard_index(boss);
    current_object_data=sf_core_hero(0);
    if(kz_forest_write(3,5,i))sf_fail("foreign actor could grant reward","jade core");
    current_object_data=boss;
    if(kz_forest_write(3,5,i))sf_fail("living boss granted reward","jade core");
    current_object_data=old;
    global_attacker=local_player_character[0];global_attack_spin=32768;
    damage_character(i,DAMAGE_BASH,255,0,TEAM_GOOD);
    if(boss[82]||boss[207]!=9||kz_forest_read(6,0))sf_fail("actual boss lethal blow granted early reward","jade core");
    current_object_data=boss;
    if(kz_forest_write(3,5,i))sf_fail("initial death call granted early reward","jade core");
    current_object_data=old;
    int at=-1;
    for(int t=0;t<115;t++){sf_tick(1);if(kz_forest_read(6,0)){at=t;break;}}
    if(at<85||at>95||boss[207]!=10||kz_forest_quest.awakened!=2)sf_fail("actual terminal animation did not authorize reward","jade core");
    current_object_data=boss;
    if(kz_forest_write(3,5,i))sf_fail("terminal callback replay accepted","jade core");
    current_object_data=old;sf_tick(15);
    unsigned char *ch=sf_core_find("CELCHEST",-1);
    if(!ch||ch[241]==255||kz_tame_u16(ch+170)==65535)sf_fail("real chest did not release its seal","jade core");
    fprintf(f,"PASS actual Guardian terminal collapse at %d ticks, no premature/repeated reward\n",at);fflush(f);
    sf_core_save_restore(slot);
    boss=sf_core_find("CJROOTBS",-1);
    if(kz_forest_quest.awakened!=2||!kz_forest_read(6,0)||kz_forest_actor_count("CJROOTSL",-1)||(boss&&boss[82]))sf_fail("terminal reward state lost on load","jade core");
    sf_core_room(0);sf_core_room(3);
    if(kz_forest_actor_count("CJROOTBS",-1)||kz_forest_actor_count("CJROOTSL",-1)||!kz_forest_read(6,0))sf_fail("defeated boss reappeared","jade core");
    ch=sf_core_find("CELCHEST",-1);unsigned char *hero=sf_core_hero(0);
    intptr_t args[3]={(intptr_t)ch,(intptr_t)hero,FALSE};
    kz_tame_put16(hero+176,0);
    sf_core_call("CCHEST","UNLOCKEFFECT",ch,3,args);
    if(ch[82]!=0||ch[65]!=ACTION_DOUBLE_BEGIN)sf_fail("native reward could not open after defeat","jade core");
    sf_core_room(0);sf_core_room(3);
    if(kz_forest_actor_count("CELCHEST",-1)!=5)sf_fail("opened Guardian reward duplicated on revisit","jade core");
}
static void sf_core_both_bosses(FILE *f){
    // Continue the SAME staged campaign, preserving all quest stages and
    // original native map object bits for the second, Jaguar arena.
    sf_core_room(4);
    if(kz_forest_quest.awakened!=2||sf_jag_mask()||kz_forest_read(6,0)||
       sf_jag_gate_count()!=1||sf_jag_count()||sf_jag_reward_count(0)!=3)
        sf_fail("Guardian victory bypassed Jaguar arena gate","combined quest");
    sf_jhero=sf_core_hero(0);sf_jother=sf_core_players>1?sf_core_hero(1):NULL;
    float gx=*(float*)sf_jgate,gy=*(float*)(sf_jgate+4);
    for(int i=0;i<sf_core_players;i++){
        unsigned char *h=sf_core_hero(i);h[80]=h[82]=60;
        sf_jag_place(h,gx+(i-1)*1.8f,gy-5.f);
    }
    unsigned char *c=sf_jag_reward(0);
    intptr_t args[3]={(intptr_t)c,(intptr_t)sf_jhero,0};
    if(sf_jag_bridge("OPEN",3,args,c)||sf_jag_reward_count(0)!=3)sf_fail("cross-arena free unlock bypass","combined quest");
    sf_jag_trigger_real();sf_jag_wait_intro();
    int ix=sf_hazard_index(sf_jag);global_attacker=local_player_character[0];global_attack_spin=0;
    damage_character(ix,DAMAGE_EDGE,255,0,TEAM_GOOD);
    if(sf_jag[82]||sf_jag_mask()||sf_jag_reward_count(0)!=3)sf_fail("early Jaguar reward","combined quest");
    sf_tick(80);if(sf_jag_mask()||sf_jag_reward_count(0)!=3)sf_fail("Jaguar reward before terminal death","combined quest");
    sf_tick(335);if(sf_jag_count()||!sf_jag_mask()||sf_jag_reward_count(1)!=3)sf_fail("actual Jaguar defeat did not unlock reward","combined quest");
    sf_core_save_restore(7);
    if(!sf_jag_mask()||kz_forest_quest.awakened!=2||sf_jag_reward_count(1)!=3||sf_jag_count())sf_fail("combined boss states not persisted in one KZS3 slot","combined quest");
    sf_core_room(3);
    if(kz_forest_actor_count("CJROOTBS",-1)||kz_forest_actor_count("CJROOTSL",-1)||!kz_forest_read(6,0)||kz_forest_actor_count("CELCHEST",-1)!=5)
        sf_fail("Jaguar state changed Guardian rewards","combined quest");
    sf_core_room(4);
    if(sf_jag_gate_count()||sf_jag_count()||sf_jag_reward_count(1)!=3||!sf_jag_mask())sf_fail("combined Jaguar revisit lost state","combined quest");
    c=sf_jag_reward(1);sf_jhero=sf_core_hero(0);
    args[0]=(intptr_t)c;args[1]=(intptr_t)sf_jhero;args[2]=0;
    kz_tame_put16(sf_jhero+176,0);
    if(!sf_jag_bridge("OPEN",3,args,c))sf_fail("combined Jaguar reward lost native unlock","combined quest");
    sf_core_room(3);sf_core_room(4);
    if(sf_jag_reward_count(1)!=2||sf_jag_count()||sf_jag_gate_count()||!sf_jag_mask())sf_fail("opened Jaguar reward duplicated","combined quest");
    sf_core_save_restore(8);
    if(kz_forest_quest.awakened!=2||!sf_jag_mask()||sf_jag_reward_count(1)!=2)sf_fail("both terminal states/consumed rewards failed KZS3 reload","combined quest");
    fprintf(f,"PASS same native KZS3 campaign: both real terminal boss states, independent gates, consumed rewards stay consumed across actual transitions and saves\n");fflush(f);
}
static void sf_core_combat(FILE *f){
    // The exact real spawned actor, positioned on a broad native terrain
    // patch for repeatable approach and contact. This is fixture only.
    sf_core_init(1);
    unsigned char *g=sf_core_find("CJPGOLEM",0),*h=sf_core_hero(0);
    int found=0;float x0=0,y0=0;
    for(int r=0;r<30&&!found;r+=3)for(int y=-r;y<=r&&!found;y+=3)for(int x=-r;x<=r&&!found;x+=3){
        if(abs(x)!=r&&abs(y)!=r)continue;
        float z=room_heightmap_height(roombuffer,x,y);
        if(z<room_water_level+.12f||z>20)continue;
        int ok=1;for(int dx=-3;dx<=10&&ok;dx++)for(int dy=-4;dy<=4;dy++)if(fabsf(room_heightmap_height(roombuffer,x+dx,y+dy)-z)>.4f){ok=0;break;}
        if(ok){found=1;x0=x;y0=y;}
    }
    if(!found)sf_fail("no flat native guardian combat fixture","jade core");
    sf_core_pose(g,x0,y0);sf_guardian_facing(g,0);sf_core_pose(h,x0+7.0f,y0);
    sf_guardian_facing(h,32768);kz_tame_put16(g+176,1);
    int first=-1,act=-1,shots=0,previous=0,peak=0,impact=-1,hits=0,oldhp=50;
    for(int t=0;t<100;t++){
        sf_tick(1);int live=sf_hazard_particles("PATTACK");
        if(g[65]==ACTION_BASH_RIGHT&&act<0)act=t;
        if(live&&!previous){shots++;if(first<0)first=t;for(int i=0;i<MAX_PARTICLE;i++)if(main_particle_on[i]&&!strncmp((const char*)main_particle_script_name[i],"PATTACK",8)){float *q=(float*)main_particle_data[i],*hp=(float*)h;fprintf(f,"particle %.2f %.2f %.2f hero %.2f %.2f %.2f height %u timer %u/%u flags %u team %u/%u\n",q[0],q[1],q[2],hp[0],hp[1],hp[2],h[175],kz_tame_u16(h+166),kz_tame_u16(h+170),kz_tame_u16(h+60),main_particle_data[i][66],h[78]);fflush(f);}}
        if(live>peak)peak=live;previous=live;
        if(h[82]!=oldhp){hits++;if(impact<0)impact=t;oldhp=h[82];}
    }
    float move=((float*)g)[0]-x0;
    fprintf(f,"combat x %.2f y %.2f movement %.3f attack=%d firstParticle=%d HP=%u shots=%d peak=%d impact=%d hits=%d\n",x0,y0,move,act,first,h[82],shots,peak,impact,hits);fflush(f);
    if(move<.5f||act<0||impact-act<15||impact-act>21||shots>1||peak>1||hits!=1||h[82]!=45)
        sf_fail("native guardian approach/contact damage not proven","jade core");
    fprintf(f,"PASS real heavy walk, native frame17 punch, one physical collision damage\n");
    // Freeze-position evasion: leave the actual fist's collision volume
    // before its sole frame event. No forced mock damage.
    sf_core_init(1);g=sf_core_find("CJPGOLEM",0);h=sf_core_hero(0);
    sf_core_pose(g,x0,y0);sf_guardian_facing(g,0);sf_core_pose(h,x0+4.2f,y0);kz_tame_put16(g+176,1);
    sf_tick(7);
    if(g[65]!=ACTION_BASH_RIGHT)sf_fail("guardian dodge fixture did not start punch","jade core");
    sf_core_pose(h,x0+4.2f,y0+5.f);sf_tick(25);
    if(h[82]!=50)sf_fail("native guardian fist hit outside its reach","jade core");
    fprintf(f,"PASS hero moved out of strike volume before contact, no damage\n");
}
static void sf_core_test(const char *path){
    FILE *f=fopen(path,"w");if(!f)sf_fail("cannot write",path);
    fprintf(stderr,"core combat test enter\n");fflush(stderr);
    sf_core_combat(f);
    const int sizes[3]={1,2,4};
    for(int p=0;p<3;p++){
        sf_core_init(sizes[p]);sf_core_room(3);
        if(kz_forest_actor_count("CJALTAR",-1)!=3||kz_forest_actor_count("CJROOTBS",-1))sf_fail("arena began awake","jade core");
        sf_core_dormant();
        unsigned char *pile=sf_core_find("CJROOTSL",-1),*hero=sf_core_hero(0);float *pp=(float*)pile;unsigned oldhp=hero[82];
        sf_core_pose(hero,pp[0],pp[1]);sf_tick(4);
        if(hero[82]!=oldhp||kz_forest_actor_count("CJROOTBS",-1))sf_fail("dormant visual interacted with hero","jade core");
        sf_core_save_restore(6);sf_core_dormant();
        sf_core_approach(1);sf_core_chest_lock();
        if(kz_forest_quest.stage[1])sf_fail("altar accepted nonexistent core","jade core");
        // Invalid input at actual gateway: player is not quest actor, out
        // of range and cannot skip a stage or awaken out of order.
        unsigned char *old=current_object_data;current_object_data=sf_core_hero(0);
        if(kz_forest_write(0,3,local_player_character[0])||kz_forest_write(-1,1,0)||kz_forest_write(3,4,0))
            sf_fail("invalid quest request accepted","jade core");
        current_object_data=old;
        const int collect_order[3]={1,0,2};
        for(int k=0;k<3;k++){
            int id=collect_order[(k+p)%3];
            sf_core_room(id);sf_core_kill(id);
            if(k==0){
                sf_core_save_restore(1);
                if(kz_forest_actor_count("CJCORE",id)!=1)sf_fail("dropped physical core lost on save load","jade core");
                sf_core_room(3);sf_core_room(id);
                if(kz_forest_actor_count("CJCORE",id)!=1||kz_forest_actor_count("CJPGOLEM",id))
                    sf_fail("uncollected core not restored on actual room reentry","jade core");
            }
            sf_core_pickup(id);
            sf_core_room(3);
            if(k==0){int wrong=(id+1)%3;sf_core_approach(wrong);if(kz_forest_quest.stage[id]!=2||kz_forest_quest.stage[wrong]!=0||kz_forest_quest.awakened)sf_fail("wrong altar consumed a core","jade core");}
            sf_core_room(id);
            if(kz_forest_actor_count("CJCORE",id)||kz_forest_actor_count("CJPGOLEM",id)||kz_forest_quest.stage[id]!=2)
                sf_fail("collected core or dead guardian duplicated on revisit","jade core");
        }
        sf_core_save_restore(2);
        sf_core_room(3);sf_core_chest_lock();
        const int order[3]={2,0,1};
        for(int k=0;k<3;k++){
            int id=order[(k+p)%3];
            sf_core_deposit(id);sf_core_approach(id); // same altar on simultaneous return
            if(k==0){sf_core_save_restore(3);if(sf_core_find("CJALTAR",id)[79]!=255)sf_fail("placed altar visual lost on load","jade core");}
        }
        if(!kz_forest_quest.awakened||!kz_forest_complete(&kz_forest_quest)||kz_forest_actor_count("CJROOTBS",-1)!=1)
            sf_fail("third offering did not awaken exactly one boss","jade core");
        unsigned char *boss=sf_core_find("CJROOTBS",-1);
        if(boss[65]!=ACTION_EXTRA||model_slot_get_ptr(boss+MODEL_BASE_FILE)!=sf_find("JROOTBOS",SDF_FILE_IS_RDY))sf_fail("wrong native awakening animation/model","jade core");
        unsigned hp[4];for(int n=0;n<sf_core_players;n++)hp[n]=sf_core_hero(n)[82];
        sf_core_save_restore(4);
        if(kz_forest_actor_count("CJROOTBS",-1)!=1||kz_forest_actor_count("CJROOTSL",-1))sf_fail("save load duplicated awakened boss","jade core");
        sf_core_safe_heroes(0,-18);
        sf_tick(110);
        for(int n=0;n<sf_core_players;n++)if(sf_core_hero(n)[82]!=hp[n])sf_fail("awakening damaged hero","jade core");
        sf_core_room(0);sf_core_room(3);
        boss=sf_core_find("CJROOTBS",-1);
        if(!boss||kz_forest_actor_count("CJROOTBS",-1)!=1||kz_forest_actor_count("CJROOTSL",-1)||boss[65]==ACTION_EXTRA)sf_fail("reentry replayed or duplicated awakening","jade core");
        for(int id=0;id<3;id++)if(kz_forest_quest.stage[id]!=3||sf_core_find("CJALTAR",id)[79]!=255)sf_fail("placed altar lost on revisit","jade core");
        sf_core_chest_lock();
        sf_core_terminal_gate(5,f);
        sf_core_both_bosses(f);
        fprintf(f,"PASS %d local heroes, three distinct real deaths/drops/pickups, different order, native room transitions, save/load dropped/carried/placed/awakened, no duplicates, exactly one non-damaging awakening and one dormant pile removed atomically at awakening, six sealed chests; terminal callback gate rejects living/foreign/repeated, persists, unlocks native reward\n",sizes[p]);fflush(f);
    }
    sf_core_init(1);if(kz_forest_quest.awakened||kz_forest_quest.stage[0]||kz_forest_quest.stage[1]||kz_forest_quest.stage[2])sf_fail("fresh campaign quest dirty","jade core");
    fprintf(f,"PASS new campaign resets quest independently of previous slot\n");
    fclose(f);
}

/* Native full-campaign and focused forest generation checks, fixture only. */
static int sf_campaign_id(const char *name) {
    int found=-1;
    for(int i=0;i<num_map_room;i++)if(kz_forest_room_named(i,name)){
       if(found>=0)sf_fail("duplicate room",name);found=i;
    }
    if(found<0)sf_fail("missing campaign room",name);
    return found;
}
static int sf_campaign_degree(int id){
    int n=0;for(int j=0;j<5;j++)if(kz_tame_u16(map_room_data[id]+14+2*j)<num_map_room)n++;return n;
}
static int sf_campaign_reach(int from,int to,int omitted){
    unsigned char seen[255]={0};unsigned short q[255];int head=0,tail=0;
    if(from==omitted||to==omitted)return FALSE;
    seen[from]=1;q[tail++]=from;
    while(head<tail){
      int now=q[head++];if(now==to)return TRUE;
      for(int d=0;d<5;d++){
       int p=kz_tame_u16(map_room_data[now]+14+2*d);
       if(p<num_map_room&&p!=omitted&&!seen[p]){seen[p]=1;q[tail++]=p;}
      }
    }return FALSE;
}
static int sf_campaign_distance(int from,int to,int omitted){
    int dist[255];unsigned short q[255];int head=0,tail=0;
    for(int i=0;i<255;i++)dist[i]=-1;
    if(from==omitted||to==omitted)return -1;
    dist[from]=0;q[tail++]=from;
    while(head<tail){
      int n=q[head++];if(n==to)return dist[n];
      for(int d=0;d<5;d++){int p=kz_tame_u16(map_room_data[n]+14+2*d);
        if(p<num_map_room&&p!=omitted&&dist[p]<0){dist[p]=dist[n]+1;q[tail++]=p;}}
    }return -1;
}
static unsigned int sf_campaign_validate(int full,int players,FILE *trace){
    int city=sf_campaign_id("ELFTWN0"),first=sf_campaign_id("SEWERST0")+1,last=sf_campaign_id("JUNGCAV0");
    int jag=sf_campaign_id("JUNGBOS0"),root=sf_campaign_id("JUNGBOS1"),shrine=sf_campaign_id("JUNGSHRN");
    int stair=sf_campaign_id("SEWERST0"),cave=full?sf_campaign_id("CAVES000"):-1;
    if(num_map_room>255||first!=stair+1||last!=first+17||city!=first+6||jag!=first+7||root!=first+15||shrine!=root+1||last!=shrine+1||
       (full&&cave!=last+1)||(!full&&last!=num_map_room-1))sf_fail("forest order/count invariant","campaign");
    if(!(map_room_data[city][13]&MAP_ROOM_FLAG_TOWN)||!(map_room_data[last][13]&MAP_ROOM_FLAG_DUAL_LEVEL)||
       !(map_room_data[jag][13]&MAP_ROOM_FLAG_BOSS)||!(map_room_data[root][13]&MAP_ROOM_FLAG_BOSS)||
       !(map_room_data[shrine][13]&MAP_ROOM_FLAG_VIRTUE))sf_fail("forest role flags","campaign");
    if(sf_campaign_degree(city)!=1||map_room_data[city][24]!=13||sf_campaign_degree(jag)!=2||sf_campaign_degree(root)!=2||
       sf_campaign_degree(shrine)!=2||sf_campaign_degree(last)!=(full?2:1))sf_fail("one bridge city or mandatory boss gate degree","campaign");
    int n=0,internal=0,pre_edges=0,post_edges=0,enter=0,exit=0,junctions=0;
    unsigned int signature=2166136261u;
    for(int i=0;i<num_map_room;i++){
      unsigned char *r=map_room_data[i],*srf=model_slot_get_ptr(r);
      unsigned char *w=srf+sdf_read_unsigned_int(srf+SRF_EXTERIOR_WALL_OFFSET);int nw=sdf_read_unsigned_short(w);
      if(r[31]==11){
       if(i<first||i>last||r[12]!=3||!(r[13]&MAP_ROOM_FLAG_OUTSIDE)||r[11])sf_fail("forest level/area/texture invariant","campaign");
       if(i!=city&&(r[30]<42*(players-1)+1||r[30]>42*(players-1)+50))sf_fail("native party difficulty not applied","campaign");
       if(i==city&&r[30])sf_fail("city difficulty not zero","campaign");
       if(sf_campaign_degree(i)>=3)junctions++;
       n++;unsigned char name[9]={0};if(!kz_name(r,name,SDF_FILE_IS_SRF))sf_fail("unknown room","campaign");
       for(int k=0;k<8;k++)signature=(signature^name[k])*16777619u;
      }
      if(full&&i>last){
       int expected=r[31]+1;
       if(kz_forest_room_named(i,"ABYSSST0"))expected=7;
       if(r[31]<3||r[31]>7||r[12]!=expected)sf_fail("legacy area IDs or shifted level incorrect","campaign");
      }
      for(int d=0;d<5;d++){
       int peer=kz_tame_u16(r+14+d*2),wall=r[24+d];
       if(peer==65535){if(wall!=255)sf_fail("unused wall has id","campaign");continue;}
       if(peer>=num_map_room||peer==i||wall>=nw||(w[4+3*wall]&15)<3)sf_fail("bad native mapped wall","campaign");
       int reverse=0;for(int k=0;k<5;k++)if(kz_tame_u16(map_room_data[peer]+14+2*k)==i)reverse++;
       if(reverse!=1)sf_fail("nonreciprocal native door","campaign");
       for(int k=0;k<d;k++)if(r[24+k]==wall||kz_tame_u16(r+14+2*k)==peer)sf_fail("duplicate wall/edge","campaign");
       if(r[31]==11){
         signature=(signature^(unsigned int)(peer-first+1))*16777619u;
         if(peer>=first&&peer<=last){
           internal++;
           if(i<jag&&peer<jag)pre_edges++;
           if(i>jag&&i<root&&peer>jag&&peer<root)post_edges++;
         }else if(i==first&&peer==stair)enter++;
         else if(i==last&&peer==cave)exit++;
         else sf_fail("unapproved forest cross-component exit","campaign");
         if(peer>i){
           int backwall=255;for(int rev=0;rev<5;rev++)if(kz_tame_u16(map_room_data[peer]+14+2*rev)==i)backwall=map_room_data[peer][24+rev];
           if(backwall==255||map_doors_overlap(i,wall,peer,backwall))sf_fail("actual native hallway intersects another room","campaign");
         }
       }
      }
      if(!sf_campaign_reach(0,i,-1))sf_fail("disconnected generated world","campaign");
    }
    int cycles=internal/2-n+1,precycles=pre_edges/2-(jag-first)+1,postcycles=post_edges/2-(root-jag-1)+1;
    int citydist=sf_campaign_distance(stair,city,-1),bossdist=sf_campaign_distance(stair,jag,city);
    int exitdist=sf_campaign_distance(stair,full?cave:last,city);
    if(n!=18||internal%2||cycles<2||cycles>3||precycles!=1||postcycles<1||junctions<5||enter!=1||exit!=(full?1:0))
       sf_fail("forest circuits/external edge invariant","campaign");
    if(citydist!=5||bossdist!=5||exitdist<0||!sf_campaign_reach(stair,jag,city)||!sf_campaign_reach(stair,last,city))
       sf_fail("city must be optional and reached deep in forest","campaign");
    for(int i=0;i<13;i++){int id=sf_campaign_id(kz_forest_normal_names[i]);if(id<first||id>last)sf_fail("normal template not in forest","campaign");}
    if(sf_campaign_reach(stair,root,jag)||sf_campaign_reach(stair,shrine,root)||
       (full&&(sf_campaign_reach(stair,cave,jag)||sf_campaign_reach(stair,cave,root))))sf_fail("boss bypass in native graph","campaign");
    int branch1=0,branch2=0;
    for(int i=0;i<3;i++){int id=sf_campaign_id(sf_core_rooms[i]);
      if(id<=jag||id>=root||!sf_campaign_reach(jag,id,root)||sf_campaign_reach(stair,id,jag))sf_fail("quest seal unreachable before Guardian","campaign");
      if(id==first+KZF_I||id==first+KZF_J)branch1++;
      if(id==first+KZF_L||id==first+KZF_M)branch2++;
    }
    if(!branch1||!branch2)sf_fail("each alternative post-Jaguar route needs a core","campaign");
    if(full){
       (void)sf_campaign_id("CAVESTN0");(void)sf_campaign_id("MINESTN0");(void)sf_campaign_id("BOSS000");
    }
    if(trace)fprintf(trace,"rooms=%u forest=%d..%d sig=%08x jag=%d guardian=%d shrine=%d cave=%d citydist=%d citydegree=%d bossdist=%d exitdist=%d junctions=%d cycles=%d precycles=%d postcycles=%d\n",num_map_room,first,last,signature,jag,root,shrine,cave,citydist,sf_campaign_degree(city),bossdist,exitdist,junctions,cycles,precycles,postcycles);
    return signature;
}
static void sf_campaign_party(int players){
    sf_core_clear();sf_core_players=players;
    sf_hazard_origin_x=sf_hazard_origin_y=0;
    for(int n=0;n<players;n++){
      unsigned char *h=sf_jag_hero((n-1)*1.4f,0,TEAM_GOOD);unsigned int id=sf_hazard_index(h);
      local_player_character[n]=id;main_character_reserve_on[id]=TRUE;player_device_type[n]=PLAYER_DEVICE_KEYBOARD;
    }
    sf_jhero=sf_core_hero(0);sf_jother=players>1?sf_core_hero(1):NULL;
}
static void sf_campaign_setup(unsigned int seed,const char *name) {
    unsigned char *gen=sf_find((char*)name,SDF_FILE_IS_RUN);
    main_video_frame=seed;map_current_room=0;map_clear();
    fast_run_script(gen,FAST_FUNCTION_SETUP,mainbuffer);
    if(!num_map_room||num_map_room>255)sf_fail("native MAPGEN returned partial/invalid map",name);
}
static void sf_campaign_graph(int players,int focused,const char *path){
    FILE *f=fopen(path,"w");if(!f)sf_fail("campaign graph report",path);
    sf_campaign_party(players);
    unsigned int sig[256];int variants=0;
    for(int i=0;i<4;i++){
       unsigned int seed=(unsigned)(i*2017+players*71);
       sf_campaign_setup(seed,"MAPGEN");
       fprintf(f,"FULL party=%d seed=%u ",players,seed);sig[i]=sf_campaign_validate(TRUE,players,f);fflush(f);
       if(i==0){
          static unsigned char original[255][40];unsigned short count=num_map_room;
          memcpy(original,map_room_data,count*40);
          sf_campaign_setup(seed,"MAPGEN");
          if(num_map_room!=count||memcmp(original,map_room_data,count*40))sf_fail("native seed replay not deterministic","campaign graph");
       }
    }
    /* Retain a genuine Sewer prefix generated by MAPGEN (including its
       real incoming stair door); exercise hundreds of graph seeds on that prefix. */
    unsigned short base=sf_campaign_id("SEWERST0")+1;
    kz_forest_rollback(base);
    static unsigned char prefix[255][40];memcpy(prefix,map_room_data,base*40);
    for(int i=0;i<focused;i++){
       num_map_room=base;memcpy(map_room_data,prefix,base*40);
       next_random=(unsigned short)(i*239+players*3151);
       if(!kz_map_add_forest(players,0))sf_fail("bounded native forest construction failed","campaign graph");
       fprintf(f,"FOCUSED party=%d seed=%u ",players,(unsigned)(i*239+players*3151));sig[i]=sf_campaign_validate(FALSE,players,f);
       if(i&&sig[i]!=sig[0])variants++;
       if(i%8==0)fflush(f);
    }
    if(focused>1&&variants<focused/2)sf_fail("insufficient random topology variety","campaign graph");
    /* Exercise the actual deterministic fallback, not merely the random success path. */
    num_map_room=base;memcpy(map_room_data,prefix,base*40);
    float axes[5];unsigned int count=kz_forest_open_walls(base-1,axes);int ok=0;
    KzForestRng rng={0x12345678u};
    for(unsigned int k=0;k<count&&!ok;k++)for(int j=0;j<5&&!ok;j++)for(int v=0;v<4&&!ok;v++){
      ok=kz_forest_region_attempt(&rng,base-1,0,players,TRUE,axes[k]+(j-2)*(PI/18.f));
      if(!ok)kz_forest_rollback(base);
    }
    if(!ok)sf_fail("deterministic fallback geometry failed","campaign graph");
    fprintf(f,"FALLBACK party=%d ",players);sf_campaign_validate(FALSE,players,f);
    fprintf(f,"PASS native full MAPGEN and %d focused random maps, deterministic fallback, %d distinct vs initial\n",focused,variants);fclose(f);
}

/* Native campaign route; no fabricated map graph, door, boss or core records. */
static int sf_campaign_slot(int room,int dest){
 for(int d=0;d<5;d++)if(kz_tame_u16(map_room_data[room]+14+2*d)==dest)return d;
 sf_fail("no native edge to requested room","campaign route");return -1;
}
static unsigned char *sf_campaign_door(int room,int dest){
 int slot=sf_campaign_slot(room,dest);
 unsigned char *door=sf_find("CDOOR",SDF_FILE_IS_RUN),*found=NULL;
 for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&main_character_script_start[i]==door&&(main_character_data[i][240]&15)==slot){
   if(found)sf_fail("duplicate live native door","campaign route");
   found=main_character_data[i];
 }
 if(!found)sf_fail("native CDOOR missing","campaign route");return found;
}
static void sf_campaign_step(int dest,int allowed,FILE *f){
 int before=map_current_room;unsigned char *door=sf_campaign_door(before,dest),*hero=sf_core_hero(0);
 float *p=(float*)door,*h=(float*)hero,*front=(float*)(door+120);
 sf_hazard_origin_x=sf_hazard_origin_y=0;sf_jag_place(hero,p[0],p[1]);h[2]=p[2];
 ((float*)(hero+120))[0]=-front[0];((float*)(hero+120))[1]=-front[1];
 global_bump_char=sf_hazard_index(hero);door[67]=EVENT_HIT_CHARACTER;
 fast_run_script(main_character_script_start[sf_hazard_index(door)],FAST_FUNCTION_EVENT,door);
 if(map_current_room!=(allowed?dest:before))sf_fail(allowed?"permitted CDOOR transition blocked":"premature boss forward exit accepted","campaign route");
 unsigned char a[9]={0},b[9]={0};kz_name(map_room_data[before],a,SDF_FILE_IS_SRF);kz_name(map_room_data[dest],b,SDF_FILE_IS_SRF);
 fprintf(f,"%s CDOOR %s(%d) -> %s(%d)\n",allowed?"PASS":"LOCKED",a,before,b,dest);fflush(f);
 if(!allowed)return;
 sf_turn=kz_tame_u16(map_room_data[dest]+8)*(2.f*PI/65536.f);
 sf_core_isolate_other_mobs();character_bone_frame_all();
 for(int n=0;n<sf_core_players;n++)sf_core_hero(n);
 (void)sf_campaign_door(dest,before);
 if(map_room_data[dest][31]==11){
   float floor=room_heightmap_height(roombuffer,h[0],h[1]);
   if(floor>25.f||floor<room_water_level-.3f||fabsf(floor-h[2])>4.f){
     fprintf(f,"bad landing %s pos %f %f %f floor %f\n",b,h[0],h[1],h[2],floor);fflush(f);
     sf_fail("native forest arrival not on safe terrain","campaign route");
   }
 }
}
static void sf_campaign_route_to(int dest,FILE *f){
 while(map_current_room!=dest){
   int origin=map_current_room,parent[255];unsigned short q[255];int head=0,tail=0;
   for(int i=0;i<255;i++)parent[i]=-1;
   parent[origin]=origin;q[tail++]=origin;
   while(head<tail&&parent[dest]<0){
     int n=q[head++];for(int d=0;d<5;d++){int p=kz_tame_u16(map_room_data[n]+14+2*d);if(p<num_map_room&&parent[p]<0){parent[p]=n;q[tail++]=p;}}
   }
   if(parent[dest]<0)sf_fail("generated route not reachable","campaign route");
   int next=dest;while(parent[next]!=origin)next=parent[next];
   sf_campaign_step(next,TRUE,f);
 }
}
static int sf_campaign_side(int id,int forward){
 for(int d=0;d<5;d++){int p=kz_tame_u16(map_room_data[id]+14+2*d);if(p<num_map_room&&((p>id)==forward))return p;}
 sf_fail("boss lacks directional route","campaign");return -1;
}
static void sf_campaign_spawn_players(int players){
 sf_core_players=players;sf_hazard_origin_x=sf_hazard_origin_y=0;
 for(int n=0;n<players;n++){
   unsigned char *h=sf_jag_hero((n-1)*1.5f,0,TEAM_GOOD);unsigned id=sf_hazard_index(h);
   main_character_reserve_on[id]=TRUE;local_player_character[n]=id;player_device_type[n]=PLAYER_DEVICE_KEYBOARD;
   h[80]=h[82]=60;
 }
 sf_jhero=sf_core_hero(0);sf_jother=players>1?sf_core_hero(1):NULL;
}
static void sf_campaign_capture(const char *stem,int kind){
 float camera[6][6]={{-6,-40,12,-6,-53,3.8f},{0,-77,66,0,0,2},{18,-29,20,0,-1,5},{0,-46,42,0,0,3},{0,-45,35,0,0,2},{12,-24,14,0,3,2.7f}};
 memcpy(sf_eye,camera[kind],3*sizeof(float));memcpy(sf_eye_target,camera[kind]+3,3*sizeof(float));
 if(kind==0&&map_room_data[map_current_room][24]!=13)sf_fail("city arrival not south bridge","campaign capture");
 sf_view(stem);
}
static void sf_campaign_dump_graph(const char *path){
 FILE *f=fopen(path,"w");if(!f)sf_fail("cannot write graph nodes",path);
 int first=sf_campaign_id("SEWERST0")+1,last=sf_campaign_id("JUNGCAV0");
 for(int i=first-1;i<=last+1;i++){
   unsigned char *r=map_room_data[i],name[9]={0};kz_name(r,name,SDF_FILE_IS_SRF);
   fprintf(f,"%d %s %d %d %u %u",i,name,((int)kz_tame_u16(r+4)-32768)*10,((int)kz_tame_u16(r+6)-32768)*10,r[12],r[13]);
   for(int d=0;d<5;d++){int p=kz_tame_u16(r+14+2*d);if(p>=first-1&&p<=last+1)fprintf(f," %d",p);}
   fprintf(f,"\n");
 }
 fclose(f);
}
static void sf_campaign_actual_route(unsigned int seed,const char *prefix){
 char path[1200];snprintf(path,sizeof path,"%s-route.txt",prefix);
 FILE *f=fopen(path,"w");if(!f)sf_fail("campaign route report",path);
 master_music_volume=0; /* proof has no audio playback */
 sf_campaign_party(2);sf_campaign_setup(seed,"MAPGEN");sf_campaign_validate(TRUE,2,f);
 snprintf(path,sizeof path,"%s-graph.txt",prefix);sf_campaign_dump_graph(path);
 int stair=sf_campaign_id("SEWERST0"),city=sf_campaign_id("ELFTWN0"),jag=sf_campaign_id("JUNGBOS0");
 int root=sf_campaign_id("JUNGBOS1"),shrine=sf_campaign_id("JUNGSHRN"),transition=sf_campaign_id("JUNGCAV0"),caves=sf_campaign_id("CAVES000");
 sf_core_clear();intptr_t args[1]={stair};sf_core_call("MAPGEN","SETCURRENTROOM",NULL,1,args);
 sf_turn=kz_tame_u16(map_room_data[stair]+8)*(2.f*PI/65536.f);
 sf_campaign_spawn_players(2);sf_campaign_route_to(city,f);
 int city_parent=kz_tame_u16(map_room_data[city]+14);
 int live_doors=0;unsigned char *door_script=sf_find("CDOOR",SDF_FILE_IS_RUN);
 for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&main_character_script_start[i]==door_script)live_doors++;
 if(map_last_town_room!=city||sf_campaign_degree(city)!=1||live_doors!=1||kz_closed_portal_count!=1||kz_closed_portals[0].wall!=55)
   sf_fail("optional city must have one live bridge door and sealed north portal","campaign");
 fprintf(f,"PASS native city leaf at 5 door crossings, only south bridge, north foliage sealed\n");fflush(f);
 snprintf(path,sizeof path,"%s-city-arrival",prefix);sf_campaign_capture(path,0);
 // A real native town save; reload must preserve the generated graph byte-for-byte.
 static unsigned char graph[255][40];unsigned short nmap=num_map_room;
 memcpy(graph,map_room_data,nmap*40);sf_core_save_restore(1);
 if(num_map_room!=nmap||memcmp(graph,map_room_data,nmap*40))sf_fail("city save changed the native graph","campaign route");
 // Same native respawn entry uses the last town, explicitly grounds both heroes.
 unsigned char *door=sf_campaign_door(city,city_parent);
 unsigned int old_door=sf_hazard_index(door);intptr_t respawn[2]={city,TRUE};sf_core_call("CDOOR","CHANGEROOM",door,2,respawn);
 if(main_character_on[old_door]&&!strncmp((const char*)main_character_script_name[old_door],"CDOOR",8))obj_destroy(main_character_data[old_door]);
 if(map_current_room!=city||map_last_town_room!=city)sf_fail("forest city respawn failed","campaign route");
 for(int n=0;n<sf_core_players;n++){float *h=(float*)sf_core_hero(n);if(hypotf(h[0],h[1])>.1f||fabsf(h[2]-room_heightmap_height(roombuffer,h[0],h[1]))>.12f)sf_fail("city respawn not grounded","campaign route");}
 fprintf(f,"PASS native Forest city last-town, KZS3 graph, and grounded respawn\n");fflush(f);
 sf_campaign_step(city_parent,TRUE,f);sf_campaign_step(city,TRUE,f);sf_campaign_step(city_parent,TRUE,f);
 fprintf(f,"PASS same reciprocal native door on both city exits and re-entry\n");fflush(f);
 sf_campaign_route_to(jag,f);
 int forward=sf_campaign_side(jag,TRUE),back=sf_campaign_side(jag,FALSE);
 sf_campaign_step(forward,FALSE,f);
 sf_campaign_step(back,TRUE,f);sf_campaign_step(jag,TRUE,f);
 if(sf_jag_mask()||sf_jag_gate_count()!=1||sf_jag_reward_count(0)!=3)sf_fail("fresh Jaguar encounter missing or reward early","campaign");
 sf_jhero=sf_core_hero(0);sf_jother=sf_core_hero(1);
 sf_jag_trigger_real();sf_jag_wait_intro();
 snprintf(path,sizeof path,"%s-jaguar-active",prefix);sf_campaign_capture(path,5);
 sf_campaign_step(forward,FALSE,f);
 int ji=sf_hazard_index(sf_jag);global_attacker=local_player_character[0];global_attack_spin=0;
 damage_character(ji,DAMAGE_EDGE,255,0,TEAM_GOOD);
 if(sf_jag[82]||sf_jag_mask())sf_fail("Jaguar lethal damage skipped terminal gate","campaign");
 sf_campaign_step(forward,FALSE,f);sf_tick(415);
 if(!sf_jag_mask()||sf_jag_count()||sf_jag_reward_count(1)!=3)sf_fail("Jaguar terminal victory not persisted","campaign");
 snprintf(path,sizeof path,"%s-jaguar-victory",prefix);sf_campaign_capture(path,1);
 sf_campaign_step(forward,TRUE,f);
 // Every authored golem is reached via real bidirectional native doors.
 for(int i=0;i<3;i++){
   int id=sf_campaign_id(sf_core_rooms[i]);sf_campaign_route_to(id,f);
   sf_core_kill(i);sf_core_pickup(i);fprintf(f,"PASS quest core %d native death/drop/collection in %s\n",i,sf_core_rooms[i]);fflush(f);
 }
 sf_campaign_route_to(root,f);
 if(kz_forest_quest.stage[0]!=2||kz_forest_quest.stage[1]!=2||kz_forest_quest.stage[2]!=2)sf_fail("core progress lost through real graph","campaign");
 sf_core_dormant();sf_campaign_step(shrine,FALSE,f);
 for(int i=0;i<3;i++)sf_core_deposit(i);
 if(!kz_forest_complete(&kz_forest_quest)||kz_forest_quest.awakened!=1)sf_fail("ritual did not awaken Guardian","campaign");
 sf_campaign_step(shrine,FALSE,f);
 sf_core_safe_heroes(0,-18);sf_tick(110);
 unsigned char *boss=sf_core_find("CJROOTBS",-1);if(!boss||boss[78]!=TEAM_MONSTER||!boss[82])sf_fail("actual Guardian awakening failed","campaign");
 snprintf(path,sizeof path,"%s-guardian-awake",prefix);sf_campaign_capture(path,2);
 int bi=sf_hazard_index(boss);global_attacker=local_player_character[0];global_attack_spin=32768;
 damage_character(bi,DAMAGE_BASH,255,0,TEAM_GOOD);
 if(boss[82]||kz_forest_read(6,0))sf_fail("Guardian lethal blow bypassed terminal gate","campaign");
 sf_campaign_step(shrine,FALSE,f);
 for(int i=0;i<115&&!kz_forest_read(6,0);i++)sf_tick(1);
 if(!kz_forest_read(6,0)||kz_forest_quest.awakened!=2||!(map_room_data[jag][33]&8))sf_fail("terminal Guardian/Jaguar state missing","campaign");
 memcpy(graph,map_room_data,nmap*40);sf_core_save_restore(2);
 if(num_map_room!=nmap||memcmp(graph,map_room_data,nmap*40)||!kz_forest_read(6,0)||!(map_room_data[jag][33]&8))sf_fail("combined KZS3 quest and graph state changed","campaign");
 fprintf(f,"PASS real terminal Jaguar and Guardian persistence plus full graph KZS3 save/load\n");fflush(f);
 sf_campaign_step(shrine,TRUE,f);
 snprintf(path,sizeof path,"%s-shrine",prefix);sf_campaign_capture(path,3);
 sf_campaign_step(transition,TRUE,f);sf_campaign_step(caves,TRUE,f);
 snprintf(path,sizeof path,"%s-caves",prefix);sf_campaign_capture(path,4);
 if(map_room_data[caves][31]!=3||map_room_data[caves][12]!=4)sf_fail("Caves legacy region after Forest incorrect","campaign");
 fprintf(f,"PASS actual generated campaign Sewers -> exploration -> optional city detour -> Jaguar -> all 3 cores -> Guardian -> shrine -> transition -> Caves, two local heroes\n");fclose(f);
}
static void sf_campaign_legacy(const char *path){
 FILE *f=fopen(path,"w");if(!f)sf_fail("legacy save proof",path);
 sf_campaign_party(1);sf_campaign_setup(2017,"KZOLDMAP");
 unsigned short count=num_map_room;for(int i=0;i<count;i++)if(map_room_data[i][31]==11)sf_fail("old source acquired forest","legacy");
 static unsigned char graph[255][40];
 sf_core_clear();intptr_t args[1]={0};sf_core_call("MAPGEN","SETCURRENTROOM",NULL,1,args);sf_campaign_spawn_players(1);
 // Snapshot the graph actually saved, including the native first-visit flag.
 memcpy(graph,map_room_data,count*40);
 if(!kz_save_game(10))sf_fail("native legacy graph staging save failed","legacy");
 static KzGame2 old2;memcpy(&old2,&kz_staged,offsetof(KzGame2,checksum));memcpy(old2.magic,"KZS2",4);
 unsigned int crc=kz_crc(&old2,offsetof(KzGame2,checksum));memcpy(old2.checksum,&crc,4);
 static KzGame1 old1;memset(&old1,0,sizeof old1);memcpy(old1.magic,"KZS1",4);old1.count=kz_staged.count;old1.room=kz_staged.room;
 memcpy(old1.map,kz_staged.map,sizeof old1.map);memcpy(old1.players,kz_staged.players,sizeof old1.players);
 for(int i=0;i<128;i++)memcpy(&old1.actor[i],&kz_staged.actor[i],sizeof old1.actor[i]);
 memcpy(old1.particle,kz_staged.particle,sizeof old1.particle);memcpy(old1.camera,kz_staged.camera,2);
 crc=kz_crc(&old1,offsetof(KzGame1,checksum));memcpy(old1.checksum,&crc,4);
 FILE *v=fopen(kz_path(11),"wb");if(!v||fwrite(&old1,sizeof old1,1,v)!=1)sf_fail("cannot stage old KZS1","legacy");fclose(v);
 v=fopen(kz_path(12),"wb");if(!v||fwrite(&old2,sizeof old2,1,v)!=1)sf_fail("cannot stage old KZS2","legacy");fclose(v);
 for(int slot=11;slot<=12;slot++){
   if(kz_version(kz_path(slot))!=slot-10||!kz_load_game(slot)||num_map_room!=count||map_current_room!=0)sf_fail("native old version failed load","legacy");
   for(int i=0;i<count;i++)if(memcmp(graph[i]+4,map_room_data[i]+4,36)||model_slot_get_ptr(graph[i])!=model_slot_get_ptr(map_room_data[i])){
      fprintf(f,"legacy mismatch slot %d room %d: ",slot,i);for(int k=4;k<40;k++)if(graph[i][k]!=map_room_data[i][k])fprintf(f,"byte%d old=%u new=%u ",k,graph[i][k],map_room_data[i][k]);fprintf(f,"\n");fflush(f);sf_fail("old saved graph regenerated or modified","legacy");}
   if(kz_forest_quest.stage[0]||kz_forest_quest.stage[1]||kz_forest_quest.stage[2]||kz_forest_quest.awakened)sf_fail("old save got new quest state","legacy");
   fprintf(f,"PASS native KZS%d legacy original MAPGEN world %u rooms, exact saved graph/levels/areas, no new Forest\n",slot-10,count);fflush(f);
 }
 fclose(f);
}

/* Forest balance proof-only helpers; actual native actors, damage, XP and room state. */
static int sf_balance_scaled(int base,int party){return (base*(100+15*(party-1))+50)/100;}
static const char *sf_balance_names[8]={"CJPFROG","CJPDRAG","CJPMONK","CJPTATU","CJPJAG","CJPCENT","CJPPLANT","CJPGOLEM"};
static const int sf_balance_xp[8]={5,6,6,6,7,7,8,0};
static void sf_balance_statistics(int party,const char *path){
 FILE *f=fopen(path,"w");if(!f)sf_fail("balance stats report",path);
 sf_core_init(party);sf_core_room(0);
 unsigned char *g=sf_core_find("CJPGOLEM",0);
 if(!g)sf_fail("actual golem missing","balance");
 fprintf(f,"%s %u %u\n","CJPGOLEM",g[80],kz_tame_u16(g+210));
 for(int i=0;i<7;i++){
    next_random=(unsigned short)(131+i*197);
    unsigned char *a=sf_hazard_actor(sf_balance_names[i],TEAM_MONSTER,0,0,0);
    if(a[82]!=a[80]||a[78]!=TEAM_MONSTER)sf_fail("invalid native spawn HP/team",sf_balance_names[i]);
    fprintf(f,"%s %u %u\n",sf_balance_names[i],a[80],kz_tame_u16(a+210));
    obj_destroy(a);
 }
 sf_core_room(4);if(sf_jag_gate_count()!=1)sf_fail("actual Jaguar gate missing","balance stats");
 sf_jhero=sf_core_hero(0);sf_jother=party>1?sf_core_hero(1):NULL;
 for(int n=0;n<party;n++){unsigned char *h=sf_core_hero(n);h[80]=h[82]=60;}
 sf_jag_trigger_real();sf_jag_wait_intro();
 if(sf_jag[82]!=sf_jag[80])sf_fail("intro changed stats","balance");
 fprintf(f,"CSOVJAG %u %u\n",sf_jag[80],kz_tame_u16(sf_jag+210));
 // Controlled starting quest state; actual native three altar deposits spawn Guardian.
 sf_core_room(3);sf_core_dormant();
 for(int id=0;id<3;id++)kz_forest_quest.stage[id]=KZ_CORE_COLLECTED;
 for(int id=0;id<3;id++)sf_core_deposit(id);
 unsigned char *b=sf_core_find("CJROOTBS",-1);
 if(!b||b[82]!=b[80])sf_fail("actual awakened guardian missing","balance");
 fprintf(f,"CJROOTBS %u %u\n",b[80],kz_tame_u16(b+210));fclose(f);
}
static void sf_balance_party_on_floor(int party,float x,float y){
 sf_mix_clear();sf_core_clear();sf_hazard_origin_x=x;sf_hazard_origin_y=y;
 for(int n=0;n<party;n++){
   unsigned char *h=sf_mix_player(TEAM_GOOD,n?12.f+n*1.1f:4.f,n?6.f:0.f);
   unsigned id=sf_hazard_index(h);local_player_character[n]=id;main_character_reserve_on[id]=TRUE;player_device_type[n]=PLAYER_DEVICE_KEYBOARD;
   h[88]=15;h[73]=1;kz_tame_put16(h+70,0);
 }
 sf_core_players=party;sf_jhero=sf_core_hero(0);sf_jother=party>1?sf_core_hero(1):NULL;
}
static void sf_balance_set_exp(int party){
 for(int n=0;n<party;n++){unsigned char *h=sf_core_hero(n);h[88]=15;h[73]=1;kz_tame_put16(h+70,0);}
}
static void sf_balance_assert_exp(int party,int amount,const char *name,FILE *f){
 for(int n=0;n<party;n++){
   unsigned char *h=sf_core_hero(n);int xp=kz_tame_u16(h+70),want=n?(amount>>1):amount;
   fprintf(f,"%s party%d hero%d XP %d expected %d\n",name,party,n+1,xp,want);
   if(xp!=want)sf_fail("native XP split or duplicate payout mismatch",name);
 }fflush(f);
}
static void sf_balance_common_deaths(int party,const char *path){
 FILE *f=fopen(path,"w");if(!f)sf_fail("balance XP report",path);
 // Native normal terrain, heroes and each actual actor in isolation.
 for(int j=0;j<7;j++){
   sf_balance_party_on_floor(party,0,0);
   unsigned char *a=sf_hazard_actor(sf_balance_names[j],TEAM_MONSTER,0,0,0);unsigned ai=sf_hazard_index(a);
   if(kz_tame_u16(a+210)!=sf_balance_xp[j])sf_fail("native reward metadata incorrect",sf_balance_names[j]);
   global_attacker=local_player_character[0];global_attack_spin=0;
   damage_character(ai,DAMAGE_EDGE,255,0,TEAM_GOOD);
   if(main_character_on[ai]&&a[82])sf_fail("lethal hit failed",sf_balance_names[j]);
   for(int t=0;t<180&&main_character_on[ai];t++)sf_tick(1);
   if(main_character_on[ai])sf_fail("native death did not finish",sf_balance_names[j]);
   sf_balance_assert_exp(party,sf_balance_xp[j],sf_balance_names[j],f);
   sf_tick(25);sf_balance_assert_exp(party,sf_balance_xp[j],sf_balance_names[j],f);
 }
 fprintf(f,"PASS native seven common single XP payouts, no duplicate, party %d\n",party);fclose(f);
}
static void sf_balance_boss_deaths(int party,const char *path){
 FILE *f=fopen(path,"w");if(!f)sf_fail("balance boss and core XP report",path);
 sf_core_init(party);sf_core_room(4);
 if(sf_jag_gate_count()!=1||sf_jag_reward_count(0)!=3)sf_fail("actual sealed Jaguar encounter missing","balance");
 sf_jhero=sf_core_hero(0);sf_jother=party>1?sf_core_hero(1):NULL;
 for(int n=0;n<party;n++){unsigned char *h=sf_core_hero(n);h[80]=h[82]=60;}
 sf_jag_trigger_real();sf_jag_wait_intro();sf_balance_set_exp(party);
 unsigned ji=sf_hazard_index(sf_jag);
 global_attacker=local_player_character[0];global_attack_spin=0;damage_character(ji,DAMAGE_EDGE,255,0,TEAM_GOOD);
 if(sf_jag[82]||sf_jag_mask())sf_fail("Jaguar premature terminal state","balance");
 sf_balance_assert_exp(party,0,"Jaguar pre-terminal",f);
 sf_tick(415);
 if(!sf_jag_mask()||sf_jag_count()||sf_jag_reward_count(1)!=3)sf_fail("Jaguar terminal gate regression","balance");
 sf_balance_assert_exp(party,75,"Jaguar terminal",f);sf_tick(25);sf_balance_assert_exp(party,75,"Jaguar terminal",f);
 // All three hostile native golems, exact unique drops and zero XP.
 for(int id=0;id<3;id++){
   sf_core_room(id);sf_balance_set_exp(party);sf_core_kill(id);sf_core_pickup(id);
   sf_balance_assert_exp(party,0,"Quest golem",f);
 }
 sf_core_room(3);sf_core_dormant();sf_core_chest_lock();
 for(int id=0;id<3;id++)sf_core_deposit(id);
 sf_core_safe_heroes(0,-18);sf_tick(110);
 unsigned char *boss=sf_core_find("CJROOTBS",-1);
 if(!boss||boss[78]!=TEAM_MONSTER||boss[80]!=55+(party-1)*15)sf_fail("native guardian scaled HP mismatch","balance");
 sf_balance_set_exp(party);int bi=sf_hazard_index(boss);
 global_attacker=local_player_character[0];global_attack_spin=32768;damage_character(bi,DAMAGE_BASH,255,0,TEAM_GOOD);
 if(boss[82]||kz_forest_read(6,0))sf_fail("Guardian premature terminal state","balance");
 sf_balance_assert_exp(party,0,"Guardian pre-terminal",f);
 for(int t=0;t<115&&!kz_forest_read(6,0);t++)sf_tick(1);
 if(!kz_forest_read(6,0)||kz_forest_quest.awakened!=2)sf_fail("Guardian terminal gate regression","balance");
 sf_balance_assert_exp(party,90,"Guardian terminal",f);sf_tick(25);sf_balance_assert_exp(party,90,"Guardian terminal",f);
 fprintf(f,"PASS two native boss terminal rewards and three unique zero-XP quest cores party %d\n",party);fclose(f);
}
static void sf_balance_jag_stagger(int party,const char *path){
 FILE *f=fopen(path,"w");if(!f)sf_fail("Jaguar stagger proof",path);
 // Find a native dry flat 14x6 region, no other actors participate.
 int found=0;float x0=0,y0=0;
 for(int r=0;r<=22&&!found;r+=2)for(int y=-r;y<=r&&!found;y+=2)for(int x=-r;x<=r&&!found;x+=2){
    float h=room_heightmap_height(roombuffer,x,y);if(h<room_water_level+.3f||h>20)continue;
    int ok=1;for(int dx=-2;dx<=13&&ok;dx++)for(int dy=-3;dy<=3;dy++)if(fabsf(room_heightmap_height(roombuffer,x+dx,y+dy)-h)>.35f){ok=0;break;}
    if(ok){x0=x;y0=y;found=1;}
 }
 if(!found)sf_fail("no valid native stagger court","Jaguar");
 sf_balance_party_on_floor(party,x0,y0);
 sf_jag=sf_hazard_actor("CSOVJAG",TEAM_MONSTER,0,0,0);sf_jag_place(sf_jag,0,0);sf_jag_face(sf_jag);
 unsigned bi=sf_hazard_index(sf_jag);
 sf_jag_wait(1,60);unsigned initial=sf_jag[82],before_hp=sf_jhero[82];
 // Same-team zero hit cannot interrupt/waste the stagger window.
 global_attacker=local_player_character[0];damage_character(bi,DAMAGE_EDGE,8,0,TEAM_MONSTER);
 if(sf_jag[82]!=initial||sf_jag[240]!=1||kz_tame_u16(sf_jag+200))sf_fail("friendly zero hit consumed stagger","Jaguar");
 damage_character(bi,DAMAGE_EDGE,3,0,TEAM_GOOD);
 if(sf_jag[82]!=initial-1||sf_jag[240]!=4||kz_tame_u16(sf_jag+200)!=220||sf_jag[65]!=ACTION_STUN_BEGIN)sf_fail("first armed hit did not cancel with real damage","Jaguar");
 sf_tick(12);if(sf_jhero[82]!=before_hp)sf_fail("cancelled attack later damaged hero","Jaguar");
 sf_jag_wait(1,100);unsigned window=kz_tame_u16(sf_jag+200),hp=sf_jag[82];
 if(!window||window>=220)sf_fail("native composure countdown missing","Jaguar");
 unsigned timer=kz_tame_u16(sf_jag+52);
 for(int n=0;n<party;n++){
   global_attacker=local_player_character[n];damage_character(bi,DAMAGE_EDGE,3,0,TEAM_GOOD);
   if(sf_jag[82]!=hp-n-1||sf_jag[240]!=1||kz_tame_u16(sf_jag+200)!=window||kz_tame_u16(sf_jag+52)!=timer)sf_fail("within-window damage interrupted attack or was ignored","Jaguar");
 }
 sf_jag_wait(4,25);
 if(sf_jhero[82]!=before_hp-5)sf_fail("composure hit changed native bite contact","Jaguar");
 fprintf(f,"PASS party%d first hit cancels and 220t window; %d real damage events in window lost %d HP, bite still dealt 5 once\n",party,party,party);fflush(f);
 // Let the exact native timer expire with players outside acquire range.
 for(int n=0;n<party;n++)sf_jag_place(sf_core_hero(n),22.f,12.f+n*1.2f);
 sf_tick(221);if(kz_tame_u16(sf_jag+200))sf_fail("stagger window failed to expire","Jaguar");
 sf_jag_place(sf_jag,0,0);sf_jag_face(sf_jag);sf_jag_place(sf_jhero,4,0);kz_tame_put16(sf_jhero+170,0);
 sf_jag_wait(1,100);global_attacker=local_player_character[0];damage_character(bi,DAMAGE_EDGE,3,0,TEAM_GOOD);
 if(sf_jag[240]!=4||kz_tame_u16(sf_jag+200)!=220)sf_fail("second stagger after timer did not rearm","Jaguar");
 fprintf(f,"PASS native 220t expiry and rearm, no permanent immunity\n");fclose(f);
}
static void sf_balance_mixed(int party,const char *prefix){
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
 unsigned char *actors[7],*heroes[4];unsigned initial[7],total=0;
 // Players must exist before monster Spawn so real local party size applies.
 for(int j=0;j<party;j++){float px=j==0?0:j==1?1.4f:j==2?-1.4f:0.f;float py=j==3?1.4f:0.f;heroes[j]=sf_mix_player(TEAM_GOOD,px,py);local_player_character[j]=sf_hazard_index(heroes[j]);player_device_type[j]=PLAYER_DEVICE_KEYBOARD;}
 for(int j=0;j<7;j++){
   next_random=(unsigned short)(1181+j*213);
   actors[j]=sf_hazard_actor(names[j],TEAM_MONSTER,0,xs[j],ys[j]);
   sf_guardian_facing(actors[j],(unsigned short)(atan2f(-ys[j],-xs[j])*65536.f/(2.f*PI)));
   initial[j]=actors[j][82];total+=initial[j];
 }
 unsigned char *npc=sf_mix_player(TEAM_NEUTRAL,5.5f,-4.5f);
 next_random=2345;sf_tick(90);
 int dmg=0;for(int n=0;n<party;n++)dmg+=100-heroes[n][82];
 FILE *f=fopen(prefix,"w");if(!f)sf_fail("balance mixed report",prefix);
 fprintf(f,"party %d enemy_HP %u aggregate_player_damage %d neutral_HP %u\n",party,total,dmg,npc[82]);
 for(int n=0;n<7;n++){fprintf(f,"%s HP %u final %u XP %u\n",names[n],initial[n],actors[n][82],kz_tame_u16(actors[n]+210));if(initial[n]!=actors[n][82])sf_fail("same-team damage",names[n]);}
 if(dmg<=0||npc[82]!=100)sf_fail("native mixed no combat or neutral damage","balance");fclose(f);
 sf_mix_clear();
}
static void sf_core_state(const char *p){
    FILE *f=fopen(p,"w");if(!f)sf_fail("cannot write",p);
    fprintf(f,"room=%d stages=%u,%u,%u awakened=%u golems=%d cores=%d altars=%d boss=%d dormant=%d\n",kz_forest_current_kind(),kz_forest_quest.stage[0],kz_forest_quest.stage[1],kz_forest_quest.stage[2],kz_forest_quest.awakened,kz_forest_actor_count("CJPGOLEM",-1),kz_forest_actor_count("CJCORE",-1),kz_forest_actor_count("CJALTAR",-1),kz_forest_actor_count("CJROOTBS",-1),kz_forest_actor_count("CJROOTSL",-1));fclose(f);
}
static void sf_core_look(float x,float y){sf_core_safe_heroes(x,y);character_bone_frame_all();}
static float sf_core_cam[6];static int sf_core_cam_valid;
static void sf_core_view(int kind,int id,const char *stem){
    if(kind==2){
        sf_eye[0]=21;sf_eye[1]=-28;sf_eye[2]=19;sf_eye_target[0]=0;sf_eye_target[1]=-1;sf_eye_target[2]=5;
    }else if(kind==3){
        sf_eye[0]=0;sf_eye[1]=-80;sf_eye[2]=77;sf_eye_target[0]=0;sf_eye_target[1]=0;sf_eye_target[2]=2;
    }else{
        if(kind==4 && sf_core_cam_valid){memcpy(sf_eye,sf_core_cam,3*sizeof(float));memcpy(sf_eye_target,sf_core_cam+3,3*sizeof(float));sf_view(stem);return;}
        unsigned char *a=kind==1?sf_core_find("CJALTAR",id):sf_core_find("CJCORE",id);
        if(!a)a=sf_core_hero(0);
        float *p=(float*)a,x=p[0],y=p[1],z=room_heightmap_height(roombuffer,x,y);
        float dx=-x,dy=-y,d=sqrtf(dx*dx+dy*dy)+.0001f;dx/=d;dy/=d;
        sf_eye[0]=x+dx*13-dy*4;sf_eye[1]=y+dy*13+dx*4;sf_eye[2]=z+(kind==1?13:10);
        sf_eye_target[0]=x;sf_eye_target[1]=y;sf_eye_target[2]=z+(kind==1?3.5f:1.0f);
        if(kind==0){memcpy(sf_core_cam,sf_eye,3*sizeof(float));memcpy(sf_core_cam+3,sf_eye_target,3*sizeof(float));sf_core_cam_valid=1;}
    }
    sf_view(stem);
}

/* Native Root Guardian gameplay integration fixture. The engine performs every
   action transition, collision, damage, hit event, quest callback and save. */
static void sf_boss_stage(int players,int full) {
    sf_core_init(players);
    if(full){
        for(int i=0;i<3;i++){
            sf_core_room(i);sf_core_kill(i);sf_core_pickup(i);
        }
    }else{
        /* A controlled starting save-state; no gameplay code replaced. */
        for(int i=0;i<3;i++)kz_forest_quest.stage[i]=KZ_CORE_COLLECTED;
    }
    sf_core_room(3);
    sf_core_chest_lock();
    for(int i=0;i<3;i++)sf_core_deposit(i);
    unsigned char *boss=sf_core_find("CJROOTBS",-1);
    if(!boss||boss[65]!=ACTION_EXTRA||boss[78]!=TEAM_NEUTRAL||kz_forest_read(6,0))
        sf_fail("boss not in protected awakening","root combat");
    sf_core_safe_heroes(0,-18);
    sf_tick(104);
    if(boss[78]!=TEAM_MONSTER||!boss[82]||boss[65]==ACTION_EXTRA||kz_forest_read(6,0))
        sf_fail("native awakening failed to activate","root combat");
    sf_core_chest_lock();
}
static void sf_boss_prepare(unsigned char *boss,int players,float distance) {
    sf_core_pose(boss,0,-1);
    sf_guardian_facing(boss,0);
    kz_tame_put16(boss+178,1);
    boss[207]=0;
    kz_tame_put16(boss+176,0);
    float xy[][2]={{0,0},{0,-2.6f},{2.0f,1.7f},{2.1f,-2.0f}};
    for(int i=0;i<players;i++){
        unsigned char *h=sf_core_hero(i);
        sf_core_pose(h,distance+xy[i][0],-1.f+xy[i][1]);
        sf_guardian_facing(h,32768);
        h[80]=h[82]=50;h[81]=0;h[97+DAMAGE_BASH]=0;
    }
    character_bone_frame_all();
}
static void sf_boss_shot(const char *stem,int t){
    char path[1200];snprintf(path,sizeof path,"%s-%03d",stem,t);
    sf_eye[0]=16;sf_eye[1]=-29;sf_eye[2]=20;
    sf_eye_target[0]=2;sf_eye_target[1]=-1;sf_eye_target[2]=4.4;
    sf_view(path);
}
static void sf_boss_stagger(int players,const char *stem){
    sf_boss_stage(players,0);
    unsigned char *boss=sf_core_find("CJROOTBS",-1);
    unsigned bi=sf_hazard_index(boss);
    sf_boss_prepare(boss,players,5.1f);
    char path[1200];snprintf(path,sizeof path,"%s.csv",stem);FILE *f=fopen(path,"w");if(!f)sf_fail("csv",path);
    int hp0=boss[82],hp1,hp2,hp3,hit=0;
    intptr_t args[2]={(intptr_t)boss,1};
    sf_core_call("CJROOTAI","START",boss,2,args);
    for(int t=0;t<28;t++)sf_tick(1);
    if(boss[65]!=ACTION_BASH_LEFT||boss[207]!=1)sf_fail("initial attack not armed","stagger");
    global_attacker=local_player_character[0];global_attack_spin=32768;
    damage_character(bi,DAMAGE_BASH,4,0,TEAM_GOOD);hp1=boss[82];
    if(hp1>=hp0||boss[207]!=0||kz_tame_u16(boss+200)!=220||boss[65]!=ACTION_STUN_BEGIN)
        sf_fail("first actual damage did not stagger","stagger");
    fprintf(f,"first stagger hp %d -> %d window=%u\n",hp0,hp1,kz_tame_u16(boss+200));fflush(f);
    sf_tick(35);
    sf_boss_prepare(boss,players,5.1f);
    args[1]=2;sf_core_call("CJROOTAI","START",boss,2,args);
    sf_tick(19);
    if(boss[65]!=ACTION_BASH_RIGHT||boss[207]!=2)sf_fail("second attack not armed","stagger");
    for(int n=0;n<players;n++){
        global_attacker=local_player_character[n];global_attack_spin=32768;
        damage_character(bi,DAMAGE_BASH,2,0,TEAM_GOOD);
    }
    hp2=boss[82];
    if(hp2>=hp1||boss[207]!=2||boss[65]!=ACTION_BASH_RIGHT||!kz_tame_u16(boss+200))
        sf_fail("damage spam killed protected windup or no real damage applied","stagger");
    sf_tick(24);
    for(int n=0;n<players;n++)if(sf_core_hero(n)[82]==44)hit++;
    if(hit!=players)sf_fail("protected strike failed actual contact","stagger");
    fprintf(f,"protected attack survives %d real attacker callbacks hp %d -> %d; %d heroes took native damage\n",players,hp1,hp2,hit);fflush(f);
    for(int t=0;t<224;t++)sf_tick(1);
    if(kz_tame_u16(boss+200))sf_fail("stagger window failed to expire","stagger");
    sf_boss_prepare(boss,players,5.1f);
    args[1]=3;sf_core_call("CJROOTAI","START",boss,2,args);
    sf_tick(23);
    if(boss[65]!=ACTION_SLASH_RIGHT||boss[207]!=3)sf_fail("third attack not armed","stagger");
    global_attacker=local_player_character[0];global_attack_spin=32768;
    damage_character(bi,DAMAGE_BASH,4,0,TEAM_GOOD);hp3=boss[82];
    if(hp3>=hp2||boss[207]!=0||kz_tame_u16(boss+200)!=220||boss[65]!=ACTION_STUN_BEGIN)
        sf_fail("stagger did not return after cooldown","stagger");
    fprintf(f,"RESULT mode=stagger players=%d first=%d->%d protected=%d->%d hits=%d window_expired=1 stagger_restored=%d->%d\n",players,hp0,hp1,hp1,hp2,hit,hp2,hp3);fclose(f);
}
static void sf_boss_trial(int players,int kind,const char *mode,const char *stem) {
    if(!strcmp(mode,"stagger")){sf_boss_stagger(players,stem);return;}
    int full=!strcmp(mode,"death");
    sf_boss_stage(players,full);
    unsigned char *boss=sf_core_find("CJROOTBS",-1);
    unsigned bi=sf_hazard_index(boss);
    int cycle=!strcmp(mode,"cycle"),walk=!strcmp(mode,"walk"),death=full,neutral=!strcmp(mode,"neutral");
    int dodge=!strcmp(mode,"dodge"),jump=!strcmp(mode,"jump"),interrupt=!strcmp(mode,"interrupt");
    int capture=!strcmp(mode,"capture")||death||walk;
    sf_boss_prepare(boss,players,walk?12.3f:5.1f);
    if(neutral)sf_core_hero(0)[78]=TEAM_NEUTRAL;
    char path[1200];snprintf(path,sizeof path,"%s.csv",stem);FILE *f=fopen(path,"w");if(!f)sf_fail("csv",path);
    fprintf(f,"tick,x,y,z,action,frame,charge,hp0,hp1,hp2,hp3,bosshp,reward\n");
    int attack=kind==1?ACTION_BASH_LEFT:kind==2?ACTION_BASH_RIGHT:ACTION_SLASH_RIGHT;
    int contact=kind==1?116:kind==2?168:437;
    int expect=kind==1?8:kind==2?6:5;
    if(walk||cycle){
        kz_tame_put16(boss+176,1);
    }else if(death){
        global_attacker=local_player_character[0];
        global_attack_spin=32768;
        damage_character(bi,DAMAGE_BASH,250,0,TEAM_GOOD);
        if(boss[82]||kz_forest_read(6,0)||boss[207]!=9)sf_fail("early reward or failed lethal damage","root combat");
    }else{
        // Call the same native authored attack start as AI, without forcing frames/damage.
        intptr_t args[2]={(intptr_t)boss,kind};
        sf_core_call("CJROOTAI","START",boss,2,args);
    }
    int hits[4]={0},old[4]={50,50,50,50},first=-1,frame_before=-1,started=0,evaded=0,reward=-1;
    float maxmove=0;int walkframes=0,shot=0,mask=0,attack_mask=0,prior_action=0;
    for(int t=0;t<(cycle?470:walk?260:death?120:90);t++){
        int fr=kz_tame_u16(boss+178);
        if(boss[65]==attack)started=1;
        int action_now=boss[65];
        if(action_now!=prior_action){
            if(action_now==ACTION_BASH_LEFT)attack_mask|=1;
            if(action_now==ACTION_BASH_RIGHT)attack_mask|=2;
            if(action_now==ACTION_SLASH_RIGHT)attack_mask|=4;
            prior_action=action_now;
        }
        if(!evaded && started && fr>=contact-11 && (dodge||interrupt||jump)){
            unsigned char *h=sf_core_hero(0);
            if(dodge)sf_core_pose(h,-11,-1);
            if(jump){
                ((float*)h)[2]=room_heightmap_height(roombuffer,((float*)h)[0],((float*)h)[1])+2.6f;
                ((float*)h)[8]=.36f;
                h[65]=h[66]=ACTION_JUMP;
                kz_tame_put16(h+60,(kz_tame_u16(h+60)|CHAR_FALL_ON)&~CHAR_ON_GROUND);
            }
            if(interrupt){
                global_attacker=local_player_character[0];global_attack_spin=32768;
                damage_character(bi,DAMAGE_BASH,4,0,TEAM_GOOD);
            }
            evaded=1;
        }
        // stationary local heroes; fixture does not override the real hit or immunity response.
        for(int i=0;i<players;i++){
            unsigned char *h=sf_core_hero(i);float *v=(float*)h;
            v[3]=v[0];v[4]=v[1];kz_tame_put16(h+176,0);
        }
        frame_before=fr;
        sf_tick(1);
        float *v=(float*)boss;maxmove=fmaxf(maxmove,hypotf(v[0],v[1]+1));
        if(boss[65]==ACTION_WALK)walkframes++;
        fprintf(f,"%d,%.3f,%.3f,%.3f,%d,%u,%d",t,v[0],v[1],v[2],boss[65],kz_tame_u16(boss+178),boss[207]);
        for(int i=0;i<4;i++){
            int hp=i<players?sf_core_hero(i)[82]:-1;
            fprintf(f,",%d",hp);
            if(i<players&&hp<old[i]){
                hits[i]++;old[i]=hp;if(first<0)first=frame_before;
                if(frame_before==116)mask|=1;if(frame_before==168)mask|=2;if(frame_before==437)mask|=4;
            }
        }
        int permission=kz_forest_read(6,0);
        if(permission&&reward<0)reward=t;
        fprintf(f,",%d,%d\n",boss[82],permission);fflush(f);
        if(capture&&t%(walk?8:4)==0){sf_boss_shot(stem,t);shot++;}
        if(cycle && ((mask&7)==7))break;
        if(cycle && mask && t%20==0){
            /* Re-stage the local hero ahead of the boss once per recovery,
               not the boss or action state. All choices remain native AI. */
            unsigned char *h=sf_core_hero(0);
            if(boss[65]==ACTION_STAND) sf_core_pose(h,((float*)boss)[0]+5.1f,((float*)boss)[1]);
        }
    }
    fprintf(f,"RESULT mode=%s players=%d attack=%d firstframe=%d hp=%d,%d,%d,%d hits=%d,%d,%d,%d walkframes=%d moved=%.3f rewardTick=%d captures=%d actualContactMask=%d choiceMask=%d\n",mode,players,kind,first,old[0],old[1],old[2],old[3],hits[0],hits[1],hits[2],hits[3],walkframes,maxmove,reward,shot,mask,attack_mask);fclose(f);
    if(death){
        if(reward<85||reward>98||boss[207]!=10||kz_forest_quest.awakened!=2||!kz_forest_read(6,0))
            sf_fail("terminal disassembly did not grant exactly one real reward","root combat");
        unsigned char *oldobj=current_object_data;current_object_data=boss;
        if(kz_forest_write(3,5,bi))sf_fail("duplicate terminal reward accepted","root combat");
        current_object_data=oldobj;
        sf_core_save_restore(4);sf_core_room(0);sf_core_room(3);
        if(!kz_forest_read(6,0)||kz_forest_actor_count("CJROOTBS",-1)||kz_forest_actor_count("CELCHEST",-1)!=6)
            sf_fail("defeat/chests failed persistence/no-respawn","root combat");
        return;
    }
    if(cycle){
        if(mask!=7||attack_mask!=7)sf_fail("native AI did not select and contact all three attacks","root combat");
        return;
    }
    if(walk){
        if(!started||walkframes<10||maxmove<1.0f||first<0)sf_fail("AI failed real pursuit/contact","root combat");
        return;
    }
    if(dodge||jump||interrupt||neutral){
        if(hits[0]||reward>=0)sf_fail("invalid damage or reward for evaded attack","root combat");
        if(!neutral&&!evaded)sf_fail("evasion timing was not reached","root combat");
        return;
    }
    if(first<contact-2||first>contact+2||reward>=0)sf_fail("contact not at native approved frame","root combat");
    for(int i=0;i<players;i++)if(hits[i]!=1||old[i]!=50-expect)sf_fail("attack duplicate or missing native damage","root combat");
}

// Actual native WSTATUS input, not a script-only claim shortcut.
static void sf_shrine_windows_draw(void){
    drawing_world=FALSE;glLoadMatrixf(window_camera_matrix);
    display_zbuffer_off();display_texture_on();display_blend_trans();display_cull_on();
    promotion_count=0;kz_nav_begin();kz_split_windows_begin();
    for(int i=0;i<main_used_window_count;i++){
        int j=main_window_order[i];main_window_poof_count=0;window3d_order=MAX_WINDOW-i;
        kz_nav_enter_window(main_window_data[j]);kz_split_window_in(j);
        kz_nav_scale_in(main_window_script_start[j]);
        fast_run_script(main_window_script_start[j],FAST_FUNCTION_REFRESH,main_window_data[j]);
        kz_nav_scale_out();kz_split_window_out();i-=main_window_poof_count;
    }
    for(int i=0;i<promotion_count;i++)promote_window(promotion_buffer[i]);
    kz_nav_end();
}
static unsigned char *sf_shrine_panel(int n){
    unsigned char *run=sf_find("WSTATUS",SDF_FILE_IS_RUN);
    for(int i=0;i<main_used_window_count;i++){
        int j=main_window_order[i];
        if(main_window_script_start[j]==run&&main_window_data[j][16]==n)return main_window_data[j];
    }
    sf_fail("actual WSTATUS window absent","Compassion");return NULL;
}
static void sf_shrine_panels(void){
    // obj_poof_all intentionally ignores WINDOW in SoulFu. Destroy each
    // actual window through its native allocator to avoid leaking slots
    // during repeated private fixture room entries (four-player capacity).
    current_object_data=sf_object;
    while(main_used_window_count) obj_destroy(main_window_data[main_window_order[main_used_window_count-1]]);
    main_window_poof_count=0;promotion_count=0;kz_nav.running=NULL;kz_nav.modal=NULL;kz_nav.hold=0;
    // Exact WLOADER native positions, including the real message window.
    obj_spawn(WINDOW,virtual_x/2.f,150.f,1.f,sf_find("WMESSAGE",SDF_FILE_IS_RUN),MAX_CHARACTER);
    float xadd=virtual_x/sf_core_players,ypos=300.f-3.f*script_window_scale;
    for(int n=0;n<sf_core_players;n++){
        unsigned char *w=obj_spawn(WINDOW,xadd*(n+.5f),ypos,n,sf_find("WSTATUS",SDF_FILE_IS_RUN),MAX_CHARACTER);
        if(!w)sf_fail("native WSTATUS spawn refused","Compassion");
        w[51]=w[43]=w[23]=0;
        player_device_controls_active[n]=TRUE;
        player_device_inventory_toggle[n]=FALSE;
    }
}
static void sf_shrine_position(float x,float y){
    // Solo screenshot/player stands beside the pedestal, not over its gem.
    if(sf_core_players==1 && x==-8.5f && y==9.5f){x=-7.f;y=11.f;}
    float sn=sinf(sf_turn),cs=cosf(sf_turn);
    for(int n=0;n<sf_core_players;n++){
        float px=x+(n%2)*.55f,py=y+(n/2)*.55f;
        sf_core_pose(sf_core_hero(n),cs*px-sn*py,sn*px+cs*py);
    }
    character_bone_frame_all();
}
static void sf_shrine_apply_window(int n,int input){
    unsigned char *w=sf_shrine_panel(n);
    int old_type=player_device_type[n],old_pads=num_joystick;
    player_device_inventory_toggle[n]=FALSE;
    if(input==1)player_device_inventory_toggle[n]=TRUE; // actual native Items edge, no physical keyboard needed
    if(input==2){
        // Actual controller START navigation edge; prove global menu does
        // not consume it while this native WSTATUS prompt has context.
        num_joystick=1;player_device_type[n]=PLAYER_DEVICE_JOYSTICK_1;
        kz_nav.edge[1]=1u<<KZ_UI_MENU;kz_nav.modal=NULL;kz_nav.hold=0;
        kz_nav_enter_window(w);
        if(!kz_nav_shop_context(n)||kz_nav_take(KZ_UI_MENU))sf_fail("global menu stole shrine START","Compassion");
    }
    drawing_world=FALSE;glLoadMatrixf(window_camera_matrix);display_zbuffer_off();
    display_texture_on();display_blend_trans();display_cull_on();
    kz_nav_enter_window(w);
    fast_run_script(sf_find("WSTATUS",SDF_FILE_IS_RUN),FAST_FUNCTION_REFRESH,w);
    if(input==2 && (kz_nav.edge[1]&(1u<<KZ_UI_MENU)))sf_fail("native START edge not consumed","Compassion");
    if(input && player_device_inventory_toggle[n])sf_fail("native Items edge not consumed","Compassion");
    player_device_type[n]=old_type;num_joystick=old_pads;
    kz_nav.edge[1]=0;player_device_inventory_toggle[n]=FALSE;
}
static void sf_shrine_capture(const char *prefix,const char *name){
    char path[1200];snprintf(path,sizeof path,"%s-%s",prefix,name);
    sf_eye[0]=8;sf_eye[1]=-12;sf_eye[2]=16;
    sf_eye_target[0]=-10;sf_eye_target[1]=12;sf_eye_target[2]=4.4;
    sf_shrine_show_ui=1;sf_view(path);sf_shrine_show_ui=0;
}
static void sf_shrine_test(int players,const char *prefix){
    char path[1200];snprintf(path,sizeof path,"%s.txt",prefix);
    FILE *f=fopen(path,"w");if(!f)sf_fail("Compassion report",path);
    sf_core_init(players);
    unsigned short turn=players==2?16384:0;
    if(!map_add_room(sf_find("JUNGSHRN",SDF_FILE_IS_SRF),6500,0,turn,17,0,3,
         MAP_ROOM_FLAG_OUTSIDE|MAP_ROOM_FLAG_VIRTUE,3,1,65535,FALSE)||num_map_room!=6)sf_fail("actual shrine staging map refused","Compassion");
    // Simulate a historical save that had visited the old empty shrine.
    map_room_data[5][32]|=3;sf_core_room(5);
    unsigned char *marker=sf_core_find("CJSHRINE",-1);
    if(!marker||kz_forest_actor_count("CJSHRINE",-1)!=1||marker[249]!=0||kz_forest_shrine_claimed())
        sf_fail("legacy 11 mask falsely claimed or missing marker","Compassion");
    sf_shrine_panels();sf_shrine_position(-8.5f,9.5f);
    if(!kz_forest_shrine_near(local_player_character[0]))sf_fail("authored shrine approach is not supported","Compassion");
    sf_shrine_apply_window(0,0);
    if(kz_forest_shrine_claimed())sf_fail("proximity alone granted reward","Compassion");
    if(players==1)sf_shrine_capture(prefix,"locked");
    sf_shrine_apply_window(0,players==2?2:1);
    if(kz_forest_shrine_claimed()||kz_forest_quest.awakened)sf_fail("shrine granted before Guardian","Compassion");
    fprintf(f,"PASS old visited empty mask11 not claimed; actual locked interaction denied, no automatic claim\n");fflush(f);
    sf_core_room(0);
    if((map_room_data[5][32]&3)!=0)sf_fail("legacy mask was not normalized on real room exit","Compassion");
    // Wrong room and unverified caller cannot consume a reward even if
    // a synthetic native input edge is present.
    unsigned char *old=current_object_data;current_object_data=sf_core_hero(0);
    player_device_inventory_toggle[0]=TRUE;
    if(kz_forest_write(7,6,local_player_character[0]))sf_fail("foreign or wrong-room grant","Compassion");
    current_object_data=old;player_device_inventory_toggle[0]=FALSE;
    for(int i=0;i<3;i++){sf_core_room(i);sf_core_kill(i);sf_core_pickup(i);}
    sf_core_room(3);for(int i=0;i<3;i++)sf_core_deposit(i);
    sf_core_room(5);sf_shrine_panels();sf_shrine_position(-8.5f,9.5f);
    sf_shrine_apply_window(0,1);
    if(kz_forest_shrine_claimed()||kz_forest_quest.awakened!=1)sf_fail("mere awakening granted Compassion","Compassion");
    sf_core_room(3);unsigned char *boss=sf_core_find("CJROOTBS",-1);
    if(!boss||boss[78]!=TEAM_MONSTER||!boss[82])sf_fail("actual awakened Guardian missing","Compassion");
    sf_core_safe_heroes(0,-18);
    global_attacker=local_player_character[0];global_attack_spin=32768;
    damage_character(sf_hazard_index(boss),DAMAGE_BASH,255,0,TEAM_GOOD);
    if(kz_forest_quest.awakened!=1||kz_forest_shrine_claimed())sf_fail("first lethal strike granted achievement","Compassion");
    int terminal=-1;for(int t=0;t<115;t++){sf_tick(1);if(kz_forest_quest.awakened==2){terminal=t;break;}}
    if(terminal<85||terminal>95||kz_forest_shrine_claimed())sf_fail("actual terminal callback/optional claim mismatch","Compassion");
    fprintf(f,"PASS actual terminal Guardian defeat after %d ticks; achievement still unclaimed\n",terminal);fflush(f);
    // Old KZS3 terminal save, shrine legacy 11; must not falsely grant.
    map_room_data[5][32]|=3;sf_core_save_restore(9);
    if(kz_forest_shrine_claimed()||(map_room_data[5][32]&3)!=3)sf_fail("old KZS3 mask migration incorrect","Compassion");
    sf_core_room(5);sf_shrine_panels();sf_shrine_position(0,-16);
    old=current_object_data;current_object_data=sf_shrine_panel(0);
    player_device_inventory_toggle[0]=TRUE;
    if(kz_forest_write(7,6,local_player_character[0]))sf_fail("far player could claim","Compassion");
    player_device_inventory_toggle[0]=FALSE;current_object_data=old;
    sf_shrine_position(-8.5f,9.5f);
    marker=sf_core_find("CJSHRINE",-1);if(!marker||marker[249]!=0)sf_fail("legacy shrine marker identity missing","Compassion");
    sf_tick(6);if(marker[79]!=255)sf_fail("defeat did not reveal actual shrine ornament","Compassion");
    if(players==1)sf_shrine_capture(prefix,"ready");
    // WSTATUS normally performs this legacy level-floor initialization
    // every frame. Run every co-op panel once without any input before
    // taking stats baseline; otherwise unrendered fixture heroes stay level0.
    for(int n=0;n<players;n++)sf_shrine_apply_window(n,0);
    if(kz_forest_shrine_claimed())sf_fail("ready shrine auto-claimed without input","Compassion");
    unsigned char stats[4][24];unsigned short goal[4];
    for(int n=0;n<players;n++){
        unsigned char *h=sf_core_hero(n);memcpy(stats[n],h+70,24);
        goal[n]=experience_function_character(local_player_character[n],EXPERIENCE_GET_NEEDED,1,FALSE);
    }
    // All local players can press during same frame. The shared state is
    // atomically committed by the first eligible WSTATUS only.
    sf_shrine_apply_window(0,players==2?2:1);
    if(!kz_forest_shrine_claimed()||(map_room_data[5][32]&3)!=1||marker[249]!=255)sf_fail("real input failed native claim","Compassion");
    for(int n=1;n<players;n++)sf_shrine_apply_window(n,1);
    sf_shrine_apply_window(0,1);
    for(int n=0;n<players;n++){
        unsigned char *h=sf_core_hero(n);
        unsigned short after=experience_function_character(local_player_character[n],EXPERIENCE_GET_NEEDED,1,FALSE);
        if(memcmp(stats[n],h+70,24)||goal[n]!=after){
            fprintf(f,"STAT DIAG hero%d goal %u->%u\n",n,goal[n],after);
            for(int k=0;k<24;k++)if(stats[n][k]!=h[70+k])fprintf(f,"actor byte %d %u->%u\n",70+k,stats[n][k],h[70+k]);
            fflush(f);sf_fail("Compassion changed XP/level/legacy virtue or actor stats","Compassion");
        }
    }
    fprintf(f,"PASS %d local heroes, actual %s interaction, shared one-time claim; unchanged XP, level and personal virtue bytes\n",players,players==2?"START":"Items");fflush(f);
    sf_tick(7);if(players==1)sf_shrine_capture(prefix,"achieved");
    sf_core_save_restore(10);
    if(!kz_forest_shrine_claimed()||(map_room_data[5][32]&3)!=1)sf_fail("achievement lost on native KZS3 load","Compassion");
    sf_core_room(0);
    if(!kz_forest_shrine_claimed())sf_fail("global achievement disappeared outside shrine","Compassion");
    sf_core_room(5);marker=sf_core_find("CJSHRINE",-1);
    if(!marker||kz_forest_actor_count("CJSHRINE",-1)!=1||marker[249]!=255||!kz_forest_shrine_claimed())sf_fail("claimed marker/revisit lost","Compassion");
    sf_shrine_panels();sf_shrine_position(-8.5f,9.5f);sf_shrine_apply_window(0,1);
    if((map_room_data[5][32]&3)!=1||!kz_forest_shrine_claimed())sf_fail("repeat lost claim","Compassion");
    if(players==1)sf_shrine_capture(prefix,"revisit");
    sf_core_init(players);
    if(kz_forest_shrine_claimed())sf_fail("new campaign inherited achievement","Compassion");
    fprintf(f,"PASS native save/load/revisit, one visible marker, old masks safe, no duplicated claim or new campaign leakage\n");fclose(f);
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
        } else if(sscanf(line,"bosstrial %d %d %15s %1023s",&a,&b,word[0],word[1])==4) {
            sf_boss_trial(a,b,word[0],word[1]);
        } else if(sscanf(line,"corelook %f %f",&yaw,&pitch)==2) {
            sf_core_look(yaw,pitch);
        } else if(sscanf(line,"shrinetest %d %1023s",&a,word[0])==2) {
            sf_shrine_test(a,word[0]);
        } else if(sscanf(line,"coretest %1023s",word[0])==1) {
            sf_core_test(word[0]);
        } else if(sscanf(line,"coreinit %d",&a)==1) {
            sf_core_init(a);
        } else if(sscanf(line,"coregoto %d",&a)==1) {
            sf_core_room(a);
        } else if(sscanf(line,"corekill %d",&a)==1) {
            sf_core_kill(a);
        } else if(sscanf(line,"corepickup %d",&a)==1) {
            sf_core_pickup(a);
        } else if(sscanf(line,"coredeposit %d",&a)==1) {
            sf_core_deposit(a);
        } else if(sscanf(line,"corestate %1023s",word[0])==1) {
            sf_core_state(word[0]);
        } else if(sscanf(line,"coreview %d %d %1023s",&a,&b,word[0])==3) {
            sf_core_view(a,b,word[0]);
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
        } else if(sscanf(line,"integrationdragon %1023s",word[0])==1) {
            sf_mix_dragon_chase(word[0]);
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
        } else if(sscanf(line,"campaignroute %d %1023s",&a,word[0])==2) {
            sf_campaign_actual_route((unsigned)a,word[0]);
        } else if(sscanf(line,"campaignlegacy %1023s",word[0])==1) {
            sf_campaign_legacy(word[0]);
        } else if(sscanf(line,"balancestats %d %1023s",&a,word[0])==2) {
            sf_balance_statistics(a,word[0]);
        } else if(sscanf(line,"balancecommon %d %1023s",&a,word[0])==2) {
            sf_balance_common_deaths(a,word[0]);
        } else if(sscanf(line,"balanceboss %d %1023s",&a,word[0])==2) {
            sf_balance_boss_deaths(a,word[0]);
        } else if(sscanf(line,"balancestagger %d %1023s",&a,word[0])==2) {
            sf_balance_jag_stagger(a,word[0]);
        } else if(sscanf(line,"balancemixed %d %1023s",&a,word[0])==2) {
            sf_balance_mixed(a,word[0]);
        } else if(sscanf(line,"campaigngraph %d %d %1023s",&a,&b,word[0])==3) {
            sf_campaign_graph(a,b,word[0]);
        } else if(sscanf(line,"foresttraptest %1023s",word[0])==1) {
            sf_hazard_test(word[0]);
        } else if(sscanf(line,"foresttrapscene %f %f %d",&yaw,&pitch,&a)==3) {
            sf_scene_hazard_stage(yaw,pitch,a);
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
