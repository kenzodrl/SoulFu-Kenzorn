// Two SDL virtual joysticks in the isolated Windows test process.
static void qa_controls(FILE *trace,int player) {
    if (SDL_NumJoysticks()!=0) exit(130);
    SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS,"1");
    if (SDL_JoystickAttachVirtual(SDL_JOYSTICK_TYPE_GAMECONTROLLER,6,24,1)!=0 ||
        SDL_JoystickAttachVirtual(SDL_JOYSTICK_TYPE_GAMECONTROLLER,6,24,1)!=1) exit(131);
    input_read();
    if (num_joystick!=2) exit(132);
    fprintf(trace,"SDL raw right stick %d/%d triggers %d/%d\n",kz_axes[1][3],kz_axes[1][4],kz_axes[1][2],kz_axes[1][5]); fflush(trace);
    if(kz_axes[1][3]!=2 || kz_axes[1][4]!=3 || kz_axes[1][2]!=4 || kz_axes[1][5]!=5) exit(148);
    int survivor=joystick_instance_id_mapping[1];
    player_device_type[1]=PLAYER_DEVICE_JOYSTICK_1;
    player_device_type[2]=PLAYER_DEVICE_JOYSTICK_2;
    player_device_button[1][0]=1;
    player_device_button[2][0]=1;
    SDL_JoystickSetVirtualButton(joystick_structure[1],0,1);
    SDL_JoystickSetVirtualAxis(joystick_structure[1],2,-25000);
    SDL_JoystickUpdate();
    input_read();
    input_update();
    if (player_device_button_pressed[1][0] || !player_device_button_pressed[2][0] ||
        !joystick_button_down[1][24] || joystick_button_down[1][27]) exit(133);
    if(kz_remap_key(PLAYER_DEVICE_JOYSTICK_1)!=0 || !kz_remap_key(PLAYER_DEVICE_JOYSTICK_2)) exit(144);
    SDL_JoystickSetVirtualAxis(joystick_structure[1],2,25000);
    SDL_JoystickUpdate();
    input_read();
    if (!joystick_button_unpressed[1][24] || joystick_button_down[1][24] ||
        !joystick_button_pressed[1][27] || !joystick_button_down[1][27]) exit(134);
    SDL_JoystickSetVirtualAxis(joystick_structure[1],2,0);
    SDL_JoystickUpdate();
    input_read();
    if (joystick_button_down[1][24] || joystick_button_down[1][27]) exit(135);
    if (SDL_JoystickDetachVirtual(0)!=0) exit(136);
    input_read();
    if (num_joystick!=1 || joystick_instance_id_mapping[0]!=survivor ||
        player_device_type[1]!=PLAYER_DEVICE_NONE || player_device_type[2]!=PLAYER_DEVICE_JOYSTICK_1 ||
        !joystick_button_down[0][1] || player_device_type[0]!=PLAYER_DEVICE_KEYBOARD) exit(137);
    SDL_JoystickSetVirtualButton(joystick_structure[0],0,0);
    SDL_JoystickUpdate();
    input_read();
    input_update();
    if(!player_device_button_unpressed[2][0]) exit(138);
    if (SDL_JoystickDetachVirtual(0)!=0) exit(139);
    input_read();
    if(num_joystick || player_device_type[2]!=PLAYER_DEVICE_NONE) exit(140);
    fprintf(trace,"PASS SDL two controllers, isolation, axis reversal, disconnect and release\n"); fflush(trace);

    unsigned char *a=qa_creature("CROWBOAT",player);
    memcpy(a+106,&player,2);
    qa_event(a,FAST_FUNCTION_EVENT,EVENT_MOUNTED);
    if(a[78]!=main_character_data[player][78]) exit(141);
    memset(a+106,255,2);
    qa_event(a,FAST_FUNCTION_EVENT,EVENT_DISMOUNTED);
    unsigned short flags=kz_word(a+60)|CHAR_HOVER_ON;
    memcpy(a+60,&flags,2);
    qa_event(a,FAST_FUNCTION_AISCRIPT,0);
    if(a[78]!=TEAM_NEUTRAL || memcmp(a,a+12,8) || !(kz_word(a+60)&CHAR_PLATFORM_ON) ||
       (kz_word(a+60)&CHAR_HOVER_ON) || !(kz_word(a+60)&CHAR_GRAVITY_ON)) exit(142);
    fprintf(trace,"PASS Rowboat releases steering, restores gravity and keeps platform\n"); fflush(trace);
    a=qa_creature("CTANKE",player);
    float speed=2.0f;
    memcpy(a+24,&speed,4); memcpy(a+28,&speed,4);
    a[207]=19;
    qa_event(a,FAST_FUNCTION_EVENT,EVENT_DISMOUNTED);
    if(memcmp(a,a+12,8) || memcmp(a+24,(float[2]){0,0},8) || a[207]) exit(143);
    fprintf(trace,"PASS Tanke releases motion and charge on dismount\n"); fflush(trace);
}

// Call the same autoaim routine as IGONNE in a controlled target layout.
static void qa_aim(FILE *trace,int player) {
    unsigned char active[MAX_CHARACTER];
    unsigned char *before=current_object_data;
    unsigned char *shooter=main_character_data[player];
    int n=(player+1)%MAX_CHARACTER;
    unsigned char *target=main_character_data[n], prior[CHARACTER_SIZE];
    memcpy(prior,target,sizeof prior);
    memcpy(active,main_character_on,sizeof active);
    memset(main_character_on,0,sizeof active);
    memset(target,0,CHARACTER_SIZE);
    main_character_on[n]=TRUE;
    target[78]=TEAM_MONSTER;
    target[175]=shooter[175];
    current_object_data=shooter;
    float origin[3]; memcpy(origin,shooter,sizeof origin);
    for(int side=-1;side<=1;side++) {
        float xyz[3]={origin[0]+10.0f,origin[1],origin[2]+side*4.0f};
        memcpy(target,xyz,sizeof xyz);
        autoaim_helper(1.5f,0.15f,0,TEAM_GOOD,50,8192,shooter[175],AUTOAIM_CRUNCH);
        float vz=autoaim_velocity_xyz[Z];
        if(autoaim_target!=n || !isfinite(vz) || fabsf(vz-side*0.15f)>.001f) exit(146+side);
    }
    memcpy(target,prior,sizeof prior);
    memcpy(main_character_on,active,sizeof active);
    current_object_data=before;
    fprintf(trace,"PASS engine autoaim checks lower, level and upper targets\n"); fflush(trace);
}
