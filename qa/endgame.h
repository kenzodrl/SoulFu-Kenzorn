// DIAGNOSTIC ONLY: matched level-10 builds in real endgame enemy encounters.
// Native AI, movement, animations, collision, damage and resources. No pinning,
// forced hits, artificial target HP, or post-spawn teleports.
typedef struct {const char *name;int cls,kind;} QaEndKit;
static const QaEndKit qa_end_kits[]={
    {"SoldierDual",0,0},{"SoldierAxe",0,1},{"SoldierSpear",0,2},
    {"Wizard",1,0},{"Priest",2,0},{"GnomeSniper",3,0},{"GnomeBazooka",3,1},{"GnomeGonne",3,2},
    {"ElfWildwood",4,0},{"ElfElemental",4,1},{"ElfTamedWhelp",4,2},
    {"Mystic",5,0},{"DwarfHammerShield",6,0},{"HubbinDual",7,0},
    {"DruidDraco",8,0},{"DruidBear",8,1},{"DruidSpider",8,2},{"DruidWolf",8,3},{"DruidBat",8,4}
};
typedef struct {const char *script;unsigned subtype,team;} QaEndFoe;
typedef struct {const char *name,*source;int count;QaEndFoe foes[3];} QaEndLayout;
// These are reduced-size, controlled samples of actual SRF object groups:
// team and subtype bits come directly from the room file, not a made-up mob.
static const QaEndLayout qa_end_layouts[]={
    {"MinesTranch","MINES002",3,{{"CTRANCH",128,TEAM_EVIL},{"CTRANCH",128,TEAM_EVIL},{"CTRANCH",128,TEAM_EVIL}}},
    {"AbyssOgre","ABYSS012",3,{{"COGRE",64,TEAM_EVIL},{"COGRE",0,TEAM_EVIL},{"COGRE",0,TEAM_EVIL}}},
    {"AbyssEyeBat","ABYSS009",3,{{"CEYEBAT",64,TEAM_EVIL},{"CEYEBAT",64,TEAM_EVIL},{"CEYEBAT",128,TEAM_EVIL}}},
    {"AbyssGhoul","ABYSS010",2,{{"CZOMBI",192,TEAM_EVIL},{"CZOMBI",192,TEAM_EVIL}}},
    {"AbyssWraith","ABYSS014",2,{{"CWRAITHE",192,TEAM_EVIL},{"CWRAITHE",192,TEAM_EVIL}}},
    {"TwinRedDragon","BOSS000",2,{{"CDRAGON",0,TEAM_MONSTER},{"CDRAGON",0,TEAM_MONSTER}}}
};
static int qa_end_legal(unsigned char *hero,int item){
    return item>0 && item_type_script[item] && hero[86]>=item_type_str[item] &&
        hero[87]>=item_type_dex[item] && hero[88]>=item_type_int[item] &&
        hero[83]>=item_type_mana[item];
}
static void qa_end_stat(unsigned char *c,int off,int goal,int *points){
    while(*points>0 && c[off]<goal){c[off]++;(*points)--;}
}
static void qa_end_mana(unsigned char *c,int goal,int *points){
    while(c[83]<goal && *points>0){
        int cost=c[83]?1:c[217];
        if(!cost || cost>*points)break;
        *points-=cost;c[83]++;
    }
}
static int qa_end_melee(unsigned char *c,int elemental,int hammer){
    int sword[]={176,168,160,152,144,136},bash[]={224,216,208,200,192,184};
    int *list=hammer?bash:sword;
    for(int i=0;i<6;i++) {
        if(qa_end_legal(c,list[i]+elemental))return list[i]+elemental;
        if(qa_end_legal(c,list[i]))return list[i];
    }
    exit(810);return 0;
}
static void qa_end_armor(unsigned char *c,int elemental){
    int tier=c[86]>=30?4:c[86]>=25?3:c[86]>=20?2:c[86]>=15?1:0;
    // Match ordinary armor by legal STR. Respect actual class restrictions.
    c[246]=(c[204]==1 || c[204]==2 || c[204]==3 || c[204]==5)?0:64+4*tier;
    c[247]=84+4*tier;
    c[248]=c[204]==1?0:104+4*tier;
    for(int s=246;s<=248;s++)if(c[s] && !qa_end_legal(c,c[s]))exit(811);
}
static void qa_end_face(unsigned char *a,const unsigned char *b) {
    if(a[65]!=ACTION_STAND && a[65]!=ACTION_WALK)return;
    float dx=kz_tame_float(b)-kz_tame_float(a),dy=kz_tame_float(b+4)-kz_tame_float(a+4);
    if(dx*dx+dy*dy<.0001f)return;
    float angle=atan2f(dy,dx),front[2]={cosf(angle),sinf(angle)};
    unsigned short spin=(unsigned short)(int)(angle*10430.37835f);
    memcpy(a+56,&spin,2);memcpy(a+120,front,8);
}
static unsigned char *qa_end_spawn_foe(const QaEndFoe *f,int id,float p[3],unsigned seed){
    unsigned char *e=sdf_find_filetype((char*)f->script,SDF_FILE_IS_RUN);
    if(!e)exit(812);
    next_random=seed%max_random;global_spawn_class=255;global_spawn_team=f->team;
    global_spawn_owner=MAX_CHARACTER;global_spawn_subtype=f->subtype;
    unsigned char *c=obj_spawn(CHARACTER,p[0],p[1],p[2],sdf_index_get_data(e),id);
    if(c!=main_character_data[id] || !c[82] || c[78]!=f->team)exit(812);
    qa_trial_pose(id,32768,1);
    return c;
}
static int qa_end_resource(unsigned char *a,int gun){
    if(gun>=232 && gun<=255)return a[85];
    if(gun==134 || gun==60 || (gun>=56 && gun<=63))return qa_shots_left(a,57);
    if(gun==8 || gun==132 || gun==133)return qa_shots_left(a,gun);
    return -1;
}
static void qa_end_priest(unsigned id,unsigned char *a,int enemy,int n) {
    KzAim *aim=kz_aims;
    kz_aim_start(0,id,3,n);
    if(n==1){aim->target=kz_tame_id(enemy);}
    else if(n==2 || n==6){
        // Sanctuary stays on self; Consecration is centred on the enemy
        // only if that target is inside its real aiming range.
        if(n==6){
            unsigned char *b=main_character_data[enemy];
            aim->dx=kz_tame_float(b)-kz_tame_float(a);
            aim->dy=kz_tame_float(b+4)-kz_tame_float(a+4);
            kz_aim_limit(aim,kz_priest_aim_range(n));
        }
    }else aim->target=kz_tame_id(id);
    kz_priest_cast(0,a,n);kz_aim_clear(0);
}
static int qa_endgame(FILE *log,int id,int layout) {
    const QaEndLayout *l=qa_end_layouts+layout;
    const int nk=(int)(sizeof qa_end_kits/sizeof qa_end_kits[0]),limit=1200,seeds=5;
    float center[3]={0};qa_ground(log,center);
    fprintf(log,"ENDGAME_LAYOUT name=%s source=%s count=%d combat_ticks=%d seeds=%d kits=%d\n",l->name,l->source,l->count,limit,seeds,nk);
    fflush(log);
    for(int seed=0;seed<seeds;seed++)for(int kit=0;kit<nk;kit++){
        const QaEndKit *k=qa_end_kits+kit;
        qa_field_clear();main_game_frame=1000;global_luck_timer=0;
        memset(kz_druid_p,0,sizeof kz_druid_p);memset(kz_throw_p,0,sizeof kz_throw_p);
        memset(kz_tame_players,0,sizeof kz_tame_players);memset(kz_tame_animals,0,sizeof kz_tame_animals);
        memset(kz_aims,0,sizeof kz_aims);memset(kz_priest_init,0,sizeof kz_priest_init);
        local_player_character[0]=id;
        for(int p=1;p<MAX_LOCAL_PLAYER;p++)local_player_character[p]=MAX_CHARACTER;
        player_device_controls_active[0]=1;player_device_type[0]=PLAYER_DEVICE_KEYBOARD;
        player_device_inventory_toggle[0]=0;
        unsigned base=719u*(seed+1);
        next_random=base%max_random;
        float start[3]={center[0]-7,center[1],center[2]};
        unsigned char *a=qa_field_spawn("CPLAYER",k->cls,TEAM_GOOD,id,start);
        if(a[204]!=k->cls)exit(813);
        a[73]=10;a[74]=0;a[80]+=5;a[82]=a[80];
        int pts=40;const int elem=layout==5?3:layout==3 || layout==4?2:0;
        int mainhand=1,dual=0,weapon=0,spell=0,form=0,pet=-1;
        // Everyone spends the same 45 earned points: 5 HP + 40 tailored
        // attribute/MP purchases, with class-specific legal loadouts.
        switch(k->cls){
            case 0:
                if(k->kind){
                    qa_end_stat(a,86,50,&pts);qa_end_stat(a,87,50,&pts);
                    a[243]=k->kind==1?31:4;a[242]=qa_end_legal(a,52)?52:48;
                }else{
                    qa_end_stat(a,87,30,&pts);qa_end_stat(a,86,50,&pts);qa_end_stat(a,87,50,&pts);
                    a[243]=a[242]=qa_end_melee(a,elem,0);dual=1;
                }break;
            case 1:
                qa_end_stat(a,88,50,&pts);qa_end_mana(a,50,&pts);qa_end_stat(a,87,50,&pts);
                spell=layout==5?245:layout==3||layout==4?244:239;
                a[242]=spell;a[243]=136;mainhand=0;break;
            case 2:
                qa_end_stat(a,88,50,&pts);qa_end_mana(a,12,&pts);qa_end_stat(a,86,50,&pts);qa_end_stat(a,87,50,&pts);
                a[243]=qa_end_melee(a,elem,1);a[242]=qa_end_legal(a,52)?52:qa_end_legal(a,48)?48:0;
                a[245]=KZ_PRIEST_RITE;break;
            case 3:
                qa_end_stat(a,88,50,&pts);qa_end_stat(a,87,50,&pts);qa_end_stat(a,86,50,&pts);
                a[243]=k->kind==2?8:k->kind==1?133:132;a[242]=184;a[218]=12;a[219]=6;
                if(k->kind==2){for(int i=224;i<240;i++)if(a[i]>=20 && a[i]<30)a[i]=0;a[224]=20;a[225]=28;}break;
            case 4:
                qa_end_stat(a,87,50,&pts);qa_end_stat(a,86,50,&pts);
                mainhand=0;a[242]=k->kind==1?60+elem:134;a[243]=136;
                for(int j=224;j<240;j++)a[j]=j<232?10:0;
                break;
            case 5:
                // Mystic uses both sword and spell; buy legal MP first.
                qa_end_stat(a,88,30,&pts);qa_end_mana(a,6,&pts);qa_end_stat(a,87,25,&pts);
                qa_end_stat(a,86,50,&pts);qa_end_stat(a,87,50,&pts);
                spell=layout==5?245:layout==3||layout==4?244:239;
                a[242]=spell;a[243]=qa_end_melee(a,elem,0);break;
            case 6:
                qa_end_stat(a,86,50,&pts);qa_end_stat(a,87,50,&pts);
                a[243]=qa_end_melee(a,elem,1);a[242]=52;break;
            case 7:
                qa_end_stat(a,87,50,&pts);qa_end_stat(a,86,50,&pts);
                a[243]=a[242]=qa_end_melee(a,elem,0);dual=1;break;
            case 8:
                qa_end_stat(a,86,50,&pts);qa_end_stat(a,87,50,&pts);
                form=k->kind==1?3:k->kind==2?2:k->kind==3?1:k->kind==4?4:5;
                a[242]=0;a[243]=136;break;
        }
        qa_end_stat(a,88,50,&pts);qa_end_stat(a,87,50,&pts);qa_end_stat(a,86,50,&pts);
        if(pts || a[86]>50||a[87]>50||a[88]>50)exit(814);
        a[85]=a[83];qa_end_armor(a,0);
        if((a[242]&&!qa_end_legal(a,a[242])) || (a[243]&&!qa_end_legal(a,a[243])))exit(815);
        weapon=a[242+mainhand];
        a[65]=a[66]=ACTION_STAND;qa_trial_pose(id,0,0);
        if(form){
            kz_druid_form(id,form);KzDruidInput *s=kz_druid_p;
            s->actor=id;s->room=map_current_room;s->generation=kz_tame_generation[id];
            if(a[218]!=form)exit(816);
        }
        if(k->cls==2)kz_priest_sync(0,id,1);
        if(k->cls==4 && k->kind==2){
            float pos[3]={start[0],start[1]-2,start[2]};
            QaEndFoe animal={"CWHELP",64,TEAM_MONSTER};
            pet=(id+4)%MAX_CHARACTER;qa_end_spawn_foe(&animal,pet,pos,base+97);
            KzTamePlayer *p=kz_tame_players;p->actor=kz_tame_id(id);
            if(!kz_tame_eligible(kz_tame_rank(pet),10,a[87]))exit(817);
            kz_tame_capture(p,kz_tame_id(pet));
            if(!kz_tame_owned(p))exit(817);
        }
        int foe[3],remaining[3],orig[3],initial=0;unsigned gen[3];
        float initial_x[3],initial_y[3];
        for(int i=0;i<l->count;i++){
            float pos[3]={center[0]+6+(i?1:0),center[1]+(i==0?0:i==1?3.8f:-3.8f),center[2]};
            initial_x[i]=pos[0];initial_y[i]=pos[1];
            foe[i]=(id+i+1)%MAX_CHARACTER;
            unsigned char *b=qa_end_spawn_foe(&l->foes[i],foe[i],pos,base+251+i*149);
            initial+=remaining[i]=orig[i]=b[82];gen[i]=kz_tame_generation[foe[i]];
        }
        character_bone_frame_all();next_random=(base+333u)%max_random;
        const int hp=a[82],str=a[86],dex=a[87],intel=a[88],mp=a[85],ammo=qa_end_resource(a,weapon);
        const int eqleft=a[242],eqright=a[243],eqarmor=a[247];
        int dealt=0,incoming=0,healing=0,kills=0,steps=0,first=0,prior=hp,dead=0,held=-1,side=mainhand;
        int attempts=0,opportunity=0,casts=0,last_cast=-60,hold_start=0;
        float walk=0.f,foe_move=0.f;int took_flight=0,flight_ticks=0;
        for(int tick=1;tick<=limit;tick++){
            int near_id=-1;float best=1e9f;
            for(int i=0;i<l->count;i++)if(remaining[i]){
                float d=qa_distance_sq(a,main_character_data[foe[i]]);
                if(d<best){best=d;near_id=foe[i];}
            }
            if(near_id<0 || !main_character_on[id] || !a[82])break;
            unsigned char *b=main_character_data[near_id];
            float dz=fabsf(kz_tame_float(b+8)-kz_tame_float(a+8));
            const int winged=(form==4||form==5);
            // Compare air-capable forms using their actual jump toggle against airborne foes.
            if(winged && (layout==2||layout==5) && !took_flight &&
               (kz_tame_u16(a+60)&CHAR_ON_GROUND) &&
               (a[65]==ACTION_STAND || a[65]==ACTION_WALK)){
                character_button_function(id,BUTTON_PRESS,2,0);
                character_button_function(id,BUTTON_UNPRESS,2,0);
                took_flight=1;
            }
            if(winged && (kz_tame_u16(a+60)&CHAR_HOVER_ON))flight_ticks++;
            int ranged=(k->cls==1 && a[85]>=item_type_mana[spell]) || k->cls==3 || k->cls==4 ||
                (k->cls==5 && a[85]>=item_type_mana[spell]) || (k->cls==0&&k->kind) || form==2 || (winged && (best>10.24f || dz>2.5f));
            if(k->cls==3 && qa_end_resource(a,weapon)==0)ranged=0;
            if(k->cls==4 && qa_end_resource(a,weapon)==0)ranged=0;
            float reach=ranged?(form==2?5.2f:winged?9.f:9.f):2.5f;
            memcpy(a+12,best>reach*reach?b:a,8);memset(a+176,0,2);
            if(best<(ranged?256.f:20.25f) && (ranged||dz<3.f))opportunity++;
            if(k->cls==0 && k->kind)kz_throw_sync(0,id);
            if(k->cls==2 && tick-last_cast>=35 && (a[65]==ACTION_STAND||a[65]==ACTION_WALK)){
                int n=0,charges=kz_priest_buff_apply(id,id,0);
                if(a[85]>=2 && a[82]+3<=a[80] && qa_rite_particle("KZPSANC",id)<0)n=2;
                else if(a[85]>=2 && !(charges&3) && best<36)n=3;
                else if(a[85]>=4 && l->count>1 && best<30.25f && kz_priest_read(id,8))n=6;
                else if(a[85]>=2 && !(charges>>2) && best<20.25f)n=5;
                else if(a[85] && best<290.f && dz<6.f)n=1;
                if(n){
                    qa_end_face(a,b);int mana=a[85];
                    qa_end_priest(id,a,near_id,n);if(a[85]<mana)casts++;
                    last_cast=tick;
                }
            }
            if(k->cls==0 && k->kind==2){
                if(held<0 && tick%42==1 && best<225.f){qa_end_face(a,b);character_button_function(id,BUTTON_PRESS,1,0);held=1;hold_start=tick;attempts++;}
                if(held>=0 && tick-hold_start>=35){character_button_function(id,BUTTON_UNPRESS,held,0);held=-1;}
            }else if(tick%3==1 && best<(ranged?256.f:20.25f)){
                if(k->cls==1 || k->cls==4)side=ranged?0:1;
                else if(k->cls==5)side=ranged?0:1;
                else if(k->cls==3)side=ranged?1:0;
                else if(form)side=winged?(ranged?1:0):form==2?1:(tick/3)&1;
                else if(dual && kz_tame_u16(a+194+side*2)&&!kz_tame_u16(a+194+(1-side)*2))side=1-side;
                qa_end_face(a,b);
                character_button_function(id,BUTTON_PRESS,side,0);held=side;attempts++;
                if(dual)side=1-side;
            }else if(tick%3==2 && held>=0){character_button_function(id,BUTTON_UNPRESS,held,0);held=-1;}
            if(form)kz_druid_strike(kz_druid_p,id);
            if(global_luck_timer)global_luck_timer--;
            character_update_all();character_collide_all();particle_update_all();
            character_bone_frame_all();character_refresh_items_all();main_game_frame++;
            steps=tick;
            for(int i=0;i<l->count;i++)if(remaining[i]){
                unsigned char *e=main_character_data[foe[i]];
                int live=main_character_on[foe[i]] && kz_tame_generation[foe[i]]==gen[i];
                int life=live?e[82]:0;
                if(live){
                    float dist=hypotf(kz_tame_float(e)-initial_x[i],kz_tame_float(e+4)-initial_y[i]);
                    if(dist>foe_move)foe_move=dist;
                }
                if(life<remaining[i]){dealt+=remaining[i]-life;if(!first)first=tick;}
                if(!life)kills++;
                remaining[i]=life;
            }
            int now=main_character_on[id]?a[82]:0;
            if(now<prior)incoming+=prior-now;else if(now>prior)healing+=now-prior;
            prior=now;
            if(main_character_on[id]){
                float dist=hypotf(kz_tame_float(a)-start[0],kz_tame_float(a+4)-start[1]);
                if(dist>walk)walk=dist;
            }
            if(!now){dead=1;break;}
            if(kills==l->count)break;
        }
        if(!steps||!isfinite(walk)||!isfinite(foe_move))exit(818);
        int net=initial;for(int i=0;i<l->count;i++)net-=remaining[i];
        int pet_live=pet>=0 && kz_tame_owned(kz_tame_players);
        int left=qa_end_resource(a,weapon);
        fprintf(log,"ENDGAME layout=%s source=%s seed=%d kit=%s class=%d STR=%d DEX=%d INT=%d HP=%d MP=%d left=%d right=%d armor=%d form=%d enemy_hp=%d targets=%d ticks=%d damage=%d net=%d incoming=%d healing=%d kills=%d dead=%d first=%d opportunity=%d attempts=%d casts=%d mp_left=%d stock=%d stock_left=%d pet_alive=%d walk=%.2f enemy_move=%.2f flight_ticks=%d\n",l->name,l->source,seed,k->name,k->cls,str,dex,intel,hp,mp,eqleft,eqright,eqarmor,form,initial,l->count,steps,dealt,net,incoming,healing,kills,dead,first,opportunity,attempts,casts,a[85],ammo,left,pet_live,walk,foe_move,flight_ticks);
        fflush(log);
    }
    fprintf(log,"PASS endgame layout=%s trials=%d\n",l->name,nk*seeds);fflush(log);return 1;
}
