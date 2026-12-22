// Isolated town profile. Use real PSHOP data and WSTATUS inventory input.
// Direct transitions are used only to deliver the contact and selector events.
static void qa_town_contact(int id,int type) {
    unsigned char *s=qa_window("WSTATUS");
    unsigned char *script=kz_lookup((const KzByte*)"PSHOP\0\0",SDF_FILE_IS_RUN);
    float pos[3];memcpy(pos,main_character_data[id],12);
    unsigned char *p=obj_spawn(PARTICLE,pos[0],pos[1],pos[2]+5.0f,script,MAX_PARTICLE);
    if(!s || !p) exit(241);
    s[23]=0;s[52]=1;s[43]=0;s[14]=0;
    memcpy(p+62,&id,2);p[67]=EVENT_HIT_CHARACTER;p[75]=type;
    fast_run_script(script,FAST_FUNCTION_EVENT,p);
    obj_destroy(p);
    if(!s[23] || s[14] || s[43] || s[53] || s[29]!=type+1) exit(242);
    unsigned char *panel=kz_lookup((const KzByte*)"WSTATUS",SDF_FILE_IS_RUN);
    if(!panel) exit(242);
    player_device_inventory_toggle[0]=TRUE;
    fast_run_script(panel,FAST_FUNCTION_REFRESH,s);
    player_device_inventory_toggle[0]=FALSE;
    if(!s[14] || !s[43] || s[44]!=8) exit(242);
}
static void qa_town_press(int row,int column) {
    unsigned char *s=qa_window("WSTATUS");
    unsigned char *script=kz_lookup((const KzByte*)"WSTATUS",SDF_FILE_IS_RUN);
    if(!s || !script || !s[23]) exit(243);
    s[43]=1;s[44]=row;s[45]=column;
    player_device_button_pressed_copy[0][0]=TRUE;
    fast_run_script(script,FAST_FUNCTION_REFRESH,s);
    player_device_button_pressed_copy[0][0]=FALSE;
}
static void qa_cash(unsigned char *actor,unsigned short amount) { memcpy(actor+188,&amount,2); }
static void qa_armor_compare(FILE *trace,int id) {
    unsigned char *a=main_character_data[id], *s=qa_window("WSTATUS");
    unsigned char *script=kz_lookup((const KzByte*)"WSTATUS",SDF_FILE_IS_RUN);
    if(!s || !script || !s[23]) exit(262);
    const unsigned char body=a[247],item=a[225],stock=s[140];
    const unsigned short cash=kz_word(a+188);
    a[247]=84; a[225]=92; s[140]=92;
    unsigned char def[7]; memcpy(def,a+97,sizeof def);
    s[43]=1;s[44]=5;s[45]=1;
    fast_run_script(script,FAST_FUNCTION_REFRESH,s);
    if(s[31]!=92 || a[247]!=84 || a[225]!=92 || kz_word(a+188)!=cash || memcmp(def,a+97,sizeof def)) exit(263);
    qa_image("armor-bag.bmp");
    s[43]=1;s[44]=8;s[45]=0;
    fast_run_script(script,FAST_FUNCTION_REFRESH,s);
    if(s[31]!=92 || a[247]!=84 || a[225]!=92 || s[140]!=92 || kz_word(a+188)!=cash || memcmp(def,a+97,sizeof def)) exit(264);
    qa_image("armor-shop.bmp");
    // Also capture the compact shop layout reported by the playtester.
    unsigned char old_equipment_armor=s[15];
    s[15]=0;
    fast_run_script(script,FAST_FUNCTION_REFRESH,s);
    qa_image("armor-shop-compact.bmp");
    s[15]=old_equipment_armor;
    a[247]=0;
    s[43]=1;s[44]=8;s[45]=0;
    fast_run_script(script,FAST_FUNCTION_REFRESH,s);
    if(s[31]!=92 || a[247]!=0 || a[225]!=92 || s[140]!=92 || kz_word(a+188)!=cash || memcmp(def,a+97,sizeof def)) exit(265);
    qa_image("armor-empty.bmp");
    a[247]=body;a[225]=item;s[140]=stock;
    fprintf(trace,"PASS armor comparison from bag and shop without changing equipment, defense, stock, or coins\n");fflush(trace);
}
static void qa_weapon_compare(FILE *trace,int id) {
    unsigned char *a=main_character_data[id], *s=qa_window("WSTATUS");
    unsigned char *script=kz_lookup((const KzByte*)"WSTATUS",SDF_FILE_IS_RUN);
    if(!s || !script || !s[23]) exit(266);
    const unsigned char dex=a[87], left=a[242], right=a[243], bag=a[225], stock=s[140];
    const unsigned short cash=kz_word(a+188);
    const unsigned char bonus=a[86]/10, merchant=s[29];
    if(merchant!=1) exit(273);
    // Dagger on the right, Dragon Sword on the left, Sword highlighted.
    a[87]=31; a[242]=176; a[243]=136; a[225]=152; s[140]=152;
    s[43]=1;s[44]=5;s[45]=1;
    fast_run_script(script,FAST_FUNCTION_REFRESH,s);
    if(s[31]!=152 || s[30]!=3 || a[242]!=176 || a[243]!=136 || a[225]!=152 || kz_word(a+188)!=cash) exit(267);
    // Read the dedicated comparison range bytes, not the shop state.
    fprintf(trace,"WEAPON_RANGES new=%u-%u right_high=%u left_high=%u str_bonus=%u\n",s[72],s[73],s[74],s[75],bonus);fflush(trace);
    if(s[72]!=1+bonus || s[73]!=4+bonus || s[74]!=2+bonus || s[75]!=7+bonus || s[29]!=merchant) exit(271);
    qa_image("weapon-bag.bmp");
    s[43]=1;s[44]=8;s[45]=0;
    fast_run_script(script,FAST_FUNCTION_REFRESH,s);
    if(s[31]!=152 || s[30]!=3 || s[140]!=152 || a[242]!=176 || a[243]!=136 || kz_word(a+188)!=cash) exit(268);
    if(s[72]!=1+bonus || s[73]!=4+bonus || s[74]!=2+bonus || s[75]!=7+bonus || s[29]!=merchant) exit(272);
    qa_image("weapon-shop.bmp");
    // Also capture the compact shop layout reported by the playtester.
    unsigned char old_equipment_weapon=s[15];
    s[15]=0;
    fast_run_script(script,FAST_FUNCTION_REFRESH,s);
    qa_image("weapon-shop-compact.bmp");
    s[15]=old_equipment_weapon;
    a[242]=0;
    fast_run_script(script,FAST_FUNCTION_REFRESH,s);
    if(s[31]!=152 || s[30]!=3 || a[242]!=0 || a[243]!=136 || s[140]!=152) exit(269);
    a[87]=0;
    fast_run_script(script,FAST_FUNCTION_REFRESH,s);
    if(s[31]!=152 || s[30]!=0 || a[243]!=136 || s[140]!=152 || s[29]!=merchant) exit(270);
    a[87]=dex; a[242]=left; a[243]=right; a[225]=bag; s[140]=stock;
    fprintf(trace,"PASS weapon comparison through bag and shop, two hands, empty hand, stat gate, no swap or purchase\n");fflush(trace);
}
static void qa_range_pick(unsigned char *s,unsigned char *w,int row,int column) {
    s[43]=1;s[44]=row;s[45]=column;
    fast_run_script(w,FAST_FUNCTION_REFRESH,s);
}
static void qa_ranged_compare(FILE *trace,int id) {
    unsigned char *a=main_character_data[id], *s=qa_window("WSTATUS");
    unsigned char *w=kz_lookup((const KzByte*)"WSTATUS",SDF_FILE_IS_RUN);
    if(!s || !w || !s[23]) exit(560);
    unsigned char cls=a[204],lvl=a[73],strength=a[86],dex=a[87],intel=a[88],left=a[242],right=a[243],bag=a[225],stock=s[140],flag=s[15],merchant=s[29];
    const unsigned short cash=kz_word(a+188);
    a[204]=3; a[73]=10; a[86]=20; a[88]=50; a[242]=0; a[243]=8; a[225]=132;
    qa_range_pick(s,w,5,1);
    fprintf(trace,"RANGED_SNIPER selected=%u hands=%u low=%u high=%u r=%u l=%u actor=%u level=%u int=%u bag=%u right=%u buttons=%u/%u/%u\n",
        s[31],s[30],s[72],s[73],s[74],s[75],a[204],a[73],a[88],a[225],a[243],s[43],s[44],s[45]);
    fflush(trace);
    qa_image("ranged-sniper-debug.bmp");
    if(s[31]!=132 || s[30]!=1 || s[72]!=11 || s[73]!=13 || s[74]!=4) exit(561);
    a[88]=30;
    qa_range_pick(s,w,5,1);
    if(s[31]!=132 || s[30]!=1 || s[72]!=7 || s[73]!=9 || s[74]!=4)exit(561);
    a[88]=50;
    qa_range_pick(s,w,5,1);
    qa_image("ranged-sniper-bag.bmp");
    a[225]=8; a[243]=132;
    qa_range_pick(s,w,5,1);
    if(s[31]!=8 || s[30]!=1 || s[72]!=2 || s[73]!=4 || s[74]!=13) exit(562);
    s[140]=133; s[15]=0;
    qa_range_pick(s,w,8,0);
    if(s[31]!=133 || s[30]!=1 || s[72]!=6 || s[73]!=6 || s[74]!=13) exit(563);
    qa_image("ranged-bazooka-shop-compact.bmp");
    a[73]=7;
    qa_range_pick(s,w,8,0);
    if(s[31]!=133 || s[30]!=0 || s[72] || s[73] || a[243]!=132) exit(564);
    a[204]=cls; a[73]=lvl; a[87]=20; a[242]=56; a[243]=right; a[225]=60;
    qa_range_pick(s,w,5,1);
    fprintf(trace,"RANGED_LONG_BOW selected=%u hands=%u low=%u high=%u equipped_high=%u STR=%u DEX=%u\n",s[31],s[30],s[72],s[73],s[75],a[86],a[87]);fflush(trace);
    if(s[31]!=60 || s[30]!=2 || s[72]!=4 || s[73]!=6 || s[75]!=5) exit(565);
    s[140]=62;
    qa_range_pick(s,w,8,0);
    if(s[31]!=62 || s[30]!=2 || s[72]!=6 || s[73]!=8 || s[75]!=5) exit(566);
    qa_image("ranged-bow-shop-compact.bmp");
    a[86]=49;
    qa_range_pick(s,w,8,0);
    if(s[31]!=62 || s[30]!=2 || s[72]!=6 || s[73]!=8 || s[75]!=5)exit(569);
    a[87]=50;
    qa_range_pick(s,w,8,0);
    if(s[31]!=62 || s[30]!=2 || s[72]!=9 || s[73]!=11 || s[75]!=8)exit(570);
    // A high-STR archer still needs 20 DEX. A low-STR archer at
    // exactly 20 DEX passes through the same shop comparison path.
    a[86]=50; a[87]=19;
    qa_range_pick(s,w,8,0);
    if(s[31]!=62 || s[30]!=0 || s[72] || s[73]) exit(567);
    a[86]=1; a[87]=20;
    qa_range_pick(s,w,8,0);
    if(s[31]!=62 || s[30]!=2 || s[72]!=6 || s[73]!=8 || s[75]!=5) exit(575);
    if(a[225]!=60 || a[242]!=56 || a[243]!=right || s[140]!=62 || s[29]!=merchant || kz_word(a+188)!=cash) exit(568);
    a[86]=20; a[87]=50; a[242]=60; a[225]=134;
    qa_range_pick(s,w,5,1);
    fprintf(trace,"RANGED_WILDWOOD selected=%u hands=%u damage=%u-%u long_high=%u\n",
            s[31],s[30],s[72],s[73],s[75]);fflush(trace);
    if(s[31]!=134 || s[30]!=2 || s[72]!=9 || s[73]!=11 || s[75]!=9)exit(571);
    qa_image("ranged-wildwood-vs-long-bow.bmp");
    a[87]=39;
    qa_range_pick(s,w,5,1);
    if(s[31]!=134 || s[30]!=0 || s[72] || s[73])exit(572);
    if(a[225]!=134 || a[242]!=60 || a[243]!=right || s[29]!=merchant || kz_word(a+188)!=cash)exit(573);
    fprintf(trace,"PASS Wildwood preview: 9-11 vs Long Bow 7-9 at equal DEX50 and DEX40 requirement\n");fflush(trace);
    a[86]=strength;a[87]=dex;a[88]=intel;a[242]=left;a[225]=bag;s[140]=stock;s[15]=flag;
    fprintf(trace,"PASS ranged comparison: Gonne 2-4, Sniper 7-9 at INT30 / 11-13 at INT50, Bazooka 6, bow damage and requirements use DEX not STR, no mutation\n");fflush(trace);
}
static void qa_town_buy(FILE *trace,int id) {
    unsigned char *a=main_character_data[id];
    unsigned char *s=qa_window("WSTATUS");
    if(!s || s[140]!=34 || a[94] || a[95]) exit(244);
    qa_armor_compare(trace,id);
    qa_weapon_compare(trace,id);
    qa_ranged_compare(trace,id);
    memset(a+224,35,16);
    qa_cash(a,100);
    qa_town_press(8,0);
    if(kz_word(a+188)!=100 || a[239]!=35 || !strstr(message_get(0),"Bag full")) exit(245);
    a[239]=0;
    qa_cash(a,19);qa_town_press(8,0);
    if(kz_word(a+188)!=19 || a[239] || !strstr(message_get(0),"Not enough coins")) exit(261);
    qa_cash(a,100);qa_town_press(8,0);
    if(kz_word(a+188)!=80 || a[239]!=34) exit(246);
    qa_cash(a,991); a[224]=34;
    qa_town_press(5,0);
    if(kz_word(a+188)!=991 || a[224]!=34 || !strstr(message_get(0),"Wallet full")) exit(247);
    qa_cash(a,990);qa_town_press(5,0);
    if(kz_word(a+188)!=1000 || a[224]) exit(248);
    fprintf(trace,"PASS WSTATUS full bag, last slot, rejection at 991 and exact sale to 1000\n");fflush(trace);
    fprintf(trace,"PASS shop explains full bag, low funds and wallet limit without losing items or coins\n");fflush(trace);
    // Keep INT at 15 for a 1:1 base award. Exclude an accidental early unlock.
    a[88]=15; a[73]=1;
    memset(a+70,0,2);a[90]=0;
    a[190]=23; a[225]=124;
    qa_town_press(10,0);
    if(a[94]!=1 || a[225]!=124 || a[190]!=23) exit(249);
    qa_town_press(10,0);
    if(a[225]!=124 || a[190]!=23 || a[94]!=1) exit(250);
    a[190]=22; qa_town_press(10,0);
    if(a[225] || a[190]!=25 || a[94]!=2) exit(251);
    a[225]=124;qa_town_press(10,0);
    if(a[225]!=124 || a[190]!=25 || a[94]!=2 || kz_word(a+70)!=60) exit(252);
    fprintf(trace,"PASS Mira request, key capacity, one fish, exact reward and repeat protection\n");fflush(trace);
    qa_town_contact(id,1);
    qa_town_press(10,0);
    if(a[95]) exit(253);
    a[73]=5;unsigned short xp=1500;memcpy(a+70,&xp,2);qa_town_press(10,0);
    if(a[95]!=1 || a[243]!=144) exit(254);
    qa_cash(a,50);qa_town_press(10,0);
    if(a[95]!=1 || a[243]!=144 || kz_word(a+188)!=50) exit(255);
    a[239]=144;qa_cash(a,961);qa_town_press(10,0);
    if(a[239]!=144 || a[95]!=1 || kz_word(a+188)!=961) exit(256);
    qa_cash(a,960);qa_town_press(10,0);
    if(a[239] || a[95]!=2 || kz_word(a+188)!=1000 || a[243]!=144) exit(257);
    if(!kz_save_game(3) || !kz_prepare(3,0) || kz_staged.actor[id].data[94]!=2 ||
       kz_staged.actor[id].data[95]!=2) exit(258);
    memset(a+94,0,2);
    if(!kz_load_game(3) || a[94]!=2 || a[95]!=2) exit(259);
    a[239]=144;qa_cash(a,20);qa_town_press(10,0);
    if(kz_word(a+188)!=20 || a[239]!=144 || kz_word(a+70)!=1620) exit(260);
    fprintf(trace,"PASS request XP once at turn-in, including after reload\n");fflush(trace);
    fprintf(trace,"PASS Bram level gate, equipped item safety, wallet limit, reward and persisted requests in slot 3\n");fflush(trace);
}


