/* Private native QA for the user-provided first monster sound pack.
   Compile into sfpreview only; no production instrumentation. */
static void sf_sfx_assets(const char *path) {
    const char *names[]={"FROGCROK","FROGSPIT","FROGSPLH","GOLSTOMP"};
    const unsigned expected[]={14333,12128,23153,39690};
    FILE *f=fopen(path,"w"); if(!f)sf_fail("cannot write sound report",path);
    master_sfx_volume=255;
    for(int i=0;i<4;i++){
        unsigned char *raw=sf_find((char*)names[i],SDF_FILE_IS_RAW);
        unsigned samples=*(unsigned int*)raw;
        if(samples+4<expected[i] || samples>expected[i]+4)sf_fail("decoded RAW duration changed",names[i]);
        unsigned peak=0;
        long long squares=0; signed short *pcm=(signed short*)(raw+4);
        for(unsigned t=0;t<samples;t++){int v=pcm[t];unsigned a=v<0?-v:v;if(a>peak)peak=a;squares+=(long long)v*v;}
        if(peak<2000 || peak>=32768 || squares==0)sf_fail("decoded RAW silent/clipped",names[i]);
        fprintf(f,"%s RAW %u samples %.5fs peak %u rms %.2f\n",names[i],samples,samples/22050.f,peak,sqrt((double)squares/samples));
    }
    fclose(f);
}

static void sf_sfx_frog_trial(int mode,const char *path){
    int setup=mode==2||mode==7?0:mode;
    sf_frog_setup(setup);
    if(mode==2){
        /* Stage an unobstructed fixed-line miss. This relocates only the test hero;
           the native projectile is emitted, collides and expires normally. */
        sf_frog_steps(5);
        sf_frog_hold(sf_frog_hero[0],7,4.4f);
        sf_frog_steps(76);
    }else if(mode==7){
        /* Native lethal damage during the telegraph; no projectile may launch. */
        sf_frog_steps(5);
        global_attacker=local_player_character[0];
        global_attack_spin=32768;
        damage_character(sf_hazard_index(sf_frog_actor_ptr),DAMAGE_BASH,250,0,TEAM_GOOD);
        if(sf_frog_actor_ptr[82])sf_fail("frog did not receive lethal hit","sfx frog");
        sf_tick(76);
    }else{
        sf_frog_steps(mode==6?51:81);
    }
    unsigned hp=sf_frog_hero[0][82],poison=kz_tame_u16(sf_frog_hero[0]+40);
    if(sf_hazard_particles("PJGFSPIT"))sf_fail("projectile did not terminate","sfx frog");
    if(mode==2||mode==6||mode==7){
        if(hp!=50||poison)sf_fail("evaded/interrupted frog inflicted damage","sfx frog");
        if(sf_frog_shots!=(mode==2?1:0))sf_fail("evaded/interrupted wrong release count","sfx frog");
    }else{
        if(hp!=47||poison==0||sf_frog_shots!=1||sf_frog_peak!=1)
            sf_fail("native acid + poison damage or single shot changed","sfx frog");
        if((mode==1||mode==4)&&(!sf_frog_hero[1]||sf_frog_hero[1][82]!=50||kz_tame_u16(sf_frog_hero[1]+40)))
            sf_fail("non-target/ally unexpectedly hit","sfx frog");
    }
    FILE *f=fopen(path,"w");if(!f)sf_fail("cannot write frog report",path);
    fprintf(f,"mode=%d first=%d shots=%d peak=%d heroHP=%u poison=%u\n",mode,sf_frog_first,sf_frog_shots,sf_frog_peak,hp,poison);
    fclose(f);sf_hidden_local_slots(NULL,NULL);
}
