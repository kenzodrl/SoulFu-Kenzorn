// Standalone Windows test. The fixture supplies stats and an unobstructed
// target. Crafting, item events, projectiles and damage run their scripts.
static void qa_plan(unsigned char *a,int plan) {
    unsigned short index=global_item_index;
    global_item_index=7;
    a[65]=a[66]=ACTION_SPECIAL_11;
    qa_wheel_target(local_player_character[0],plan);
    fast_run_script(item_type_script[7],FAST_FUNCTION_UNPRESSED,a);
    a[65]=a[66]=ACTION_STAND; a[199]=0;
    global_item_index=index;
}
static void qa_craft(FILE *log,unsigned char *a,int n) {
    qa_plan(a,n+8);
    fprintf(log,"PLAN %d level=%u int=%u known=%u state=%u ammo=%u\n",n,a[73],a[88],a[94],a[95],a[226]);fflush(log);
    if((a[95]&32) || kz_wheels[0].open) exit(302);
}
static int qa_pings(void) {
    unsigned char *marker=kz_lookup((const KzByte*)"PEXCLAIM",SDF_FILE_IS_RUN);
    if(!marker) exit(330);
    int total=0;
    for(int i=0;i<MAX_PARTICLE;i++)
        if(main_particle_on[i] && main_particle_script_start[i]==marker && kz_word(main_particle_data[i]+54)==24) total++;
    return total;
}
// Set the die immediately before the release, after the menu sound.
static void qa_hat_roll(FILE *log,unsigned char *a,int plan,int roll) {
    unsigned int seed=0;
    while(seed<max_random && random_table[seed]%20!=roll-1) seed++;
    if(seed>=max_random) exit(351);
    next_random=seed;
    qa_craft(log,a,plan);
}
static void qa_rigs(FILE *log,int id) {
    unsigned char *a=main_character_data[id];
    if(a[204]!=3 || a[225]!=7 || a[218] || a[219]) exit(303);
    a[73]=1;a[94]=1;a[95]=2;
    const int need[]={0,20,25,30,35,40,50};
    memset(a+226,0,14);
    unsigned char bag[16];memcpy(bag,a+224,16);
    for(int i=1;i<=6;i++){
        unsigned char before=a[94],state=a[95];
        a[88]=need[i]-1;
        qa_hat_roll(log,a,i,1);
        if(a[94]!=before || a[95]!=state) exit(304);
        a[88]=need[i];
        qa_hat_roll(log,a,i,15);
        if(a[94]!=before || a[95]!=state) exit(305);
        if(i==1){
            a[88]=25;
            qa_hat_roll(log,a,i,20);
            if(a[94]!=before || a[95]!=state) exit(306);
        }
        qa_hat_roll(log,a,i,i==1?19:14);
        if((a[95]&31)!=(2|(i<<2)) || !(a[94]&(2<<i)) || (a[94]&3)!=1) exit(307);
        if(memcmp(a+224,bag,16) || a[218] || a[219]) exit(308);
    }
    qa_hat_roll(log,a,6,20);
    if(a[95]!=2 || a[94]!=253) exit(309);
    qa_hat_roll(log,a,1,20);
    if(a[95]!=6 || memcmp(a+224,bag,16)) exit(310);
    if(!kz_save_game(4) || !kz_prepare(4,0) || kz_staged.actor[id].data[94]!=253 || kz_staged.actor[id].data[95]!=6) exit(311);
    a[94]=a[95]=0;
    if(!kz_load_game(4) || a[94]!=253 || a[95]!=6) exit(312);
    fprintf(log,"PASS workshop gates at level 1, six free hats, INT, failed rolls preserve gear, quest bits, slot 4 reload\n");fflush(log);
}
static void qa_scan(FILE *log,int id) {
    unsigned char *a=main_character_data[id];
    qa_craft(log,a,2);
    unsigned char *chest=qa_creature("CCHEST",id), *foe=qa_creature("CWUFF",id);
    float xyz[3];memcpy(xyz,a,12);
    xyz[0]+=7;memcpy(chest,xyz,12);chest[240]=0;chest[65]=chest[66]=ACTION_STAND;
    xyz[0]-=14;memcpy(foe,xyz,12);foe[78]=TEAM_MONSTER;foe[79]=32;foe[216]|=8;
    unsigned char *player=main_character_script_start[id];
    int old=qa_pings();
    fast_run_script(player,FAST_FUNCTION_REFRESH,a);
    int close=qa_pings()-old;
    fprintf(log,"SCAN nearby=%d chest hp=%d hidden hp=%d\n",close,chest[82],foe[82]);fflush(log);
    if(close<2 || foe[79]!=32 || !(foe[216]&8)) exit(313);
    chest[240]=32;foe[78]=TEAM_GOOD;
    old=qa_pings();
    fast_run_script(player,FAST_FUNCTION_REFRESH,a);
    if(qa_pings()-old!=close-2) exit(314);
    float distant_x=xyz[0]-40;memcpy(foe,&distant_x,4);foe[78]=TEAM_MONSTER;
    old=qa_pings();fast_run_script(player,FAST_FUNCTION_REFRESH,a);
    if(qa_pings()-old!=close-2) exit(315);
    unsigned char *s=kz_lookup((const KzByte*)"PTRAP\0\0\0",SDF_FILE_IS_RUN);
    unsigned char *trap=obj_spawn(PARTICLE,xyz[0],xyz[1],xyz[2],s,MAX_PARTICLE);
    if(!trap) exit(316);
    unsigned int saved=main_game_frame;main_game_frame=240;
    memcpy(trap,xyz,12);trap[67]=EVENT_TIMER;trap[73]=0;
    old=qa_pings();fast_run_script(s,FAST_FUNCTION_EVENT,trap);
    if(qa_pings()!=old+1 || trap[73]) exit(317);
    trap[73]=1;fast_run_script(s,FAST_FUNCTION_EVENT,trap);
    if(qa_pings()!=old+1) exit(318);
    main_game_frame=saved;
    obj_destroy(trap);obj_destroy(foe);obj_destroy(chest);
    fprintf(log,"PASS scanner chest, trap, hidden hostile, ally, spent and distant exclusions\n");fflush(log);
}
static unsigned char *qa_round(FILE *log,int id,int gun,int ammo) {
    unsigned char *a=main_character_data[id];
    unsigned char *script=item_type_script[gun];
    if(!script) exit(319);
    a[243]=gun;weapon_setup_grip=MODEL_RIGHT_FILE;
    a[65]=a[66]=ACTION_STAND;a[196]=a[197]=0;
    int pool=gun+86,other=437-pool;
    a[pool]=ammo;
    int unchanged=a[other];
    memset(a+226,0,14);a[226]=20;
    fast_run_script(main_character_script_start[id],FAST_FUNCTION_MODELSETUP,a);
    global_item_index=gun;
    fast_run_script(script,FAST_FUNCTION_EVENT,a);
    fprintf(log,"FIRE gun=%d action=%u timer=%d\n",gun,a[65],kz_word(a+196));fflush(log);
    if(a[65]!=29 || !kz_word(a+196)) exit(320);
    fast_run_script(script,FAST_FUNCTION_FRAMEEVENT,a);
    unsigned char *round_script=kz_lookup((const KzByte*)"PGONNE\0\0",SDF_FILE_IS_RUN);
    for(int i=0;i<MAX_PARTICLE;i++){
        unsigned char *p=main_particle_data[i];
        if(!main_particle_on[i] || main_particle_script_start[i]!=round_script || p[75]!=gun || kz_word(p+76)!=id) continue;
        fast_run_script(main_particle_script_start[i],FAST_FUNCTION_REFRESH,p);
        if(a[226]!=20 || a[other]!=unchanged) exit(352);
        if(!ammo) {
            if(a[pool] || main_particle_on[i]) exit(321);
            return NULL;
        }
        if(a[pool]!=ammo-1 || !main_particle_on[i]) exit(322);
        fast_run_script(main_particle_script_start[i],FAST_FUNCTION_REFRESH,p);
        if(kz_word(p+54)!=(gun==132?96:46)) exit(323);
        int mastery=(a[88]-(gun==132?30:35))/5;
        if(p[73]!=(mastery>0?mastery:0))exit(543);
        return p;
    }
    exit(324);
}
static void qa_guns(FILE *log,int id) {
    unsigned char *a=main_character_data[id];
    a[243]=8;a[73]=5;a[88]=50;
    qa_craft(log,a,7);
    if(a[239] || a[218]) exit(353);
    a[73]=10;
    for(int i=226;i<=239;i++) a[i]=20;
    qa_craft(log,a,7);
    if(a[226]!=20 || a[239]!=20 || a[218]) exit(325);
    a[238]=a[239]=0;
    qa_craft(log,a,7);qa_craft(log,a,8);
    if(a[239]!=132 || a[238]!=133 || a[218]!=6 || a[219]!=3 || a[226]!=20) exit(326);
    // Reload one from the bag and the other from the hand with no free slot.
    a[243]=133;a[238]=20;
    qa_craft(log,a,7);qa_craft(log,a,7);qa_craft(log,a,8);qa_craft(log,a,8);
    if(a[218]!=12 || a[219]!=6 || a[239]!=132 || a[238]!=20 || a[226]!=20) exit(354);
    if(!kz_save_game(5) || !kz_prepare(5,0)) exit(355);
    a[218]=a[219]=0;
    if(!kz_load_game(5) || a[218]!=12 || a[219]!=6 || a[243]!=133 || a[239]!=132) exit(356);
    fprintf(log,"PASS separate reserves, capped refills, full bag and slot 5 reload\n");fflush(log);
    unsigned char *targets[4];
    float xyz[3];memcpy(xyz,a,12);
    for(int i=0;i<4;i++){
        unsigned char *t=targets[i]=qa_creature("CWUFF",id);
        memcpy(t,xyz,12);
        t[78]=i==2 ? TEAM_GOOD : TEAM_MONSTER;
        t[80]=t[82]=40; t[81]=0;
        memset(t+97,0,7);memset(t+170,0,2);
    }
    float away=xyz[0]+12;memcpy(targets[3],&away,4);
    int victim=(int)(((uintptr_t)targets[0]-(uintptr_t)main_character_data[0])/CHARACTER_SIZE);
    qa_round(log,id,132,0);
    unsigned char *p=qa_round(log,id,132,12);
    memcpy(p+62,&victim,2);p[67]=EVENT_HIT_CHARACTER;
    fast_run_script(kz_lookup((const KzByte*)"PGONNE\0\0",SDF_FILE_IS_RUN),FAST_FUNCTION_EVENT,p);
    fprintf(log,"SNIPER hp=%u adjacent=%u\n",targets[0][82],targets[1][82]);fflush(log);
    if(targets[0][82]>=40 || targets[1][82]!=40) exit(327);
    qa_round(log,id,133,0);
    memset(targets[0]+170,0,2);
    targets[0][82]=40;
    int health=a[82];
    p=qa_round(log,id,133,6);memcpy(p,xyz,12);p[67]=EVENT_HIT_WALL;
    fast_run_script(kz_lookup((const KzByte*)"PGONNE\0\0",SDF_FILE_IS_RUN),FAST_FUNCTION_EVENT,p);
    fprintf(log,"BAZOOKA hp=%d,%d ally=%d far=%d owner=%d/%d\n",targets[0][82],targets[1][82],targets[2][82],targets[3][82],a[82],health);fflush(log);
    if(targets[0][82]>=40 || targets[1][82]>=40 || targets[2][82]!=40 || targets[3][82]!=40 || health!=a[82]) exit(328);
    // Defense values of a red dragon, with and without native signed
    // weaknesses. Test the same visible projectiles used above.
    for(int n=0;n<4;n++){
        const int edge[4]={10,4,50,252},fire[4]={8,4,50,252};
        const int least[4]={21,12,1,16},most[4]={23,14,1,18},splash[4]={5,6,1,14};
        for(int i=0;i<2;i++){
            unsigned char *t=targets[i];
            t[82]=40;t[81]=0;t[97]=edge[n];t[100]=fire[n];
            memset(t+170,0,2);
        }
        p=qa_round(log,id,132,12);
        memcpy(p+62,&victim,2);p[67]=EVENT_HIT_CHARACTER;
        fast_run_script(kz_lookup((const KzByte*)"PGONNE\0\0",SDF_FILE_IS_RUN),FAST_FUNCTION_EVENT,p);
        int direct=40-targets[0][82];
        if(targets[1][82]!=40)exit(541);
        targets[0][82]=40;targets[0][81]=0;memset(targets[0]+170,0,2);
        p=qa_round(log,id,133,6);memcpy(p,xyz,12);p[67]=EVENT_HIT_WALL;
        fast_run_script(kz_lookup((const KzByte*)"PGONNE\0\0",SDF_FILE_IS_RUN),FAST_FUNCTION_EVENT,p);
        fprintf(log,"ARMOR edge=%d fire=%d sniper=%d blast=%d,%d\n",edge[n],fire[n],direct,40-targets[0][82],40-targets[1][82]);fflush(log);
        if(direct<least[n] || direct>most[n] || 40-targets[0][82]!=splash[n] ||
           40-targets[1][82]!=splash[n] || a[82]!=health || targets[2][82]!=40 || targets[3][82]!=40 ||
           targets[0][97]!=edge[n] || targets[0][100]!=fire[n])exit(542);
    }
    // High INT must not apply the group bonus to a lone target.
    for(int i=0;i<2;i++){targets[i][82]=40;targets[i][81]=0;targets[i][100]=8;memset(targets[i]+170,0,2);}
    memcpy(targets[1],&away,4);
    unsigned char *crate=qa_creature("CCRATE",id);
    unsigned char *far_crate=qa_creature("CCRATE",id);
    unsigned char *chest=qa_creature("CCHEST",id);
    memcpy(crate,xyz,12);memcpy(far_crate,xyz,12);memcpy(far_crate,&away,4);
    memcpy(chest,xyz,12);
    const int before_crate=crate[82],before_far=far_crate[82],before_chest=chest[82];
    if(crate[78]!=TEAM_NEUTRAL || before_crate!=10 || before_far!=10 ||
       (crate[240]>>6)!=0 || !before_chest) exit(546);
    p=qa_round(log,id,133,6);memcpy(p,xyz,12);p[67]=EVENT_HIT_WALL;
    fast_run_script(kz_lookup((const KzByte*)"PGONNE\0\0",SDF_FILE_IS_RUN),FAST_FUNCTION_EVENT,p);
    if(targets[0][82]!=38 || targets[1][82]!=40)exit(544);
    fprintf(log,"CRATES near=%u far=%u chest=%u subtype=%u\n",crate[82],far_crate[82],chest[82],crate[240]>>6);fflush(log);
    if(crate[82] || (crate[240]>>6)!=3 || far_crate[82]!=before_far ||
       chest[82]!=before_chest || a[82]!=health || targets[2][82]!=40) exit(547);
    obj_destroy(crate);obj_destroy(far_crate);obj_destroy(chest);
    a[88]=35;
    memcpy(targets[1],xyz,12);
    for(int i=0;i<2;i++){targets[i][82]=40;targets[i][81]=0;memset(targets[i]+170,0,2);}
    p=qa_round(log,id,133,6);memcpy(p,xyz,12);p[67]=EVENT_HIT_WALL;
    fast_run_script(kz_lookup((const KzByte*)"PGONNE\0\0",SDF_FILE_IS_RUN),FAST_FUNCTION_EVENT,p);
    if(targets[0][82]!=38 || targets[1][82]!=38)exit(545);
    a[88]=50;
    for(int i=0;i<4;i++) obj_destroy(targets[i]);
    fprintf(log,"PASS Sniper single target, Bazooka splash, owner and ally safety, cost and dry fire\n");fflush(log);
}

