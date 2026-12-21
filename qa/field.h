// Instrumented executable only. Use the real combat update loop in a
// disposable copy of the town. No scripted damage or hit callbacks here.
static unsigned char *qa_field_spawn(char *name,int job,int team,int id,float xyz[3]){
    unsigned char *e=sdf_find_filetype(name,SDF_FILE_IS_RUN);
    if(!e)exit(421);
    global_spawn_class=job;global_spawn_team=team;
    global_spawn_owner=MAX_CHARACTER;global_spawn_subtype=0;
    unsigned char *p=obj_spawn(CHARACTER,xyz[0],xyz[1],xyz[2],sdf_index_get_data(e),id);
    if(!p || !p[82])exit(422);
    return p;
}
static void qa_field_clear(void){
    for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i])obj_destroy(main_character_data[i]);
    for(int i=0;i<MAX_PARTICLE;i++)if(main_particle_on[i])obj_destroy(main_particle_data[i]);
}
static void qa_field_pin(unsigned char *p,float *xyz,unsigned short angle){
    memcpy(p,xyz,12);memcpy(p+12,xyz,8);
    memset(p+24,0,12);memcpy(p+56,&angle,2);
    memset(p+176,0,2);
}
static int qa_shots_left(unsigned char *p,int gun){
    if(gun==232)return p[85];
    if(gun==132 || gun==133)return p[86+gun];
    if(gun==8 || gun==57){
        int lo=gun==8?20:10,count=0;
        for(int i=224;i<240;i++)if(p[i]>=lo && p[i]<lo+10)count+=lo+10-p[i];
        return count;
    }
    return -1;
}
static const char *const qa_kit_name[]={"Soldier","Wizard","Healer","Gnome","Elf","Mystic","Dwarf","Hubbin",
                       "Gnome","Gnome","Gnome","Gnome","Gnome"};
static const int qa_job[]={0,1,2,3,4,5,6,7,3,3,3,3,3};
static const int qa_gun[]={144,232,184,8,57,144,192,141,8,132,132,133,133};
static const int qa_int[]={0,0,0,30,0,0,0,0,50,30,50,35,50};

