// The only eligible target during these tests is the player. Exercise actual
// charge/secondary callbacks. Inspect spell type, owner and team before motion.
static int qa_bolts(int id, int damage) {
    int n=0;
    unsigned char *script=kz_lookup((const KzByte*)"PBEAM\0\0",SDF_FILE_IS_RUN);
    if (!script) exit(164);
    for(int i=0;i<MAX_PARTICLE;i++) {
        unsigned char *p=main_particle_data[i];
        if(!main_particle_on[i] || main_particle_script_start[i]!=script || kz_word(p+76)!=id) continue;
        if(p[78]!=TEAM_MONSTER || p[73]!=5 || p[74]!=damage || p[75]) exit(165);
        n++;
    }
    return n;
}
static void qa_arcs(FILE *trace,int player) {
    unsigned char *hero=main_character_data[player];
    unsigned char teams[MAX_CHARACTER];
    for(int i=0;i<MAX_CHARACTER;i++) {
        teams[i]=main_character_data[i][78];
        if(main_character_on[i] && i!=player) main_character_data[i][78]=TEAM_NEUTRAL;
    }
    float pos[3]; memcpy(pos,hero,12);
    for(int n=0;n<3;n++) {
        int damage=n==0 ? 1 : 2;
        global_spawn_team=TEAM_MONSTER;
        global_spawn_owner=MAX_CHARACTER;
        global_spawn_subtype=n==2 ? 192 : 0;
        unsigned char *script=kz_lookup((const KzByte*)(n==2?"CWRAITHE":"CWATCHER"),SDF_FILE_IS_RUN);
        unsigned char *a=obj_spawn(CHARACTER,pos[0]-(n==0?6:16),pos[1],pos[2],script,MAX_CHARACTER);
        if(!a) exit(166);
        int id=(int)(((uintptr_t)a-(uintptr_t)main_character_data[0])/CHARACTER_SIZE);
        float front[]={1,0};
        memcpy(a+120,front,8);
        a[65]=a[66]=ACTION_STAND;
        memset(a+200,0,4);
        qa_event(a,FAST_FUNCTION_AISCRIPT,0);
        fprintf(trace,"ARC %d charge=%u team=%u target=%u expect=%d\n",n,kz_word(a+200),a[78],kz_word(a+62),player);
        fflush(trace);
        if(kz_word(a+200)!=(n==0 ? 15 : 30) || kz_word(a+62)!=player || qa_bolts(id,damage)) exit(167);
        memset(a+200,0,2);
        hero[78]=TEAM_MONSTER;
        qa_event(a,FAST_FUNCTION_EVENT,EVENT_SECONDARY_TIMER);
        if(qa_bolts(id,damage) || kz_word(a+202)) exit(168);
        hero[78]=TEAM_GOOD;
        qa_event(a,FAST_FUNCTION_EVENT,EVENT_SECONDARY_TIMER);
        if(qa_bolts(id,damage)!=1 || kz_word(a+202)!=100) exit(169);
        qa_event(a,FAST_FUNCTION_EVENT,EVENT_SECONDARY_TIMER);
        if(qa_bolts(id,damage)!=1) exit(170);
    }
    for(int i=0;i<MAX_CHARACTER;i++) if(i==player || main_character_data[i][78]==TEAM_NEUTRAL)
        main_character_data[i][78]=teams[i];
    fprintf(trace,"PASS Watcher close and ranged arcs, Spork lightning, ally cancellation and cooldown\n"); fflush(trace);
}
