// Standalone Windows test. The fixture supplies stats and an unobstructed
// target. Crafting, item events, projectiles and damage run their scripts.
static void qa_plan(unsigned char *a,int plan) {
    static const int axes[]={0,8,9,1,5,4,6,2,10};
    unsigned short index=global_item_index;
    global_item_index=7;
    a[65]=a[66]=ACTION_SPECIAL_11;
    a[199]=axes[plan];
    fast_run_script(item_type_script[7],FAST_FUNCTION_UNPRESSED,a);
    a[65]=a[66]=ACTION_STAND; a[199]=0;
    global_item_index=index;
}
static void qa_craft(FILE *log,unsigned char *a,int n) {
    if(!(a[95]&32)) qa_plan(a,0);
    if(!(a[95]&32)) exit(301);
    qa_plan(a,n);
    fprintf(log,"PLAN %d level=%u int=%u known=%u state=%u ammo=%u\n",n,a[73],a[88],a[94],a[95],a[226]);fflush(log);
    if(a[95]&32) exit(302);
}
static int qa_pings(void) {
    unsigned char *marker=kz_lookup((const KzByte*)"PEXCLAIM",SDF_FILE_IS_RUN);
    if(!marker) exit(330);
    int total=0;
    for(int i=0;i<MAX_PARTICLE;i++)
        if(main_particle_on[i] && main_particle_script_start[i]==marker && kz_word(main_particle_data[i]+54)==24) total++;
    return total;
}
static void qa_rigs(FILE *log,int id) {
    unsigned char *a=main_character_data[id];
    if(a[204]!=3 || a[225]!=7) exit(303);
    a[73]=4;a[88]=25;a[94]=1;a[95]=2;
    qa_craft(log,a,2);
    if(a[94]!=1 || a[95]!=2) exit(304);
    a[73]=5;a[88]=24;qa_craft(log,a,2);
    if(a[94]!=1 || a[95]!=2) exit(305);
    a[73]=10;a[88]=50;
    memset(a+226,0,14);a[226]=28;
    qa_craft(log,a,1);
    if(a[226]!=28 || a[94]!=1) exit(306);
    for(int i=226;i<=231;i++) a[i]=20;
    for(int i=1;i<=6;i++){
        qa_craft(log,a,i);
        if((a[95]&31)!=(2|(i<<2)) || !(a[94]&(2<<i)) || (a[94]&3)!=1) exit(307);
    }
    if(a[226] || a[227]!=28 || a[94]!=253) exit(308);
    qa_craft(log,a,6);
    if(a[95]!=2 || a[227]!=28) exit(309);
    qa_craft(log,a,1);
    if(a[95]!=6 || a[227]!=28) exit(310);
    if(!kz_save_game(4) || !kz_prepare(4,0) || kz_staged.actor[id].data[94]!=253 || kz_staged.actor[id].data[95]!=6) exit(311);
    a[94]=a[95]=0;
    if(!kz_load_game(4) || a[94]!=253 || a[95]!=6) exit(312);
    fprintf(log,"PASS workshop gates, six hats, exclusivity, ammo stacks, quest bits and slot 4 reload\n");fflush(log);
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
    memset(a+226,0,14);a[226]=30-ammo;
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
        if(ammo<gun-130) {
            if(a[226]!=30-ammo || main_particle_on[i]) exit(321);
            return NULL;
        }
        if(a[226]!=30-ammo+(gun-130) || !main_particle_on[i]) exit(322);
        fast_run_script(main_particle_script_start[i],FAST_FUNCTION_REFRESH,p);
        if(kz_word(p+54)!=(gun==132?96:46)) exit(323);
        return p;
    }
    exit(324);
}
static void qa_guns(FILE *log,int id) {
    unsigned char *a=main_character_data[id];
    for(int i=226;i<=239;i++) a[i]=20;
    qa_craft(log,a,7);
    if(a[226]!=20 || a[239]!=20) exit(325);
    a[238]=a[239]=0;
    qa_craft(log,a,7);qa_craft(log,a,8);
    if(a[239]!=132 || a[238]!=133 || a[226]!=0 || a[227]!=24) exit(326);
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
    unsigned char *p=qa_round(log,id,132,10);
    memcpy(p+62,&victim,2);p[67]=EVENT_HIT_CHARACTER;
    fast_run_script(kz_lookup((const KzByte*)"PGONNE\0\0",SDF_FILE_IS_RUN),FAST_FUNCTION_EVENT,p);
    fprintf(log,"SNIPER hp=%u adjacent=%u\n",targets[0][82],targets[1][82]);fflush(log);
    if(targets[0][82]>=40 || targets[1][82]!=40) exit(327);
    qa_round(log,id,133,2);
    memset(targets[0]+170,0,2);
    targets[0][82]=40;
    int health=a[82];
    p=qa_round(log,id,133,10);memcpy(p,xyz,12);p[67]=EVENT_HIT_WALL;
    fast_run_script(kz_lookup((const KzByte*)"PGONNE\0\0",SDF_FILE_IS_RUN),FAST_FUNCTION_EVENT,p);
    fprintf(log,"BAZOOKA hp=%d,%d ally=%d far=%d owner=%d/%d\n",targets[0][82],targets[1][82],targets[2][82],targets[3][82],a[82],health);fflush(log);
    if(targets[0][82]>=40 || targets[1][82]>=40 || targets[2][82]!=40 || targets[3][82]!=40 || health!=a[82]) exit(328);
    fprintf(log,"PASS Sniper single target, Bazooka splash, owner and ally safety, cost and dry fire\n");fflush(log);
}
