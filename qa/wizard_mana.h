// Separate fixture. Use the same compiled Wizard timer and WSTATUS respawn as the game.
static void qa_mana_tick(FILE *trace, int id, unsigned char *a) {
    a[67]=EVENT_THIRDIARY_TIMER;
    unsigned short before=0, after;
    // Native event clears the expired timer before dispatch.
    memcpy(a+202,&before,sizeof before);
    const unsigned int mana=a[85], lock=a[84], intellect=a[88], job=a[204];
    fast_run_script(main_character_script_start[id],FAST_FUNCTION_EVENT,a);
    memcpy(&after,a+202,sizeof after);
    fprintf(trace,"MANA_TICK id=%d event=%u class=%u int=%u mana=%u->%u lock=%u->%u timer=%u->%u\n",id,a[67],job,intellect,mana,a[85],lock,a[84],before,after);
    fflush(trace);
}
static void qa_mana_respawn(FILE *trace,int id) {
    unsigned char *a=main_character_data[id], *s=qa_window("WSTATUS");
    unsigned char *w=kz_lookup((const KzByte*)"WSTATUS",SDF_FILE_IS_RUN);
    if(!s || !w || !main_character_reserve_on[id] || map_current_room!=0)exit(601);
    a[204]=1;a[88]=10;a[83]=20;a[84]=2;a[85]=16;
    qa_mana_tick(trace,id,a);
    if(a[85]!=17 || a[84]!=2 || kz_word(a+202)!=420)exit(602);
    a[88]=50;
    qa_mana_tick(trace,id,a);qa_mana_tick(trace,id,a);
    if(a[85]!=18 || a[84]!=2 || kz_word(a+202)!=180)exit(603);
    a[88]=255;
    qa_mana_tick(trace,id,a);
    if(a[85]!=18 || kz_word(a+202)!=180)exit(604);
    a[204]=2;a[88]=10;a[85]=16;
    qa_mana_tick(trace,id,a);
    if(a[85]!=17 || a[84]!=2 || kz_word(a+202)!=1700)exit(605);
    fprintf(trace,"PASS Wizard mana timer: INT 10=420, INT 50=180, healers unchanged, locked mana stays locked\n");fflush(trace);

    a[204]=1;a[88]=20;a[73]=1;
    a[82]=0;a[81]=2;a[83]=20;a[84]=2;a[85]=6;
    // Simulate the reserved player's disappearance without advancing the fade.
    obj_destroy(a);
    if(main_character_on[id])exit(606);
    player_device_button_pressed_copy[0][PLAYER_DEVICE_BUTTON_LEFT]=TRUE;
    fast_run_script(w,FAST_FUNCTION_REFRESH,s);
    player_device_button_pressed_copy[0][PLAYER_DEVICE_BUTTON_LEFT]=FALSE;
    fprintf(trace,"MANA_RESPAWN live=%d hp=%u/%u wound=%u mana=%u/%u lock=%u\n",
        main_character_on[id],a[82],a[80],a[81],a[85],a[83],a[84]);fflush(trace);
    if(!main_character_on[id] || !a[82] || a[82]!=a[80] || a[81] || a[83]!=20 || a[85]!=20 || a[84])exit(607);
    fprintf(trace,"PASS town respawn restores full mana and clears its lock\n");fflush(trace);
    // Actual compiled WSTATUS respawn: recreate Kenzo's level 2 Gnome.
    // Verify the cumulative XP threshold 100 means 0 progress toward 250.
    a[204]=3;a[73]=2;a[74]=3;a[80]=11;a[81]=0;a[82]=0;
    a[83]=0;a[84]=0;a[85]=0;a[86]=12;a[87]=9;a[88]=24;
    unsigned short progress=180;memcpy(a+70,&progress,2);
    KzItemId slots[25];
    for(int k=0;k<25;k++)if(kz_item_wearable(224+k))slots[k]=kz_item_get(a,224+k);
    obj_destroy(a);
    if(main_character_on[id])exit(608);
    player_device_button_pressed_copy[0][PLAYER_DEVICE_BUTTON_LEFT]=TRUE;
    fast_run_script(w,FAST_FUNCTION_REFRESH,s);
    player_device_button_pressed_copy[0][PLAYER_DEVICE_BUTTON_LEFT]=FALSE;
    fprintf(trace,"DEATH_RESPAWN class=%u level=%u points=%u HP=%u/%u STR=%u DEX=%u INT=%u XP=%u\n",
        a[204],a[73],a[74],a[82],a[80],a[86],a[87],a[88],kz_word(a+70));
    if(!main_character_on[id]||a[204]!=3||a[73]!=2||a[74]!=3||
       a[80]!=11||a[82]!=11||a[83]!=0||a[86]!=12||a[87]!=9||a[88]!=24||kz_word(a+70)!=100)exit(609);
    for(int k=0;k<25;k++)if(kz_item_wearable(224+k)&&slots[k]!=kz_item_get(a,224+k))exit(610);
    fprintf(trace,"PASS death preserves Gnome level 2, allocated and unspent attributes, inventory; XP reset to level floor\n");fflush(trace);

}