static unsigned char *qa_level_ten(int n,int id,float a[3]){
    int gun=qa_gun[n],side=(gun==232 || gun==57)?0:1;
    int ranged=!side || qa_job[n]==3;
    unsigned char *hero=qa_field_spawn("CPLAYER",qa_job[n],TEAM_GOOD,id,a);
    if(hero[204]!=qa_job[n] || hero!=main_character_data[id])exit(423);
    // Spend 45 points. Same 5 HP investment on all routes.
    hero[73]=10;hero[74]=0;hero[80]+=5;hero[82]=hero[80];
    int strength=ranged?0:20;
    int intellect=qa_job[n]==3 ? qa_int[n]-hero[88] : qa_job[n]==1 ? 20 : 0;
    int dex=40-strength-intellect;
    if(hero[87]+dex>50){strength+=hero[87]+dex-50;dex=50-hero[87];}
    hero[86]+=strength;hero[87]+=dex;hero[88]+=intellect;
    if(hero[86]>50 || hero[87]>50 || hero[88]>50 || dex<0)exit(424);
    hero[242+side]=gun;
    if(qa_job[n]==3){hero[218]=12;hero[219]=6;}
    if(qa_job[n]==1){hero[83]+=5;hero[85]=hero[83];hero[87]-=5;}
    return hero;
}
// Focused assay only: same encounter and distance, real animations and projectiles.
// DEX 50 Elf vs INT 50 Wizard, equal level/point budgets, no pets or potions.
static void qa_elf_wizard_bench(FILE *log,int id,const float *origin){
    const char *const shots[]={"LongBow","Missile","Iceball","LongBowIce"};
    const int guns[]={60,232,245,63};
    int trials=0;
    for(int kind=0;kind<2;kind++)for(int seed=0;seed<5;seed++)for(int kit=0;kit<4;kit++){
        qa_field_clear();
        unsigned int base=(seed+1)*719u;
        next_random=base%max_random;
        float a[3]={origin[0]-3.0f,origin[1],origin[2]};
        float b[3]={a[0]+10.f,a[1],a[2]};
        int gun=guns[kit],side=0,wizard=kit==1 || kit==2,job=wizard?1:4;
        unsigned char *hero=qa_field_spawn("CPLAYER",job,TEAM_GOOD,id,a);
        int attr_gain=50-hero[wizard?88:87];
        int extra=40-attr_gain-(wizard?5:0);
        if(attr_gain<0 || extra<0 || hero[wizard?87:86]+extra>50)exit(681);
        hero[73]=10;hero[74]=0;hero[wizard?88:87]=50;hero[wizard?87:86]+=extra;
        hero[80]+=5;hero[82]=hero[80];
        hero[242+side]=gun;
        if(wizard){hero[83]+=5;hero[85]=hero[83];}
        else {memset(hero+224,0,16);memset(hero+224,10,6);}
        if(hero[204]!=job || hero[242+side]!=gun)exit(682);
        int target=(id+1)%MAX_CHARACTER;
        next_random=(base+251)%max_random;
        unsigned char *foe=qa_field_spawn(kind?"CDRAGON":"CSKULTON",255,TEAM_MONSTER,target,b);
        for(int t=0;t<2;t++){
            int who=t?target:id;
            unsigned char *p=main_character_data[who];
            fast_run_script(main_character_script_start[who],FAST_FUNCTION_MODELSETUP,p);
            fast_run_script(main_character_script_start[who],FAST_FUNCTION_DEFENSERATING,p);
            memset(p+166,0,6);memset(p+194,0,4);
        }
        foe[80]=foe[82]=240;foe[81]=0;
        if(kind && (signed char)foe[97+DAMAGE_ICE]!=-4)exit(683);
        hero[65]=hero[66]=ACTION_STAND;
        qa_field_pin(hero,a,0);qa_field_pin(foe,b,32768);
        character_bone_frame_all();
        int start=wizard?hero[85]:qa_shots_left(hero,57),at5=-1,landed=0,last=foe[82];
        int depleted=-1,final_tick=0,first=-1,debits=0,total_damage=0,refills=0;
        next_random=(base+333)%max_random;
        main_game_frame=1000;
        for(int tick=1;tick<=1200;tick++){
            qa_field_pin(hero,a,0);qa_field_pin(foe,b,32768);
            int before=wizard?hero[85]:qa_shots_left(hero,57);
            if(tick%3==1)character_button_function(id,BUTTON_PRESS,side,0);
            if(tick%3==2)character_button_function(id,BUTTON_UNPRESS,side,0);
            character_update_all();
            character_collide_all();
            particle_update_all();
            character_bone_frame_all();
            character_refresh_items_all();
            main_game_frame++;
            final_tick=tick;
            if(foe[82]<last){total_damage+=last-foe[82];landed++;if(first<0)first=tick;}
            last=foe[82];
            int balance=wizard?hero[85]:qa_shots_left(hero,57);
            if(balance<before)debits+=before-balance;
            if(depleted<0 && balance<(kit==2?2:1))depleted=tick;
            if(tick==300)at5=total_damage;
            if(!main_character_on[id] || !main_character_on[target] || !last || !hero[82])break;
            // Byte-sized HP: restore the test reservoir, not armor or combat state.
            if(last<60){foe[82]=240;last=240;refills++;}
        }
        fprintf(log,"ELF_BENCH target=%s seed=%d kit=%s int=%u dex=%u str=%u edge=%d ice=%d mana_or_ammo_start=%d spent=%d damage5=%d damage20=%d hits=%d first=%d depleted=%d ticks=%d hero_hp=%u reserve_refills=%d\n",
                kind?"RedDragon":"Skulton",seed,shots[kit],hero[88],hero[87],hero[86],(signed char)foe[97+DAMAGE_EDGE],(signed char)foe[97+DAMAGE_ICE],start,debits,at5,total_damage,landed,first,depleted,final_tick,hero[82],refills);fflush(log);
        if(!main_character_on[id] || hero[wizard?88:87]!=50 || start!=(wizard?hero[83]:60) || last>240 || final_tick!=1200 || !debits)exit(684);
        trials++;
    }
    if(trials!=40)exit(685);
    fprintf(log,"PASS matched DEX50 Long Bow and INT50 Wizard trials=%d\n",trials);fflush(log);
}

