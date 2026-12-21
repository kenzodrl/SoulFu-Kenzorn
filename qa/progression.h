// Diagnostics only. The control and the duo share P1's seed, loadout,
// enemies and terrain. In a duo, the second hero is always a Soldier.
// The same basic attack policy runs for both heroes; no hit or heal is injected.
typedef struct {
    unsigned char *actor;
    int id, side, weapon, ranged, held, hp, incoming, start_ammo, spent, alive;
    int stats[3], mana;
    float x,y,moved;
} QaProgressHero;

static int qa_progress_ammo(unsigned char *p,int item){
    if(item==245)return p[85]; // Iceball orb
    if(item==59)return qa_shots_left(p,57); // Ice bow shares quiver
    return qa_shots_left(p,item);
}

static QaProgressHero qa_progress_hero(int cls,int id,int tier,float pos[3],int kit,int priest_test){
    // IDs from DEFINE.TXT and the Kenzorn item registry, in class order.
    const int late_weapon[]={160,245,208,132,59,160,224,149};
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
    if(kit==2 && cls==5){
        // Both Mystic arms of the experiment get the same legal budget:
        // buy enough max MP for Deflect and invest up to INT 30.
        while(c[83]<4){
            int cost=c[83]?1:c[217];
            if(!cost || points<cost)exit(587);
            points-=cost;
            c[83]++;
        }
        while(c[88]<30){
            if(points<=0)exit(587);
            points--;c[88]++;
        }
    }
    for(int n=0;n<points;n++){
        int stat=86+(n&1);
        if(cls==1 || cls==3)stat=(c[88]<35)?88:87;
        if(cls==4)stat=87;
        if(priest_test && cls==2)stat=c[88]<35?88:86;
        if(c[stat]>=50)stat=(c[87]<50)?87:86;
        if(c[stat]>=50)exit(581);
        c[stat]++;
    }
    c[73]=tier;c[74]=0;c[82]=c[80];c[85]=c[83];
    if(kit){
        int item=late_weapon[cls];
        // Dwarf level-10 STR is >=35 with the matched allocation.
        if(!item_type_script[item] || c[86]<item_type_str[item] ||
           c[87]<item_type_dex[item] || c[88]<item_type_int[item] ||
           c[83]<item_type_mana[item])exit(590+cls);
        c[242+side]=item;
        if(cls==3)c[218]=6; // one normal Sniper batch; raw ammo is logged
        if(kit==2 && cls==2)c[244]=4;  // equip Healer's Kiss in both matched arms
        if(kit==2 && cls==5)c[242]=249; // Deflect, other hand
    }
    c[65]=c[66]=ACTION_STAND;
    qa_trial_pose(id,0,0);
    QaProgressHero h={
        .actor=c,.id=id,.side=side,.weapon=c[242+side],.ranged=ranged,
        .hp=c[82],.alive=1,.x=pos[0],.y=pos[1],
        .stats={c[86],c[87],c[88]},.mana=c[85],
    };
    h.start_ammo=qa_progress_ammo(c,h.weapon);
    if(!h.weapon || (ranged && h.start_ammo<=0))exit(582);
    return h;
}
// Modes: original starter baseline, matched late loadout, paired support.
static void qa_run_progression_trial(FILE *log,int id,int tier,int mode){
    float center[3]={0};
    qa_ground(log,center);
    int count=tier==5?2:1;
    unsigned moved=0,damage_trials=0;
    int trials=0;
    unsigned actual_casts[8]={0};
    const int priest_test=mode==7;
    unsigned actual_rite[7]={0};
    for(int cls=0;cls<8;cls++){
    if(priest_test ? cls>2 : ((mode==2 && cls!=2 && cls!=5) || (mode>=3 && cls!=3)))continue;
    const int arms=priest_test?(cls==2?4:1):(mode>=3?3:2);
    for(int seed=0;seed<(priest_test?5:3);seed++)for(int arm_mode=1;arm_mode<=arms;arm_mode++){
        int party=priest_test?(arm_mode>=3?2:1):mode>=3?1:mode==2?2:arm_mode;
        int support=priest_test?!(arm_mode&1):mode==2 && arm_mode==2;
        qa_field_clear();
        main_game_frame=1000;global_luck_timer=0;
        unsigned seed_base=719u*(seed+1);
        int partner=(id+1)%MAX_CHARACTER;
        local_player_character[0]=id;
        local_player_character[1]=MAX_CHARACTER;
        next_random=seed_base%max_random;
        float pos[3]={center[0]-7,center[1]-1.5f,center[2]};
        QaProgressHero heroes[2]={qa_progress_hero(cls,id,mode>=3 && !priest_test?10:tier,pos,mode>=3?0:mode,priest_test),{0}};
        if(mode>=3 && !priest_test){
            QaProgressHero *g=&heroes[0];
            unsigned char *actor=g->actor;
            const int weapons[]={8,132,133}; // Gonne, Sniper, Bazooka
            int wanted_int=mode==4?35:50;
            int shift=wanted_int-actor[88];
            if(shift<0 || actor[87]<shift || actor[83] || actor[85])exit(601);
            actor[87]-=shift;
            actor[88]+=shift;
            g->stats[1]=actor[87];
            g->stats[2]=actor[88];
            int item=weapons[arm_mode-1];
            if(!item_type_script[item] || actor[86]<item_type_str[item] ||
               actor[87]<item_type_dex[item] || actor[88]<item_type_int[item] ||
               actor[83]<item_type_mana[item])exit(602);
            actor[243]=g->weapon=item;
            if(item==132)actor[218]=12;
            if(item==133)actor[219]=6;
            g->start_ammo=qa_progress_ammo(actor,item);
            if(g->start_ammo<=0)exit(603);
            qa_trial_pose(id,0,0);
        }
        if(party==2){
            pos[1]+=3.f;
            next_random=(seed_base+103u)%max_random;
            heroes[1]=qa_progress_hero(0,partner,tier,pos,0,0);
        }
        int foe[2]={0},arm[2]={0},shield[2]={0},hp[2]={0},remaining[2]={0};
        float foe_pos[2][2];
        int initial=0,kills=0,steps=0,first=0,dealt=0,cast=0,p2_healed=0;
        int first_cast=0, last_attempt=-40;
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
        if(priest_test && cls==2){
            // Each seed begins without cooldowns or effects carried between arms.
            kz_priest_init[0]=0;
            kz_priest_sync(0,id,1);
        }
        int rite_trial[7]={0};
        int hp1_start=heroes[0].hp,hp2_start=heroes[1].hp;
        next_random=(seed_base+333u)%max_random;
        for(int tick=1;tick<=375;tick++){
            QaProgressHero *a=&heroes[0],*mate=&heroes[1];
            if(priest_test && cls==2 && support && a->alive &&
               tick-last_attempt>=60 && (a->actor[65]==ACTION_STAND || a->actor[65]==ACTION_WALK)){
                unsigned char *c=a->actor;
                unsigned char *recipient=party==2 && mate->alive?mate->actor:c;
                const int recipient_id=recipient==c?id:partner;
                const int close=recipient==c || qa_distance_sq(c,recipient)<25.f;
                unsigned char *target=main_character_data[foe[0]];
                int spell=0;
                if(close && (c[82]+2<=c[80] || (recipient!=c && recipient[82]+2<=recipient[80])) && c[85]>=2)
                    spell=2;
                else if(tier>=5 && close && c[85]>=2 && !(kz_priest_buff_apply(recipient_id,recipient_id,0)>>2))
                    spell=5;
                else if(tier>=2 && close && c[85]>=2 && !(kz_priest_buff_apply(recipient_id,recipient_id,0)&3u) &&
                        (!rite_trial[3] || recipient[82]+2<=recipient[80]))
                    spell=3;
                else if(c[85] && qa_distance_sq(c,target)<130.f && (party==1 || c[85]>2))
                    spell=1;
                if(spell){
                    unsigned char *face=(spell==1 || recipient==c)?target:recipient;
                    float x,y,tx,ty;
                    memcpy(&x,c,4);memcpy(&y,c+4,4);memcpy(&tx,face,4);memcpy(&ty,face+4,4);
                    float angle=atan2f(ty-y,tx-x), front[2]={cosf(angle),sinf(angle)};
                    unsigned short facing=(unsigned short)(int)(angle*10430.37835f);
                    memcpy(c+120,front,8);memcpy(c+56,&facing,2);
                    const int mp=c[85];
                    kz_priest_casting[0]=spell;
                    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,c);
                    kz_priest_casting[0]=0;
                    if(c[85]<mp){cast++;rite_trial[spell]++;if(!first_cast)first_cast=tick;}
                    last_attempt=tick;
                }
            }
            // Target the local ally through the native enchantment callback.
            // Only the scripted target selection is injected, not the effect.
            if(support && a->alive && mate->alive && cls==5 && tick==1){
                int mp=a->actor[85];
                enchant_cursor_character=id;enchant_cursor_target=partner;
                enchant_cursor_target_item=0;enchant_cursor_itemindex=249;
                call_enchantment_function();
                if(a->actor[85]<mp && (mate->actor[216]&32)){cast++;first_cast=tick;}
            }
            // Use the real Kiss special while close to a wounded ally.
            // The heart must travel and collide normally to restore HP.
            if(!priest_test && support && a->alive && mate->alive && cls==2 &&
               mate->hp<mate->actor[80] && a->hp>2 && tick-last_attempt>=40 &&
               (a->actor[65]==ACTION_STAND || a->actor[65]==ACTION_WALK) &&
               qa_distance_sq(a->actor,mate->actor)<36.f){
                float x,y,tx,ty;
                memcpy(&x,a->actor,4);memcpy(&y,a->actor+4,4);
                memcpy(&tx,mate->actor,4);memcpy(&ty,mate->actor+4,4);
                unsigned short angle=(unsigned short)((int)(atan2f(ty-y,tx-x)*10430.37835f)&65535);
                memcpy(a->actor+56,&angle,2);
                int hp=a->actor[82];
                // Invoke the same native Kiss item callback as the input
                // handler. Counting immediately after a queued button missed
                // the actual HP cost until the next advance of the engine.
                unsigned short previous_item=global_item_index;
                global_item_index=4;
                fast_run_script(item_type_script[4],FAST_FUNCTION_EVENT,a->actor);
                global_item_index=previous_item;
                if(a->actor[82]<hp){cast++;if(!first_cast)first_cast=tick;}
                last_attempt=tick;
            }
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
                if(p==1 && life>h->hp)p2_healed+=life-h->hp;
                h->hp=life;
                h->alive=(life>0);
                alive+=h->alive;
                if(h->alive){
                    float xy[2];memcpy(xy,h->actor,8);
                    float d=hypotf(xy[0]-h->x,xy[1]-h->y);
                    if(d>h->moved)h->moved=d;
                    h->spent=h->start_ammo-qa_progress_ammo(h->actor,h->weapon);
                }
            }
            if(!alive || kills==count)break;
        }
        QaProgressHero *h=&heroes[0],*b=&heroes[1];
        if(!steps || !isfinite(enemy_moved) || !isfinite(h->moved) || !isfinite(b->moved))exit(584);
        if(enemy_moved>.25f)moved++;
        if(dealt)damage_trials++;
        fprintf(log,"PROGRESSION level=%d class=%s seed=%d party=%d weapon=%d str=%d dex=%d int=%d mana=%d ammo=%d enemy_hp=%d enemies=%d foe=%d.%d.%d,%d.%d.%d ticks=%d first=%d damage=%d kills=%d p1_hp=%d p1_hurt=%d p1_ammo_spent=%d p2_hp=%d p2_hurt=%d p2_ammo_spent=%d mode=%d support=%d casts=%d first_cast=%d p2_healed=%d walk=%.2f p2_walk=%.2f enemy_move=%.2f\n",
            mode>=3 && !priest_test?10:tier,qa_kit_name[cls],seed,party,h->weapon,h->stats[0],h->stats[1],h->stats[2],h->mana,h->start_ammo,initial,count,
            hp[0],arm[0],shield[0],hp[1],arm[1],shield[1],steps,first,dealt,kills,h->hp,h->incoming,h->spent,
            b->hp,b->incoming,b->spent,mode,support,cast,first_cast,p2_healed,h->moved,b->moved,enemy_moved);
        fflush(log);
        actual_casts[cls]+=cast;
        if(priest_test){
            fprintf(log,"PRIEST_MATCH tier=%d cls=%d seed=%d party=%d rites=%d hp1_start=%d hp1=%d hp2_start=%d hp2=%d hurt1=%d hurt2=%d healed2=%d kills=%d damage=%d foe_hp=%d ticks=%d bolt=%d sanctuary=%d ward=%d bless=%d mp_left=%u\n",
                tier,cls,seed,party,support,hp1_start,h->hp,hp2_start,b->hp,h->incoming,b->incoming,p2_healed,kills,dealt,initial,steps,rite_trial[1],rite_trial[2],rite_trial[3],rite_trial[5],cls==2 && h->alive?h->actor[85]:0);
            fflush(log);
            for(int i=1;i<=6;i++)actual_rite[i]+=rite_trial[i];
        }
        trials++;
    }
    }
    local_player_character[1]=MAX_CHARACTER;
    if(trials!=(priest_test?30:mode==2?12:mode>=3?9:48) || !moved || !damage_trials)exit(585);
    if(priest_test){
        if(!actual_casts[2] || (tier>=5 && !actual_rite[5]))exit(720);
        fprintf(log,"PASS measured Priest tier=%d trials=%d casts=%u\n",tier,trials,actual_casts[2]);
    } else if(mode==0)fprintf(log,"PASS progression level=%d trials=%d enemies_moved=%u with_damage=%u\n",tier,trials,moved,damage_trials);
    else fprintf(log,"PASS focused mode=%d trials=%d enemies_moved=%u with_damage=%u kiss=%u deflect=%u\n",
                 mode,trials,moved,damage_trials,actual_casts[2],actual_casts[5]);
    fflush(log);
}
