// Native movement diagnosis only. No gameplay changes.
typedef struct {const char *name;int cls,form,fly;} QaMobilityKit;
static const QaMobilityKit qa_mobility_kits[]={
  {"Soldier",0,0,0},{"DruidHuman",8,0,0},{"Wolf",8,1,0},{"Spider",8,2,0},
  {"Bear",8,3,0},{"BatGround",8,4,0},{"DracoGround",8,5,0},{"BatFlight",8,4,1},{"DracoFlight",8,5,1}
};
static void qa_mobility_step(void){
    character_update_all();character_collide_all();particle_update_all();character_bone_frame_all();character_refresh_items_all();main_game_frame++;
}
static unsigned char *qa_mobility_spawn(const QaMobilityKit *k,int id,int dex,unsigned seed,float xyz[3]){
    qa_field_clear();main_game_frame=1000;
    memset(kz_druid_p,0,sizeof kz_druid_p);memset(kz_throw_p,0,sizeof kz_throw_p);
    memset(kz_aims,0,sizeof kz_aims);memset(kz_tame_players,0,sizeof kz_tame_players);
    next_random=seed%max_random;
    local_player_character[0]=id;player_device_controls_active[0]=1;player_device_type[0]=PLAYER_DEVICE_KEYBOARD;
    player_device_inventory_toggle[0]=0;
    for(int p=1;p<MAX_LOCAL_PLAYER;p++){local_player_character[p]=MAX_CHARACTER;player_device_type[p]=PLAYER_DEVICE_NONE;player_device_controls_active[p]=0;}
    // Baseline diagnostic isolates the known recycled-form initialization defect.
    if(k->cls==8){main_character_data[id][218]=0;main_character_data[id][219]=0;}
    unsigned char *a=qa_field_spawn("CPLAYER",k->cls,TEAM_GOOD,id,xyz);
    if(k->cls==8 && (a[KZ_FORM_BYTE] || a[219]))exit(836);
    if(!a || !a[82])exit(830);
    a[73]=10;a[86]=50;a[87]=dex;
    a[65]=a[66]=ACTION_STAND;
    qa_trial_pose(id,0,0);
    if(k->form){
        kz_druid_form(id,k->form);
        kz_druid_p[0].actor=id;kz_druid_p[0].room=map_current_room;
        kz_druid_p[0].generation=kz_tame_generation[id];
    }
    for(int t=0;t<30;t++){memcpy(a+12,a,8);memset(a+176,0,2);qa_mobility_step();}
    if(!(kz_tame_u16(a+60)&CHAR_ON_GROUND)||a[65]!=ACTION_STAND)exit(831);
    return a;
}
static int qa_endgame(FILE *log,int id,int layout){
    (void)layout;
    float center[3]={0};qa_ground(log,center);
    const int kits=sizeof qa_mobility_kits/sizeof qa_mobility_kits[0];
    for(int dex=10;dex<=30;dex+=20)for(int seed=0;seed<3;seed++)for(int kit=0;kit<kits;kit++){
        const QaMobilityKit *k=qa_mobility_kits+kit;
        unsigned base=719u*(seed+1);
        float start[3]={center[0]-7.f,center[1],center[2]};
        unsigned char *a=qa_mobility_spawn(k,id,dex,base,start);
        float floor=kz_tame_float(a+8),alt=0.f;
        if(k->fly){
            if(!kz_druid_button(id,BUTTON_PRESS,2)||!kz_druid_in_flight(a))exit(832);
            for(int t=0;t<100;t++){memcpy(a+12,a,8);qa_mobility_step();}
            alt=kz_tame_float(a+8)-floor;
            if(!kz_druid_in_flight(a)||alt<1.f)exit(833);
        }
        float sx=kz_tame_float(a),sy=kz_tame_float(a+4),goal[2]={sx+14.f,sy};
        float past[5]={sx,sx,sx,sx,sx},best=0.f,dist=0.f,side=0.f;
        int t3=0,t10=0,used=0;
        for(int t=1;t<=360;t++){
            memcpy(a+12,goal,8);memset(a+176,0,2);qa_mobility_step();
            float px=kz_tame_float(a),py=kz_tame_float(a+4);
            dist=px-sx;side=fmaxf(side,fabsf(py-sy));
            if(t>=5)best=fmaxf(best,(px-past[t%5])*12.f);
            past[t%5]=px;
            if(dist>=3.f&&!t3)t3=t;
            if(dist>=10.f){t10=t;used=t;break;}
            used=t;
        }
        if(!t3||!t10||!isfinite(best)||side>3.f)exit(834);
        // A new actor at original flat start: no teleport during measured movement.
        a=qa_mobility_spawn(k,id,dex,base,start);
        float z=kz_tame_float(a+8),x=kz_tame_float(a),y=kz_tame_float(a+4);
        float fwd[2]={1.f,0.f};memcpy(a+120,fwd,8);
        player_device_xy[0][0]=1.f;player_device_xy[0][1]=0.f;
        character_button_function(id,BUTTON_PRESS,2,0);
        character_button_function(id,BUTTON_UNPRESS,2,0);
        float maxz=0.f,airtravel=0.f;int airticks=0,landed=0,pressed_land=0;
        for(int t=1;t<=180;t++){
            if(k->form>=4 && t>55 && !pressed_land && kz_druid_stable(a)){
                kz_druid_button(id,BUTTON_PRESS,2);pressed_land=1;
            }
            float dest[2]={x+8.f,y};memcpy(a+12,dest,8);memset(a+176,0,2);qa_mobility_step();
            const float rise=kz_tame_float(a+8)-z;
            maxz=fmaxf(maxz,rise);
            if(rise>.15f){airticks=t;airtravel=fmaxf(airtravel,hypotf(kz_tame_float(a)-x,kz_tame_float(a+4)-y));}
            if(airticks && !(kz_tame_u16(a+60)&CHAR_HOVER_ON) && kz_druid_stable(a)){landed=t;break;}
        }
        player_device_xy[0][0]=player_device_xy[0][1]=0.f;
        // Report failed jump/landing separately; do not discard a valid measured ground pace.
        if(maxz<.1f||!landed){fprintf(log,"MOBILITY_JUMP_WARN kit=%s dex=%d seed=%d jump=%.3f landed=%d flags=%u action=%u slot=%u\\n",k->name,dex,seed,maxz,landed,kz_tame_u16(a+60),a[65],a[244]);fflush(log);exit(835);}
        fprintf(log,"MOBILITY kit=%s dex=%d seed=%d form=%d fly=%d t3=%d t10=%d speed10=%.3f peak5=%.3f maxz=%.3f airtravel=%.3f airticks=%d landing=%d hover=%.3f\n",
           k->name,dex,seed,k->form,k->fly,t3,t10,600.f/t10,best,maxz,airtravel,airticks,landed,alt);fflush(log);
        (void)used;
    }
    fprintf(log,"PASS mobility trials=%d\n",kits*6);fflush(log);return 1;
}
