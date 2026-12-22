// Isolated scripted events in the diagnostic process after backup recovery.
static unsigned char *qa_creature(const char *name,int player) {
    float pos[3];
    memcpy(pos,main_character_data[player],sizeof pos);
    unsigned char *entry=sdf_find_filetype((char*)name,SDF_FILE_IS_RUN);
    if(!entry) exit(109);
    global_spawn_team=TEAM_GOOD;
    global_spawn_owner=player;
    global_spawn_subtype=0;
    unsigned char *actor=obj_spawn(CHARACTER,pos[0]+2.0f,pos[1],pos[2],sdf_index_get_data(entry),MAX_CHARACTER);
    if(!actor) exit(110);
    return actor;
}

static void qa_event(unsigned char *actor, int function, int event) {
    actor[67]=event;
    int id=(int)(((uintptr_t)actor-(uintptr_t)main_character_data[0])/CHARACTER_SIZE);
    if (id<0 || id>=MAX_CHARACTER || !main_character_on[id]) exit(111);
    fast_run_script(main_character_script_start[id],function,actor);
}

static void qa_special(FILE *trace,int player) {
    unsigned char *a=qa_creature("CWUFF",player);
    qa_event(a,FAST_FUNCTION_EVENT,EVENT_MOUNTED);
    if(kz_word(a+176)!=0) exit(112);
    a[65]=a[66]=ACTION_BLOCK; a[207]=65;
    qa_event(a,FAST_FUNCTION_EVENT,EVENT_DISMOUNTED);
    if(a[65]==ACTION_BASH_LEFT || a[66]!=ACTION_STAND || a[207] || kz_word(a+176)!=20) exit(113);
    a[65]=a[66]=ACTION_THRUST_LEFT; a[207]=22;
    qa_event(a,FAST_FUNCTION_EVENT,EVENT_DISMOUNTED);
    if(a[66]!=ACTION_STAND || a[207] || a[65]!=ACTION_THRUST_RIGHT) exit(114);
    fprintf(trace,"PASS Wuff dismount cancels crouch and breath\n"); fflush(trace);

    a=qa_creature("CTRANCH",player);
    a[65]=ACTION_BASH_LEFT; a[205]|=1; a[200]=12;
    qa_event(a,FAST_FUNCTION_EVENT,EVENT_DISMOUNTED);
    if(a[65]!=ACTION_STAND || (a[205]&1) || kz_word(a+200) || kz_word(a+176)!=20) exit(115);
    fprintf(trace,"PASS Tranch dismount clears collision attack\n"); fflush(trace);

    a=qa_creature("CPORC",player);
    a[192]=6; a[176]=1;
    qa_event(a,FAST_FUNCTION_EVENT,EVENT_HIT_WALL);
    qa_event(a,FAST_FUNCTION_AISCRIPT,0);
    if(a[192]!=6 || memcmp(a,a+12,8)) exit(116);
    fprintf(trace,"PASS allied Porc keeps Stand after wall contact\n"); fflush(trace);

    a=qa_creature("CCARRION",player);
    for (int i=0;i<5;i++) {
        int key=i==4 ? 2 : i;
        memset(a+242,0,4);
        if(i<4) a[242+key]=1;
        unsigned short flags=CHAR_ON_GROUND|CHAR_GRAVITY_ON;
        memcpy(a+60,&flags,2);
        a[65]=a[66]=ACTION_STAND;
        qa_event(a,FAST_FUNCTION_BUTTONEVENT,key);
        if(!(kz_word(a+60)&CHAR_HOVER_ON) || (kz_word(a+60)&CHAR_GRAVITY_ON)) exit(117+i);
        qa_event(a,FAST_FUNCTION_BUTTONEVENT,key|8);
        if((kz_word(a+60)&CHAR_HOVER_ON) || !(kz_word(a+60)&CHAR_GRAVITY_ON)) exit(122+i);
    }
    fprintf(trace,"PASS Carrion flight and release on four Jump slots and native fallback\n"); fflush(trace);
}