// Zoom the diagnostic camera for review. The production camera stays unchanged.
static void qa_gun_pose(FILE *log,int id,int gun) {
    unsigned char *a=main_character_data[id];
    a[243]=gun;
    a[65]=a[66]=ACTION_STAND;
    unsigned short spin=11500;
    memcpy(a+56,&spin,2);
    camera_distance=camera_to_distance=10.0f;
    fast_run_script(main_character_script_start[id],FAST_FUNCTION_MODELSETUP,a);
    const char *name=gun==132?"KZSNIPER":"KZBAZOOK";
    unsigned char *model=kz_lookup((const KzByte*)name,SDF_FILE_IS_RDY);
    fprintf(log,"MODEL %s equipped=%d\n",name,model && model_slot_get_ptr(a+MODEL_RIGHT_FILE)==model);
    fflush(log);
    if(!model || model_slot_get_ptr(a+MODEL_RIGHT_FILE)!=model) exit(342);
}

static int qa_sights_delay(unsigned char *a){
    a[65]=a[66]=ACTION_STAND;
    a[87]=10;a[88]=35;a[224]=21;a[243]=8;
    a[196]=a[197]=0;
    global_item_index=8;weapon_setup_grip=MODEL_RIGHT_FILE;
    fast_run_script(item_type_script[8],FAST_FUNCTION_EVENT,a);
    return kz_word(a+196);
}

