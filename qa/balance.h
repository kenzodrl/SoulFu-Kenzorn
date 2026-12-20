// Test subjects are freshly spawned CPLAYER actors in the dedicated travel process.
static void qa_progression(FILE *trace, unsigned char *p, const char *name) {
    int id=(int)(((uintptr_t)p-(uintptr_t)main_character_data[0])/CHARACTER_SIZE);
    if(id<0 || id>=MAX_CHARACTER || p[80]<5 || !paying_customer) exit(224);
    p[73]=1; p[74]=0; memset(p+70,0,2); memset(p+89,0,5);
    experience_function_character(id,EXPERIENCE_GIVE,50,TRUE);
    int xp=kz_word(p+70), hp=p[82], resistance=(signed char)p[98];
    fprintf(trace,"BALANCE %s INT=%u first50=%d bashDef=%d hp=%d\n",name,p[88],xp,resistance,hp);
    fflush(trace);
    if(xp!=35+p[88]) exit(225);
    // Apply the same hit to every starting kit, leaving equipped defenses intact.
    damage_character(id,DAMAGE_BASH,3,0,TEAM_MONSTER);
    int loss=hp-p[82];
    int expected=resistance>3 ? 0 : resistance< -3 ? 6 : 3-resistance;
    fprintf(trace,"HIT %s actual=%d expected=%d\n",name,loss,expected);fflush(trace);
    if(loss!=expected || !p[82]) exit(226);
    for(int level=1;level<10;level++) {
        if(experience_function_character(id,EXPERIENCE_GET_NEEDED,1,TRUE)!=level_experience_needed[level]) exit(227);
        for(int k=89;k<94;k++) if(p[k]==255) exit(331);
        if(level==5){
            int start=kz_word(p+70);
            experience_function_character(id,EXPERIENCE_GIVE,50,TRUE);
            int earned=kz_word(p+70)-start;
            if(earned!=35+p[88]) exit(332);
            p[90]=255;
            experience_function_character(id,EXPERIENCE_GIVE,50,TRUE);
            if(kz_word(p+70)!=start+2*earned) exit(333);
            p[90]=0;
        }
        experience_function_character(id,EXPERIENCE_GIVE,10000,TRUE);
        if(p[73]!=level+1 || p[74]!=5*level || kz_word(p+70)!=level_experience_needed[level]) exit(228);
    }
    experience_function_character(id,EXPERIENCE_GIVE,30000,TRUE);
    if(p[73]!=10 || p[74]!=45 || kz_word(p+70)!=10000) exit(229);
    fprintf(trace,"PASS %s damage, progression 1-10, zero required badges, 45 points and cap\n",name);fflush(trace);
}

