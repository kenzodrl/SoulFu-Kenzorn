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
// Drive complete cycles across simulation frames using the production
// per-player input, CPLAYER button handler, Tinker and WSTATUS renderer.
static int qa_wheel_session(FILE *log,int id) {
    static int trial,step,wait,down,up;
    static unsigned int tick;
    static float x0,y0;
    unsigned char *hero=main_character_data[id];
    const char *name[]={"wheel-neutral","wheel-locked","workshop","wheel-sniper","wheel-mouse","wheel-keys"};
    const int expect[]={0,6,8,5,7,1};
    int n=expect[trial];
    int key=trial>=4;
    mouse_x=13;mouse_y=20;
    player_device_type[0]=key?PLAYER_DEVICE_KEYBOARD:2;
    player_device_xy[0][0]=player_device_xy[0][1]=0;
    if(step==0){
        if(hero[65]!=ACTION_STAND && hero[65]!=ACTION_WALK)return 0;
        hero[244]=7;hero[225]=0;
        hero[73]=trial<2?5:10;hero[88]=trial<2?25:50;
        if(trial==2)hero[94]=8; // already learned Scanner
        if(trial==0){memcpy(&x0,hero,4);memcpy(&y0,hero+4,4);}
        player_device_button_pressed[0][2]=1;down++;
        tick=main_game_frame;step=1;wait=0;
        return 0;
    }
    if(step==1){
        if(trial==4){
            mouse_x=virtual_x*.5f+54;mouse_y=187;
        }else if(trial==5){
            player_device_xy[0][1]=-1;
        }else if(n || main_game_frame-tick<12){
            float a=(n?n-1:4)*.3926990817f;
            player_device_xy[0][0]=sinf(a);player_device_xy[0][1]=-cosf(a);
        }
        if(main_game_frame-tick<32)return 0;
        fprintf(log,"WHEEL %s actor=%d action=%d sector=%d want=%d active=%d\n",
                name[trial],id,hero[65],kz_wheel_read(id,0),n,player_device_controls_active[0]);fflush(log);
        if(kz_wheel_read(id,0)!=n || !kz_wheel_pose(hero[65]))exit(371);
        char filename[48];snprintf(filename,sizeof filename,"%s.bmp",name[trial]);
        qa_image(filename);
        if(trial==4){mouse_x=virtual_x*.5f;mouse_y=133;}
        if(trial==5)player_device_xy[0][1]=1;
        player_device_button_unpressed[0][2]=1;up++;
        step=2;tick=main_game_frame;return 0;
    }
    if(step==2){
        if(main_game_frame-tick<6)return 0;
        if(++wait>30 || kz_wheel_read(id,0)!=-1 || kz_wheel_pose(hero[65]) ||
           (hero[95]&32) || (hero[198]&68) || (hero[199]&64))exit(372);
        if(trial<2 && ((hero[95]&28) || hero[219] || hero[218]))exit(373);
        if(trial==2 && (hero[95]&28)!=8)exit(374);
        if(trial>=3 && (hero[218]!=6 || hero[219]))exit(375);
        if(trial>=4 && ((hero[95]&28)!=8 || hero[94]!=8))exit(376);
        fprintf(log,"PASS one press %s closed on release rig=%d ammo=%d/%d\n",
              name[trial],(hero[95]&28)>>2,hero[218],hero[219]);fflush(log);
        if(trial<5){trial++;step=0;return 0;}
        if(down!=6 || up!=6)exit(377);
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
