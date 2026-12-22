static unsigned qa_tame_actor(const char *script,float x,float y,float z,unsigned team) {
    unsigned char *run=kz_lookup((const KzByte*)script,SDF_FILE_IS_RUN);
    if(!run)exit(601);
    global_spawn_owner=MAX_CHARACTER;global_spawn_subtype=0;
    unsigned char *c=obj_spawn(CHARACTER,x,y,z,run,MAX_CHARACTER);
    if(!c)exit(602);
    unsigned i;
    for(i=0;i<MAX_CHARACTER && main_character_data[i]!=c;i++){}
    if(i==MAX_CHARACTER)exit(603);
    c[78]=team;c[65]=ACTION_STAND;
    if(strcmp(script,"CPLAYER"))c[240]&=63;
    kz_tame_put16(c+62,65535);
    return i;
}

static void qa_tame_press(unsigned p,unsigned actor) {
    float x=player_device_xy[p][0],y=player_device_xy[p][1];
    player_device_xy[p][0]=player_device_xy[p][1]=0;
    player_device_button_pressed[p][3]=1;
    kz_tame_input(p,actor);
    // Hold-to-aim, then release to begin the actual channel.
    player_device_button_unpressed[p][3]=1;
    kz_tame_input(p,actor);
    player_device_xy[p][0]=x;player_device_xy[p][1]=y;
}
static void qa_tame_unpress(unsigned p,unsigned actor) {
    player_device_button_unpressed[p][3]=1;
    kz_tame_input(p,actor);
}

