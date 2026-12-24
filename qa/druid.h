// Select native radial direction through the real Special II input adapter.
static void qa_druid_finish_shift(unsigned id){
    if(kz_druid_p[0].pending){
        const unsigned before=main_character_data[id][218];
        if(before==kz_druid_p[0].next_form)exit(756);
        main_game_frame+=KZ_SHIFT_FRAMES-1;
        kz_druid_input(0,id);
        if(main_character_data[id][218]!=before)exit(757);
        main_game_frame++;
        kz_druid_input(0,id);
        if(kz_druid_p[0].pending || main_character_data[id][218]==before)exit(758);
    }
}
static void qa_druid_select_xy(unsigned id,float dx,float dy,unsigned expected){
    unsigned char *a=main_character_data[id];
    a[65]=a[66]=ACTION_STAND;
    kz_druid_u16put(a+60,(kz_tame_u16(a+60)|CHAR_ON_GROUND)&~CHAR_FALL_ON);
    player_device_xy[0][0]=player_device_xy[0][1]=0.f;
    player_device_button_pressed[0][KZ_SHAPE_BUTTON]=1;
    kz_druid_input(0,id);
    if(!a[218] || dx!=0.f || dy!=0.f)main_game_frame+=KZ_SHAPE_HOLD;
    player_device_xy[0][0]=dx; player_device_xy[0][1]=dy;
    kz_druid_input(0,id);
    if((!a[218] || dx!=0.f || dy!=0.f) && kz_druid_read(id,0)!=(int)expected)exit(668);
    player_device_button_unpressed[0][KZ_SHAPE_BUTTON]=1;
    kz_druid_input(0,id);
    qa_druid_finish_shift(id);
    player_device_xy[0][0]=player_device_xy[0][1]=0.f;
}
static void qa_druid_select(unsigned id,float direction) {
    unsigned char *a=main_character_data[id];
    a[65]=a[66]=ACTION_STAND;
    kz_druid_u16put(a+60,(kz_tame_u16(a+60)|CHAR_ON_GROUND)&~CHAR_FALL_ON);
    player_device_xy[0][0]=0.f;
    player_device_button_pressed[0][3]=1;
    kz_druid_input(0,id);
    if(!a[218] || direction!=0.f)main_game_frame+=KZ_SHAPE_HOLD;
    player_device_xy[0][0]=direction;
    kz_druid_input(0,id);
    if((!a[218] || direction!=0.f) && kz_druid_read(id,0)!=(direction<0?KZ_WOLF:direction>0?KZ_SPIDER:0))exit(625);
    player_device_button_unpressed[0][3]=1;
    kz_druid_input(0,id);
    qa_druid_finish_shift(id);
    player_device_xy[0][0]=0.f;
}
// These deterministic contact fixtures advance the attack clock without
// running intermediate movement ticks; expire the real collision protection
// explicitly when a later, distinct attack is being tested.
static void qa_druid_expire_protection(unsigned char *c){
    kz_druid_u16put(c+166,0);kz_druid_u16put(c+170,0);
}
static void qa_druid_forms(FILE *trace,unsigned id){
    unsigned char *a=main_character_data[id];
    const unsigned hp=a[82],armor=a[247],weapon=a[243],dex=a[87],mana=a[85];
    const int saved_def=(signed char)a[97];
    unsigned char original_bag[16];
    memcpy(original_bag,a+224,sizeof original_bag);
    if(a[224]!=2 || a[244]!=KZ_JUMP || a[KZ_SHAPE_SLOT]!=0 ||
       kz_druid_read(id,4)!=1 ||
       !kz_lookup((const KzByte*)"=IDRUID",SDF_FILE_IS_RGB))exit(647);
    // A full legacy bag must not lose the original action or any item.
    memset(a+224,129,sizeof original_bag);a[KZ_SHAPE_SLOT]=2;
    if(kz_druid_wheel_slot(a) || a[KZ_SHAPE_SLOT]!=2 || kz_druid_read(id,4)!=0)exit(648);
    a[239]=0;
    if(!kz_druid_wheel_slot(a) || a[KZ_SHAPE_SLOT] || a[239]!=2 || a[238]!=129)exit(649);
    memcpy(a+224,original_bag,sizeof original_bag);
    // Brief press and neutral release are safe; the class action is not Talk.
    kz_druid_u16put(a+60,kz_tame_u16(a+60)|CHAR_ON_GROUND);
    a[65]=a[66]=ACTION_STAND;
    player_device_xy[0][0]=-1.f;
    player_device_button_pressed[0][KZ_SHAPE_BUTTON]=1;
    kz_druid_input(0,id);
    player_device_button_unpressed[0][KZ_SHAPE_BUTTON]=1;
    kz_druid_input(0,id);
    if(a[218] || player_device_button_pressed[0][KZ_SHAPE_BUTTON] ||
       player_device_button_unpressed[0][KZ_SHAPE_BUTTON])exit(650);
    player_device_xy[0][0]=0.f;
    qa_druid_select(id,0.f);
    if(a[218])exit(651);
    fprintf(trace,"PASS Wildshape Special II: separate from Talk and Jump, no tap cast, safe legacy bag migration\n");
    fflush(trace);
    a[86]=13;
    qa_druid_select(id,1.f);
    if(a[218]!=KZ_HUMAN)exit(626);
    qa_druid_select(id,-1.f);
    if(a[218]!=KZ_WOLF || model_slot_get_ptr(a+256)!=kz_lookup((const KzByte*)"KZDWOLF\0",SDF_FILE_IS_RDY))exit(627);
    {
        const unsigned char *anim=model_slot_get_ptr(a+256);
        if(kz_tame_u16(anim+6+2*ACTION_JUMP_BEGIN)==65535 ||
           kz_tame_u16(anim+6+2*ACTION_JUMP)==65535 ||
           kz_tame_u16(anim+6+2*ACTION_JUMP_END)==65535 ||
           kz_tame_u16(anim+6+2*ACTION_BASH_RIGHT)==65535)exit(637);
    }
    if(a[82]!=hp || a[247]!=armor || a[243]!=weapon || a[87]!=dex || a[85]!=mana || (signed char)a[97]!=saved_def+1)exit(628);
    // A neutral fixture with no defenses reveals the final damage passed to
    // the engine, including any accidental use of the enchanted human weapon.
    const float x=kz_tame_float(a),y=kz_tame_float(a+4),z=kz_tame_float(a+8);
    const float fwd=1.f,zero_f=0.f;
    memcpy(a+120,&fwd,4);memcpy(a+124,&zero_f,4);
    const unsigned foe=qa_tame_actor("CRAT",x+4.10f,y+1.0f,z,TEAM_EVIL);
    unsigned char *enemy=main_character_data[foe];
    memset(enemy+97,0,7);enemy[80]=99;enemy[82]=99;
    a[243]=136|2;
    if(!kz_druid_button(id,BUTTON_PRESS,1) || a[65]!=ACTION_BASH_RIGHT || enemy[82]!=99)exit(633);
    main_game_frame+=3;
    kz_druid_strike(kz_druid_p,id);
    if(enemy[82]!=99)exit(634);
    main_game_frame+=3;
    kz_druid_strike(kz_druid_p,id);
    if(enemy[82]!=96 || a[243]!=(136|2))exit(634);
    kz_druid_strike(kz_druid_p,id);
    if(enemy[82]!=96)exit(635);
    a[65]=a[66]=ACTION_STAND;
    player_device_xy[0][0]=1.f;
    if(!kz_druid_button(id,BUTTON_PRESS,2) || a[65]!=ACTION_JUMP_BEGIN ||
       kz_tame_float(a+32)<.65f || kz_tame_float(a+24)<.40f ||
       !(kz_tame_u16(a+60)&CHAR_FALL_ON))exit(636);
    player_device_xy[0][0]=0.f;
    const float none=0.f;
    memcpy(a+24,&none,4);memcpy(a+32,&none,4);
    main_game_frame+=25;a[65]=a[66]=ACTION_STAND;
    qa_druid_expire_protection(enemy);
    if(!kz_druid_button(id,BUTTON_PRESS,0) || a[65]!=ACTION_BASH_LEFT ||
       !a[219] || kz_tame_float(a+24)<.7f)exit(644);
    main_game_frame+=5;
    kz_druid_strike(kz_druid_p,id);
    if(enemy[82]!=91)exit(645);
    const unsigned char before=a[82];
    damage_character(id,DAMAGE_EDGE,4,0,TEAM_MONSTER);
    if(a[82]>=before)exit(646);
    a[82]=(unsigned char)hp;
    a[219]=0;
    main_game_frame+=30;
    a[243]=(unsigned char)weapon;
    obj_destroy(enemy);
    qa_image("druid-wolf.bmp");
    fprintf(trace,"TRACE Wolf attacks and jump completed\n");fflush(trace);
    qa_druid_select(id,0.f);
    if(a[218]!=KZ_HUMAN)exit(629);
    a[86]=20;
    qa_druid_select(id,1.f);
    if(a[218]!=KZ_HUMAN)exit(630);
    main_game_frame+=KZ_SHAPE_RECOVER;
    qa_druid_select(id,1.f);
    if(a[218]!=KZ_SPIDER || model_slot_get_ptr(a+256)!=kz_lookup((const KzByte*)"KZDSPID\0",SDF_FILE_IS_RDY))exit(631);
    {
        const unsigned char *anim=model_slot_get_ptr(a+256);
        if(kz_tame_u16(anim+6+2*ACTION_JUMP_BEGIN)==65535 ||
           kz_tame_u16(anim+6+2*ACTION_JUMP)==65535 ||
           kz_tame_u16(anim+6+2*ACTION_JUMP_END)==65535 ||
           kz_tame_u16(anim+6+2*ACTION_BASH_RIGHT)==65535)exit(638);
    }
    a[65]=a[66]=ACTION_STAND;
    kz_druid_u16put(a+60,kz_tame_u16(a+60)|CHAR_ON_GROUND);
    fprintf(trace,"TRACE Spider rig and actions loaded\n");fflush(trace);
    const unsigned spider_foe=qa_tame_actor("CRAT",x+3.80f,y+1.20f,z,TEAM_MONSTER);
    const unsigned extra_foe=qa_tame_actor("CRAT",x+3.80f,y+1.9f,z,TEAM_EVIL);
    const unsigned outside=qa_tame_actor("CRAT",x+3.80f,y+3.0f,z,TEAM_MONSTER);
    const unsigned ally_web=qa_tame_actor("CRAT",x+3.80f,y+1.4f,z,TEAM_GOOD);
    const unsigned neutral_web=qa_tame_actor("CRAT",x+3.80f,y+1.7f,z,TEAM_NEUTRAL);
    const unsigned targets[]={spider_foe,extra_foe,outside,ally_web,neutral_web};
    for(unsigned j=0;j<5;j++){
        unsigned char *c=main_character_data[targets[j]];
        memset(c+97,0,7);c[80]=99;c[82]=99;
    }
    if(!kz_druid_button(id,BUTTON_PRESS,1) || a[65]!=ACTION_BASH_RIGHT)exit(639);
    main_game_frame+=3;kz_druid_strike(kz_druid_p,id);
    if(main_character_data[spider_foe][82]!=99)exit(640);
    main_game_frame+=5;kz_druid_strike(kz_druid_p,id);
    unsigned char *web=NULL,*web_script=kz_lookup((const KzByte*)"KZDWEB\0",SDF_FILE_IS_RUN);
    if(!web_script)exit(641);
    for(unsigned j=0;j<MAX_PARTICLE;j++)
        if(main_particle_on[j] && main_particle_script_start[j]==web_script){web=main_particle_data[j];break;}
    if(!web || kz_tame_float(web+24)<.5f || kz_tame_u16(web+76)!=id)exit(642);
    fprintf(trace,"TRACE Spider launched projectile before collision\n");fflush(trace);
    memcpy(web,main_character_data[spider_foe],12);
    web[67]=EVENT_HIT_CHARACTER;
    {unsigned short target=(unsigned short)extra_foe;memcpy(web+62,&target,2);}
    fast_run_script(web_script,FAST_FUNCTION_EVENT,web);
    fprintf(trace,"TRACE Spider web hostile collision event returned\n");fflush(trace);
    if(main_character_data[spider_foe][82]!=96 || main_character_data[extra_foe][82]!=96 ||
       main_character_data[outside][82]!=99 || main_character_data[ally_web][82]!=99 ||
       main_character_data[neutral_web][82]!=99)exit(643);
    for(unsigned j=0;j<5;j++)obj_destroy(main_character_data[targets[j]]);
    fprintf(trace,"PASS Wildshape web hits both hostile factions; friendly/neutral HP safe, outside targets untouched\n");
    a[65]=a[66]=ACTION_STAND;
    if(!kz_druid_button(id,BUTTON_PRESS,2) || kz_tame_float(a+32)<.86f || a[65]!=ACTION_JUMP_BEGIN)exit(632);
    const float zero=0.f;
    memcpy(a+32,&zero,4);
    a[65]=a[66]=ACTION_STAND;
    qa_image("druid-spider.bmp");
    fprintf(trace,"PASS Wildshape motion: extended bite, one impact, and distinct forward and high jumps\n");
    fprintf(trace,"PASS Wildshape Wuff and Tranch rigs, force gates, higher jump, defense, reversion and no heal\n");
    fflush(trace);
}

