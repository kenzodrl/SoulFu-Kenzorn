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
// Effects are tried in a loaded room. A and P count the actors and the shots
// from 0; X Y Z are feet, turned with the room:
//   actor SCRIPT X Y FACING TEAM CLASS     a character; FACING in degrees
//   actorbyte A OFFSET VALUE         a byte of that character
//   actorsetup A                     run its ModelSetup again
//   walk A VX VY                     feet per second, whatever is in the way
//   missile SCRIPT X Y Z VX VY VZ TICKS     a particle that flies that long
//   call SCRIPT FUNCTION actor A | place X Y Z | shot P
//   passes N                         draw N times more after every step
//   trace FILE SCRIPT N              N steps; particles of SCRIPT, all of
//                                    them, the dice and the characters
//   hide 0|1                         views leave the particles out
//   sun X Y Z AMBIENT                light of the room, not turned with it;
//                                    1 0.5 -1 0.25 is the one of the game
//   lamp X Y Z RADIUS LIGHT          LIGHT from -255 to 255 at the middle
//   bench FILE N                     milliseconds for N pictures
#include <time.h>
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
#define SF_ACTORS 16
static struct { unsigned short index; float vx,vy; } sf_actor[SF_ACTORS];
static struct { unsigned short index; int ticks; unsigned char *script; } sf_missile[SF_ACTORS];
static int sf_actor_count,sf_shot_count,sf_passes,sf_hidden;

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
    main_unused_character_count=MAX_CHARACTER;
    main_unused_particle_count=MAX_PARTICLE;
    sf_actor_count=sf_shot_count=sf_passes=sf_hidden=0;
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

static void sf_step_actors(void) {
    for(int i=0;i<sf_actor_count;i++) if(main_character_on[sf_actor[i].index]) {
        float *at=(float*)main_character_data[sf_actor[i].index];
        at[0]+=sf_actor[i].vx/62.5f; at[1]+=sf_actor[i].vy/62.5f;
    }
    for(int i=0;i<sf_shot_count;i++) {
        unsigned short p=sf_missile[i].index;
        if(!main_particle_on[p] || main_particle_script_start[p]!=sf_missile[i].script) sf_missile[i].ticks=-1;
        if(sf_missile[i].ticks>=0 && sf_missile[i].ticks--==0) {
            main_particle_on[p]=FALSE;
            main_unused_particle_count++;
        }
    }
}