static float qa_climb(unsigned char *v){
    float z,hover;
    memcpy(&z,v+8,4);memset(v+20,0,4);
    qa_event(v,FAST_FUNCTION_BUTTONEVENT,0);
    memcpy(&hover,v+20,4);
    return hover-z;
}

// All measurements use the production callbacks in the disposable workshop session.
static void qa_rig_effects(FILE *log,int id) {
    unsigned char *a=main_character_data[id];
    int normal=qa_sights_delay(a);
    qa_craft(log,a,3);
    int enhanced=qa_sights_delay(a);
    a[73]=5;
    int early=qa_sights_delay(a);
    fprintf(log,"SIGHTS delay=%d with=%d level5=%d\n",normal,enhanced,early);fflush(log);
    if(normal!=48 || enhanced!=40 || early!=40) exit(343);

    // At level 7 INT 35 the ordinary threshold is 52%, Engineer raises it to 62%.
    a[73]=7;a[88]=35;
    qa_craft(log,a,4);
    unsigned int seed=0;
    while(seed<max_random && random_table[seed]%20!=11) seed++;
    if(seed>=max_random) exit(344);
    next_random=seed;
    qa_plan(a,8);
    unsigned char *script=kz_lookup((const KzByte*)"CCOPTER",SDF_FILE_IS_RUN), *v=NULL;
    int index=0;
    for(int i=0;i<MAX_CHARACTER;i++){
        if(main_character_on[i] && main_character_script_start[i]==script && kz_word(main_character_data[i]+76)==id) {
            v=main_character_data[i];index=i;break;
        }
    }
    if(!v || v[80]!=13 || v[82]!=13) exit(345);
    fprintf(log,"ENGINEER level=7 int=35 d20=12 hp=%u\n",v[82]);fflush(log);
    a[73]=10;a[88]=50;
    render_fill_temp_character_bone_number(model_slot_get_ptr(v+256));
    a[64]=temp_character_bone_number[SADDLE_BONE];
    if(a[64]==255)exit(365);
    memcpy(v+106,&id,2);memcpy(a+164,&index,2);
    a[65]=a[66]=ACTION_RIDE;
    qa_event(v,FAST_FUNCTION_EVENT,EVENT_MOUNTED);
    float base=qa_climb(v);
    // Replicate switching to the learned Guardian design before riding.
    a[95]=(a[95]&3)|(5<<2);
    float guarded=qa_climb(v);
    fprintf(log,"COPTER target=%.2f with=%.2f\n",base,guarded);fflush(log);
    if(!isfinite(base)||!isfinite(guarded)||fabsf(base-1.50f)>.001f||fabsf(guarded-1.50f)>.001f) exit(346);

    // Check a distant, unowned, damaged and fully repaired machine.
    a[95]=(a[95]&3)|(6<<2);
    unsigned int tick=main_game_frame;main_game_frame=624;
    unsigned char *player=main_character_script_start[id];
    memset(a+224,0,16);a[225]=7;a[226]=28;
    memcpy(v,a,12);v[82]=12;
    float away;memcpy(&away,a,4);away+=14;memcpy(v,&away,4);
    fast_run_script(player,FAST_FUNCTION_REFRESH,a);
    if(v[82]!=12 || a[226]!=28) exit(347);
    memcpy(v,a,12);memset(v+76,255,2);
    fast_run_script(player,FAST_FUNCTION_REFRESH,a);
    if(v[82]!=12 || a[226]!=28) exit(348);
    memcpy(v+76,&id,2);
    fast_run_script(player,FAST_FUNCTION_REFRESH,a);
    fprintf(log,"CROWN hp=%u ammo=%d\n",v[82],30-a[226]);fflush(log);
    if(v[82]!=13 || a[226]!=28) exit(349);
    fast_run_script(player,FAST_FUNCTION_REFRESH,a);
    if(v[82]!=13 || a[226]!=28) exit(350);
    main_game_frame=tick;
    fprintf(log,"PASS rig effects Sights, Engineer, Guardian and Crown\n");fflush(log);
}