static void qa_druid_bear(FILE *trace,unsigned id){
    unsigned char *a=main_character_data[id];
    qa_druid_select(id,0.f);
    if(a[218])exit(652);
    main_game_frame+=KZ_SHAPE_RECOVER+1;
    const int human_edge=(signed char)a[97],human_bash=(signed char)a[98];
    const unsigned hp=a[82];
    for(unsigned str=24;str<=25;str++){
        a[86]=(unsigned char)str;
        a[65]=a[66]=ACTION_STAND;
        kz_druid_u16put(a+60,kz_tame_u16(a+60)|CHAR_ON_GROUND);
        player_device_button_pressed[0][KZ_SHAPE_BUTTON]=1;
        kz_druid_input(0,id);
        main_game_frame+=KZ_SHAPE_HOLD;
        player_device_xy[0][1]=-1.f;
        kz_druid_input(0,id);
        if(kz_druid_read(id,0)!=KZ_BEAR)exit(653);
        player_device_button_unpressed[0][KZ_SHAPE_BUTTON]=1;
        kz_druid_input(0,id);
        qa_druid_finish_shift(id);
        player_device_xy[0][1]=0.f;
        if(a[218]!=(str==25?KZ_BEAR:KZ_HUMAN))exit(654);
    }
    if(a[82]!=hp || (signed char)a[97]!=human_edge+2 || (signed char)a[98]!=human_bash+2 ||
       model_slot_get_ptr(a+256)!=kz_lookup((const KzByte*)"KZDBEAR",SDF_FILE_IS_RDY))exit(655);
    const float x=kz_tame_float(a),y=kz_tame_float(a+4),z=kz_tame_float(a+8);
    const unsigned targets[]={qa_tame_actor("CRAT",x+1.55f,y+.70f,z,TEAM_MONSTER),
        qa_tame_actor("CRAT",x+1.52f,y-1.70f,z,TEAM_EVIL),
        qa_tame_actor("CRAT",x+5.45f,y+0.f,z,TEAM_MONSTER),
        qa_tame_actor("CRAT",x+.60f,y+5.05f,z,TEAM_EVIL),
        qa_tame_actor("CRAT",x-2.0f,y+0.f,z,TEAM_MONSTER),
        qa_tame_actor("CRAT",x+2.0f,y-.2f,z,TEAM_NEUTRAL)};
    for(unsigned j=0;j<6;j++){
        unsigned char *enemy=main_character_data[targets[j]];
        memset(enemy+97,0,7);enemy[80]=99;enemy[82]=99;
    }
    main_game_frame+=100;
    a[65]=a[66]=ACTION_STAND;
    kz_druid_u16put(a+60,kz_tame_u16(a+60)|CHAR_ON_GROUND);
    if(!kz_druid_button(id,BUTTON_PRESS,1) || a[65]!=ACTION_BASH_RIGHT)exit(656);
    // The slow wind-up cannot deal damage before the actual landing.
    main_game_frame+=KZ_BEAR_SLAM_CONTACT-1;
    kz_druid_strike(kz_druid_p,id);
    if(main_character_data[targets[0]][82]!=99 || main_character_data[targets[1]][82]!=99)exit(657);
    main_game_frame++;
    kz_druid_strike(kz_druid_p,id);
    kz_druid_strike(kz_druid_p,id);
    if(main_character_data[targets[0]][82]!=94 || main_character_data[targets[1]][82]!=94 ||
       main_character_data[targets[2]][82]!=99 || main_character_data[targets[3]][82]!=99 ||
       main_character_data[targets[4]][82]!=94 || main_character_data[targets[5]][82]!=99)exit(657);
    // Switching hands cannot skip the heavy recovery after a slam.
    main_game_frame+=KZ_BEAR_SLAM_COOLDOWN-KZ_BEAR_SLAM_CONTACT-1;
    a[65]=a[66]=ACTION_STAND;
    if(!kz_druid_button(id,BUTTON_PRESS,0) || a[65]!=ACTION_STAND)exit(657);
    main_game_frame++;
    const float fwd=1.f,zero=0.f;
    memcpy(a+120,&fwd,4);memcpy(a+124,&zero,4);
    for(unsigned j=0;j<6;j++){
        unsigned char *c=main_character_data[targets[j]];
        c[82]=99;qa_druid_expire_protection(c);
    }
    if(!kz_druid_button(id,BUTTON_PRESS,0) || a[65]!=ACTION_BASH_LEFT)exit(656);
    main_game_frame+=KZ_BEAR_SWIPE_CONTACT-1;kz_druid_strike(kz_druid_p,id);
    if(main_character_data[targets[0]][82]!=99)exit(657);
    main_game_frame++;kz_druid_strike(kz_druid_p,id);
    // Left attack covers two sides and farther forward, but cannot strike
    // behind the hero or damage a neutral actor.
    for(unsigned j=0;j<4;j++)if(main_character_data[targets[j]][82]!=92)exit(657);
    if(main_character_data[targets[4]][82]!=99 || main_character_data[targets[5]][82]!=99)exit(657);
    kz_druid_strike(kz_druid_p,id);
    for(unsigned j=0;j<4;j++)if(main_character_data[targets[j]][82]!=92)exit(657);
    for(unsigned j=0;j<6;j++)obj_destroy(main_character_data[targets[j]]);
    fprintf(trace,"PASS Wildshape Bear: 25 STR, no heal, tougher hide, timed ground slam and wider forward swipe once per target\n");
    fflush(trace);
}

