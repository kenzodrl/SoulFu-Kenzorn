// Isolated fixture: use live actor state through the real gesture callback.
static void qa_throwkit(FILE *log,int id){
    float xyz[3]={0};qa_ground(log,xyz);qa_field_clear();
    local_player_character[0]=id;
    unsigned char *a=qa_field_spawn("CPLAYER",0,TEAM_GOOD,id,xyz);
    a[242]=30;a[243]=31;a[65]=a[66]=ACTION_STAND;
    unsigned short ground=CHAR_ON_GROUND;memcpy(a+60,&ground,2);
    memset(a+42,0,2);memset(a+194,0,4);
    player_device_controls_active[0]=1;player_device_inventory_toggle[0]=0;
    memset(kz_throw_p,0,sizeof kz_throw_p);
    main_game_frame=1000;kz_throw_sync(0,id);kz_throw_sync(0,id);
    if(item_type_str[30]!=20 || item_type_str[31]!=40 || item_type_str[32]!=20 || item_type_str[4]!=40 || !(item_type_flags[30]&1) || !(item_type_flags[31]&1) ||
       !(item_type_flags[32]&1) || !(item_type_flags[4]&1))exit(710);
    a[86]=19;a[198]=a[199]=0;
    kz_throw_button(id,BUTTON_PRESS,0,0);
    if(a[198]&1)exit(711);
    a[86]=20;kz_throw_button(id,BUTTON_PRESS,0,0);
    if(!(a[198]&1) || kz_throw_read(id,0)!=1 || kz_throw_read(id,2)!=1 ||
       kz_throw_read(id,2)!=2 || !kz_throw_read(id,8) || !kz_throw_read(id,4))exit(712);
    a[86]=50;a[198]=a[199]=0;
    kz_throw_button(id,BUTTON_PRESS,1,0);
    if(a[198]&2)exit(713);
    main_game_frame+=68;kz_throw_sync(0,id);
    if(kz_throw_read(id,4))exit(714);
    a[242]=32;a[243]=4;kz_throw_sync(0,id);
    a[198]=0;a[86]=20;
    kz_throw_button(id,BUTTON_PRESS,0,0);
    main_game_frame+=4;kz_throw_button(id,BUTTON_UNPRESS,0,0);
    if(!(a[198]&1) || kz_throw_read(id,2)!=0 || kz_throw_read(id,2)!=2)exit(715);
    a[198]=0;a[86]=39;
    kz_throw_button(id,BUTTON_PRESS,1,0);
    main_game_frame+=16;kz_throw_button(id,BUTTON_UNPRESS,1,0);
    if(a[198]&2)exit(716);
    a[86]=40;kz_throw_button(id,BUTTON_PRESS,1,0);
    main_game_frame+=16;kz_throw_button(id,BUTTON_UNPRESS,1,0);
    if(!(a[198]&2) || kz_throw_read(id,3)!=1 || kz_throw_read(id,3)!=2)exit(717);
    // Modern Priest can own the old Kiss position without automatic deletion.
    qa_field_clear();a=qa_field_spawn("CPLAYER",2,TEAM_GOOD,id,xyz);
    a[83]=8;a[85]=8;a[230]=4;
    fast_run_script(main_character_script_start[id],FAST_FUNCTION_REFRESH,a);
    if(a[230]!=4)exit(718);
    fprintf(log,"PASS STR weapons: requirements, press and hold, one frame event, shared cooldown, recovered model and Priest item retained\n");fflush(log);
}