static void qa_field(FILE *log,int id,float *origin){
    if(getenv("KZ_ELF_BENCH")){qa_elf_wizard_bench(log,id,origin);return;}
    int total=0;
    for(int opponent=0;opponent<2;opponent++)for(int seed=0;seed<3;seed++)for(int n=0;n<13;n++){
        qa_field_clear();
        unsigned base=(seed+1)*719u;
        next_random=base%max_random;
        int gun=qa_gun[n],side=(gun==232 || gun==57)?0:1;
        int ranged=!side || qa_job[n]==3;
        float a[3]={origin[0]-3.0f,origin[1],origin[2]};
        float b[3]={a[0]+(ranged?10.f:2.9f),a[1],a[2]};
        unsigned char *hero=qa_level_ten(n,id,a);
        int target=(id+1)%MAX_CHARACTER;
        next_random=(base+251)%max_random;
        unsigned char *foe=qa_field_spawn(opponent?"CDRAGON":"CSKULTON",255,TEAM_MONSTER,target,b);
        foe[80]=foe[82]=200;foe[81]=0;
        for(int t=0;t<2;t++){
            int who=t?target:id;
            unsigned char *p=main_character_data[who];
            fast_run_script(main_character_script_start[who],FAST_FUNCTION_MODELSETUP,p);
            fast_run_script(main_character_script_start[who],FAST_FUNCTION_DEFENSERATING,p);
            memset(p+166,0,6);memset(p+194,0,4);
        }
        hero[65]=hero[66]=ACTION_STAND;
        qa_field_pin(hero,a,0);qa_field_pin(foe,b,32768);
        character_bone_frame_all();
        int start=qa_shots_left(hero,gun),hit_ticks=0,first=0,attacks=0;
        int prior=foe[82],hp=hero[82];
        next_random=(base+333)%max_random;
        main_game_frame=1000;
        for(int tick=1;tick<=300;tick++){
            // Pin both positions. Preserve natural animation, stun, armor,
            // accuracy, delays, projectile travel, damage and mana costs.
            qa_field_pin(hero,a,0);qa_field_pin(foe,b,32768);
            if(tick%3==1)character_button_function(id,BUTTON_PRESS,side,0);
            if(tick%3==2)character_button_function(id,BUTTON_UNPRESS,side,0);
            int before=hero[65];
            character_update_all();
            character_collide_all();
            particle_update_all();
            character_bone_frame_all();
            character_refresh_items_all();
            main_game_frame++;
            if(before==ACTION_STAND && hero[65]!=ACTION_STAND)attacks++;
            if(foe[82]<prior){hit_ticks++;if(!first)first=tick;}
            prior=foe[82];
            if(!main_character_on[id] || !main_character_on[target] || !prior || !hero[82])break;
        }
        int used=start-qa_shots_left(hero,gun);
        fprintf(log,"FIELD target=%s seed=%d kit=%d class=%s weapon=%d str=%d dex=%d int=%d spent=%d damage=%d hurt_ticks=%d first=%d starts=%d received=%d\n",
                opponent?"Dragon":"Skulton",seed,n,qa_kit_name[n],gun,hero[86],hero[87],hero[88],used,200-prior,hit_ticks,first,attacks,hp-hero[82]);
        fflush(log);
        if(!main_character_on[id] || hero[204]!=qa_job[n] || prior>200)exit(425);
        total++;
    }
    if(total!=78)exit(426);
    fprintf(log,"PASS field sample 8 classes, 13 kits, 2 stationary targets and 3 seeds\n");fflush(log);
}

