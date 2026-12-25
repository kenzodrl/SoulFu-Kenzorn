/* Private native QA, no runtime instrumentation in production.
   All effects come from exact user-provided WAVs, not synthesized in QA. */
static void sf_boss_sfx_assets(const char *path) {
    const char *names[]={"FROGCROK","FROGSPIT","FROGSPLH","GOLSTOMP","JAGROAR","JAGBITE","JAGLEAP","JAGDEATH","GOLWAKE","GOLSLAM","GOLSWEEP","GOLCRUMB"};
    const unsigned expected[]={14333,12128,23153,39690,38588,12128,24255,39690,40793,16538,20948,42998};
    FILE *f=fopen(path,"w");if(!f)sf_fail("cannot write sound report",path);
    master_sfx_volume=255;
    for(int i=0;i<12;i++){
        unsigned char *raw=sf_find((char*)names[i],SDF_FILE_IS_RAW);
        unsigned samples=*(unsigned int*)raw;
        if(samples+4<expected[i]||samples>expected[i]+4)sf_fail("decoded RAW duration changed",names[i]);
        unsigned peak=0;long long squares=0;signed short *pcm=(signed short*)(raw+4);
        for(unsigned t=0;t<samples;t++){int v=pcm[t];unsigned a=v<0?-v:v;if(a>peak)peak=a;squares+=(long long)v*v;}
        if(peak<2000||peak>=32767||squares==0)sf_fail("decoded RAW silent/clipped",names[i]);
        fprintf(f,"%s RAW %u samples %.5fs peak %u rms %.2f\n",names[i],samples,samples/22050.f,peak,sqrt((double)squares/samples));
    }
    fclose(f);
}

/* Basic Jaguar combat fixtures use actual native actor, AI and physics.
   Party size includes the four local player slots. No attack frames forced. */
static void sf_boss_sfx_jag(int party,int kind,int evade,const char *path){
    unsigned char *heroes[4]={NULL,NULL,NULL,NULL};
    if(party!=1&&party!=2&&party!=4)sf_fail("invalid party","jag sfx");
    sf_jag_setup(kind==1?1:2);
    heroes[0]=sf_jhero;
    for(int k=1;k<party;k++){
        const float ys[]={0,1.7f,-1.7f,2.8f};
        heroes[k]=sf_jag_hero((kind==1?4.f:8.f)+(k==3?1.1f:0.f),ys[k],TEAM_GOOD);
    }
    sf_jother=party>1?heroes[1]:NULL;sf_jag_set_locals();
    for(int k=2;k<party;k++){unsigned ix=sf_hazard_index(heroes[k]);local_player_character[k]=ix;main_character_reserve_on[ix]=TRUE;player_device_type[k]=PLAYER_DEVICE_KEYBOARD;}
    character_bone_frame_all();
    if(kind==1){
        sf_jag_wait(1,60);
        if(evade){sf_tick(9);sf_jag_place(heroes[0],12,2);}
        sf_jag_wait(4,20);
    }else{
        sf_jag_wait(2,100);
        if(evade)sf_jag_place(heroes[0],8,9);
        sf_jag_wait(3,50);sf_jag_wait(4,70);
    }
    int damaged=0;
    for(int k=0;k<party;k++)if(heroes[k][82]<60)damaged++;
    if((evade&&damaged)||(!evade&&damaged<1)||(kind==1&&damaged>1))sf_fail("actual damage mismatch","jag sfx");
    int hps[4]={0,0,0,0};for(int k=0;k<party;k++)hps[k]=heroes[k][82];
    sf_tick(10);
    for(int k=0;k<party;k++)if(heroes[k][82]!=hps[k])sf_fail("repeated damage","jag sfx");
    FILE *f=fopen(path,"w");if(!f)sf_fail("cannot write jag proof",path);
    fprintf(f,"PASS party=%d attack=%d evade=%d damaged=%d; native recovery latch and no repeated HP loss\n",party,kind,evade,damaged);fclose(f);
    sf_jhero=sf_jother=NULL;sf_jag_set_locals();
}

/* The wake cue must occur only on a successful third deposit, not on a
   live awakened save/load or CDOOR reentry, nor repeated after defeat. */
static void sf_boss_sfx_resume(int party,const char *path){
    sf_boss_stage(party,0);
    sf_core_safe_heroes(0,-18);
    sf_core_save_restore(11);
    sf_core_room(0);sf_core_room(3);sf_core_safe_heroes(0,-18);
    unsigned char *boss=sf_core_find("CJROOTBS",-1);
    if(!boss||boss[78]!=TEAM_MONSTER||boss[65]==ACTION_EXTRA||kz_forest_quest.awakened!=1)sf_fail("awakened guardian not restored","sfx resume");
    sf_tick(6);
    global_attacker=local_player_character[0];global_attack_spin=32768;
    damage_character(sf_hazard_index(boss),DAMAGE_BASH,255,0,TEAM_GOOD);
    if(boss[82]||boss[207]!=9||kz_forest_read(6,0))sf_fail("bad collapse start","sfx resume");
    sf_core_safe_heroes(0,-18);sf_tick(120);
    if(kz_forest_quest.awakened!=2||!kz_forest_read(6,0))sf_fail("missing terminal guardian reward","sfx resume");
    sf_core_save_restore(11);sf_core_room(0);sf_core_room(3);sf_tick(12);
    if(kz_forest_actor_count("CJROOTBS",-1)||!kz_forest_read(6,0))sf_fail("defeat not preserved","sfx resume");
    FILE *f=fopen(path,"w");if(!f)sf_fail("cannot write resume proof",path);
    fprintf(f,"PASS party=%d actual three altar deposits, active save/load and native reentry; terminal defeat save/load and no respawn\n",party);fclose(f);
}
