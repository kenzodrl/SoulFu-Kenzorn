/* Native Root Guardian gameplay integration fixture. The engine performs every
   action transition, collision, damage, hit event, quest callback and save. */
static void sf_boss_stage(int players,int full) {
    sf_core_init(players);
    if(full){
        for(int i=0;i<3;i++){
            sf_core_room(i);sf_core_kill(i);sf_core_pickup(i);
        }
    }else{
        /* A controlled starting save-state; no gameplay code replaced. */
        for(int i=0;i<3;i++)kz_forest_quest.stage[i]=KZ_CORE_COLLECTED;
    }
    sf_core_room(3);
    sf_core_chest_lock();
    for(int i=0;i<3;i++)sf_core_deposit(i);
    unsigned char *boss=sf_core_find("CJROOTBS",-1);
    if(!boss||boss[65]!=ACTION_EXTRA||boss[78]!=TEAM_NEUTRAL||kz_forest_read(6,0))
        sf_fail("boss not in protected awakening","root combat");
    sf_core_safe_heroes(0,-18);
    sf_tick(104);
    if(boss[78]!=TEAM_MONSTER||!boss[82]||boss[65]==ACTION_EXTRA||kz_forest_read(6,0))
        sf_fail("native awakening failed to activate","root combat");
    sf_core_chest_lock();
}
static void sf_boss_prepare(unsigned char *boss,int players,float distance) {
    sf_core_pose(boss,0,-1);
    sf_guardian_facing(boss,0);
    kz_tame_put16(boss+178,1);
    boss[207]=0;
    kz_tame_put16(boss+176,0);
    float xy[][2]={{0,0},{0,-2.6f},{2.0f,1.7f},{2.1f,-2.0f}};
    for(int i=0;i<players;i++){
        unsigned char *h=sf_core_hero(i);
        sf_core_pose(h,distance+xy[i][0],-1.f+xy[i][1]);
        sf_guardian_facing(h,32768);
        h[80]=h[82]=50;h[81]=0;h[97+DAMAGE_BASH]=0;
    }
    character_bone_frame_all();
}
static void sf_boss_shot(const char *stem,int t){
    char path[1200];snprintf(path,sizeof path,"%s-%03d",stem,t);
    sf_eye[0]=16;sf_eye[1]=-29;sf_eye[2]=20;
    sf_eye_target[0]=2;sf_eye_target[1]=-1;sf_eye_target[2]=4.4;
    sf_view(path);
}
static void sf_boss_stagger(int players,const char *stem){
    sf_boss_stage(players,0);
    unsigned char *boss=sf_core_find("CJROOTBS",-1);
    unsigned bi=sf_hazard_index(boss);
    sf_boss_prepare(boss,players,5.1f);
    char path[1200];snprintf(path,sizeof path,"%s.csv",stem);FILE *f=fopen(path,"w");if(!f)sf_fail("csv",path);
    int hp0=boss[82],hp1,hp2,hp3,hit=0;
    intptr_t args[2]={(intptr_t)boss,1};
    sf_core_call("CJROOTAI","START",boss,2,args);
    for(int t=0;t<28;t++)sf_tick(1);
    if(boss[65]!=ACTION_BASH_LEFT||boss[207]!=1)sf_fail("initial attack not armed","stagger");
    global_attacker=local_player_character[0];global_attack_spin=32768;
    damage_character(bi,DAMAGE_BASH,4,0,TEAM_GOOD);hp1=boss[82];
    if(hp1>=hp0||boss[207]!=0||kz_tame_u16(boss+200)!=220||boss[65]!=ACTION_STUN_BEGIN)
        sf_fail("first actual damage did not stagger","stagger");
    fprintf(f,"first stagger hp %d -> %d window=%u\n",hp0,hp1,kz_tame_u16(boss+200));fflush(f);
    sf_tick(35);
    sf_boss_prepare(boss,players,5.1f);
    args[1]=2;sf_core_call("CJROOTAI","START",boss,2,args);
    sf_tick(19);
    if(boss[65]!=ACTION_BASH_RIGHT||boss[207]!=2)sf_fail("second attack not armed","stagger");
    for(int n=0;n<players;n++){
        global_attacker=local_player_character[n];global_attack_spin=32768;
        damage_character(bi,DAMAGE_BASH,2,0,TEAM_GOOD);
    }
    hp2=boss[82];
    if(hp2>=hp1||boss[207]!=2||boss[65]!=ACTION_BASH_RIGHT||!kz_tame_u16(boss+200))
        sf_fail("damage spam killed protected windup or no real damage applied","stagger");
    sf_tick(24);
    for(int n=0;n<players;n++)if(sf_core_hero(n)[82]==44)hit++;
    if(hit!=players)sf_fail("protected strike failed actual contact","stagger");
    fprintf(f,"protected attack survives %d real attacker callbacks hp %d -> %d; %d heroes took native damage\n",players,hp1,hp2,hit);fflush(f);
    for(int t=0;t<224;t++)sf_tick(1);
    if(kz_tame_u16(boss+200))sf_fail("stagger window failed to expire","stagger");
    sf_boss_prepare(boss,players,5.1f);
    args[1]=3;sf_core_call("CJROOTAI","START",boss,2,args);
    sf_tick(23);
    if(boss[65]!=ACTION_SLASH_RIGHT||boss[207]!=3)sf_fail("third attack not armed","stagger");
    global_attacker=local_player_character[0];global_attack_spin=32768;
    damage_character(bi,DAMAGE_BASH,4,0,TEAM_GOOD);hp3=boss[82];
    if(hp3>=hp2||boss[207]!=0||kz_tame_u16(boss+200)!=220||boss[65]!=ACTION_STUN_BEGIN)
        sf_fail("stagger did not return after cooldown","stagger");
    fprintf(f,"RESULT mode=stagger players=%d first=%d->%d protected=%d->%d hits=%d window_expired=1 stagger_restored=%d->%d\n",players,hp0,hp1,hp1,hp2,hit,hp2,hp3);fclose(f);
}
static void sf_boss_trial(int players,int kind,const char *mode,const char *stem) {
    if(!strcmp(mode,"stagger")){sf_boss_stagger(players,stem);return;}
    int full=!strcmp(mode,"death");
    sf_boss_stage(players,full);
    unsigned char *boss=sf_core_find("CJROOTBS",-1);
    unsigned bi=sf_hazard_index(boss);
    int cycle=!strcmp(mode,"cycle"),walk=!strcmp(mode,"walk"),death=full,neutral=!strcmp(mode,"neutral");
    int dodge=!strcmp(mode,"dodge"),jump=!strcmp(mode,"jump"),interrupt=!strcmp(mode,"interrupt");
    int capture=!strcmp(mode,"capture")||death||walk;
    sf_boss_prepare(boss,players,walk?12.3f:5.1f);
    if(neutral)sf_core_hero(0)[78]=TEAM_NEUTRAL;
    char path[1200];snprintf(path,sizeof path,"%s.csv",stem);FILE *f=fopen(path,"w");if(!f)sf_fail("csv",path);
    fprintf(f,"tick,x,y,z,action,frame,charge,hp0,hp1,hp2,hp3,bosshp,reward\n");
    int attack=kind==1?ACTION_BASH_LEFT:kind==2?ACTION_BASH_RIGHT:ACTION_SLASH_RIGHT;
    int contact=kind==1?116:kind==2?168:437;
    int expect=kind==1?8:kind==2?6:5;
    if(walk||cycle){
        kz_tame_put16(boss+176,1);
    }else if(death){
        global_attacker=local_player_character[0];
        global_attack_spin=32768;
        damage_character(bi,DAMAGE_BASH,250,0,TEAM_GOOD);
        if(boss[82]||kz_forest_read(6,0)||boss[207]!=9)sf_fail("early reward or failed lethal damage","root combat");
    }else{
        // Call the same native authored attack start as AI, without forcing frames/damage.
        intptr_t args[2]={(intptr_t)boss,kind};
        sf_core_call("CJROOTAI","START",boss,2,args);
    }
    int hits[4]={0},old[4]={50,50,50,50},first=-1,frame_before=-1,started=0,evaded=0,reward=-1;
    float maxmove=0;int walkframes=0,shot=0,mask=0,attack_mask=0,prior_action=0;
    for(int t=0;t<(cycle?470:walk?260:death?120:90);t++){
        int fr=kz_tame_u16(boss+178);
        if(boss[65]==attack)started=1;
        int action_now=boss[65];
        if(action_now!=prior_action){
            if(action_now==ACTION_BASH_LEFT)attack_mask|=1;
            if(action_now==ACTION_BASH_RIGHT)attack_mask|=2;
            if(action_now==ACTION_SLASH_RIGHT)attack_mask|=4;
            prior_action=action_now;
        }
        if(!evaded && started && fr>=contact-11 && (dodge||interrupt||jump)){
            unsigned char *h=sf_core_hero(0);
            if(dodge)sf_core_pose(h,-11,-1);
            if(jump){
                ((float*)h)[2]=room_heightmap_height(roombuffer,((float*)h)[0],((float*)h)[1])+2.6f;
                ((float*)h)[8]=.36f;
                h[65]=h[66]=ACTION_JUMP;
                kz_tame_put16(h+60,(kz_tame_u16(h+60)|CHAR_FALL_ON)&~CHAR_ON_GROUND);
            }
            if(interrupt){
                global_attacker=local_player_character[0];global_attack_spin=32768;
                damage_character(bi,DAMAGE_BASH,4,0,TEAM_GOOD);
            }
            evaded=1;
        }
        // stationary local heroes; fixture does not override the real hit or immunity response.
        for(int i=0;i<players;i++){
            unsigned char *h=sf_core_hero(i);float *v=(float*)h;
            v[3]=v[0];v[4]=v[1];kz_tame_put16(h+176,0);
        }
        frame_before=fr;
        sf_tick(1);
        float *v=(float*)boss;maxmove=fmaxf(maxmove,hypotf(v[0],v[1]+1));
        if(boss[65]==ACTION_WALK)walkframes++;
        fprintf(f,"%d,%.3f,%.3f,%.3f,%d,%u,%d",t,v[0],v[1],v[2],boss[65],kz_tame_u16(boss+178),boss[207]);
        for(int i=0;i<4;i++){
            int hp=i<players?sf_core_hero(i)[82]:-1;
            fprintf(f,",%d",hp);
            if(i<players&&hp<old[i]){
                hits[i]++;old[i]=hp;if(first<0)first=frame_before;
                if(frame_before==116)mask|=1;if(frame_before==168)mask|=2;if(frame_before==437)mask|=4;
            }
        }
        int permission=kz_forest_read(6,0);
        if(permission&&reward<0)reward=t;
        fprintf(f,",%d,%d\n",boss[82],permission);fflush(f);
        if(capture&&t%(walk?8:4)==0){sf_boss_shot(stem,t);shot++;}
        if(cycle && ((mask&7)==7))break;
        if(cycle && mask && t%20==0){
            /* Re-stage the local hero ahead of the boss once per recovery,
               not the boss or action state. All choices remain native AI. */
            unsigned char *h=sf_core_hero(0);
            if(boss[65]==ACTION_STAND) sf_core_pose(h,((float*)boss)[0]+5.1f,((float*)boss)[1]);
        }
    }
    fprintf(f,"RESULT mode=%s players=%d attack=%d firstframe=%d hp=%d,%d,%d,%d hits=%d,%d,%d,%d walkframes=%d moved=%.3f rewardTick=%d captures=%d actualContactMask=%d choiceMask=%d\n",mode,players,kind,first,old[0],old[1],old[2],old[3],hits[0],hits[1],hits[2],hits[3],walkframes,maxmove,reward,shot,mask,attack_mask);fclose(f);
    if(death){
        if(reward<85||reward>98||boss[207]!=10||kz_forest_quest.awakened!=2||!kz_forest_read(6,0))
            sf_fail("terminal disassembly did not grant exactly one real reward","root combat");
        unsigned char *oldobj=current_object_data;current_object_data=boss;
        if(kz_forest_write(3,5,bi))sf_fail("duplicate terminal reward accepted","root combat");
        current_object_data=oldobj;
        sf_core_save_restore(4);sf_core_room(0);sf_core_room(3);
        if(!kz_forest_read(6,0)||kz_forest_actor_count("CJROOTBS",-1)||kz_forest_actor_count("CELCHEST",-1)!=6)
            sf_fail("defeat/chests failed persistence/no-respawn","root combat");
        return;
    }
    if(cycle){
        if(mask!=7||attack_mask!=7)sf_fail("native AI did not select and contact all three attacks","root combat");
        return;
    }
    if(walk){
        if(!started||walkframes<10||maxmove<1.0f||first<0)sf_fail("AI failed real pursuit/contact","root combat");
        return;
    }
    if(dodge||jump||interrupt||neutral){
        if(hits[0]||reward>=0)sf_fail("invalid damage or reward for evaded attack","root combat");
        if(!neutral&&!evaded)sf_fail("evasion timing was not reached","root combat");
        return;
    }
    if(first<contact-2||first>contact+2||reward>=0)sf_fail("contact not at native approved frame","root combat");
    for(int i=0;i<players;i++)if(hits[i]!=1||old[i]!=50-expect)sf_fail("attack duplicate or missing native damage","root combat");
}