// Two virtual pads, two status windows, one common screen. Aim at different
// learned plans and release one pad without disturbing the other selection.
static void qa_pair_input(int p,int held,int n){
    SDL_Joystick *j=joystick_structure[p];
    float a=(n-1)*.3926990817f;
    if(SDL_JoystickSetVirtualAxis(j,0,n?lroundf(30000*sinf(a)):0)<0 ||
       SDL_JoystickSetVirtualAxis(j,1,n?lroundf(-30000*cosf(a)):0)<0 ||
       SDL_JoystickSetVirtualButton(j,2,held)<0)exit(431);
}
static void qa_pair_poll(void){
    SDL_JoystickUpdate();input_read();input_update();
}
static int qa_pair(FILE *log,int id){
    static int stage,other;
    static unsigned tick;
    if(!stage){
        float origin[3];memcpy(origin,main_character_data[id],12);
        qa_field(log,id,origin);
        qa_field_clear();
        player_device_type[0]=PLAYER_DEVICE_KEYBOARD;
        qa_camera_attach();
        other=(id+1)%MAX_CHARACTER;
        local_player_character[1]=other;
        for(int p=0;p<2;p++){
            float spot[3]={origin[0]+(p?2.f:-2.f),origin[1],origin[2]};
            unsigned char *h=qa_field_spawn("CPLAYER",3,TEAM_GOOD,p?other:id,spot);
            h[73]=10;h[88]=50;h[94]=p?4:8;h[95]=0;
            h[225]=0;h[244]=p?1:7;h[245]=p?7:1;
            h[65]=h[66]=ACTION_STAND;memset(h+176,0,2);
            player_device_controls_active[p]=TRUE;
            for(int b=0;b<5;b++)player_device_button[p][b]=b==p+2?3:0;
            fast_run_script(main_character_script_start[p?other:id],FAST_FUNCTION_MODELSETUP,h);
        }
        float x=virtual_x*.25f;
        unsigned char *panel=qa_window("WSTATUS");
        if(!panel)exit(432);
        memcpy(panel,&x,4);
        if(!obj_spawn(WINDOW,3*x,282.0f,1.0f,kz_lookup((const KzByte*)"WSTATUS\0",SDF_FILE_IS_RUN),MAX_CHARACTER))exit(433);
        tick=main_game_frame;stage=1;return 0;
    }
    unsigned char *a=main_character_data[id],*b=main_character_data[other];
    if(main_game_frame-tick<40)return 0;
    fprintf(log,"PAIR step=%d acts=%u,%u slots=%d,%d rigs=%d,%d\n",stage,a[65],b[65],
            kz_wheel_read(id,0),kz_wheel_read(other,0),a[95]&28,b[95]&28);fflush(log);
    switch(stage){
    case 1:
        qa_pair_input(0,1,8);qa_pair_input(1,1,7);qa_pair_poll();break;
    case 2:
        qa_image("coop-both.bmp");
        if(kz_wheel_read(id,0)!=8 || kz_wheel_read(other,0)!=7)exit(434);
        qa_pair_input(0,0,8);qa_pair_poll();break;
    case 3:
        qa_image("coop-one.bmp");
        if(kz_wheel_read(id,0)!=-1 || kz_wheel_read(other,0)!=7 || (a[95]&28)!=8 || (b[95]&28))exit(435);
        qa_pair_input(0,0,0);qa_pair_input(1,0,7);qa_pair_poll();break;
    case 4:
        qa_image("coop-done.bmp");
        if(kz_wheel_read(other,0)!=-1 || (a[95]&28)!=8 || (b[95]&28)!=4)exit(436);
        qa_pair_input(1,0,0);qa_pair_input(0,1,8);qa_pair_poll();break;
    case 5:
        if(kz_wheel_read(id,0)!=8)exit(437);
        if(SDL_JoystickDetachVirtual(0)<0)exit(438);
        qa_pair_poll();break;
    case 6:
        if(kz_wheel_read(id,0)!=-1 || (a[95]&28)!=8 || (b[95]&28)!=4 ||
           player_device_type[0]!=PLAYER_DEVICE_NONE || player_device_type[1]!=PLAYER_DEVICE_JOYSTICK_1)exit(439);
        fprintf(log,"PASS two SDL wheels, independent releases, disconnect cancels and surviving pad follows its player\n");fflush(log);
        return 1;
    }
    stage++;tick=main_game_frame;return 0;
}
