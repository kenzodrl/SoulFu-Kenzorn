static void qa_druid_select(unsigned id,float direction) {
    unsigned char *a=main_character_data[id];
    a[65]=a[66]=ACTION_STAND;
    kz_druid_u16put(a+60,kz_tame_u16(a+60)|CHAR_ON_GROUND);
    player_device_xy[0][0]=0.f;
    player_device_button_pressed[0][3]=1;
    kz_druid_input(0,id);
    main_game_frame+=KZ_SHAPE_HOLD;
    player_device_xy[0][0]=direction;
    kz_druid_input(0,id);
    if(!a[218] && direction && kz_druid_read(id,0)!=(direction<0?KZ_WOLF:KZ_SPIDER))exit(625);
    player_device_button_unpressed[0][3]=1;
    kz_druid_input(0,id);
    player_device_xy[0][0]=0.f;
}
static void qa_druid_forms(FILE *trace,unsigned id){
    unsigned char *a=main_character_data[id];
    const unsigned hp=a[82],armor=a[247],weapon=a[243],dex=a[87],mana=a[85];
    const int saved_def=(signed char)a[97];
    a[86]=13;
    qa_druid_select(id,1.f);
    if(a[218]!=KZ_HUMAN)exit(626);
    qa_druid_select(id,-1.f);
    if(a[218]!=KZ_WOLF || model_slot_get_ptr(a+256)!=kz_lookup((const KzByte*)"WUFFANIM",SDF_FILE_IS_RDY))exit(627);
    if(a[82]!=hp || a[247]!=armor || a[243]!=weapon || a[87]!=dex || a[85]!=mana || (signed char)a[97]!=saved_def+1)exit(628);
    // A neutral fixture with no defenses reveals the final damage passed to
    // the engine, including any accidental use of the enchanted human weapon.
    const float x=kz_tame_float(a),y=kz_tame_float(a+4),z=kz_tame_float(a+8);
    const float fwd=1.f,zero_f=0.f;
    memcpy(a+120,&fwd,4);memcpy(a+124,&zero_f,4);
    const unsigned foe=qa_tame_actor("CRAT",x+2.0f,y,z,TEAM_MONSTER);
    unsigned char *enemy=main_character_data[foe];
    memset(enemy+97,0,7);enemy[80]=99;enemy[82]=99;
    a[243]=136|2;
    if(!kz_druid_button(id,BUTTON_PRESS,1) || enemy[82]!=96 || a[243]!=(136|2))exit(633);
    a[243]=(unsigned char)weapon;
    obj_destroy(enemy);
    qa_image("druid-wolf.bmp");
    qa_druid_select(id,0.f);
    if(a[218]!=KZ_HUMAN)exit(629);
    a[86]=20;
    qa_druid_select(id,1.f);
    if(a[218]!=KZ_HUMAN)exit(630);
    main_game_frame+=KZ_SHAPE_RECOVER;
    qa_druid_select(id,1.f);
    if(a[218]!=KZ_SPIDER || model_slot_get_ptr(a+256)!=kz_lookup((const KzByte*)"TRANCH\0",SDF_FILE_IS_RDY))exit(631);
    a[65]=a[66]=ACTION_STAND;
    kz_druid_u16put(a+60,kz_tame_u16(a+60)|CHAR_ON_GROUND);
    if(!kz_druid_button(id,BUTTON_PRESS,2) || kz_tame_float(a+32)<.75f)exit(632);
    const float zero=0.f;
    memcpy(a+32,&zero,4);
    a[65]=a[66]=ACTION_STAND;
    qa_image("druid-spider.bmp");
    fprintf(trace,"PASS Wildshape Wuff and Tranch rigs, force gates, higher jump, defense, reversion and no heal\n");
    fflush(trace);
}