// Resolve the actual projectile resource, exercise its native SRC event.
static unsigned char *qa_druid_airshot(void){
    unsigned char *run=kz_lookup((const KzByte*)"KZDAIR\0",SDF_FILE_IS_RUN);
    if(!run)exit(741);
    for(unsigned k=0;k<MAX_PARTICLE;k++)if(main_particle_on[k] && main_particle_script_start[k]==run)return main_particle_data[k];
    exit(742);
}
static void qa_druid_airhit(unsigned char *shot,unsigned target){
    unsigned char *run=kz_lookup((const KzByte*)"KZDAIR\0",SDF_FILE_IS_RUN);
    unsigned short target_id=(unsigned short)target;
    memcpy(shot+62,&target_id,2);
    memcpy(shot,main_character_data[target],12);
    shot[67]=EVENT_HIT_CHARACTER;
    fast_run_script(run,FAST_FUNCTION_EVENT,shot);
}
static void qa_druid_late_gates(FILE *trace,unsigned id){
    unsigned char *a=main_character_data[id];
    const unsigned hp=a[82], armor=a[247], weapon=a[243];
    qa_druid_select_xy(id,0.f,0.f,0);
    if(a[218])exit(669);
    for(unsigned form=4;form<=5;form++){
        const unsigned threshold=form==4?35:45;
        const float dx=form==4?-.8f:.8f;
        main_game_frame+=KZ_SHAPE_RECOVER+1;
        a[86]=(unsigned char)(threshold-1);
        qa_druid_select_xy(id,dx,.8f,form);
        if(a[218])exit(670);
        a[86]=(unsigned char)threshold;
        qa_druid_select_xy(id,dx,.8f,form);
        if(a[218]!=form || a[82]!=hp || a[83] || a[84] || a[85] || a[247]!=armor || a[243]!=weapon)exit(671);
        const unsigned char *anim=model_slot_get_ptr(a+256);
        if(anim!=kz_lookup((const KzByte*)(form==4?"KZDBAT\0":"KZDDRACO"),SDF_FILE_IS_RDY))exit(679);
        if(!anim || kz_tame_u16(anim+6+2*ACTION_STAND)==65535 ||
           kz_tame_u16(anim+6+2*ACTION_BASH_RIGHT)==65535)exit(672);
        const float x=kz_tame_float(a),y=kz_tame_float(a+4),z=kz_tame_float(a+8);
        const float fwd=1.f,zero=0.f;
        memcpy(a+120,&fwd,4);memcpy(a+124,&zero,4);
        // Native flight toggle sets real hover flags, keeps limits and controls,
        // and releases gravity correctly after a second Jump or a revert.
        if(!kz_druid_button(id,BUTTON_PRESS,2) || !kz_druid_in_flight(a) ||
           (kz_tame_u16(a+60)&CHAR_GRAVITY_ON))exit(743);
        kz_druid_flight_tick(id);
        const float floor=room_heightmap_height_slow(roombuffer,x,y);
        if(!kz_druid_in_flight(a) || kz_tame_float(a+20)<=floor || kz_tame_float(a+20)>floor+7.01f)exit(744);
        float gotox=x+6.f;
        memcpy(a+12,&gotox,4);memcpy(a+16,&y,4);
        kz_druid_flight_steer(id);
        if(kz_tame_float(a+24)<=0.f)exit(745);
        if(!kz_druid_button(id,BUTTON_PRESS,2) || kz_druid_in_flight(a) ||
           !(kz_tame_u16(a+60)&CHAR_GRAVITY_ON))exit(746);
        kz_druid_u16put(a+60,(kz_tame_u16(a+60)|CHAR_ON_GROUND)&~CHAR_FALL_ON);
        memcpy(a+12,&x,4);memcpy(a+24,&zero,4);memcpy(a+28,&zero,4);memcpy(a+32,&zero,4);
        fprintf(trace,"PASS Wildshape flight form=%u hover, bounded altitude, native steering and controlled landing\n",form);
        const unsigned near_id=qa_tame_actor("CRAT",x+2.4f,y+.45f,z,TEAM_EVIL);
        const unsigned side=qa_tame_actor("CRAT",x+2.4f,y-1.25f,z,TEAM_MONSTER);
        const unsigned rear=qa_tame_actor("CRAT",x-2.2f,y,z,TEAM_MONSTER);
        const unsigned ally=qa_tame_actor("CRAT",x+2.0f,y+.90f,z,TEAM_GOOD);
        const unsigned far_id=qa_tame_actor("CRAT",x+8.0f,y,z,TEAM_MONSTER);
        const unsigned foes[]={near_id,side,rear,ally,far_id};
        for(unsigned k=0;k<5;k++){
            unsigned char *c=main_character_data[foes[k]];
            memset(c+97,0,7);c[80]=99;c[82]=99;
        }
        main_game_frame+=60;
        a[65]=a[66]=ACTION_STAND;
        kz_druid_u16put(a+60,kz_tame_u16(a+60)|CHAR_ON_GROUND);
        if(!kz_druid_button(id,BUTTON_PRESS,1) || a[65]!=ACTION_BASH_RIGHT)exit(675);
        main_game_frame+=form==4?5:6;
        kz_druid_strike(kz_druid_p,id);
        if(main_character_data[near_id][82]!=99)exit(747); // no hitscan damage
        unsigned char *shot=qa_druid_airshot();
        if(kz_tame_float(shot+24)<.6f)exit(748);
        if(shot[75]!=(form==5?36:20))exit(748);
        if(form==5){
            // Verify a fireball is still alive after the old maximum life.
            unsigned char *run=kz_lookup((const KzByte*)"KZDAIR\0",SDF_FILE_IS_RUN);
            for(int tick=0;tick<10;tick++){
                shot[67]=EVENT_TIMER;
                fast_run_script(run,FAST_FUNCTION_EVENT,shot);
                if(shot[75]!=36-2*(tick+1))exit(748);
            }
            if(qa_druid_airshot()!=shot)exit(748);
            fprintf(trace,"PASS Draco fireball lifetime extends beyond original range\n");
        }
        // Ordinary projectile collision must give allies a zero-damage
        // hit and end this shot. Isolate the ally so Draco splash cannot
        // reach the hostile damage fixture during this contact.
        const float ally_x=x+8.5f,ally_y=y+5.f;
        unsigned char *friend_data=main_character_data[ally];
        memcpy(friend_data,&ally_x,4);memcpy(friend_data+4,&ally_y,4);
        qa_druid_airhit(shot,ally);
        if(friend_data[82]!=99 || !kz_tame_u16(friend_data+170))exit(749);
        main_game_frame+=60;a[65]=a[66]=ACTION_STAND;
        if(!kz_druid_button(id,BUTTON_PRESS,1))exit(750);
        main_game_frame+=form==4?5:6;kz_druid_strike(kz_druid_p,id);
        shot=qa_druid_airshot();
        qa_druid_airhit(shot,near_id);
        const unsigned hit=main_character_data[near_id][82];
        if(hit>=99 || main_character_data[rear][82]!=99 || main_character_data[ally][82]!=99 || main_character_data[far_id][82]!=99)exit(676);
        if((form==5 && main_character_data[side][82]>=99) || (form==4 && main_character_data[side][82]!=99))exit(677);
        kz_druid_strike(kz_druid_p,id);
        if(main_character_data[near_id][82]!=hit)exit(678);
        main_game_frame+=60;
        a[65]=a[66]=ACTION_STAND;
        for(unsigned k=0;k<5;k++)qa_druid_expire_protection(main_character_data[foes[k]]);
        kz_druid_u16put(a+60,kz_tame_u16(a+60)|CHAR_ON_GROUND);
        if(!kz_druid_button(id,BUTTON_PRESS,0) || a[65]!=ACTION_BASH_LEFT)exit(680);
        if(form==4 && kz_tame_float(a+24)<.45f)exit(680); // distinct bite swoop
        main_game_frame+=form==4?4:13;
        kz_druid_strike(kz_druid_p,id);
        if(main_character_data[near_id][82]>=hit)exit(681);
        if(main_character_data[ally][82]!=99 || main_character_data[rear][82]!=99)exit(682);
        if(form==5){
            // The original fireball explodes on terrain as well as on contact.
            for(unsigned k=0;k<5;k++){
                main_character_data[foes[k]][82]=99;
                qa_druid_expire_protection(main_character_data[foes[k]]);
            }
            main_game_frame+=60;a[65]=a[66]=ACTION_STAND;
            if(!kz_druid_button(id,BUTTON_PRESS,1))exit(750);
            main_game_frame+=6;kz_druid_strike(kz_druid_p,id);
            shot=qa_druid_airshot();
            memcpy(shot,main_character_data[near_id],12);
            shot[67]=EVENT_HIT_WALL;
            fast_run_script(kz_lookup((const KzByte*)"KZDAIR\0",SDF_FILE_IS_RUN),FAST_FUNCTION_EVENT,shot);
            if(main_character_data[near_id][82]>=99 || main_character_data[side][82]>=99 ||
               main_character_data[ally][82]!=99 || main_character_data[rear][82]!=99 || main_character_data[far_id][82]!=99)exit(751);
            fprintf(trace,"PASS Draco fireball terrain explosion hits clustered hostiles, not allies or distant actors\n");
            // Neutral scenery also detonates the shot, without neutral actor HP damage.
            for(unsigned k=0;k<5;k++){
                main_character_data[foes[k]][82]=99;
                qa_druid_expire_protection(main_character_data[foes[k]]);
            }
            const unsigned obstacle=qa_tame_actor("CRAT",x+2.4f,y+.6f,z,TEAM_NEUTRAL);
            unsigned char *ob=main_character_data[obstacle];ob[80]=ob[82]=99;
            main_game_frame+=60;a[65]=a[66]=ACTION_STAND;
            if(!kz_druid_button(id,BUTTON_PRESS,1))exit(750);
            main_game_frame+=6;kz_druid_strike(kz_druid_p,id);
            qa_druid_airhit(qa_druid_airshot(),obstacle);
            if(ob[82]!=99 || main_character_data[near_id][82]>=99 ||
               main_character_data[ally][82]!=99 || main_character_data[rear][82]!=99)exit(751);
            obj_destroy(ob);
            fprintf(trace,"PASS Draco fireball detonates on neutral scenery without hurting neutral or friendly actors\n");
        }
        for(unsigned k=0;k<5;k++)obj_destroy(main_character_data[foes[k]]);
        memcpy(a+24,&zero,4);memcpy(a+28,&zero,4);memcpy(a+32,&zero,4);
        fprintf(trace,"PASS Wildshape late form=%u attack respects hostile target and single hit\n",form);
        fprintf(trace,"PASS Wildshape late form=%u requires %u STR and preserves HP, gear and zero mana\n",form,threshold);
        a[65]=a[66]=ACTION_STAND;
        kz_druid_u16put(a+60,kz_tame_u16(a+60)|CHAR_ON_GROUND);
        if(!kz_druid_button(id,BUTTON_PRESS,2) || !kz_druid_in_flight(a))exit(750);
        qa_druid_select_xy(id,0.f,0.f,0);
        if(a[218] || (kz_tame_u16(a+60)&CHAR_HOVER_ON) || !(kz_tame_u16(a+60)&CHAR_GRAVITY_ON))exit(673);
        fprintf(trace,"PASS Wildshape revert clears hovering and restores human gravity\n");
    }
    main_game_frame+=KZ_SHAPE_RECOVER+1;
    a[86]=50;
    qa_druid_select_xy(id,0.f,-1.f,3);
    if(a[218]!=3)exit(674);
    fflush(trace);
}

