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

typedef struct {int cls,kind,mainhand,dual,weapon,spell,form,held,side,hold_start,last_cast,casts,flight,flight_ticks,initial_hp,prior_hp,incoming,healing,ko,stock;} QaDuoHero;
typedef struct {const char *name;int k0,k1;} QaDuoPair;
// Indices match the solo build table, with the same 45 points per hero.
static const QaDuoPair qa_duo_pairs[]={
    {"Soldier_Priest",0,4},{"Soldier_Elf",0,9},{"Sniper_Draco",5,14},
    {"Elf_Wizard",9,3},{"Bear_Priest",15,4},{"Sniper_Bazooka",5,6},
    {"Soldier_Dwarf",0,12}
};
static void qa_duo_setup(QaDuoHero *h,unsigned p,unsigned id,int kit,int layout,float start[3],unsigned base){
    const QaEndKit *k=qa_end_kits+kit;
    next_random=base%max_random;
    unsigned char *a=qa_field_spawn("CPLAYER",k->cls,TEAM_GOOD,id,start);
    if(!a || a[204]!=k->cls)exit(823);
        a[73]=10;a[74]=0;a[80]+=5;a[82]=a[80];
        int pts=40;const int elem=layout==5?3:layout==3 || layout==4?2:0;
        int mainhand=1,dual=0,weapon=0,spell=0,form=0;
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
            kz_druid_form(id,form);KzDruidInput *s=kz_druid_p+p;
            s->actor=id;s->room=map_current_room;s->generation=kz_tame_generation[id];
            if(a[218]!=form)exit(816);
        }
        if(k->cls==2)kz_priest_sync(p,id,1);

    memset(h,0,sizeof *h);
    h->cls=k->cls;h->kind=k->kind;h->mainhand=mainhand;h->dual=dual;h->weapon=weapon;h->spell=spell;h->form=form;
    h->held=-1;h->side=mainhand;h->last_cast=-60;h->initial_hp=h->prior_hp=a[82];h->stock=qa_end_resource(a,weapon);
}
static void qa_duo_priest_cast(unsigned p,unsigned id,unsigned char *a,int enemy,int n,unsigned beneficiary){
    KzAim *aim=kz_aims+p;
    kz_aim_start(p,id,3,n);
    if(n==1)aim->target=kz_tame_id(enemy);
    else if(n==2 || n==6){
        const unsigned char *b=main_character_data[n==6?enemy:beneficiary];
        aim->dx=kz_tame_float(b)-kz_tame_float(a);aim->dy=kz_tame_float(b+4)-kz_tame_float(a+4);
        kz_aim_limit(aim,kz_priest_aim_range(n));
    }else aim->target=kz_tame_id(beneficiary);
    kz_priest_cast(p,a,n);kz_aim_clear(p);
}
static void qa_duo_input(QaDuoHero *h,unsigned p,unsigned id,unsigned ally,int near_id,float best,int layout,int tick,int count){
    unsigned char *a=main_character_data[id],*b=main_character_data[near_id];
    if(!a[82])return;
    float dz=fabsf(kz_tame_float(b+8)-kz_tame_float(a+8));
    const int winged=h->form==4||h->form==5;
    if(winged && (layout==2 || layout==5) && !h->flight && (kz_tame_u16(a+60)&CHAR_ON_GROUND) &&
       (a[65]==ACTION_STAND||a[65]==ACTION_WALK)){
        character_button_function(id,BUTTON_PRESS,2,0);character_button_function(id,BUTTON_UNPRESS,2,0);h->flight=1;
    }
    if(winged && (kz_tame_u16(a+60)&CHAR_HOVER_ON))h->flight_ticks++;
    int ranged=(h->cls==1 && a[85]>=item_type_mana[h->spell]) || h->cls==3 || h->cls==4 ||
        (h->cls==5 && a[85]>=item_type_mana[h->spell]) || (h->cls==0&&h->kind) || h->form==2 ||
        (winged && (best>10.24f||dz>2.5f));
    if((h->cls==3||h->cls==4) && qa_end_resource(a,h->weapon)==0)ranged=0;
    float reach=ranged?(h->form==2?5.2f:9.f):2.5f;
    memcpy(a+12,best>reach*reach?b:a,8);memset(a+176,0,2);
    if(h->cls==0&&h->kind)kz_throw_sync(p,id);
    if(h->cls==2 && tick-h->last_cast>=35 && (a[65]==ACTION_STAND||a[65]==ACTION_WALK)){
        unsigned char *other=main_character_data[ally];
        const int partner_live=main_character_on[ally] && other[82] && qa_distance_sq(a,other)<=36.f;
        unsigned beneficiary=id;
        if(partner_live && other[82]*a[80]<a[82]*other[80])beneficiary=ally;
        const unsigned char *target=main_character_data[beneficiary];
        int n=0,charges=kz_priest_buff_apply(id,beneficiary,0);
        if(a[85]>=2 && target[82]+3<=target[80] && qa_rite_particle("KZPSANC",id)<0)n=2;
        else if(a[85]>=2 && !(charges&3) && best<36)n=3;
        else if(a[85]>=4 && count>1 && best<30.25f && kz_priest_read(id,8))n=6;
        else {
            if(partner_live)beneficiary=ally;
            charges=kz_priest_buff_apply(id,beneficiary,0);
            if(a[85]>=2 && !(charges>>2) && best<20.25f)n=5;
            else if(a[85] && best<290.f && dz<6.f)n=1;
        }
        if(n){qa_end_face(a,b);int mana=a[85];qa_duo_priest_cast(p,id,a,near_id,n,beneficiary);if(a[85]<mana)h->casts++;h->last_cast=tick;}
    }
    if(h->cls==0 && h->kind==2){
        if(h->held<0 && tick%42==1 && best<225.f){qa_end_face(a,b);character_button_function(id,BUTTON_PRESS,1,0);h->held=1;h->hold_start=tick;}
        if(h->held>=0 && tick-h->hold_start>=35){character_button_function(id,BUTTON_UNPRESS,h->held,0);h->held=-1;}
    }else if(tick%3==1 && best<(ranged?256.f:20.25f)){
        if(h->cls==1 || h->cls==4 || h->cls==5)h->side=ranged?0:1;
        else if(h->cls==3)h->side=ranged?1:0;
        else if(h->form)h->side=winged?(ranged?1:0):h->form==2?1:(tick/3)&1;
        else if(h->dual && kz_tame_u16(a+194+h->side*2)&&!kz_tame_u16(a+194+(1-h->side)*2))h->side=1-h->side;
        qa_end_face(a,b);
        character_button_function(id,BUTTON_PRESS,h->side,0);h->held=h->side;
        if(h->dual)h->side=1-h->side;
    }else if(tick%3==2 && h->held>=0){character_button_function(id,BUTTON_UNPRESS,h->held,0);h->held=-1;}
    if(h->form)kz_druid_strike(kz_druid_p+p,id);
}
static int qa_endgame(FILE *log,int id,int layout) {
    const QaEndLayout *l=qa_end_layouts+layout;
    const int pairs=sizeof qa_duo_pairs/sizeof qa_duo_pairs[0],limit=1200,seeds=5;
    float center[3]={0};qa_ground(log,center);
    fprintf(log,"DUO_LAYOUT name=%s source=%s seeds=%d pairs=%d\n",l->name,l->source,seeds,pairs);fflush(log);
    for(int seed=0;seed<seeds;seed++)for(int pair=0;pair<pairs;pair++){
        const QaDuoPair *k=qa_duo_pairs+pair;
        qa_field_clear();main_game_frame=1000;global_luck_timer=0;
        memset(kz_druid_p,0,sizeof kz_druid_p);memset(kz_throw_p,0,sizeof kz_throw_p);
        memset(kz_tame_players,0,sizeof kz_tame_players);memset(kz_tame_animals,0,sizeof kz_tame_animals);
        memset(kz_aims,0,sizeof kz_aims);memset(kz_priest_init,0,sizeof kz_priest_init);
        unsigned hero[2]={(unsigned)id,(unsigned)(id+1)%MAX_CHARACTER};
        for(int p=0;p<2;p++){local_player_character[p]=hero[p];player_device_controls_active[p]=1;player_device_type[p]=PLAYER_DEVICE_KEYBOARD;player_device_inventory_toggle[p]=0;}
        for(int p=2;p<MAX_LOCAL_PLAYER;p++){local_player_character[p]=MAX_CHARACTER;player_device_type[p]=PLAYER_DEVICE_NONE;player_device_controls_active[p]=0;}
        unsigned base=719u*(seed+1);
        QaDuoHero h[2];
        for(int p=0;p<2;p++){
            float start[3]={center[0]-7,center[1]+(p?1.25f:-1.25f),center[2]};
            qa_duo_setup(&h[p],p,hero[p],p?k->k1:k->k0,layout,start,base);
        }
        int foe[3],remaining[3],initial=0;unsigned gen[3];
        for(int i=0;i<l->count;i++){
            float pos[3]={center[0]+6+(i?1:0),center[1]+(i==0?0:i==1?3.8f:-3.8f),center[2]};
            foe[i]=(id+i+2)%MAX_CHARACTER;
            unsigned char *b=qa_end_spawn_foe(&l->foes[i],foe[i],pos,base+251+i*149);
            initial+=remaining[i]=b[82];gen[i]=kz_tame_generation[foe[i]];
        }
        character_bone_frame_all();next_random=(base+333u)%max_random;
        int steps=0,kills=0,first=0,dealt=0;
        for(int tick=1;tick<=limit;tick++){
            int living=0;
            for(int p=0;p<2;p++){
                unsigned char *a=main_character_data[hero[p]];
                if(!main_character_on[hero[p]]||!a[82])continue;
                living++;
                int near_id=-1;float best=1e9f;
                for(int i=0;i<l->count;i++)if(remaining[i]){float dd=qa_distance_sq(a,main_character_data[foe[i]]);if(dd<best){best=dd;near_id=foe[i];}}
                if(near_id>=0)qa_duo_input(h+p,p,hero[p],hero[1-p],near_id,best,layout,tick,l->count);
            }
            if(!living)break;
            if(global_luck_timer)global_luck_timer--;
            character_update_all();character_collide_all();particle_update_all();character_bone_frame_all();character_refresh_items_all();main_game_frame++;
            steps=tick;
            for(int i=0;i<l->count;i++)if(remaining[i]){
                int life=main_character_on[foe[i]]&&kz_tame_generation[foe[i]]==gen[i]?main_character_data[foe[i]][82]:0;
                if(life<remaining[i]){dealt+=remaining[i]-life;if(!first)first=tick;}
                if(!life)kills++;
                remaining[i]=life;
            }
            for(int p=0;p<2;p++){
                int now=main_character_on[hero[p]]?main_character_data[hero[p]][82]:0;
                if(now<h[p].prior_hp)h[p].incoming+=h[p].prior_hp-now;else if(now>h[p].prior_hp)h[p].healing+=now-h[p].prior_hp;
                h[p].prior_hp=now;if(!now)h[p].ko=1;
            }
            if(kills==l->count||(!h[0].prior_hp&&!h[1].prior_hp))break;
        }
        int net=initial;for(int i=0;i<l->count;i++)net-=remaining[i];
        fprintf(log,"ENDGAME layout=%s source=%s seed=%d kit=%s p1=%s p2=%s enemy_hp=%d targets=%d ticks=%d damage=%d net=%d kills=%d dead1=%d dead2=%d hp1=%d hp2=%d remain1=%d remain2=%d incoming1=%d incoming2=%d healing1=%d healing2=%d casts1=%d casts2=%d stock1=%d stock2=%d left1=%d left2=%d flight1=%d flight2=%d first=%d\n",
            l->name,l->source,seed,k->name,qa_end_kits[k->k0].name,qa_end_kits[k->k1].name,initial,l->count,steps,dealt,net,kills,h[0].ko,h[1].ko,h[0].initial_hp,h[1].initial_hp,h[0].prior_hp,h[1].prior_hp,h[0].incoming,h[1].incoming,h[0].healing,h[1].healing,h[0].casts,h[1].casts,h[0].stock,h[1].stock,qa_end_resource(main_character_data[hero[0]],h[0].weapon),qa_end_resource(main_character_data[hero[1]],h[1].weapon),h[0].flight_ticks,h[1].flight_ticks,first);fflush(log);
        if(!steps)exit(824);
    }
    fprintf(log,"PASS endgame layout=%s trials=%d\n",l->name,pairs*seeds);fflush(log);return 1;
}
