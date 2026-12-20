// Test-only callbacks. Use the real item registry and book renderer.
static int qa_books(FILE *trace,unsigned char *hero) {
    static int which=0,step=0,wait=0;
    static const char *titles[]={"GUIDE","SPELLS","BEASTS","ARMS","ROGUE"};
    static const int pages[]={25,15,21,12,4};
    unsigned char *book=qa_window("WBOOK");
    if(++wait>150) exit(181);
    if(step==0){
        if(book) exit(182);
        unsigned short previous=global_item_index;
        int item=40+which;
        global_item_index=item;
        if(!item_get_type_name(item) || !strstr((const char *)NAME_STRING,titles[which])) exit(183);
        fprintf(trace,"READ item=%d name=%s\n",item,NAME_STRING); fflush(trace);
        fast_run_script(item_type_script[item],FAST_FUNCTION_EVENT,hero);
        global_item_index=previous;
        step=1;
    }else if(step==1 && book && kz_word(book+18)) {
        fprintf(trace,"READ pages=%u expected=%d\n",kz_word(book+18),pages[which]); fflush(trace);
        if(kz_word(book+18)!=pages[which]) exit(184);
        // Advance to the first double page through the native page animation.
        book[16]=1; book[17]=0;
        step=2;
    }else if(step==2 && book && kz_word(book+12)==32 && !kz_word(book+16)){
        step=3;
    }else if(step==3 && book){
        if(which==0) qa_image("guide.bmp");
        if(which==1) qa_image("spells.bmp");
        if(which<2) {
            // Render late chapters without simulating seven more turns.
            unsigned short turn=which==0 ? 320 : 224;
            memcpy(book+12,&turn,2);
            step=4;
        } else {
            book[20]=255;
            step=6;
        }
    }else if(step==4 && book) {
        step=5;
    }else if(step==5 && book) {
        if(kz_word(book+12)!=(which==0 ? 320 : 224)) exit(279);
        qa_image(which==0 ? "gnome-guide.bmp" : "spell-costs.bmp");
        fprintf(trace,"PASS rendered %s late chapter index %u\n",titles[which],kz_word(book+12)>>4);
        book[20]=255;
        step=6;
    }else if(step==6 && !book) {
        step=0; wait=0;
        if(++which==5) {
            fprintf(trace,"PASS 5 books identify, open, turn pages and close\n"); fflush(trace);
            return 1;
        }
    }
    return 0;
}

// Keep the profile untouched. Temporarily give a loaded player the G'nome
// class and Tinker inputs. Choose a successful table roll for both checks.
static void qa_tinker(FILE *trace,int player) {
    unsigned char *hero=main_character_data[player], prior[CHARACTER_SIZE];
    unsigned char *copter=kz_lookup((const KzByte*)"CCOPTER",SDF_FILE_IS_RUN);
    unsigned int seed=0;
    while(seed<max_random && (random_table[seed]%20)>=5) seed++;
    if(seed>=max_random || !copter || !item_type_script[7]) exit(185);
    memcpy(prior,hero,sizeof prior);
    unsigned short index=global_item_index, rng=next_random;
    for(int intelligence=29;intelligence<=30;intelligence++){
        hero[204]=3; hero[88]=intelligence; hero[199]=8|2;
        qa_wheel_target(player,8);
        hero[65]=hero[66]=ACTION_SPECIAL_11;
        global_item_index=7;
        next_random=seed;
        fast_run_script(item_type_script[7],FAST_FUNCTION_UNPRESSED,hero);
        unsigned char *vehicle=NULL;
        for(int i=0;i<MAX_CHARACTER;i++)
            if(main_character_on[i] && main_character_script_start[i]==copter &&
               kz_word(main_character_data[i]+76)==player) vehicle=main_character_data[i];
        fprintf(trace,"TINKER int=%d axis=10 d20=%d copter=%d\n",intelligence,(random_table[seed]%20)+1,vehicle!=NULL);
        fflush(trace);
        if(intelligence==29 && vehicle) exit(186);
        if(intelligence==30){
            if(!vehicle || !(kz_word(vehicle+60)&CHAR_CAN_BE_MOUNTED)) exit(187);
            memcpy(vehicle+106,&player,2);
            qa_event(vehicle,FAST_FUNCTION_EVENT,EVENT_MOUNTED);
            if(vehicle[78]!=hero[78] || kz_word(vehicle+176)) exit(188);
            memset(vehicle+106,255,2);
            vehicle[207]=50;
            qa_event(vehicle,FAST_FUNCTION_EVENT,EVENT_DISMOUNTED);
            if(vehicle[78]!=TEAM_NEUTRAL || vehicle[207] || kz_word(vehicle+62)<MAX_CHARACTER) exit(189);
        }
    }
    memcpy(hero,prior,sizeof prior);
    next_random=rng; global_item_index=index;
    fprintf(trace,"PASS Tinker Copter threshold, successful roll, mount and dismount\n"); fflush(trace);
}
