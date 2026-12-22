// Standalone town profile. Use settled pickups with the engine's real RUN
// pointers, movement pass and collision events. No direct calls to pickup.
static unsigned char *qa_pickup(char *name,float *center,float dx,int item) {
    unsigned char *run=kz_loot_script(name);
    if(!run)exit(560);
    global_spawn_owner=MAX_CHARACTER;
    unsigned char *p=obj_spawn(PARTICLE,center[0]+dx,center[1],center[2]+.15f,run,MAX_PARTICLE);
    if(!p)exit(561);
    unsigned short flags=PART_SPIN_ON|PART_CHAR_COLLISION_ON|PART_SLOW_ON|PART_HIT_OWNER_ON;
    unsigned short life=1700;
    memset(p+24,0,12);memcpy(p+60,&flags,2);memcpy(p+52,&life,2);memset(p+54,0,2);
    if(!strcmp(name,"PDROP"))p[74]=item;
    if(!strcmp(name,"PCOIN"))p[51]=item;
    if(!strcmp(name,"PHEART"))p[79]=253;
    return p;
}
static void qa_utility(FILE *log,int id){
    float origin[3]={0};qa_ground(log,origin);
    qa_field_clear();
    local_player_character[0]=id;
    unsigned char *a=qa_field_spawn("CPLAYER",3,TEAM_GOOD,id,origin);
    a[73]=1;a[88]=20;a[94]=252;a[95]=4;a[80]=20;a[81]=0;a[82]=19;
    a[65]=a[66]=ACTION_STAND;
    memset(a+224,0,16);memset(a+170,0,2);memset(a+42,0,2);
    qa_field_pin(a,origin,0);qa_cash(a,0);
    fast_run_script(main_character_script_start[id],FAST_FUNCTION_MODELSETUP,a);
    character_bone_frame_all();
    KzLoot loot=kz_loot_sources();
    if(!loot.coins || !loot.drops || !loot.hearts)exit(562);
    unsigned char *coin=qa_pickup("PCOIN",origin,3.5f,10);
    unsigned char *heart=qa_pickup("PHEART",origin,-3.1f,0);
    unsigned char *item=qa_pickup("PDROP",origin,3.2f,34);
    unsigned char *ammo=qa_pickup("PDROP",origin,-3.4f,20);
    unsigned char *key=qa_pickup("PKEY",origin,-3.3f,0);
    const float out_of_range=KZ_COLLECTOR_RANGE+.1f;
    unsigned char *outside=qa_pickup("PCOIN",origin,out_of_range,1);
    // Directly verify the old cutoff is gone with settled real-game loot.
    unsigned char *farther=qa_pickup("PCOIN",origin,4.1f,1);
    float first,px;memcpy(&first,coin,4);
    a[88]=19;kz_collect(&loot,loot.coins,coin,kz_word(coin+60));
    if(memcmp(coin,&first,4))exit(563);
    a[88]=20;a[82]=20;
    qa_cash(a,1000);memset(a+224,34,16);
    unsigned char *objects[]={coin,heart,item,ammo,key,outside};
    unsigned char *scripts[]={loot.coins,loot.hearts,loot.drops,loot.drops,kz_loot_script("PKEY"),loot.coins};
    for(int j=0;j<6;j++){
        unsigned char *obj=objects[j];float was[2];memcpy(was,obj,8);
        kz_collect(&loot,scripts[j],obj,kz_word(obj+60));
        if(memcmp(was,obj,8))exit(564);
    }
    a[82]=19;qa_cash(a,0);memset(a+224,0,16);
    kz_collect(&loot,scripts[4],key,kz_word(key+60));
    kz_collect(&loot,loot.coins,outside,kz_word(outside+60));
    memcpy(&px,key,4);if(fabsf(px-origin[0]+3.3f)>.01f)exit(565);
    memcpy(&px,outside,4);if(fabsf(px-origin[0]-out_of_range)>.01f)exit(566);
    float farther_before;memcpy(&farther_before,farther,4);
    kz_collect(&loot,loot.coins,farther,kz_word(farther+60));
    memcpy(&px,farther,4);
    if(!(px<farther_before-.01f))exit(574);
    obj_destroy(farther);
    obj_destroy(key);obj_destroy(outside);
    // Active fuses are dangerous projectiles, never settled loot.
    float check;memcpy(&check,item,4);item[54]=1;
    kz_collect(&loot,loot.drops,item,kz_word(item+60));
    if(memcmp(item,&check,4))exit(573);
    item[54]=0;
    // A nearer party member has priority. A closed door blocks a pull.
    int other=(id+1)%MAX_CHARACTER;
    float nearby[3]={origin[0]+2.f,origin[1],origin[2]};
    unsigned char *b=qa_field_spawn("CPLAYER",0,TEAM_GOOD,other,nearby);
    local_player_character[1]=other;qa_field_pin(b,nearby,0);qa_cash(b,0);
    kz_collect(&loot,loot.coins,coin,kz_word(coin+60));
    if(memcmp(coin,&first,4))exit(567);
    local_player_character[1]=MAX_CHARACTER;
    b[104]|=MORE_FLAG_DOOR;b[66]=ACTION_STAND;
    kz_collect(&loot,loot.coins,coin,kz_word(coin+60));
    if(memcmp(coin,&first,4))exit(568);
    obj_destroy(b);
    fprintf(log,"PASS pickup limits, full wallet, bag and HP, team priority, keys, distance and closed door\n");fflush(log);
    for(int tick=0;tick<64;tick++){
        particle_update_all();main_game_frame++;
        if(tick==0){
            memcpy(&px,coin,4);
            fprintf(log,"PULL %.3f to %.3f hero=%.3f who=%.8s actor=%u next=%u team=%u\n",first,px,origin[0],main_character_script_name[id],id,local_player_character[0],a[78]);
            fflush(log);
            if(!(px<first && first-px<.09f))exit(569);
        }
    }
    int potion=0,rounds=0;
    for(int j=224;j<240;j++){potion+=a[j]==34;rounds+=a[j]==20;}
    fprintf(log,"COLLECTOR coins=%u hp=%u/20 potion=%d ammo=%d\n",kz_word(a+188),a[82],potion,rounds);fflush(log);
    if(kz_word(a+188)!=10 || a[82]!=20 || potion!=1 || rounds!=1)exit(570);

    // Compare effective damage with exactly the same equipment, then remove
    // the rig via the same release callback that put it on.
    a[88]=40;a[80]=a[82]=80;a[81]=0;
    int base[4]={0},loss[4]={0};
    const int types[]={DAMAGE_EDGE,DAMAGE_BASH,DAMAGE_FIRE,DAMAGE_ICE};
    const int bonus[]={4,4,2,0};
    for(int step=0;step<3;step++){
        if(step)qa_craft(log,a,5);
        if((a[95]&28)!=(step==1?20:step==2?0:4))exit(571);
        for(int hit=0;hit<2;hit++)fast_run_script(main_character_script_start[id],FAST_FUNCTION_DEFENSERATING,a);
        for(int j=0;j<4;j++){
            int defense=(signed char)a[97+types[j]];
            if(!step)base[j]=defense;
            int expected=step==1?bonus[j]:0;
            a[82]=80;a[81]=0;memset(a+170,0,2);
            damage_character(id,types[j],16,0,TEAM_MONSTER);
            int lost=80-a[82];
            if(!step)loss[j]=lost;
            fprintf(log,"PROTECTION phase=%d type=%d armor=%d hp_lost=%d\n",step,types[j],defense,lost);fflush(log);
            if(defense!=base[j]+expected || lost!=loss[j]-expected)exit(572);
        }
    }
    fprintf(log,"PASS Guardian edge bash fire, ice unchanged, no stacking, removed on second use\n");fflush(log);
}
