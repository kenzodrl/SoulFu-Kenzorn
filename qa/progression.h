// Diagnostics only. The control and the duo share P1's seed, loadout,
// enemies and terrain. In a duo, the second hero is always a Soldier.
// The same basic attack policy runs for both heroes; no hit or heal is injected.
typedef struct {
    unsigned char *actor;
    int id, side, weapon, ranged, held, hp, incoming, start_ammo, spent, alive;
    int stats[3], mana;
    float x,y,moved;
} QaProgressHero;

static QaProgressHero qa_progress_hero(int cls,int id,int tier,float pos[3]){
    unsigned char *c=qa_field_spawn("CPLAYER",cls,TEAM_GOOD,id,pos);
    if(c!=main_character_data[id] || c[204]!=cls)exit(580);
    const int side=cls==1 || cls==4 ? 0 : 1;
    const int ranged=!side || cls==3;
    if(cls==1)c[242]=232; // fixed Magic Missile; do not randomize between spells
    int points=5*(tier-1);
    int hp_bonus=tier>1?5:0;
    c[80]+=hp_bonus;
    points-=hp_bonus;
    if(cls==1 && points>=c[217] && c[217]){
        points-=c[217];
        c[83]++;
    }
    for(int n=0;n<points;n++){
        int stat=86+(n&1);
        if(cls==1 || cls==3)stat=(c[88]<35)?88:87;
        if(cls==4)stat=87;
        if(c[stat]>=50)stat=(c[87]<50)?87:86;
        if(c[stat]>=50)exit(581);
        c[stat]++;
    }
    c[73]=tier;c[74]=0;c[82]=c[80];c[85]=c[83];
    c[65]=c[66]=ACTION_STAND;
    qa_trial_pose(id,0,0);
    QaProgressHero h={
        .actor=c,.id=id,.side=side,.weapon=c[242+side],.ranged=ranged,
        .hp=c[82],.alive=1,.x=pos[0],.y=pos[1],
        .stats={c[86],c[87],c[88]},.mana=c[85],
    };
    h.start_ammo=qa_shots_left(c,h.weapon);
    if(!h.weapon || (ranged && h.start_ammo<=0))exit(582);
    return h;
}
static void qa_run_progression_trial(FILE *log,int id,int tier){
    float center[3]={0};
    qa_ground(log,center);
    int count=tier==5?2:1;
    unsigned moved=0,damage_trials=0;
    int trials=0;
    for(int cls=0;cls<8;cls++)for(int seed=0;seed<3;seed++)for(int party=1;party<=2;party++){
        qa_field_clear();
        main_game_frame=1000;global_luck_timer=0;
        unsigned seed_base=719u*(seed+1);
        int partner=(id+1)%MAX_CHARACTER;
        local_player_character[0]=id;
        local_player_character[1]=MAX_CHARACTER;
        next_random=seed_base%max_random;
        float pos[3]={center[0]-7,center[1]-1.5f,center[2]};
        QaProgressHero heroes[2]={qa_progress_hero(cls,id,tier,pos),{0}};
        if(party==2){
            pos[1]+=3.f;
            next_random=(seed_base+103u)%max_random;
            heroes[1]=qa_progress_hero(0,partner,tier,pos);
        }
        int foe[2]={0},arm[2]={0},shield[2]={0},hp[2]={0},remaining[2]={0};
        float foe_pos[2][2];
        int initial=0,kills=0,steps=0,first=0,dealt=0;
        float enemy_moved=0.f;
        for(int k=0;k<count;k++){
            next_random=(seed_base+251u+k*149u)%max_random;
            float spot[3]={center[0]+6,center[1]+(k?3.f:0.f),center[2]};
            memcpy(foe_pos[k],spot,sizeof foe_pos[k]);
            foe[k]=(id+2+k)%MAX_CHARACTER;
            unsigned char *e=qa_field_spawn(tier==10?"CDRAGON":"CSKULTON",255,TEAM_MONSTER,foe[k],spot);
            qa_trial_pose(foe[k],32768,1);
            initial+=(hp[k]=remaining[k]=e[82]);
            arm[k]=e[243];
            shield[k]=e[242];
        }
        local_player_character[1]=(party==2)?partner:MAX_CHARACTER;
        character_bone_frame_all();
        next_random=(seed_base+333u)%max_random;
        for(int tick=1;tick<=375;tick++){
            for(int p=0;p<party;p++){
                QaProgressHero *h=&heroes[p];
                if(!h->alive)continue;
                float best=1e9f;
                unsigned char *nearest=NULL;
                for(int k=0;k<count;k++)if(remaining[k]){
                    unsigned char *e=main_character_data[foe[k]];
                    float d=qa_distance_sq(h->actor,e);
                    if(d<best){best=d;nearest=e;}
                }
                if(!nearest)exit(583);
                float reach=h->ranged?9.f:2.5f;
                memcpy(h->actor+12,(best>reach*reach)?nearest:h->actor,8);
                memset(h->actor+176,0,2);
                if(tick%3==1 && best<(h->ranged?256.f:20.25f)){
                    character_button_function(h->id,BUTTON_PRESS,h->side,0);
                    h->held=1;
                }else if(tick%3==2 && h->held){
                    character_button_function(h->id,BUTTON_UNPRESS,h->side,0);
                    h->held=0;
                }
            }
            if(global_luck_timer>0)global_luck_timer--;
            character_update_all();character_collide_all();particle_update_all();
            character_bone_frame_all();character_refresh_items_all();main_game_frame++;
            steps=tick;
            for(int k=0;k<count;k++)if(remaining[k]){
                unsigned char *e=main_character_data[foe[k]];
                int life=main_character_on[foe[k]]?e[82]:0;
                if(main_character_on[foe[k]]){
                    float xy[2];memcpy(xy,e,8);
                    float d=hypotf(xy[0]-foe_pos[k][0],xy[1]-foe_pos[k][1]);
                    if(d>enemy_moved)enemy_moved=d;
                }
                if(life<remaining[k]){
                    dealt+=remaining[k]-life;
                    if(!first)first=tick;
                }
                if(!life)kills++;
                remaining[k]=life;
            }
            int alive=0;
            for(int p=0;p<party;p++){
                QaProgressHero *h=&heroes[p];
                if(!h->alive)continue;
                int life=main_character_on[h->id]?h->actor[82]:0;
                if(life<h->hp)h->incoming+=h->hp-life;
                h->hp=life;
                h->alive=(life>0);
                alive+=h->alive;
                if(h->alive){
                    float xy[2];memcpy(xy,h->actor,8);
                    float d=hypotf(xy[0]-h->x,xy[1]-h->y);
                    if(d>h->moved)h->moved=d;
                    h->spent=h->start_ammo-qa_shots_left(h->actor,h->weapon);
                }
            }
            if(!alive || kills==count)break;
        }
        QaProgressHero *h=&heroes[0],*b=&heroes[1];
        if(!steps || !isfinite(enemy_moved) || !isfinite(h->moved) || !isfinite(b->moved))exit(584);
        if(enemy_moved>.25f)moved++;
        if(dealt)damage_trials++;
        fprintf(log,"PROGRESSION level=%d class=%s seed=%d party=%d weapon=%d str=%d dex=%d int=%d mana=%d ammo=%d enemy_hp=%d enemies=%d foe=%d.%d.%d,%d.%d.%d ticks=%d first=%d damage=%d kills=%d p1_hp=%d p1_hurt=%d p1_ammo_spent=%d p2_hp=%d p2_hurt=%d p2_ammo_spent=%d walk=%.2f p2_walk=%.2f enemy_move=%.2f\n",
            tier,qa_kit_name[cls],seed,party,h->weapon,h->stats[0],h->stats[1],h->stats[2],h->mana,h->start_ammo,initial,count,
            hp[0],arm[0],shield[0],hp[1],arm[1],shield[1],steps,first,dealt,kills,h->hp,h->incoming,h->spent,
            b->hp,b->incoming,b->spent,h->moved,b->moved,enemy_moved);
        fflush(log);
        trials++;
    }
    local_player_character[1]=MAX_CHARACTER;
    if(trials!=48 || !moved || !damage_trials)exit(585);
    fprintf(log,"PASS progression level=%d trials=%d enemies_moved=%u with_damage=%u\n",tier,trials,moved,damage_trials);
    fflush(log);
}
