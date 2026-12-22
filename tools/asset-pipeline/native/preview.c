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
        int a,b,c,d,e; float yaw,pitch,zoom; unsigned colour;
        if(sscanf(line,"size %d %d",&a,&b)==2) {
            SDL_SetWindowSize(main_window,a,b);
            SDL_PumpEvents();
            SDL_GL_SwapWindow(main_window);
            display_handle_resize(a,b);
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
        } else if(line[0]!='\n' && line[0]!='#') sf_fail("order not understood:",line);
    }
    fclose(in);
    GLenum error=glGetError();
    fprintf(stderr,"SFPIPE DONE gl=%u\n",error);
    fflush(NULL);
    _exit(0);
}
