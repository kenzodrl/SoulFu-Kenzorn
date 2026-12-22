// Diagnostic process only. WMAIN creates the four real WCONTROL panels.
// Device assignment precedes Spawn so LoadBindings reads the shipped records.
static void qa_camera_attach(void) {
    if (SDL_NumJoysticks()) exit(202);
    SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS,"1");
    for(int i=0;i<4;i++)
        if(SDL_JoystickAttachVirtual(SDL_JOYSTICK_TYPE_GAMECONTROLLER,6,24,1)!=i) exit(203);
    input_read();
    if(num_joystick!=4) exit(204);
    for(int i=0;i<4;i++) player_device_type[i]=PLAYER_DEVICE_JOYSTICK_1+i;
}

static void qa_cam_input(FILE *trace,int pad,int axis,int value,int turn,int zoom) {
    SDL_Joystick *joy=joystick_structure[pad];
    if((axis<0 ? SDL_JoystickSetVirtualHat(joy,0,value) :
                 SDL_JoystickSetVirtualAxis(joy,axis,value))<0) exit(205);
    SDL_JoystickUpdate();
    input_read();
    input_update();
    int game=play_game_active, skip=main_frame_skip, rotation=camera_rotation_add_xy[X];
    float distance=camera_to_distance;
    play_game_active=TRUE;
    main_frame_skip=1;
    camera_rotation_add_xy[X]=0;
    camera_to_distance=35.0f;
    input_camera_controls();
    int r=camera_rotation_add_xy[X];
    float z=camera_to_distance-35.0f;
    if ((r>0)-(r<0)!=turn || (z>0)-(z<0)!=zoom) {
        fprintf(trace,"Camera pad=%d axis=%d value=%d rotation=%d zoom=%.3f expected %d %d\n",
                pad,axis,value,r,z,turn,zoom);
        fflush(trace); exit(206);
    }
    play_game_active=game;
    main_frame_skip=skip;
    camera_rotation_add_xy[X]=rotation;
    camera_to_distance=distance;
}

static void qa_cam_bindings(FILE *trace,int mask) {
    const int defaults[4]={25,28,24,27};
    for(int p=0;p<4;p++) {
        if(player_device_type[p]!=PLAYER_DEVICE_JOYSTICK_1+p) exit(207);
        if(p>0 && player_device_button[p][0]!=0) exit(215);
        for(int k=0;k<4;k++) {
            int want=(k==2 && (mask & (1<<p))) ? 22 : defaults[k];
            if(player_device_button[p][5+k]!=want) {
                fprintf(trace,"Camera P%d binding %d read %d expected %d\n",p+1,5+k,player_device_button[p][5+k],want);
                fflush(trace); exit(208);
            }
        }
    }
}

static unsigned char *qa_cam_panel(int p) {
    unsigned char *script=kz_lookup((const KzByte*)"WCONTROL",SDF_FILE_IS_RUN);
    for(int i=0;i<main_used_window_count;i++) {
        int id=main_window_order[i];
        unsigned char *panel=main_window_data[id];
        if(main_window_script_start[id]==script && panel[35]==p) return panel;
    }
    exit(210);
}

static void qa_cam_check(FILE *trace) {
    qa_cam_bindings(trace,0);
    qa_image("controls.bmp");
    for(int i=0;i<4;i++) {
        qa_cam_input(trace,i,2,-25000,1,0);
        qa_cam_input(trace,i,2,25000,-1,0);
        qa_cam_input(trace,i,2,JOY_TOLERANCE/2,0,0);
        qa_cam_input(trace,i,2,0,0,0);
        qa_cam_input(trace,i,3,-25000,0,-1);
        qa_cam_input(trace,i,3,25000,0,1);
        qa_cam_input(trace,i,3,0,0,0);
        qa_cam_input(trace,i,0,24000,0,0);
        if(player_device_xy[i][X]<=0) exit(209);
        qa_cam_input(trace,i,0,0,0,0);
        qa_cam_input(trace,i,-1,SDL_HAT_LEFT,0,0);
        qa_cam_input(trace,i,-1,SDL_HAT_CENTERED,0,0);
        fprintf(trace,"PASS P%d SDL right stick rotation, zoom, dead zone, release, independent left stick and hat\n",i+1);
        fflush(trace);
    }
    // Same waiting-for-input state as clicking the camera-left row.
    kz_remap_key(0);
    for(int p=1;p<=2;p++) {
        qa_cam_panel(p)[19]=PLAYER_DEVICE_BUTTON_MOVE_LEFT+1;
        qa_cam_input(trace,p,-1,SDL_HAT_LEFT,0,0);
        qa_cam_input(trace,p,-1,SDL_HAT_CENTERED,0,0);
    }
}

static void qa_cam_reset_one(FILE *trace) {
    qa_cam_bindings(trace,6);
    qa_cam_input(trace,2,2,-25000,0,0);
    qa_cam_input(trace,2,2,0,0,0);
    qa_cam_input(trace,2,-1,SDL_HAT_LEFT,1,0);
    qa_cam_input(trace,2,-1,SDL_HAT_CENTERED,0,0);
    qa_cam_panel(2)[17]=250; // R-Stick button callback for P3
}