static void qa_druid_armored(FILE *trace,unsigned id){
    unsigned char *a=main_character_data[id];
    const float zero=0.f,fwd=1.f;
    const unsigned char hp=a[82];
    const unsigned expected[5][2]={{4,2},{2,2},{5,4},{3,3},{5,4}};
    const unsigned contact[5][2]={{5,6},{5,8},{KZ_BEAR_SWIPE_CONTACT,KZ_BEAR_SLAM_CONTACT},{4,5},{13,6}};
    unsigned char *web_script=kz_lookup((const KzByte*)"KZDWEB\0",SDF_FILE_IS_RUN);
    if(!web_script)exit(687);
    a[86]=50;
    for(unsigned form=1;form<=5;form++){
        kz_druid_form(id,form);
        for(unsigned side=0;side<2;side++){
            main_game_frame+=100;
            a[65]=a[66]=ACTION_STAND;
            kz_druid_u16put(a+60,(kz_tame_u16(a+60)|CHAR_ON_GROUND)&~CHAR_FALL_ON);
            memcpy(a+120,&fwd,4);memcpy(a+124,&zero,4);
            memcpy(a+24,&zero,4);memcpy(a+28,&zero,4);memcpy(a+32,&zero,4);
            const float x=kz_tame_float(a),y=kz_tame_float(a+4),z=kz_tame_float(a+8);
            const unsigned foe=qa_tame_actor("CRAT",x+2.4f,y+.3f,z,TEAM_MONSTER);
            unsigned char *c=main_character_data[foe];
            memset(c+97,0,7);c[80]=c[82]=99;
            c[97+DAMAGE_EDGE]=10;c[97+DAMAGE_BASH]=6;c[97+DAMAGE_FIRE]=8;
            if(!kz_druid_button(id,BUTTON_PRESS,side))exit(688);
            main_game_frame+=contact[form-1][side];
            kz_druid_strike(kz_druid_p,id);
            if(form==2 && side==1){
                unsigned char *web=NULL;
                for(unsigned k=0;k<MAX_PARTICLE;k++)
                    if(main_particle_on[k] && main_particle_script_start[k]==web_script){web=main_particle_data[k];break;}
                if(!web)exit(689);
                memcpy(web,c,12);
                web[67]=EVENT_TIMER;
                fast_run_script(web_script,FAST_FUNCTION_EVENT,web);
            }
            if(form>=4 && side==1)qa_druid_airhit(qa_druid_airshot(),foe);
            const unsigned damage=99-c[82];
            fprintf(trace,"TRACE armored natural attack form=%u side=%u damage=%u expected=%u\n",form,side,damage,expected[form-1][side]);fflush(trace);
            if(damage!=expected[form-1][side])exit(690);
            kz_druid_strike(kz_druid_p,id);
            if(99-c[82]!=damage || a[82]!=hp)exit(691);
            obj_destroy(c);
        }
    }
    main_game_frame+=100;
    kz_druid_form(id,KZ_BEAR);
    a[65]=a[66]=ACTION_STAND;
    kz_druid_u16put(a+60,(kz_tame_u16(a+60)|CHAR_ON_GROUND)&~CHAR_FALL_ON);
    memcpy(a+24,&zero,4);memcpy(a+28,&zero,4);memcpy(a+32,&zero,4);
    fprintf(trace,"PASS Wildshape high armor: all ten natural attacks damage red dragon resistance, with no repeat or self-hit\n");fflush(trace);
    // Direct selection from existing animal, no transient human form.
    main_game_frame+=KZ_SHAPE_RECOVER+1;
    qa_druid_select_xy(id,-.8f,0.f,KZ_WOLF);
    if(a[218]!=KZ_WOLF)exit(759);
    qa_druid_select_xy(id,.8f,0.f,KZ_SPIDER);
    if(a[218]!=KZ_WOLF)exit(760); // direct change cooldown
    main_game_frame+=KZ_SHIFT_RECOVER;
    qa_druid_select_xy(id,.8f,0.f,KZ_SPIDER);
    if(a[218]!=KZ_SPIDER)exit(761);
    main_game_frame+=KZ_SHIFT_RECOVER;
    a[86]=19;qa_druid_select_xy(id,.8f,.8f,KZ_DRACO);
    if(a[218]!=KZ_SPIDER)exit(762);
    a[86]=50;
    qa_druid_select_xy(id,-.8f,0.f,KZ_WOLF);
    if(a[218]!=KZ_WOLF)exit(763);
    main_game_frame+=KZ_SHIFT_RECOVER;
    // Interrupted anticipation must leave original form unchanged.
    if(!kz_druid_choose(0,id,KZ_SPIDER) || !kz_druid_p[0].pending)exit(764);
    kz_tame_damage_serial[id]++;
    main_game_frame+=KZ_SHIFT_FRAMES;kz_druid_input(0,id);
    if(a[218]!=KZ_WOLF || kz_druid_p[0].pending)exit(765);
    qa_druid_select_xy(id,-.8f,.8f,KZ_BAT);
    if(a[218]!=KZ_BAT)exit(766);
    main_game_frame+=KZ_SHIFT_RECOVER;
    if(!kz_druid_button(id,BUTTON_PRESS,2) || !kz_druid_in_flight(a))exit(767);
    qa_druid_select_xy(id,.8f,.8f,KZ_DRACO);
    if(a[218]!=KZ_DRACO || (kz_tame_u16(a+60)&CHAR_HOVER_ON) ||
       !(kz_tame_u16(a+60)&CHAR_GRAVITY_ON))exit(768);
    qa_druid_select_xy(id,0.f,0.f,0);
    if(a[218] || a[82]!=hp)exit(769);
    main_game_frame+=KZ_SHAPE_RECOVER+1;
    kz_druid_form(id,KZ_BEAR);
    a[65]=a[66]=ACTION_STAND;
    kz_druid_u16put(a+60,(kz_tame_u16(a+60)|CHAR_ON_GROUND)&~CHAR_FALL_ON);
    fprintf(trace,"PASS Wildshape direct transitions Wolf-Spider-Wolf and Bat-Draco; gating, interruption, cooldown and tap revert\n");fflush(trace);
}