static void sf_tick(int count) {
    while(count-->0) {
        sf_step_actors();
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
static void sf_paint(void) {
    int outside=map_room_data[0][13]&4;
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
    character_shadow_draw_all();
    character_draw_all_prime();
    character_draw_all(FALSE,FALSE);
    if(!sf_hidden && room_water_type==WATER_TYPE_WATER) particle_draw_below_water();
    water_draw_room(roombuffer);
    character_draw_all(TRUE,FALSE);
    if(!sf_hidden && room_water_type!=WATER_TYPE_WATER) particle_draw_below_water();
    if(!sf_hidden) particle_draw_above_water();
    character_draw_all(FALSE,TRUE);
    drawing_world=FALSE;
}

static void sf_view(const char *stem) {
    char path[1200];
    int w=(int)screen_x,h=(int)screen_y;
    sf_paint();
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

// ---- effects

static void sf_actor_new(char *script,float x,float y,float facing,int team,int kind) {
    if(sf_actor_count>=SF_ACTORS) sf_fail("too many actors:",script);
    float in[3]={x,y,0},at[3];
    sf_with_room(in,at);
    at[2]=room_heightmap_height_slow(roombuffer,at[0],at[1]);
    global_spawn_team=(unsigned char)team;
    global_spawn_class=(unsigned char)kind;
    unsigned char *data=obj_spawn(CHARACTER,at[0],at[1],at[2],sf_find(script,SDF_FILE_IS_RUN),65535);
    if(!data) sf_fail("no place for the actor",script);
    sf_actor[sf_actor_count].index=(unsigned short)((data-main_character_data[0])/CHARACTER_SIZE);
    sf_actor[sf_actor_count].vx=sf_actor[sf_actor_count].vy=0;
    sf_actor_count++;
    *(unsigned short*)(data+56)=(unsigned short)(int)(facing*65536.0f/360.0f);
    character_bone_frame_all();
}

static unsigned char *sf_actor_get(int a) {
    if(a<0 || a>=sf_actor_count) sf_fail("no such actor","");
    return main_character_data[sf_actor[a].index];
}

static void sf_shot_new(char *script,const float *in,const float *speed,int ticks) {
    if(sf_shot_count>=SF_ACTORS) sf_fail("too many shots:",script);
    float at[3],v[3];
    sf_with_room(in,at); sf_with_room(speed,v);
    unsigned char *run=sf_find(script,SDF_FILE_IS_RUN);
    unsigned char *data=obj_spawn(PARTICLE,at[0],at[1],at[2],run,65535);
    if(!data) sf_fail("no place for the shot",script);
    for(int k=0;k<3;k++) ((float*)(data+24))[k]=v[k]/62.5f;
    sf_missile[sf_shot_count].index=(unsigned short)((data-main_particle_data[0])/PARTICLE_SIZE);
    sf_missile[sf_shot_count].script=run;
    sf_missile[sf_shot_count++].ticks=ticks;
}

static void sf_call(char *script,char *function,char *what,char *rest) {
    unsigned char *run=sf_find(script,SDF_FILE_IS_RUN);
    int entry=src_find_function_entry(run,function),a=0;
    if(!entry) sf_fail("no such function:",function);
    unsigned char *code=run+sdf_read_unsigned_short(run+entry);
    current_object_data=sf_object;
    if(!strcmp(what,"place")) {
        float in[3],at[3];
        if(sscanf(rest,"%f %f %f",in,in+1,in+2)!=3) sf_fail("three numbers are needed:",rest);
        sf_with_room(in,at);
        run_script(code,run,0,NULL,3,at);
        return;
    }
    if(sscanf(rest,"%d",&a)!=1) sf_fail("a number is needed:",rest);
    intptr_t who;
    if(!strcmp(what,"actor")) who=(intptr_t)sf_actor_get(a);
    else if(a<0 || a>=sf_shot_count) sf_fail("no such shot:",rest),who=0;
    else who=(intptr_t)main_particle_data[sf_missile[a].index];
    run_script(code,run,1,&who,0,NULL);
}

// All bytes of all characters: an effect that touches one shows up here.
static unsigned long long sf_characters(void) {
    unsigned long long hash=1469598103934665603ULL;
    for(int i=0;i<MAX_CHARACTER;i++) if(main_character_on[i])
        for(int k=0;k<CHARACTER_SIZE;k++) hash=(hash^main_character_data[i][k])*1099511628211ULL;
    return hash;
}

static void sf_trace(const char *path,char *script,int count) {
    unsigned char *run=strcmp(script,"-")?sf_find(script,SDF_FILE_IS_RUN):NULL;
    FILE *out=fopen(path,"a");
    if(!out) sf_fail("cannot write",path);
    for(int t=0;t<count;t++) {
        sf_tick(1);
        for(int i=0;i<sf_passes;i++) sf_paint();
        int mine=0,seen=0,all=0;
        unsigned long long hash=1469598103934665603ULL;
        for(int i=0;i<MAX_PARTICLE;i++) if(main_particle_on[i]) {
            all++;
            if(run && main_particle_script_start[i]==run) {
                mine++;
                if(main_particle_data[i][74]!=255) seen++;
                for(int k=0;k<PARTICLE_SIZE;k++) if(k<44 || k>47)
                    hash=(hash^main_particle_data[i][k])*1099511628211ULL;
            }
        }
        fprintf(out,"%u %d %d %d %u %016llx %016llx\n",main_game_frame,mine,seen,all,(unsigned)next_random,sf_characters(),hash);
    }
    if(fclose(out)) sf_fail("cannot write",path);
}

// The light that room_uncompress has worked out is kept in one byte of every
// vertex. The game does this once, when a room is loaded; a prototype may do
// it again with another sun, and add lamps that stay where they are.
static void sf_lamp(const float *in,float radius,float light) {
    float at[3];
    sf_with_room(in,at);
    unsigned char *data=roombuffer+*(unsigned int*)(roombuffer+SRF_VERTEX_OFFSET);
    int count=*(unsigned short*)data; data+=2;
    for(int i=0;i<count;i++,data+=26) {
        float *v=(float*)data,d=0;
        for(int k=0;k<3;k++) d+=(v[k]-at[k])*(v[k]-at[k]);
        d=1-sqrtf(d)/radius;
        if(d<=0) continue;
        int b=data[25]+(int)(light*d*d*(3-2*d));
        data[25]=(unsigned char)(b<0?0:b>255?255:b);
    }
}

static void sf_bench(const char *path,int count) {
    FILE *out=fopen(path,"a");
    if(!out) sf_fail("cannot write",path);
    struct timespec a,b;
    sf_paint(); glFinish();
    for(int i=0;i<count;i++) {
        clock_gettime(CLOCK_MONOTONIC,&a);
        sf_paint(); glFinish();
        clock_gettime(CLOCK_MONOTONIC,&b);
        fprintf(out,"%.4f\n",(b.tv_sec-a.tv_sec)*1e3+(b.tv_nsec-a.tv_nsec)/1e6);
    }
    if(fclose(out)) sf_fail("cannot write",path);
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
        int a,b,c,d,e,f; float yaw,pitch,zoom,three[6]; unsigned colour;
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
        } else if(sscanf(line,"actor %15s %f %f %f %d %d",word[0],&yaw,&pitch,&zoom,&a,&b)==6) {
            sf_actor_new(word[0],yaw,pitch,zoom,a,b);
        } else if(sscanf(line,"actorbyte %d %d %d",&a,&b,&c)==3) {
            if(b<0 || b>=CHARACTER_SIZE) sf_fail("no such byte",line);
            sf_actor_get(a)[b]=(unsigned char)c;
        } else if(sscanf(line,"actorsetup %d",&a)==1) {
            unsigned char *data=sf_actor_get(a);
            fast_run_script(main_character_script_start[sf_actor[a].index],FAST_FUNCTION_MODELSETUP,data);
        } else if(sscanf(line,"walk %d %f %f",&a,&yaw,&pitch)==3) {
            float in[3]={yaw,pitch,0},v[3];
            sf_actor_get(a);
            sf_with_room(in,v);
            sf_actor[a].vx=v[0]; sf_actor[a].vy=v[1];
        } else if(sscanf(line,"missile %15s %f %f %f %f %f %f %d",word[0],three,three+1,three+2,three+3,three+4,three+5,&a)==8) {
            sf_shot_new(word[0],three,three+3,a);
        } else if(sscanf(line,"call %15s %31s %15s %1023[^\n]",word[0],word[1],word[2],word[3])==4) {
            sf_call(word[0],word[1],word[2],word[3]);
        } else if(sscanf(line,"passes %d",&a)==1) {
            sf_passes=a;
        } else if(sscanf(line,"trace %1023s %15s %d",word[0],word[1],&a)==3) {
            sf_trace(word[0],word[1],a);
        } else if(sscanf(line,"hide %d",&a)==1) {
            sf_hidden=a;
        } else if(sscanf(line,"sun %f %f %f %f",three,three+1,three+2,three+3)==4) {
            room_setup_lighting(roombuffer,three,three[3]);
        } else if(sscanf(line,"lamp %f %f %f %f %f",three,three+1,three+2,three+3,three+4)==5) {
            sf_lamp(three,three[3],three[4]);
        } else if(sscanf(line,"bench %1023s %d",word[0],&a)==2) {
            sf_bench(word[0],a);
        } else if(line[0]!='\n' && line[0]!='#') sf_fail("order not understood:",line);
    }
    fclose(in);
    GLenum error=glGetError();
    fprintf(stderr,"SFPIPE DONE gl=%u\n",error);
    fflush(NULL);
    _exit(0);
}
