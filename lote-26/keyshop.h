// Test the route economy with the native pickup and merchant handlers.
// Coin particles and contacts are fixtures; no player money or keys are written.
static void qa_keyshop_pickup(int player){
    unsigned char *hero=main_character_data[player];
    unsigned char *script=kz_lookup((const KzByte*)"PCOIN\0\0",SDF_FILE_IS_RUN);
    float xyz[3];memcpy(xyz,hero,sizeof xyz);
    if(!script||kz_word(hero+188)!=0)exit(590);
    unsigned short owner=global_spawn_owner, target=(unsigned short)player;
    global_spawn_owner=MAX_CHARACTER;
    unsigned char *coin=obj_spawn(PARTICLE,xyz[0],xyz[1],xyz[2]+.15f,script,MAX_PARTICLE);
    global_spawn_owner=owner;
    if(!coin)exit(591);
    coin[51]=10;
    memcpy(coin+62,&target,sizeof target);
    coin[67]=EVENT_HIT_CHARACTER;
    fast_run_script(script,FAST_FUNCTION_EVENT,coin);
    if(kz_word(hero+188)!=10)exit(592);
}
static void qa_key_purchase(FILE *out,int player){
    int plan=qa_key_route(out,-1);
    unsigned char *actor=main_character_data[player],*s=qa_window("WSTATUS");
    int owned=actor[190],count=plan>owned ? plan-owned:0;
    if(!s || count>25 || plan>25 || !s[23])exit(527);
    int collected=0;
    if(kz_word(actor+188)||owned||count<1)exit(593);
    qa_town_press(9,0);
    if(actor[190]!=0 || kz_word(actor+188)!=0)exit(594);
    for(int i=0;i<count;i++){
        qa_keyshop_pickup(player);
        if(actor[190]!=owned+i)exit(595);
        collected+=10;
        qa_town_press(9,0);
        int coins=kz_word(actor+188);
        if(actor[190]!=owned+i+1 || coins!=0){
            fprintf(out,"KEYSHOP failed row=%d keys=%d money=%d\n",i,actor[190],coins);fflush(out);
            exit(528);
        }
    }
    qa_town_press(9,0);
    if(actor[190]!=owned+count || kz_word(actor+188)!=0)exit(529);
    fprintf(out,"KEYSHOP start=%d plan=%d fixture_coins_collected=%d bought=%d refused_at_zero=1\n",owned,plan,collected,count);
    fprintf(out,"PASS collect then buy: started at zero; native coin pickups=%d; keys=%d; wallet=0\n",count,count);fflush(out);
    // Leave keyboard selection through the normal inventory action. The
    // merchant panel should stay open until we actually walk away.
    unsigned char *script=kz_lookup((const KzByte*)"WSTATUS",SDF_FILE_IS_RUN);
    if(!script || !s[43] || !s[14])exit(553);
    player_device_inventory_toggle[0]=TRUE;
    fast_run_script(script,FAST_FUNCTION_REFRESH,s);
    player_device_inventory_toggle[0]=FALSE;
    if(s[43] || !player_device_controls_active[0] || !s[23])exit(554);
}