static void qa_tame_fixture(FILE *trace,unsigned player) {
    unsigned char *a=main_character_data[player];
    const float x=kz_tame_float(a),y=kz_tame_float(a+4),z=kz_tame_float(a+8)+1.5f;
    const float unity=1.f, zero=0.f;
    memcpy(a+8,&z,4);
    memcpy(a+120,&unity,4);memcpy(a+124,&zero,4);
    a[65]=ACTION_STAND;a[78]=TEAM_GOOD;a[204]=KZ_ELF_CLASS;
    a[73]=1;a[87]=10;a[245]=KZ_TAME_ITEM;
    player_device_controls_active[0]=1; player_device_type[0]=PLAYER_DEVICE_KEYBOARD;
    player_device_inventory_toggle[0]=0;
    kz_tame_input(0,player);
    const unsigned tougher=qa_tame_actor("CTRANCH",x+.9f,y,z,TEAM_EVIL);
    const unsigned outsider=qa_tame_actor("CPLAYER",x+1.1f,y,z,TEAM_MONSTER);
    const unsigned wuff=qa_tame_actor("CRAT",x+1.4f,y,z,TEAM_MONSTER);
    unsigned char *w=main_character_data[wuff];
    const unsigned char full=w[80];
    if(!full || w[82]!=full || !kz_tame_check(0,kz_tame_id(player),kz_tame_id(wuff),1) ||
       kz_tame_check(0,kz_tame_id(player),kz_tame_id(tougher),1) ||
       kz_tame_check(0,kz_tame_id(player),kz_tame_id(outsider),1))exit(604);
    const unsigned far_rat=qa_tame_actor("CRAT",x+3.5f,y,z,TEAM_EVIL);
    // A hostile animal on either faction is eligible; neutral and allied animals are never eligible.
    unsigned char *candidate=main_character_data[far_rat];
    if(!kz_tame_check(0,kz_tame_id(player),kz_tame_id(far_rat),1))exit(739);
    candidate[78]=TEAM_NEUTRAL;
    if(kz_tame_check(0,kz_tame_id(player),kz_tame_id(far_rat),1))exit(739);
    candidate[78]=TEAM_GOOD;
    if(kz_tame_check(0,kz_tame_id(player),kz_tame_id(far_rat),1))exit(739);
    candidate[78]=TEAM_EVIL;
    fprintf(trace,"PASS Tame: both enemy factions eligible, friendly and neutral animals excluded\n");fflush(trace);
    float oldcamera[2]={map_side_xy[0],map_side_xy[1]};
    float oldaxis[2]={player_device_xy[0][0],player_device_xy[0][1]};
    map_side_xy[0]=1;map_side_xy[1]=0;
    player_device_xy[0][0]=1;player_device_xy[0][1]=0;
    player_device_button_pressed[0][3]=1;kz_tame_input(0,player);
    if(kz_tame_players[0].hold.active || kz_aims[0].kind!=KZ_AIM_TAME)exit(738);
    for(int i=0;i<4;i++)kz_tame_input(0,player);
    player_device_xy[0][0]=0;player_device_button_unpressed[0][3]=1;kz_tame_input(0,player);
    if(!kz_tame_players[0].hold.active || kz_tame_players[0].hold.target.slot!=far_rat ||
       !kz_tame_hesitate(far_rat) || kz_tame_hesitate(wuff))exit(738);
    // Cancel without capturing, restore exact fixture conditions.
    kz_tame_stop(kz_tame_players);obj_destroy(main_character_data[far_rat]);
    map_side_xy[0]=oldcamera[0];map_side_xy[1]=oldcamera[1];
    player_device_xy[0][0]=oldaxis[0];player_device_xy[0][1]=oldaxis[1];
    fprintf(trace,"PASS Elf cursor: steer past nearer animal; release channels selected animal only\n");fflush(trace);
    qa_tame_press(0,player);
    if(!kz_tame_players[0].hold.active || kz_tame_players[0].hold.target.slot!=wuff ||
       !kz_tame_hesitate(wuff) || kz_tame_hesitate(tougher))exit(605);
    ++kz_tame_damage_serial[wuff];
    kz_tame_input(0,player);
    if(kz_tame_players[0].hold.active || kz_tame_hesitate(wuff) || w[78]!=TEAM_MONSTER)exit(606);
    qa_tame_unpress(0,player);
    main_game_frame+=KZ_TAME_RETRY+1;
    qa_tame_press(0,player);
    main_game_frame+=KZ_TAME_HOLD;
    kz_tame_input(0,player);
    if(!kz_tame_owned(kz_tame_players) || w[82]!=full ||
       w[78]!=TEAM_GOOD || kz_tame_u16(w+76)!=player)exit(607);
    qa_tame_unpress(0,player);
    const unsigned prev_dex=w[87];
    a[87]=40;a[73]=8;
    kz_tame_input(0,player);
    if(w[87]<=prev_dex)exit(608);
    qa_tame_press(0,player);
    if(!kz_tame_players[0].hold.active || kz_tame_players[0].hold.target.slot!=tougher)exit(609);
    main_game_frame+=KZ_TAME_HOLD;
    kz_tame_input(0,player);
    if(kz_tame_players[0].companion.slot!=wuff || !kz_tame_players[0].offer.active ||
       main_character_data[tougher][78]!=TEAM_EVIL)exit(610);
    qa_tame_unpress(0,player);
    qa_tame_press(0,player);
    main_game_frame+=KZ_TAME_HOLD;
    kz_tame_input(0,player);
    if(kz_tame_players[0].companion.slot!=tougher || !w[82] || w[78]!=TEAM_NEUTRAL)exit(611);
    qa_tame_unpress(0,player);
    const unsigned porc=qa_tame_actor("CPORC",x+1.25f,y,z,TEAM_MONSTER);
    const unsigned queen=qa_tame_actor("CTRANCH",x+1.25f,y,z,TEAM_MONSTER);
    main_character_data[queen][240]|=192;
    if(kz_tame_rank(porc)!=KZ_TAME_NONE || kz_tame_rank(queen)!=KZ_TAME_NONE)exit(618);
    for(unsigned bow=56;bow<64;bow++)
        if(item_type_str[bow] || item_type_dex[bow]!=(bow<60?10:20))exit(619);
    if(item_type_str[134] || item_type_dex[134]!=40)exit(620);
    fprintf(trace,"PASS Elf bows: Bow 10, Long Bow 20, Wildwood 40 DEX without STR\n");
    fprintf(trace,"PASS Elf Tame targets: full-health rat accepted, Porc and Spider Queen rejected\n");
    const int old_local=local_player_character[1];
    global_spawn_class=KZ_ELF_CLASS;
    global_spawn_team=TEAM_GOOD;
    const unsigned second=qa_tame_actor("CPLAYER",x,y+1,z,TEAM_GOOD);
    unsigned char *b=main_character_data[second];
    const int saved_device=player_device_type[1];
    unsigned char *tame_icon=kz_lookup((const KzByte*)"=ITAME\0",SDF_FILE_IS_RGB);
    fprintf(trace,"TAME_LOADOUT class=%u special2=%u fourth=%u fifth=%u icon=%u registered=%u\n",
            b[204],b[245],b[228],b[229],tame_icon!=NULL,tame_icon && item_type_icon[KZ_TAME_ITEM]==tame_icon);
    fflush(trace);
    if(b[204]!=KZ_ELF_CLASS || b[245]!=KZ_TAME_ITEM || b[228]!=2 || b[229]!=0 ||
       !tame_icon || item_type_icon[KZ_TAME_ITEM]!=tame_icon)exit(612);
    b[73]=1; b[87]=10;
    memcpy(b+120,&unity,4);memcpy(b+124,&zero,4);
    local_player_character[1]=second;
    player_device_controls_active[1]=1;player_device_type[1]=PLAYER_DEVICE_KEYBOARD;
    player_device_inventory_toggle[1]=0;
    unsigned char *wild_icon=kz_lookup((const KzByte*)"=IWILD\0",SDF_FILE_IS_RGB);
    if(!wild_icon || item_type_icon[134]!=wild_icon || item_type_script[KZ_TAME_ITEM]==item_type_script[134])exit(617);
    const unsigned partner=qa_tame_actor("CWUFF",x+1.5f,y+1,z,TEAM_MONSTER);
    qa_tame_press(1,second);
    if(!kz_tame_players[1].hold.active || kz_tame_players[0].hold.active)exit(613);
    qa_tame_press(0,player);
    if(kz_tame_players[0].hold.active)exit(614);
    main_game_frame+=KZ_TAME_HOLD;
    kz_tame_input(1,second);
    if(kz_tame_players[1].companion.slot!=partner || kz_tame_players[0].companion.slot!=tougher ||
       kz_tame_u16(main_character_data[partner]+76)!=second)exit(615);
    qa_tame_unpress(1,second);
    const int room=map_current_room;
    const int dest=qa_passage(trace,player,-1);
    if(dest==room || !kz_tame_owned(kz_tame_players) || !kz_tame_owned(kz_tame_players+1))exit(616);
    local_player_character[1]=old_local;
    player_device_type[1]=saved_device;
    fprintf(trace,"PASS Elf Tame party: independent bonds and standard door transit\n");fflush(trace);
    fprintf(trace,"PASS Elf Tame live: full health, attack hesitation, damage interrupt, rank gates, growth and peaceful replacement\n");
    fflush(trace);
}
