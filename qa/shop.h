// A dedicated test profile uses the actual PSHOP contact event to open WSTATUS.
// No save writes. Only the triggering collision, inputs, balance and the number
// of free actor slots are supplied by the diagnostic executable.
static void qa_shop_open(FILE *trace,int id) {
    unsigned char *status=qa_window("WSTATUS");
    unsigned char *script=kz_lookup((const KzByte*)"PSHOP\0\0",SDF_FILE_IS_RUN);
    float xyz[3];
    memcpy(xyz,main_character_data[id],sizeof xyz);
    if(!script || !status || kz_word(status+220)!=id) exit(216);
    unsigned char *shop=obj_spawn(PARTICLE,xyz[0],xyz[1],xyz[2]+5.0f,script,MAX_PARTICLE);
    if(!shop) exit(217);
    status[52]=1; // Even the legacy mouse-shop preference must not auto-open.
    shop[75]=15; // SHOP_TYPE_PET
    memcpy(shop+62,&id,2);
    shop[67]=EVENT_HIT_CHARACTER;
    fast_run_script(script,FAST_FUNCTION_EVENT,shop);
    obj_destroy(shop);
    fprintf(trace,"SHOP open=%u pet=%u gem=%u prices=%u/%u\n",status[23],status[53],
            status[14],status[55]*10,status[54]*10);
    fflush(trace);
    if(!status[23] || !status[53] || status[14] || status[43] || status[54]!=20 || status[55]!=20) exit(218);
    unsigned char *panel=kz_lookup((const KzByte*)"WSTATUS",SDF_FILE_IS_RUN);
    if(!panel) exit(219);
    player_device_inventory_toggle[0]=TRUE;
    fast_run_script(panel,FAST_FUNCTION_REFRESH,status);
    player_device_inventory_toggle[0]=FALSE;
    if(!status[14] || !status[43] || status[44]!=8) exit(218);
    fprintf(trace,"PASS shop contact keeps panel closed even with legacy mouse setting, explicit Items opens it\n");
    fflush(trace);
}

static void qa_shop_buy(FILE *trace,int id) {
    unsigned char *status=qa_window("WSTATUS"), *hero=main_character_data[id];
    unsigned char *panel=kz_lookup((const KzByte*)"WSTATUS",SDF_FILE_IS_RUN);
    unsigned char *pet=kz_lookup((const KzByte*)"CKITTEN",SDF_FILE_IS_RUN);
    if(!status || !status[23] || !status[53] || !status[14] || !panel || !pet) exit(219);
    qa_image("shop.bmp");
    int capacity=main_unused_character_count;
    if(!capacity) exit(220);
    for(int kind=0;kind<2;kind++) {
        // Same selection in three conditions. The last purchase is exactly affordable.
        for(int trial=0;trial<3;trial++) {
            unsigned short balance=trial==0 ? 199 : 200;
            memcpy(hero+188,&balance,2);
            main_unused_character_count=trial==1 ? 0 : capacity;
            status[43]=1; // joy_mode
            status[44]=8+kind;
            player_device_button_pressed_copy[0][0]=TRUE;
            fast_run_script(panel,FAST_FUNCTION_REFRESH,status);
            player_device_button_pressed_copy[0][0]=FALSE;
            unsigned char *child=NULL;
            int found=0;
            for(int i=0;i<MAX_CHARACTER;i++) {
                if(main_character_on[i] && main_character_script_start[i]==pet &&
                   kz_word(main_character_data[i]+76)==id) {
                    child=main_character_data[i];
                    found++;
                }
            }
            int money=kz_word(hero+188);
            fprintf(trace,"SHOP %s %s balance %d -> %d owned=%d slots=%d\n",
                    kind?"Puppy":"Kitten",trial==0?"short":trial==1?"full":"buy",
                    balance,money,found,main_unused_character_count);
            fflush(trace);
            if(trial!=2) {
                if(money!=balance || found || main_unused_character_count!=(trial==1?0:capacity)) exit(221);
            } else {
                if(money || found!=1 || !child || child[78]!=hero[78] ||
                   child[73]!=1 || child[240]>>7!=kind || main_unused_character_count!=capacity-1) exit(222);
                obj_destroy(child);
                if(main_unused_character_count!=capacity) exit(223);
            }
            main_unused_character_count=capacity;
        }
    }
    fprintf(trace,"PASS both pet shop rows, insufficient funds, no free actor slot and exact debit on success\n");
    fflush(trace);
}
