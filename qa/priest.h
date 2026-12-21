// Real spell callbacks in a separate disposable game process, never in the portable build.
static void qa_priest_foundation(FILE *trace,int id) {
    unsigned char *a=main_character_data[id], *s=qa_window("WSTATUS");
    unsigned char *hero=kz_lookup((const KzByte*)"CPLAYER\0",SDF_FILE_IS_RUN);
    if(!hero || !s)exit(641);
    global_spawn_class=2;global_spawn_team=TEAM_GOOD;
    unsigned char *fresh=obj_spawn(CHARACTER,0,0,20,hero,MAX_CHARACTER);
    if(!fresh || fresh[204]!=2 || fresh[83]!=6 || fresh[84] || fresh[85]!=6 || fresh[225]!=KZ_PRIEST_RITE || fresh[230]!=4)exit(642);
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

    // Real compiled Rite callbacks; use the real local owner/room binding.
    int p=-1;
    for(int t=0;t<MAX_LOCAL_PLAYER;t++)if(local_player_character[t]==id){p=t;break;}
    if(p<0 || !item_type_script[KZ_PRIEST_RITE])exit(649);
    kz_priest_sync(p,id,1);
    kz_priest_casting[p]=1;
    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,a);
    fprintf(trace,"PRIEST_BOLT mana=%u action=%u\n",a[85],a[65]);fflush(trace);
    if(a[85]!=19 || a[84])exit(650);
    a[65]=1;a[66]=1;
    kz_priest_casting[p]=2;
    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,a);
    fprintf(trace,"PRIEST_SANCTUARY mana=%u action=%u\n",a[85],a[65]);fflush(trace);
    if(a[85]!=17 || a[84])exit(651);
    a[65]=1;a[66]=1;
    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,a);
    if(a[85]!=17 || a[84])exit(652);
    kz_priest_casting[p]=0;
    fprintf(trace,"PASS Priest starter Rites reserve mana only for a successful cast, no duplicate Sanctuary\n");fflush(trace);

    // Verify the equipped gesture path against the real native input adapter.
    unsigned char olddev=player_device_type[p], oldeq=a[244];
    int oldpause=pause_active,oldinventory=player_device_inventory_toggle[p];
    pause_active=0;player_device_inventory_toggle[p]=0;
    unsigned short oldmount;
    memcpy(&oldmount,a+164,2);
    unsigned short no_mount=MAX_CHARACTER;
    memcpy(a+164,&no_mount,2);
    player_device_type[p]=PLAYER_DEVICE_KEYBOARD;
    a[244]=KZ_PRIEST_RITE; a[65]=ACTION_STAND; a[66]=ACTION_STAND;
    player_device_button_pressed[p][2]=1;
    kz_priest_input(p,a);
    if(kz_priest_state[p].phase!=KZ_PRIEST_PENDING || a[85]!=17)exit(653);
    kz_priest_state[p].pressed=main_game_frame-KZ_PRIEST_HOLD_FRAMES;
    kz_priest_input(p,a);
    if(kz_priest_state[p].phase!=KZ_PRIEST_OPEN || kz_priest_read(id,0)<0)exit(654);
    kz_priest_state[p].hover=3;
    player_device_button_unpressed[p][2]=1;
    kz_priest_input(p,a);
    if(kz_priest_state[p].selected!=3 || a[85]!=17 || kz_priest_state[p].phase)exit(655);
    player_device_button_pressed[p][2]=player_device_button_unpressed[p][2]=1;
    kz_priest_input(p,a);
    fprintf(trace,"PRIEST_WARD_GESTURE slot=%d mana=%u charges=%u\n",kz_priest_state[p].selected,a[85],kz_priest_buffs[id].ward_left);fflush(trace);
    if(a[85]!=15 || kz_priest_buffs[id].ward_left!=3)exit(656);
    pause_active=oldpause;player_device_inventory_toggle[p]=oldinventory;
    player_device_type[p]=olddev;
    a[244]=oldeq;
    memcpy(a+164,&oldmount,2);

    // Cleanse works at full HP and spends no mana without a valid poison target.
    a[82]=a[80]; a[81]=0;
    unsigned short poison=500;
    memcpy(a+40,&poison,2);
    kz_priest_casting[p]=4;
    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,a);
    memcpy(&poison,a+40,2);
    fprintf(trace,"PRIEST_CLEANSE hp=%u max=%u poison=%u mana=%u\n",a[82],a[80],poison,a[85]);fflush(trace);
    if(poison || a[82]!=a[80] || a[85]!=14)exit(657);
    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,a);
    if(a[85]!=14)exit(658);

    // Real damage path must consume one Ward charge per hit. The fourth
    // strike costs full damage; an adjacent hostile player actor is a fixture.
    float ax,ay,az;
    memcpy(&ax,a,4);memcpy(&ay,a+4,4);memcpy(&az,a+8,4);
    global_spawn_class=0;global_spawn_team=TEAM_MONSTER;
    unsigned char *enemy=obj_spawn(CHARACTER,ax+2,ay,az,hero,MAX_CHARACTER);
    if(!enemy)exit(659);
    int enemy_id=(int)((enemy-main_character_data[0])/CHARACTER_SIZE);
    a[80]=50;a[82]=50;a[81]=0;a[97+DAMAGE_BASH]=0;
    const int afterhits[]={48,46,44,37};
    for(int t=0;t<4;t++){
        global_attacker=(unsigned short)enemy_id;
        current_object_data=enemy;
        damage_character((unsigned short)id,DAMAGE_BASH,7,0,TEAM_MONSTER);
        if(a[82]!=afterhits[t])exit(660);
    }
    fprintf(trace,"PRIEST_WARD_DAMAGE hp=%u charges=%u\n",a[82],kz_priest_buffs[id].ward_left);fflush(trace);
    if(kz_priest_buffs[id].ward_left)exit(661);

    // Consecration cannot fire below level 8 even with the INT requirement met.
    a[73]=7;a[85]=20;a[65]=ACTION_STAND;a[66]=ACTION_STAND;
    kz_priest_casting[p]=6;
    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,a);
    if(a[85]!=20)exit(662);
    a[73]=8;
    memcpy(enemy,a,12);
    float next=ax+2.f;memcpy(enemy,&next,4);
    enemy[78]=TEAM_MONSTER;enemy[80]=30;enemy[81]=0;enemy[82]=30;enemy[97+DAMAGE_BASH]=0;
    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,a);
    fprintf(trace,"PRIEST_AREA enemy_hp=%u own_hp=%u mana=%u\n",enemy[82],a[82],a[85]);fflush(trace);
    if(enemy[82]!=26 || a[82]!=37 || a[85]!=16)exit(663);
    kz_priest_casting[p]=0;
    obj_destroy(enemy);
    fprintf(trace,"PASS Priest support gestures, Ward absorption, Cleanse and late-game Consecration\n");fflush(trace);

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