// Real native character/particle events for each attack against a native
// crate + barrel and an actual allied Squire. No fake health/death logic.
static void qa_druid_world_interactions(FILE *trace,unsigned id){
    unsigned char *a=main_character_data[id];
    const float zero=0.f,fwd=1.f;
    const unsigned contact[5][2]={{5,6},{5,8},{KZ_BEAR_SWIPE_CONTACT,KZ_BEAR_SLAM_CONTACT},{4,5},{13,6}};
    const char *scripts[]={"CCRATE","CBARREL","CSQUIRE"};
    unsigned char *web_run=kz_lookup((const KzByte*)"KZDWEB\0",SDF_FILE_IS_RUN);
    if(!web_run)exit(906);
    a[86]=50;
    for(unsigned form=1;form<=5;form++){
        kz_druid_form(id,form);
        for(unsigned side=0;side<2;side++){
            for(unsigned kind=0;kind<3;kind++){
                main_game_frame+=100;
                a[65]=a[66]=ACTION_STAND;
                kz_druid_u16put(a+60,(kz_tame_u16(a+60)|CHAR_ON_GROUND)&~CHAR_FALL_ON);
                memcpy(a+120,&fwd,4);memcpy(a+124,&zero,4);
                memcpy(a+24,&zero,4);memcpy(a+28,&zero,4);memcpy(a+32,&zero,4);
                const float x=kz_tame_float(a),y=kz_tame_float(a+4),z=kz_tame_float(a+8);
                const unsigned target=qa_tame_actor(scripts[kind],x+1.8f,y+.12f,z,kind==2?TEAM_GOOD:TEAM_NEUTRAL);
                unsigned char *c=main_character_data[target];
                qa_druid_expire_protection(c);
                const unsigned before=c[82],wounds=c[81],serial=kz_tame_damage_serial[target];
                const unsigned short flags=kz_tame_u16(c+60);
                kz_druid_u16put(c+60,flags|CHAR_ON_GROUND);
                if(kz_druid_target_kind(id,target)!=(kind==2?KZ_DRUID_SAFE_HIT:KZ_DRUID_DAMAGE_HIT))exit(907);
                // Exactly the same native button path as mapped keyboard/controller.
                character_button_function(id,BUTTON_PRESS,side,0);
                if(!kz_druid_p[0].attack)exit(908);
                main_game_frame+=contact[form-1][side];
                kz_druid_strike(kz_druid_p,id);
                if(form==KZ_SPIDER && side==1){
                    unsigned char *web=NULL;
                    for(unsigned k=0;k<MAX_PARTICLE;k++)
                        if(main_particle_on[k] && main_particle_script_start[k]==web_run){web=main_particle_data[k];break;}
                    if(!web)exit(909);
                    memcpy(web,c,12);kz_druid_u16put(web+62,target);web[67]=EVENT_HIT_CHARACTER;
                    fast_run_script(web_run,FAST_FUNCTION_EVENT,web);
                }
                if(form>=KZ_BAT && side==1)qa_druid_airhit(qa_druid_airshot(),target);
                if(kind<2){
                    // Broken subtype and disabled collision prove execution of
                    // the ordinary crate/barrel event, not merely reduced HP.
                    if(c[82] || (c[240]>>6)!=3 || c[249]!=255)exit(910);
                }else{
                    if(c[82]!=before || c[81]!=wounds || kz_tame_damage_serial[target]!=serial ||
                       !kz_tame_u16(c+170))exit(911);
                    int number=0;
                    for(unsigned k=0;k<MAX_PARTICLE;k++)if(main_particle_on[k] &&
                        main_particle_script_start[k]==pnumber_file && main_particle_data[k][51]==0 &&
                        fabsf(kz_tame_float(main_particle_data[k])-kz_tame_float(c))<.01f &&
                        fabsf(kz_tame_float(main_particle_data[k]+4)-kz_tame_float(c+4))<.01f)number++;
                    if(!number)exit(912);
                }
                fprintf(trace,"PASS Druid natural form=%u hand=%u %s HP=%u->%u native event (ally zero damage)\n",
                    form,side,scripts[kind],before,c[82]);fflush(trace);
                obj_destroy(c);
            }
        }
    }
    main_game_frame+=100;
    kz_druid_form(id,KZ_BEAR);
    a[65]=a[66]=ACTION_STAND;
    kz_druid_u16put(a+60,(kz_tame_u16(a+60)|CHAR_ON_GROUND)&~CHAR_FALL_ON);
    memcpy(a+24,&zero,4);memcpy(a+28,&zero,4);memcpy(a+32,&zero,4);
}