// A new Gnome via the class menu. XP awards, the stat button and the
// blueprint release are driven by the probe. Never assign INT directly.
static int qa_gnome_build(FILE *trace,int id,float *height) {
    unsigned char *hero=main_character_data[id], *window=qa_window("WSTATUS");
    unsigned char *status=kz_lookup((const KzByte*)"WSTATUS",SDF_FILE_IS_RUN);
    unsigned char *copter=kz_lookup((const KzByte*)"CCOPTER",SDF_FILE_IS_RUN);
    if(!window || !status || !copter || hero[204]!=3 || hero[73]!=1 || hero[225]!=7) exit(230);
    int initial=hero[88];
    fprintf(trace,"GNOME start=%d level=%d points=%d\n",initial,hero[73],hero[74]);fflush(trace);
    int grants=0;
    while(hero[88]<30 && grants<4) {
        experience_function_character(id,EXPERIENCE_GIVE,1000,TRUE);
        grants++;
        if(hero[74]!=5) exit(231);
        while(hero[74] && hero[88]<30) {
            int before=hero[88];
            window[13]=1;window[41]=255;
            fast_run_script(status,FAST_FUNCTION_REFRESH,window);
            if(hero[88]!=before+1) exit(232);
        }
    }
    window[13]=0;
    if(hero[88]!=30 || hero[73]!=4 || grants!=3 || hero[74]!=initial-15) exit(233);
    unsigned int seed=0;
    while(seed<max_random && random_table[seed]%20!=6) seed++;
    if(seed>=max_random) exit(234);
    next_random=seed;
    hero[199]=10;
    qa_wheel_target(id,8);
    hero[65]=hero[66]=ACTION_SPECIAL_11;
    global_item_index=7;
    fast_run_script(item_type_script[7],FAST_FUNCTION_UNPRESSED,hero);
    fprintf(trace,"GNOME level=%d int=%d unspent=%d d20=7\n",hero[73],hero[88],hero[74]);fflush(trace);
    for(int i=0;i<MAX_CHARACTER;i++) {
        unsigned char *vehicle=main_character_data[i];
        if(!main_character_on[i] || main_character_script_start[i]!=copter || kz_word(vehicle+76)!=id) continue;
        if(vehicle[82]!=12 || vehicle[80]!=12 || !(kz_word(vehicle+60)&CHAR_CAN_BE_MOUNTED)) exit(235);
        memcpy(height,vehicle+8,4);
        // Simulate a short fall onto the freshly made vehicle. The game's
        // normal collision path must select the saddle and call both scripts.
        float z=*height+vehicle[175]-.15f,descending=-.1f;
        memcpy(hero,vehicle,8);memcpy(hero+8,&z,4);memcpy(hero+32,&descending,4);
        memset(hero+166,0,2);memset(vehicle+166,0,2);
        character_collide_all();
        render_fill_temp_character_bone_number(model_slot_get_ptr(vehicle+256));
        int saddle=temp_character_bone_number[SADDLE_BONE];
        fprintf(trace,"BOARD rider=%d/%d mount=%d/%d bone=%d/%d flags=%u/%u\n",
            kz_word(vehicle+106),id,kz_word(hero+164),i,hero[64],saddle,kz_word(hero+60),kz_word(vehicle+60));
        fflush(trace);
        if(vehicle[78]!=hero[78] || kz_word(vehicle+106)!=id || kz_word(hero+164)!=i ||
           saddle==255 || hero[64]!=saddle || hero[65]!=ACTION_RIDE) exit(236);
        fprintf(trace,"PASS boarding by collision with correct saddle\n");fflush(trace);
        return i;
    }
    exit(237);
}

// Compare the actual IGONNE callback at equal DEX and identical ammunition.
// Keep the original inventory and class for the rest of the traversal probe.
static void qa_gonne(FILE *trace,int player) {
    unsigned char *hero=main_character_data[player],prior[CHARACTER_SIZE];
    unsigned short index=global_item_index, grip=weapon_setup_grip;
    memcpy(prior,hero,sizeof prior);
    if(!item_type_script[8]) exit(280);
    const unsigned char intelligence[]={15,30,35,50,50};
    const unsigned char dexterity[]={10,10,10,10,47};
    const unsigned char gnome_delay[]={64,53,48,48,0};
    for(int cls=0;cls<8;cls++) {
        for(int j=0;j<5;j++) {
            hero[204]=cls;hero[73]=10;hero[87]=dexterity[j];hero[88]=intelligence[j];
            hero[65]=hero[66]=ACTION_STAND;
            hero[196]=hero[197]=0;
            hero[224]=21; // ITEM_AMMO_9 triggers the long reload.
            hero[243]=8;
            global_item_index=8;
            weapon_setup_grip=MODEL_RIGHT_FILE;
            fast_run_script(item_type_script[8],FAST_FUNCTION_EVENT,hero);
            int delay=kz_word(hero+196);
            int expected=cls==3 ? gnome_delay[j] : (j==4 ? 5 : 64);
            if(cls==3 || cls==0) {
                fprintf(trace,"GONNE class=%d dex=%d int=%d delay=%d expected=%d\n",cls,dexterity[j],intelligence[j],delay,expected);
                fflush(trace);
            }
            if(hero[65]!=29 || delay!=expected) exit(281);
        }
    }
    memcpy(hero,prior,sizeof prior);
    global_item_index=index;
    weapon_setup_grip=grip;
    fprintf(trace,"PASS 40 Gonne reload checks across eight classes at level 10\n");fflush(trace);
}
