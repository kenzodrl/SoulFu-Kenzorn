// Isolated recipe fixtures feed the same 16 angular midpoints as the
// end-to-end input fixture below. No special page or persistent flag.
static void qa_wheel_target(int id,int recipe){
    const int slot[]={0,1,2,3,4,13,14,16,15,7,8,9,10,11,12,5,6};
    if(recipe<0 || recipe>16 || local_player_character[0]!=id)exit(370);
    int n=slot[recipe];
    float a=(n-1)*.3926990817f;
    kz_wheels[0]=(KzWheel){.open=1,.actor=id,.button=2,.releasing=1,
        .sector=n?kz_wheel_angle(sinf(a),-cosf(a),0):0};
}
// Route a half-tilt through the normal SDL mapping, with Tinker in
// Special 2. The scanner at 157.5 degrees used to bias towards south.
static void qa_wheel_pad(int mode){
    if(mode==1){
        SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS,"1");
        if(SDL_NumJoysticks() || SDL_JoystickAttachVirtual(SDL_JOYSTICK_TYPE_GAMECONTROLLER,6,24,1)!=0)exit(379);
        input_read();
        if(num_joystick!=1)exit(380);
        player_device_type[0]=PLAYER_DEVICE_JOYSTICK_1;
        for(int j=0;j<5;j++)player_device_button[0][j]=j==3?3:0;
    }
    SDL_Joystick *joy=joystick_structure[0];
    if(SDL_JoystickSetVirtualAxis(joy,0,mode?6270:0)<0 ||
       SDL_JoystickSetVirtualAxis(joy,1,mode?15137:0)<0 ||
       SDL_JoystickSetVirtualButton(joy,2,mode==1)<0)exit(381);
    SDL_JoystickUpdate();
    input_read();
    input_update();
    if(mode==1 && !player_device_button_pressed[0][3])exit(382);
    if(mode==2 && !player_device_button_unpressed[0][3])exit(383);
}
// Drive complete cycles across simulation frames using the production
// per-player input, CPLAYER button handler, Tinker and WSTATUS renderer.
static int qa_wheel_session(FILE *log,int id) {
    static int trial,step,wait,down,up;
    static unsigned int tick;
    static float x0,y0;
    unsigned char *hero=main_character_data[id];
    const char *name[]={"wheel-neutral","wheel-locked","workshop","wheel-sniper","wheel-mouse","wheel-keys",
                        "wheel-half","wheel-tap","wheel-tap-neutral","wheel-quick-refill"};
    const int expect[]={0,6,8,5,7,1,8,8,0,5};
    int n=expect[trial],b=trial>=4?3:2;
    int key=trial==4 || trial==5;
    mouse_x=13;mouse_y=20;
    player_device_type[0]=key?PLAYER_DEVICE_KEYBOARD:2;
    if(trial!=6)player_device_xy[0][0]=player_device_xy[0][1]=0;
    if(step==0){
        if(hero[65]!=ACTION_STAND && hero[65]!=ACTION_WALK)return 0;
        hero[244]=b==2?7:1;hero[245]=b==3?7:1;hero[225]=0;
        hero[73]=trial<2?5:10;hero[88]=trial<2?25:50;
        if(trial==2)hero[94]=8; // already learned Scanner
        if(trial==6)qa_wheel_pad(1);
        else player_device_button_pressed[0][b]=1;
        down++;
        tick=main_game_frame;step=1;wait=0;
        if(trial==9){hero[243]=132;hero[218]=1;}
        if(trial>=7 && trial<9){
            // Press and release within one simulation tick. The selected tap
            // equips the Scanner. The following neutral tap must leave it on.
            if(n){player_device_xy[0][0]=.383f;player_device_xy[0][1]=.924f;}
            player_device_button_unpressed[0][b]=1;up++;step=2;
        }
        return 0;
    }
    if(step==1){
        if(trial==9){
            if(main_game_frame-tick<8)return 0;
            if(!wait){
                player_device_button_pressed[0][1]=1;
                player_device_button_unpressed[0][1]=1;
                wait=1;return 0;
            }
            if(kz_wheel_read(id,0)!=n || hero[218]!=1 ||
                (hero[198]&34) || (hero[199]&32))exit(384);
            qa_image("wheel-quick-refill.bmp");
            player_device_button_unpressed[0][b]=1;
            up++;step=2;tick=main_game_frame;return 0;
        }
        if(trial==4){
            float cx,cy,u;kz_wheel_layout(0,&cx,&cy,&u);
            mouse_x=cx+9.63f*u*sinf(6*.3926990817f);
            mouse_y=cy-9.63f*u*cosf(6*.3926990817f);
        }else if(trial==5){
            player_device_xy[0][1]=-1;
        }else if(trial!=6 && (n || main_game_frame-tick<12)){
            float a=(n?n-1:4)*.3926990817f;
            player_device_xy[0][0]=sinf(a);player_device_xy[0][1]=-cosf(a);
        }
        if(main_game_frame-tick<32)return 0;
        fprintf(log,"WHEEL %s actor=%d action=%d sector=%d want=%d active=%d\n",
                name[trial],id,hero[65],kz_wheel_read(id,0),n,player_device_controls_active[0]);fflush(log);
        if(kz_wheel_read(id,0)!=n || !kz_wheel_pose(hero[65]))exit(371);
        char filename[48];snprintf(filename,sizeof filename,"%s.bmp",name[trial]);
        qa_image(filename);
        if(trial==4){float u;kz_wheel_layout(0,&mouse_x,&mouse_y,&u);}
        if(trial==5)player_device_xy[0][1]=1;
        if(trial==6)qa_wheel_pad(2);
        else player_device_button_unpressed[0][b]=1;
        up++;
        step=2;tick=main_game_frame;return 0;
    }
    if(step==2){
        if(trial==6 && !wait){qa_wheel_pad(0);wait=1;}
        if(main_game_frame-tick<6)return 0;
        if(++wait>30 || kz_wheel_read(id,0)!=-1 || kz_wheel_pose(hero[65]) ||
           (hero[95]&32) || (hero[198]&(17<<b)) || (hero[199]&(16<<b)))exit(372);
        if(trial<2 && ((hero[95]&28) || hero[219] || hero[218]))exit(373);
        if(trial==2 && (hero[95]&28)!=8)exit(374);
        if(trial>=3 && (hero[218]!=(trial==9?7:6) || hero[219]))exit(375);
        if(trial>=4 && ((hero[95]&28)!=(trial==6?0:8) || hero[94]!=8))exit(376);
        fprintf(log,"PASS one press %s closed on release rig=%d ammo=%d/%d\n",
              name[trial],(hero[95]&28)>>2,hero[218],hero[219]);fflush(log);
        if(trial<9){trial++;step=0;return 0;}
        if(down!=10 || up!=10)exit(377);
        memcpy(&x0,hero,4);memcpy(&y0,hero+4,4);
        tick=main_game_frame;step=3;
    }
    player_device_xy[0][0]=1;
    if(main_game_frame-tick<48)return 0;
    float x,y;memcpy(&x,hero,4);memcpy(&y,hero+4,4);
    float distance=hypotf(x-x0,y-y0);
    fprintf(log,"FREE distance=%.3f presses=%d releases=%d\n",distance,down,up);fflush(log);
    if(!isfinite(distance) || distance<.2f || kz_wheels[0].open)exit(378);
    qa_image("wheel-exit.bmp");
    return 1;
}
