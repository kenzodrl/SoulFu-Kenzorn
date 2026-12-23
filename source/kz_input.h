// Input indices 1..19 are physical buttons. 20..29 are the D-pad,
// triggers and right stick. Index 0 means unbound.
static unsigned short kz_pad_key[MAX_JOYSTICK];
static unsigned short kz_remap_key(int device) {
    unsigned short key=0;
    if (device==PLAYER_DEVICE_NONE) {
        last_key_pressed=0;
        memset(kz_pad_key,0,sizeof kz_pad_key);
    } else if (device==PLAYER_DEVICE_KEYBOARD) {
        key=last_key_pressed;
        last_key_pressed=0;
    } else if (device>=PLAYER_DEVICE_JOYSTICK_1 && device<PLAYER_DEVICE_JOYSTICK_1+num_joystick) {
        int pad=device-PLAYER_DEVICE_JOYSTICK_1;
        key=kz_pad_key[pad];
        kz_pad_key[pad]=0;
    }
    return key;
}

static void kz_button(int pad, int button, int pressed) {
    if (pad<0 || pad>=num_joystick || button<=0 || button>=MAX_JOYSTICK_BUTTON) return;
    if (!!joystick_button_down[pad][button] == !!pressed) return;
    joystick_button_down[pad][button]=!!pressed;
    if (pressed) {
        joystick_button_pressed[pad][button]=TRUE;
        kz_pad_key[pad]=button;
    } else {
        joystick_button_unpressed[pad][button]=TRUE;
    }
}

static void kz_right_stick(int pad,int axis,int value) {
    if (pad<0 || pad>=num_joystick || (axis!=3 && axis!=4)) return;
    int minus=value < -JOY_TOLERANCE, plus=value > JOY_TOLERANCE;
    joystick_position_xy[pad][axis]=(float)(plus-minus);
    kz_button(pad,axis+21,minus);
    kz_button(pad,axis+24,plus);
}

// Map SDL axes into the existing bindings (left stick, trigger, right stick,
// trigger). Legacy raw joysticks without an SDL layout retain their numbering.
static int kz_axes[MAX_JOYSTICK][6];
static void kz_read_axes(int pad,int device) {
    static const int legacy[6]={0,1,3,4,2,5};
    for (int axis=0;axis<6;axis++) kz_axes[pad][axis]=axis;
    if (!SDL_IsGameController(device)) return;
    SDL_GameController *controller=SDL_GameControllerOpen(device);
    if (!controller) return;
    for (int axis=0;axis<6;axis++) {
        SDL_GameControllerButtonBind b=SDL_GameControllerGetBindForAxis(controller,(SDL_GameControllerAxis)axis);
        kz_axes[pad][legacy[axis]]=b.bindType==SDL_CONTROLLER_BINDTYPE_AXIS ? b.value.axis : -1;
    }
    SDL_GameControllerClose(controller);
}
static int kz_axis(int pad,int raw) {
    if (pad>=0 && pad<num_joystick)
        for (int i=0;i<6;i++) if(kz_axes[pad][i]==raw) return i;
    return 255;
}

// Interface side of a pad change, in kz_nav.h.
static void kz_nav_open_pad(int pad,int device);
static void kz_nav_pads_moved(const int *previous,int old_count);
static void kz_nav_pad_lost(int player,int previous_pad);
static void kz_nav_give_pads_back(unsigned fresh);
static void kz_nav_keep_guids(void);

static void kz_refresh_pads(int hotplug) {
    unsigned fresh=0;
    int original[MAX_LOCAL_PLAYER], old_pad[MAX_LOCAL_PLAYER];
    for(int i=0;i<MAX_LOCAL_PLAYER;i++) {
        int pad=player_device_type[i]-PLAYER_DEVICE_JOYSTICK_1;
        old_pad[i]=pad;
        original[i]=(hotplug && pad>=0 && pad<num_joystick) ? joystick_instance_id_mapping[pad] : -1;
    }
    int previous[MAX_JOYSTICK], old_count=num_joystick;
    float axes[MAX_JOYSTICK][5];
    unsigned char down[MAX_JOYSTICK][MAX_JOYSTICK_BUTTON];
    memcpy(previous,joystick_instance_id_mapping,sizeof previous);
    memcpy(axes,joystick_position_xy,sizeof axes);
    memcpy(down,joystick_button_down,sizeof down);
    kz_nav_keep_guids();
    input_free_joysticks();
    memset(kz_pad_key,0,sizeof kz_pad_key);
    memset(joystick_structure,0,sizeof joystick_structure);
    memset(joystick_instance_id_mapping,0xff,sizeof joystick_instance_id_mapping);
    memset(joystick_position_xy,0,sizeof joystick_position_xy);
    memset(joystick_button_down,0,sizeof joystick_button_down);
    memset(joystick_button_pressed,0,sizeof joystick_button_pressed);
    memset(joystick_button_unpressed,0,sizeof joystick_button_unpressed);
    int total=SDL_NumJoysticks();
    num_joystick=0;
    for (int i=0;i<total && num_joystick<MAX_JOYSTICK;i++) {
        SDL_Joystick *dev=SDL_JoystickOpen(i);
        if (!dev) continue;
        int id=SDL_JoystickInstanceID(dev);
        if(id<0) { SDL_JoystickClose(dev); continue; }
        joystick_structure[num_joystick]=dev;
        joystick_instance_id_mapping[num_joystick]=id;
        kz_read_axes(num_joystick,i);
        kz_nav_open_pad(num_joystick,i);
        fresh|=1u<<num_joystick;
        for(int n=0; n<old_count; n++) {
            if(previous[n]!=id) continue;
            fresh&=~(1u<<num_joystick);
            memcpy(joystick_position_xy[num_joystick],axes[n],sizeof axes[n]);
            memcpy(joystick_button_down[num_joystick],down[n],sizeof down[n]);
            break;
        }
        num_joystick++;
    }
    if (!hotplug) return;
    kz_nav_pads_moved(previous,old_count);
    // SDL device indices are re-numbered when a lower index disappears.
    // Follow the original instance. Never hand a different player its controls.
    for(int i=0;i<MAX_LOCAL_PLAYER;i++) {
        if(player_device_type[i]<PLAYER_DEVICE_JOYSTICK_1) continue;
        int pad=input_map_joystick_instance_id(original[i]);
        player_device_type[i]=(pad<num_joystick) ? PLAYER_DEVICE_JOYSTICK_1+pad : PLAYER_DEVICE_NONE;
        if(pad<num_joystick) continue;
        kz_nav_pad_lost(i,old_pad[i]);
        player_device_xy[i][0]=player_device_xy[i][1]=0;
        player_device_inventory_toggle[i]=player_device_inventory_down[i]=FALSE;
        for(int b=0;b<4;b++) {
            player_device_button_pressed[i][b]=FALSE;
            player_device_button_unpressed[i][b]=TRUE;
        }
    }
    kz_nav_give_pads_back(fresh);
}
