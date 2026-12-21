// Real spell callbacks in a separate disposable game process, never in the portable build.
static void qa_priest_foundation(FILE *trace,int id) {
    unsigned char *a=main_character_data[id], *s=qa_window("WSTATUS");
    unsigned char *hero=kz_lookup((const KzByte*)"CPLAYER\0",SDF_FILE_IS_RUN);
    if(!hero || !s)exit(641);
    global_spawn_class=2;global_spawn_team=TEAM_GOOD;
    unsigned char *fresh=obj_spawn(CHARACTER,0,0,20,hero,MAX_CHARACTER);
    if(!fresh || fresh[204]!=2 || fresh[83]!=6 || fresh[84] || fresh[85]!=6)exit(642);
    obj_destroy(fresh);
    // Exercise the live player callback with an old save's zero-sized mana pool.
    a[204]=2;a[83]=0;a[84]=0;a[85]=0;
    fast_run_script(main_character_script_start[id],FAST_FUNCTION_REFRESH,a);
    fprintf(trace,"PRIEST_MIGRATE hp=%u max=%u mana=%u lock=%u\n",a[82],a[83],a[85],a[84]);fflush(trace);
    if(a[83]!=6 || a[84] || a[85]!=6)exit(647);
    a[85]=0;
    fast_run_script(main_character_script_start[id],FAST_FUNCTION_REFRESH,a);
    if(a[83]!=6 || a[85]!=0)exit(648);
    a[204]=2; a[88]=50; a[83]=20; a[84]=0; a[85]=20;
    a[65]=1;a[66]=1; memset(a+194,0,4);
    unsigned char inv[16];memcpy(inv,a+224,sizeof inv);
    const int list[]={244,234,241,248,240,250};
    for(unsigned i=0;i<sizeof list/sizeof list[0];i++){
        int orb=list[i];
        if(!item_type_script[orb])exit(643);
        global_item_index=(unsigned short)orb;
        fast_run_script(item_type_script[orb],FAST_FUNCTION_EVENT,a);
        fast_run_script(item_type_script[orb],FAST_FUNCTION_UNPRESSED,a);
        if(a[85]!=20 || a[84] || a[65]!=1 || enchant_cursor_active || memcmp(inv,a+224,sizeof inv))exit(644);
    }
    global_item_index=241;
    fast_run_script(item_type_script[241],FAST_FUNCTION_DIRECTUSAGE,s);
    if(a[85]!=20 || a[84] || enchant_cursor_active || memcmp(inv,a+224,sizeof inv))exit(645);
    fprintf(trace,"PASS Priest spawns with six mana, blocks Fireball, Animate Dead, Enchant, Portal, Teleport and Firestorm without mutation\n");fflush(trace);

    // Same high-INT Fireball callback must work unchanged for Wizard and Mystic.
    const int classes[]={1,5};
    for(unsigned i=0;i<sizeof classes/sizeof classes[0];i++){
        a[204]=(unsigned char)classes[i];a[85]=20;a[65]=1;a[66]=1;
        memset(a+194,0,4); // Native left/right reload timers.
        global_item_index=244;
        fast_run_script(item_type_script[244],FAST_FUNCTION_EVENT,a);
        fprintf(trace,"PRIEST_CONTROL class=%u mana=%u action=%u\n",a[204],a[85],a[65]);fflush(trace);
        if(a[85]!=18)exit(646);
    }
    fprintf(trace,"PASS Wizard and Mystic legacy Fireball unchanged\n");fflush(trace);
}