// Travel through actual CDOOR event and generated campaign graph, preserving
// the rig, defenses, HP and all inventory ids for every form.
static void qa_druid_room_travel(FILE *trace,unsigned id){
    unsigned char *a=main_character_data[id];
    const int town=map_current_room;
    const char rigs[5][9]={"KZDWOLF","KZDSPID","KZDBEAR","KZDBAT","KZDDRACO"};
    float pos[3],front[2];memcpy(pos,a,sizeof pos);memcpy(front,a+120,sizeof front);
    const unsigned short old_spin=kz_tame_u16(a+56);
    a[86]=50;
    for(unsigned form=1;form<=5;form++){
        main_game_frame+=100;
        kz_druid_form(id,form);
        kz_druid_u16put(a+60,(kz_tame_u16(a+60)|CHAR_ON_GROUND)&~CHAR_FALL_ON);
        a[65]=a[66]=ACTION_STAND;
        const unsigned hp=a[82],wounds=a[81],strength=a[86],dex=a[87],intel=a[88],mana=a[85];
        KzItemId items[KZ_ITEM_SLOTS];
        for(unsigned k=0;k<KZ_ITEM_SLOTS;k++)items[k]=(k==16 || k==17)?0:kz_item_get(a,KZ_ITEM_FIRST+k);
        unsigned char def[7];memcpy(def,a+97,sizeof def);
        if(kz_druid_air_form(form)){
            character_button_function(id,BUTTON_PRESS,2,0);
            if(!kz_druid_in_flight(a))exit(913);
        }
        const int dest=qa_passage(trace,id,-1);
        if(dest==town)exit(914);
        for(unsigned leg=0;leg<2;leg++){
            kz_druid_input(0,id);
            if(a[218]!=form || !main_character_on[id] || a[82]!=hp || a[81]!=wounds ||
               a[86]!=strength || a[87]!=dex || a[88]!=intel || a[85]!=mana ||
               memcmp(def,a+97,sizeof def) || model_slot_get_ptr(a+256)!=kz_lookup((const KzByte*)rigs[form-1],SDF_FILE_IS_RDY) ||
               kz_druid_in_flight(a) || !(kz_tame_u16(a+60)&CHAR_GRAVITY_ON) ||
               kz_druid_p[0].flight || kz_druid_p[0].pending || kz_druid_p[0].attack ||
               kz_druid_p[0].room!=map_current_room)exit(915);
            for(unsigned k=0;k<KZ_ITEM_SLOTS;k++)
                if(k!=16 && k!=17 && items[k]!=kz_item_get(a,KZ_ITEM_FIRST+k))exit(916);
            if(leg==0){
                if(qa_passage(trace,id,town)!=town)exit(917);
            }
        }
        fprintf(trace,"PASS Druid form=%u real CDOOR travel %d -> %d -> %d; rig, HP, defense, inventory preserved; hover landed\n",
              form,town,dest,town);fflush(trace);
    }
    // A dead character still displays the death rig but does not revive
    // transformed. Deliberate manual reversion remains independent of travel.
    const unsigned hp=a[82];a[82]=0;kz_druid_input(0,id);
    if(a[218]!=KZ_DRACO || !kz_druid_p[0].dead)exit(918);
    a[82]=hp;kz_druid_input(0,id);
    if(a[218] || kz_druid_p[0].dead)exit(919);
    main_game_frame+=KZ_SHAPE_RECOVER+1;
    kz_druid_form(id,KZ_BEAR);
    memcpy(a,pos,sizeof pos);memcpy(a+12,pos,8);memcpy(a+120,front,sizeof front);
    kz_druid_u16put(a+56,old_spin);
    a[65]=a[66]=ACTION_STAND;
    kz_druid_u16put(a+60,(kz_tame_u16(a+60)|CHAR_ON_GROUND)&~CHAR_FALL_ON);
    memset(a+24,0,12);
    fprintf(trace,"PASS Druid revival still returns to human; door traversal does not\n");fflush(trace);
}
