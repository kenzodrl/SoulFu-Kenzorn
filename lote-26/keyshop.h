// Prepare for the original shortest route using the same interface that sells
// keys to a player. The only subsidy here is a known starting coin balance.
static void qa_key_purchase(FILE *out,int player){
    int plan=qa_key_route(out,-1);
    unsigned char *actor=main_character_data[player],*s=qa_window("WSTATUS");
    int owned=actor[190],count=plan>owned ? plan-owned:0;
    if(!s || count>25 || plan>25 || !s[23])exit(527);
    int supplied=10*count;
    qa_cash(actor,supplied);
    for(int i=0;i<count;i++){
        qa_town_press(9,0);
        int coins=kz_word(actor+188);
        if(actor[190]!=owned+i+1 || coins!=supplied-10*(i+1)){
            fprintf(out,"KEYSHOP failed row=%d keys=%d money=%d\n",i,actor[190],coins);fflush(out);
            exit(528);
        }
    }
    qa_town_press(9,0);
    if(actor[190]!=owned+count || kz_word(actor+188)!=0)exit(529);
    fprintf(out,"KEYSHOP start=%d plan=%d coins=%d bought=%d refused_at_zero=1\n",owned,plan,supplied,count);fflush(out);
    // Leave keyboard selection through the normal inventory action. The
    // merchant panel should stay open until we actually walk away.
    unsigned char *script=kz_lookup((const KzByte*)"WSTATUS",SDF_FILE_IS_RUN);
    if(!script || !s[43] || !s[14])exit(553);
    player_device_inventory_toggle[0]=TRUE;
    fast_run_script(script,FAST_FUNCTION_REFRESH,s);
    player_device_inventory_toggle[0]=FALSE;
    if(s[43] || !player_device_controls_active[0] || !s[23])exit(554);
}
