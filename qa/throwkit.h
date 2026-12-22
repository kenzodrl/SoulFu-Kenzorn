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
    main_game_frame+=29;kz_throw_sync(0,id);
    if(a[198]&2)exit(717);
    main_game_frame++;kz_throw_sync(0,id);
    if(!(a[198]&2) || kz_throw_read(id,3)!=1 || kz_throw_read(id,3)!=2)exit(717);
    a[198]=0;kz_throw_button(id,BUTTON_UNPRESS,1,0);
    if(a[198]&2)exit(717); // release after the auto-throw cannot melee or throw again
    unsigned char *script=kz_thrown_resource("KZPTHROW",SDF_FILE_IS_RUN);
    if(!script)exit(725);
    unsigned char *shot=obj_spawn(PARTICLE,xyz[0],xyz[1],xyz[2]+2,script,MAX_PARTICLE);
    if(!shot)exit(725);
    unsigned slot=(unsigned)(((uintptr_t)shot-(uintptr_t)main_particle_data[0])/PARTICLE_SIZE);
    unsigned short owner=id;memcpy(shot+76,&owner,2);shot[71]=1;shot[79]=255;
    kz_item_set(shot,KZ_SHOT_THROWN,4);
    if(!kz_throw_read(id,9) || !kz_throw_read(id,5) || !kz_throw_spear_live(id,1,4))exit(726);
    // Exercise the actual native particle movement and script lifecycle.
    // Record orientation through launch, deceleration, floor contact and
    // settling; never substitute a synthetic jump from state 2 to 3.
    float launch[3]={0.30f,0.12f,-0.02f},previous_matrix[12],actual[12];
    memcpy(shot+24,launch,12);shot[73]=0;
    kz_throw_pose_tick(shot,4);kz_throw_visual_matrix(shot,4,previous_matrix);
    shot[67]=EVENT_TIMER;fast_run_script(script,FAST_FUNCTION_EVENT,shot);
    if(shot[73]!=2)exit(735);
    kz_throw_visual_matrix(shot,4,actual);
    for(int d=0;d<9;d++)if(fabsf(actual[d]-previous_matrix[d])>0.0001f)exit(735);
    int landed=0;
    for(int frame=0;frame<28;frame++){
        particle_update_all();main_game_frame++;
        if(!main_particle_on[slot])exit(736);
        kz_throw_visual_matrix(shot,4,actual);
        float dot=0;
        for(int d=0;d<3;d++)dot+=actual[6+d]*previous_matrix[6+d];
        if(dot<0.9985f || fabsf(actual[8])>0.47f)exit(736);
        for(int d=3;d<6;d++)if(fabsf(actual[d]-previous_matrix[d])>0.0001f)exit(736);
        memcpy(previous_matrix,actual,sizeof actual);
        if(shot[73]==3){landed=1;break;}
    }
    if(!landed)exit(736);
    for(int frame=0;frame<10;frame++){
        particle_update_all();main_game_frame++;
        if(shot[73]!=3 || !main_particle_on[slot])exit(737);
        kz_throw_visual_matrix(shot,4,actual);
        float dot=0;for(int d=0;d<3;d++)dot+=actual[6+d]*previous_matrix[6+d];
        if(dot<0.9985f)exit(737);
        memcpy(previous_matrix,actual,sizeof actual);
    }
    if(fabsf(actual[8])>0.001f)exit(737);
    if(shot[73]!=3 || shot[79]!=255 || !main_particle_on[slot])exit(727);
    shot[67]=EVENT_TIMER;fast_run_script(script,FAST_FUNCTION_EVENT,shot);
    if(shot[73]!=4 || shot[79]!=0 || !main_particle_on[slot])exit(728);
    kz_throw_sync(0,id);if(!kz_throw_read(id,5))exit(728);
    shot[67]=EVENT_TIMER;fast_run_script(script,FAST_FUNCTION_EVENT,shot);
    if(main_particle_on[slot])exit(729);
    kz_throw_sync(0,id);if(kz_throw_read(id,5))exit(729);
    // Every projectile uses exactly the equipped RDY and material resources,
    // not the old sprite representation. Check orientation has no scaling.
    const int visual_ids[]={30,31,32,4};
    memset(kz_throw_p,0,sizeof kz_throw_p);
    for(int k=0;k<4;k++){
        kz_item_set(a,KZ_RIGHT,visual_ids[k]);kz_throw_sync(0,id);kz_throw_sync(0,id);
        fast_run_script(main_character_script_start[id],FAST_FUNCTION_MODELSETUP,a);
        unsigned char *model=NULL,*tex[5],*hand[5];
        if(!kz_throw_visual_assets(visual_ids[k],&model,tex) || model!=model_slot_get_ptr(a+544))exit(730);
        model_slot_resolve_textures(a+544,hand);
        for(int t=0;t<5;t++)if(tex[t]!=hand[t])exit(730);
        unsigned char pose[PARTICLE_SIZE]={0};float velocity[3]={1.0f,0.4f,-0.2f},matrix[12];
        memcpy(pose+24,velocity,12);kz_throw_visual_matrix(pose,visual_ids[k],matrix);
        for(int j=0;j<3;j++)for(int m=0;m<3;m++){
            float dot=0;for(int d=0;d<3;d++)dot+=matrix[j*3+d]*matrix[m*3+d];
            if(fabsf(dot-(j==m?1.0f:0.0f))>0.0001f)exit(731);
        }
    }
    // Visual axis remains locked across every spin phase and reverse
    // return velocity, and the actual broad X/Z blade plane, not local X,
    // rotates around its thin local Y axis. Spear pitch evolves <=3 deg/tick.
    unsigned char pose[PARTICLE_SIZE]={0};
    float *v=(float*)(pose+24),m[12],axis[3];
    v[0]=1.0f;v[1]=0.5f;v[2]=0.0f;
    kz_throw_pose_tick(pose,30);kz_throw_visual_matrix(pose,30,m);
    memcpy(axis,m+3,12);
    for(unsigned step=1;step<=16;step++){
        unsigned short phase=step*4096;memcpy(pose+56,&phase,2);
        if(step==8){v[0]=-1.0f;v[1]=-0.5f;}
        kz_throw_pose_tick(pose,30);kz_throw_visual_matrix(pose,30,m);
        for(int d=0;d<3;d++)if(fabsf(m[3+d]-axis[d])>0.0001f)exit(732);
    }
    memset(pose,0,sizeof pose);v[0]=1.15f;v[1]=0.4f;
    kz_throw_pose_tick(pose,32);kz_throw_visual_matrix(pose,32,m);memcpy(axis,m+3,12);
    pose[73]=2;
    int previous=pose[70];
    for(int step=0;step<20;step++){
        v[2]-=0.05f;kz_throw_pose_tick(pose,32);kz_throw_visual_matrix(pose,32,m);
        if(abs((int)pose[70]-previous)>3)exit(733);
        for(int d=0;d<3;d++)if(fabsf(m[3+d]-axis[d])>0.0001f)exit(733);
        previous=pose[70];
    }
    if(pose[70]>=120 || pose[70]<100 || fabsf(v[0])>=0.1f)exit(734);
    pose[73]=3;
    for(int step=0;step<12;step++){
        kz_throw_pose_tick(pose,32);
        if(abs((int)pose[70]-previous)>3)exit(734);
        previous=pose[70];
    }
    if(pose[70]!=128)exit(734);
    fprintf(log,"PASS throw trajectory: native X/Z axe blade plane spins about fixed local Y; actual spear flight-to-floor pose continuous, pitch <=28 deg, 3 deg/tick and settles level\n");fflush(log);
    fprintf(log,"PASS throw feedback: spear fires at 30 held ticks, release does not repeat, lands, vanishes and recovers; four native RDY and material slots equal equipped models\n");fflush(log);
    // Exercise actual script collision callbacks for every weapon and faction, not just the engine's collision filtering.
    for(int k=0;k<4;k++)for(int faction=0;faction<4;faction++){
        const unsigned teams[]={TEAM_MONSTER,TEAM_EVIL,TEAM_GOOD,TEAM_NEUTRAL};
        unsigned target=qa_tame_actor("CRAT",xyz[0]+1.5f,xyz[1],xyz[2],teams[faction]);
        unsigned char *b=main_character_data[target];memset(b+97,0,7);b[80]=99;b[82]=99;
        global_spawn_owner=id;global_spawn_team=TEAM_GOOD;
        unsigned char *p=obj_spawn(PARTICLE,xyz[0],xyz[1],xyz[2]+1,script,MAX_PARTICLE);
        if(!p)exit(740);
        unsigned short owner_id=id, target_id=target;
        memcpy(p+76,&owner_id,2);memcpy(p+62,&target_id,2);
        p[78]=TEAM_GOOD;p[73]=0;p[74]=8;p[75]=0;p[67]=EVENT_HIT_CHARACTER;
        kz_item_set(p,KZ_SHOT_THROWN,visual_ids[k]);
        fast_run_script(script,FAST_FUNCTION_EVENT,p);
        if((faction<2 && b[82]>=99) || (faction>=2 && b[82]!=99))exit(740);
        obj_destroy(b);
        unsigned ps=(unsigned)((p-main_particle_data[0])/PARTICLE_SIZE);
        if(ps<MAX_PARTICLE && main_particle_on[ps])obj_destroy(p);
    }
    fprintf(log,"PASS thrown weapons: all four damage both enemy factions, never allied or neutral targets\n");fflush(log);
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
        unsigned char *b=qa_field_spawn(layout?"CDRAGON":"CSKULTON",255,layout?TEAM_MONSTER:TEAM_EVIL,foe,pos);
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
                if(tick%42==1 && distance<225.f){character_button_function(id,BUTTON_PRESS,1,0);held=1;}
                if(held&&tick%42==36){character_button_function(id,BUTTON_UNPRESS,1,0);held=0;}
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