// Same 5 deterministic seeds and active monster AI as Soldier/Elf trials.
static void qa_throw_motion(FILE *log,int id){
    float center[3]={0};qa_ground(log,center);
    const int items[]={30,31,32,4};
    const char *names[]={"ThrowingAxe","GreatThrowingAxe","SpearThrow","WarSpearThrow"};
    int samples=0,normal_damage[4]={0};
    for(int layout=0;layout<2;layout++)for(int seed=0;seed<5;seed++)for(int k=0;k<4;k++){
        qa_field_clear();main_game_frame=1000;global_luck_timer=0;
        memset(kz_throw_p,0,sizeof kz_throw_p);
        local_player_character[0]=id;
        player_device_controls_active[0]=1;player_device_inventory_toggle[0]=0;
        unsigned base=719u*(seed+1);next_random=base%max_random;
        float start[3]={center[0]-7,center[1],center[2]};
        unsigned char *a=qa_field_spawn("CPLAYER",0,TEAM_GOOD,id,start);
        a[73]=10;a[74]=0;a[80]+=5;a[82]=a[80];
        unsigned points=40,need=50-a[86];if(need>points)need=points;
        a[86]+=need;a[87]+=points-need;
        a[242]=52;a[243]=items[k];a[246]=80;a[247]=100;a[248]=120;
        a[65]=a[66]=ACTION_STAND;qa_trial_pose(id,0,0);
        float pos[3]={center[0]+6,center[1],center[2]};
        next_random=(base+251)%max_random;
        int foe=(id+1)%MAX_CHARACTER;
        unsigned char *b=qa_field_spawn(layout?"CDRAGON":"CSKULTON",255,TEAM_MONSTER,foe,pos);
        qa_trial_pose(foe,32768,1);
        character_bone_frame_all();next_random=(base+333)%max_random;
        unsigned remain=b[82],initial=remain;int first=0,steps=0,starts=0,held=0,dealt=0;
        const float reach=k<2?7.f:10.f;
        unsigned mana=a[85];
        for(int tick=1;tick<=(layout?1200:375);tick++){
            if(!main_character_on[id] || !a[82] || !remain)break;
            kz_throw_sync(0,id);
            float distance=qa_distance_sq(a,b);
            if(distance>reach*reach)memcpy(a+12,b,8);else memcpy(a+12,a,8);
            memset(a+176,0,2);
            unsigned short prior=kz_tame_u16(a+196);
            if(k<2){
                if(tick%3==1 && distance<144.f)character_button_function(id,BUTTON_PRESS,1,0);
                if(tick%3==2)character_button_function(id,BUTTON_UNPRESS,1,0);
            }else{
                if(tick%18==1 && distance<225.f){character_button_function(id,BUTTON_PRESS,1,0);held=1;}
                if(held&&tick%18==15){character_button_function(id,BUTTON_UNPRESS,1,0);held=0;}
            }
            if(global_luck_timer)global_luck_timer--;
            character_update_all();character_collide_all();particle_update_all();
            character_bone_frame_all();character_refresh_items_all();main_game_frame++;
            if(kz_tame_u16(a+196)>prior)starts++;
            unsigned life=main_character_on[foe]?b[82]:0;
            if(life<remain){dealt+=remain-life;if(!first)first=tick;}
            remain=life;steps=tick;
        }
        if(!steps || a[243]!=items[k] || a[85]!=mana)exit(719);
        if(!layout)normal_damage[k]+=dealt;
        fprintf(log,"STR_MOTION layout=%s seed=%d kit=%s str=%d dex=%d hp=%d enemy_hp=%d ticks=%d first=%d damage=%d started=%d dead=%d kills=%d\n",
          layout?"dragon":"solo",seed,names[k],a[86],a[87],a[82],initial,steps,first,dealt,starts,!a[82],!remain);
        fflush(log);samples++;
    }
    if(samples!=40)exit(720);
    fprintf(log,"STR_NORMAL_TOTALS axe=%d great=%d spear=%d war=%d\n",normal_damage[0],normal_damage[1],normal_damage[2],normal_damage[3]);
    fprintf(log,"PASS 40 live strength ranged trials\n");fflush(log);
    for(int k=0;k<4;k++)if(!normal_damage[k])exit(721+k);
}