// Exercise real PSHOP proximity and WSTATUS Items with an isolated board fixture.
static void qa_recruit_board(FILE *trace,int id) {
    unsigned char *a=main_character_data[id], *s=qa_window("WSTATUS");
    unsigned char *shop=kz_lookup((const KzByte*)"PSHOP\0\0\0",SDF_FILE_IS_RUN);
    unsigned char *w=kz_lookup((const KzByte*)"WSTATUS",SDF_FILE_IS_RUN);
    unsigned char *squire=kz_lookup((const KzByte*)"CSQUIRE",SDF_FILE_IS_RUN);
    if(!s || !shop || !w || !squire) exit(548);
    float pos[3];memcpy(pos,a,12);
    unsigned char *board=obj_spawn(PARTICLE,pos[0]+16.0f,pos[1],pos[2],shop,MAX_PARTICLE);
    if(!board) exit(549);
    s[23]=s[29]=s[43]=s[51]=s[69]=0;board[75]=14;
    player_device_inventory_toggle[0]=FALSE;
    fast_run_script(shop,FAST_FUNCTION_REFRESH,board);
    if(s[69]) exit(550);
    memcpy(board,pos,12);
    fast_run_script(shop,FAST_FUNCTION_REFRESH,board);
    if(!s[69]) exit(551);
    fast_run_script(w,FAST_FUNCTION_REFRESH,s);
    if(s[23] || !s[69]) exit(552);
    qa_cash(a,200);
    player_device_inventory_toggle[0]=TRUE;
    fast_run_script(w,FAST_FUNCTION_REFRESH,s);
    player_device_inventory_toggle[0]=FALSE;
    if(!s[23] || s[29]!=15 || !s[14] || kz_word(a+188)!=200) exit(553);
    qa_town_press(8,0);
    if(kz_word(a+188)) exit(554);
    int count=0;
    for(int i=0;i<MAX_CHARACTER;i++)
        if(main_character_on[i] && main_character_script_start[i]==squire &&
           kz_word(main_character_data[i]+76)==id) count++;
    if(count!=1) exit(555);
    obj_destroy(board);
    fprintf(trace,"PASS ground-level recruit board, explicit Items, native price 200 and player-owned Squire\n");fflush(trace);
}
