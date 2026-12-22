// Diagnostic only. Players follow a simple policy. Hostiles use the game's
// own steering and attacks. No direct damage, pinning or post-spawn teleports.
static float qa_distance_sq(unsigned char *a,unsigned char *b){
    float av[2],bv[2];memcpy(av,a,8);memcpy(bv,b,8);
    float dx=av[0]-bv[0],dy=av[1]-bv[1];
    return dx*dx+dy*dy;
}
static void qa_trial_pose(int id,unsigned short spin,unsigned short ai){
    unsigned char *p=main_character_data[id];
    memcpy(p+56,&spin,2);memcpy(p+176,&ai,2);
    memcpy(p+12,p,8);
    fast_run_script(main_character_script_start[id],FAST_FUNCTION_MODELSETUP,p);
    fast_run_script(main_character_script_start[id],FAST_FUNCTION_DEFENSERATING,p);
    memset(p+166,0,6);memset(p+194,0,4);
}
static void qa_ground(FILE *log,float *center){
    // Locate a broad, dry, traversable strip in this copy of TOWN000.
    int best=-1;
    for(int x=-36;x<=36;x+=2)for(int y=-36;y<=36;y+=2){
        float z=room_heightmap_height(roombuffer,x,y);
        if(!isfinite(z) || z<room_water_level+.3f)continue;
        int samples=0,clear=1;
        for(int i=-13;i<=13;i++)for(int j=-9;j<=9;j++){
            float here=room_heightmap_height(roombuffer,x+i,y+j);
            if(isfinite(here) && fabsf(here-z)<.35f)samples++;
            else if(abs(i)<=8 && abs(j)<=4)clear=0;
        }
        if(clear && samples>best){best=samples;center[0]=x;center[1]=y;center[2]=z;}
    }
    if(best<0)exit(501);
    fprintf(log,"GROUND x=%.2f y=%.2f z=%.2f flat=%d/513\n",center[0],center[1],center[2],best);
    fflush(log);
}
static void qa_druid_motion(FILE *log,int id){
    const char *opponents[]={"solo","group","dragon"};
    float center[3]={0};qa_ground(log,center);
    int samples=0;
    for(int layout=0;layout<3;layout++){
        int moved=0,retaliated=0,damaged=0,walked=0;
        int count=layout==1 ? 3:1;
        for(int seed=0;seed<5;seed++)for(int kit=0;kit<10;kit++){
            qa_field_clear();
            main_game_frame=1000;global_luck_timer=0;
            unsigned base=719u*(seed+1);
            next_random=base%max_random;
            float start[3]={center[0]-7,center[1],center[2]};
            const int form=1+kit/2,side=kit%2;
            local_player_character[0]=id;
            memset(kz_druid_p,0,sizeof kz_druid_p);
            unsigned char *hero=qa_field_spawn("CPLAYER",8,TEAM_GOOD,id,start);
            if(hero!=main_character_data[id] || hero[204]!=8)exit(683);
            // Same 45-point budget and five HP purchases, remaining points
            // raise Strength to cap then invest the remainder in Dexterity.
            hero[73]=10;hero[74]=0;hero[80]+=5;hero[82]=hero[80];
            unsigned points=40, need=50-hero[86];
            if(need>points)need=points;
            hero[86]+=need;hero[87]+=points-need;
            hero[65]=hero[66]=ACTION_STAND;
            qa_trial_pose(id,0,0);
            kz_druid_form(id,form);
            kz_druid_p[0].actor=id;kz_druid_p[0].room=map_current_room;
            kz_druid_p[0].generation=kz_tame_generation[id];
            if(hero[218]!=form || !model_slot_get_ptr(hero+256) || hero[85])exit(684);
            int flight_started=0;
            if(layout==2 && kz_druid_air_form(form))player_device_controls_active[0]=1;
            const int hp=hero[82],str=hero[86],dex=hero[87];
            int foe[3],remain[3],faced[3]={0},initial=0;
            float initial_x[3],initial_y[3];
            int arms[3]={0},off[3]={0};
            for(int i=0;i<count;i++){
                next_random=(base+251+i*149)%max_random;
                float pos[3]={center[0]+6+(i?1:0),center[1]+(i==0?0:i==1?3.8f:-3.8f),center[2]};
                initial_x[i]=pos[0];initial_y[i]=pos[1];
                int who=foe[i]=(id+i+1)%MAX_CHARACTER;
                unsigned char *q=qa_field_spawn(layout==2?"CDRAGON":"CSKULTON",255,TEAM_MONSTER,who,pos);
                if(q!=main_character_data[who])exit(502);
                qa_trial_pose(who,32768,1);
                initial+=remain[i]=q[82];
                arms[i]=q[243];off[i]=q[242];
            }
            character_bone_frame_all();
            next_random=(base+333)%max_random;
            int first=0,received=0,dealt=0,steps=0,attacked=0,kills=0,dead=0,prior=hp,spent=0;
            unsigned started=0,contacts=0,opportunities=0,last_contact=0;
            float min_contact_range=1000.f,min_contact_z=1000.f,max_contact_z=0.f;
            float hero_dist=0.f,foe_dist=0.f;
            for(int tick=1;tick<=375;tick++){
                int near_id=-1;
                float best=1e9f;
                for(int i=0;i<count;i++)if(remain[i]){
                    float dd=qa_distance_sq(hero,main_character_data[foe[i]]);
                    if(dd<best){best=dd;near_id=foe[i];}
                }
                if(near_id<0)break;
                unsigned char *q=main_character_data[near_id];
                // Spawn does not guarantee ground contact before the first native movement tick.
                // Take off only once the actor is actually ready, as a live player would.
                if(layout==2 && kz_druid_air_form(form) && !flight_started && kz_druid_stable(hero)){
                    kz_druid_button(id,BUTTON_PRESS,2);
                    flight_started=kz_druid_in_flight(hero);
                }
                // Supply a movement goal, never a new position. The engine
                // handles speed, facing, knockback, stun, reach and recovery.
                float reach=form==2 && side==1?5.5f:kz_druid_air_form(form) && side==1?9.f:2.5f;
                if(best>reach*reach)memcpy(hero+12,q,8);else memcpy(hero+12,hero,8);
                memset(hero+176,0,2);
                if(best<((form==2||kz_druid_air_form(form)) && side==1?(form==2?64.f:144.f):20.25f))opportunities++;
                if(tick%3==1 && best<((form==2||kz_druid_air_form(form)) && side==1?(form==2?64.f:144.f):20.25f)){
                    const unsigned before=kz_druid_p[0].strike;
                    character_button_function(id,BUTTON_PRESS,side,0);attacked=1;
                    if(before!=kz_druid_p[0].strike)started++;
                }else if(tick%3==2 && attacked){
                    character_button_function(id,BUTTON_UNPRESS,side,0);attacked=0;
                }
                if(global_luck_timer>0)global_luck_timer--;
                // The normal input loop delivers deferred animal hit contacts.
                // This synthetic motion loop calls that same contact routine before updating actors.
                const unsigned attack=kz_druid_p[0].attack;
                const unsigned contact=attack==6?4u:attack==7?5u:attack==8?6u:attack==9?6u:
                                       attack==4?13u:attack==5?7u:attack==2?5u:attack==3?8u:3u;
                if(attack && main_game_frame-kz_druid_p[0].strike>=contact && last_contact!=kz_druid_p[0].strike){
                    last_contact=kz_druid_p[0].strike;contacts++;
                    const float range=sqrtf(best),dz=fabsf(kz_tame_float(q+8)-kz_tame_float(hero+8));
                    if(range<min_contact_range)min_contact_range=range;
                    if(dz<min_contact_z)min_contact_z=dz;
                    if(dz>max_contact_z)max_contact_z=dz;
                }
                kz_druid_strike(kz_druid_p,id);
                character_update_all();character_collide_all();particle_update_all();
                character_bone_frame_all();character_refresh_items_all();main_game_frame++;
                steps=tick;
                for(int i=0;i<count;i++)if(remain[i]){
                    unsigned char *victim=main_character_data[foe[i]];
                    int active=main_character_on[foe[i]];
                    int life=active?victim[82]:0;
                    if(active){
                        float xy[2];memcpy(xy,victim,8);
                        float dist=hypotf(xy[0]-initial_x[i],xy[1]-initial_y[i]);
                        if(dist>foe_dist)foe_dist=dist;
                    }
                    if(life<remain[i]){
                        dealt+=remain[i]-life;faced[i]=1;
                        if(!first)first=tick;
                    }
                    if(!life)kills++;
                    remain[i]=life;
                }
                int now=main_character_on[id]?hero[82]:0;
                if(now<prior)received+=prior-now;
                prior=now;
                if(main_character_on[id]){
                    float xy[2];memcpy(xy,hero,8);
                    float dist=hypotf(xy[0]-start[0],xy[1]-start[1]);
                    if(dist>hero_dist)hero_dist=dist;
                    spent=0;
                }
                if(!now){dead=1;break;}
                if(kills==count)break;
            }
            if(layout==2 && kz_druid_air_form(form) && steps>30 && !flight_started)exit(755);
            if(foe_dist>.25f)moved++;
            if(hero_dist>.25f)walked++;
            if(received)retaliated++;
            if(dealt)damaged++;
            if(!steps || !isfinite(hero_dist) || !isfinite(foe_dist))exit(503);
            fprintf(log,"DRUID_MOTION layout=%s seed=%d form=%d attack=%d str=%d dex=%d hp=%d enemy_hp=%d ticks=%d first=%d damage=%d incoming=%d targets=%d kills=%d dead=%d walk=%.2f enemy_move=%.2f\n",
                opponents[layout],seed,form,side,str,dex,hp,initial,steps,first,dealt,received,
                faced[0]+faced[1]+faced[2],kills,dead,hero_dist,foe_dist);
            fprintf(log,"DRUID_DIAG layout=%s seed=%d form=%d attack=%d opportunities=%u started=%u contacts=%u min_range=%.2f min_z=%.2f max_z=%.2f\n",opponents[layout],seed,form,side,opportunities,started,contacts,min_contact_range,min_contact_z,max_contact_z);
            (void)spent; (void)arms; (void)off;
            fflush(log);samples++;
        }
        fprintf(log,"DRUID_LIVE layout=%s trials=50 enemies_moved=%d player_moved=%d received=%d dealt=%d\n",
                opponents[layout],moved,walked,retaliated,damaged);fflush(log);
        if(!moved || !walked)exit(685);
    }
    if(samples!=150)exit(686);
    fprintf(log,"PASS 150 live Druid combat samples across five forms and both attacks\n");fflush(log);
}


// Matched endgame comparison. All variants spend the same 45 points at level
// ten and get the highest legal ordinary armor. No tame, buffs or potions.
// 6s common enemies, 20s dragon; alternate hands only for legal dual weapons.
static void qa_soldier_elf_motion(FILE *log,int id){
    const char *opponents[]={"solo","group","dragon"};
    const char *kitname[]={"SoldierDragonDual","SoldierObsidianDual","SoldierDragonShield","SoldierIceDual","SoldierFastDual","ElfWildwood","ElfIceLongbow","ElfLongbow"};
    float center[3]={0};qa_ground(log,center);
    int samples=0;
    for(int layout=0;layout<3;layout++){
        const int count=layout==1?3:1;
        const int limit=layout==2?1200:375;
        for(int seed=0;seed<5;seed++)for(int kit=0;kit<8;kit++){
            qa_field_clear();main_game_frame=1000;global_luck_timer=0;
            const unsigned base=719u*(seed+1);
            next_random=base%max_random;
            float start[3]={center[0]-7,center[1],center[2]};
            const int elf=kit>=5,dual=kit==0||kit==1||kit==3||kit==4;
            const int right=elf?0:kit==1?168:kit==3?179:176;
            const int left=elf?(kit==5?134:kit==6?63:60):dual?right:52;
            unsigned char *hero=qa_field_spawn("CPLAYER",elf?4:0,TEAM_GOOD,id,start);
            if(hero!=main_character_data[id] || hero[204]!=(elf?4:0))exit(692);
            local_player_character[0]=id;
            hero[73]=10;hero[74]=0;hero[80]+=5;hero[82]=hero[80];
            unsigned points=40;
            if(elf){
                unsigned need=50-hero[87];if(need>points)need=points;
                hero[87]+=need;points-=need;hero[86]+=points;
            }else{
                // Dragon sword requires DEX30; Obsidian DEX25. The fast
                // variant buys enough STR for full tier-five armor first.
                unsigned need=(kit==1?25:30)>hero[87]?(kit==1?25:30)-hero[87]:0;
                if(need>points)exit(693);
                hero[87]+=need;points-=need;
                if(kit==4){
                    need=30>hero[86]?30-hero[86]:0;
                    if(need>points)exit(694);
                    hero[86]+=need;points-=need;
                    hero[87]+=points;
                }else hero[86]+=points;
            }
            if(hero[86]>50||hero[87]>50)exit(695);
            hero[243]=(unsigned char)right;hero[242]=(unsigned char)left;
            if(hero[86]<item_type_str[left]||hero[87]<item_type_dex[left]||
               (right&&(hero[86]<item_type_str[right]||hero[87]<item_type_dex[right])))exit(696);
            // Choose best legal armor for the build, not a free STR bypass.
            const int tier=hero[86]>=30?4:hero[86]>=25?3:hero[86]>=20?2:hero[86]>=15?1:0;
            hero[246]=64+4*tier;hero[247]=84+4*tier;hero[248]=104+4*tier;
            // Same supply constraint for both Elf variants: 80 arrows,
            // no resupply inside the test or consumables.
            if(elf){for(unsigned k=224;k<240;k++)hero[k]=0;for(unsigned k=224;k<232;k++)hero[k]=10;}
            hero[65]=hero[66]=ACTION_STAND;qa_trial_pose(id,0,0);
            const int hp=hero[82],stock=elf?qa_shots_left(hero,57):0,str=hero[86],dex=hero[87];
            if(elf&&stock!=80)exit(697);
            int foe[3],remain[3],faced[3]={0},initial=0;
            float initial_x[3],initial_y[3];
            for(int i=0;i<count;i++){
                next_random=(base+251+i*149)%max_random;
                float pos[3]={center[0]+6+(i?1:0),center[1]+(i==0?0:i==1?3.8f:-3.8f),center[2]};
                initial_x[i]=pos[0];initial_y[i]=pos[1];
                const int who=foe[i]=(id+i+1)%MAX_CHARACTER;
                unsigned char *q=qa_field_spawn(layout==2?"CDRAGON":"CSKULTON",255,TEAM_MONSTER,who,pos);
                if(q!=main_character_data[who])exit(698);
                qa_trial_pose(who,32768,1);initial+=remain[i]=q[82];
            }
            character_bone_frame_all();next_random=(base+333)%max_random;
            int first=0,received=0,dealt=0,steps=0,kills=0,dead=0,prior=hp,spent=0;
            int held=-1,side=elf?0:1,attempts=0,started=0,opportunity=0,press_left=0,press_right=0;
            float walk=0.f,foe_dist=0.f;
            for(int tick=1;tick<=limit;tick++){
                int near_id=-1;float best=1e9f;
                for(int i=0;i<count;i++)if(remain[i]){
                    float dd=qa_distance_sq(hero,main_character_data[foe[i]]);
                    if(dd<best){best=dd;near_id=foe[i];}
                }
                if(near_id<0)break;
                unsigned char *q=main_character_data[near_id];
                const float dz=fabsf(kz_tame_float(q+8)-kz_tame_float(hero+8));
                const float reach=elf?9.f:2.5f;
                if(best>reach*reach)memcpy(hero+12,q,8);else memcpy(hero+12,hero,8);
                memset(hero+176,0,2);
                // Geometric range window is a proxy, not guaranteed contact.
                if(best<(elf?256.f:20.25f) && (elf || dz<3.0f))opportunity++;
                const unsigned action=hero[65],left_timer=kz_tame_u16(hero+194),right_timer=kz_tame_u16(hero+196);
                if(tick%3==1 && best<(elf?256.f:20.25f)){
                    // Alternate legal hand inputs even when the engine queues
                    // the animation until its next update. Prefer a ready hand.
                    if(dual && kz_tame_u16(hero+194+side*2) && !kz_tame_u16(hero+194+(1-side)*2))side=1-side;
                    character_button_function(id,BUTTON_PRESS,side,0);
                    held=side;attempts++;
                    if(side)press_right++;else press_left++;
                    if(dual)side=1-side;
                }else if(tick%3==2 && held>=0){
                    character_button_function(id,BUTTON_UNPRESS,held,0);held=-1;
                }
                if(global_luck_timer>0)global_luck_timer--;
                character_update_all();character_collide_all();particle_update_all();
                character_bone_frame_all();character_refresh_items_all();main_game_frame++;
                steps=tick;
                const unsigned next_action=hero[65];
                if(kz_tame_u16(hero+194)>left_timer || kz_tame_u16(hero+196)>right_timer ||
                   ((next_action>=ACTION_BASH_LEFT && next_action<=ACTION_SLASH_RIGHT) && next_action!=action))started++;
                for(int i=0;i<count;i++)if(remain[i]){
                    unsigned char *victim=main_character_data[foe[i]];
                    const int active=main_character_on[foe[i]],life=active?victim[82]:0;
                    if(active){
                        float xy[2];memcpy(xy,victim,8);
                        const float dist=hypotf(xy[0]-initial_x[i],xy[1]-initial_y[i]);
                        if(dist>foe_dist)foe_dist=dist;
                    }
                    if(life<remain[i]){dealt+=remain[i]-life;faced[i]=1;if(!first)first=tick;}
                    if(!life)kills++;
                    remain[i]=life;
                }
                const int now=main_character_on[id]?hero[82]:0;
                if(now<prior)received+=prior-now;
                prior=now;
                if(main_character_on[id]){
                    float xy[2];memcpy(xy,hero,8);
                    const float dist=hypotf(xy[0]-start[0],xy[1]-start[1]);
                    if(dist>walk)walk=dist;
                    if(elf)spent=stock-qa_shots_left(hero,57);
                }
                if(!now){dead=1;break;}
                if(kills==count)break;
            }
            if(!steps||!isfinite(walk)||!isfinite(foe_dist))exit(699);
            fprintf(log,"SE_MOTION layout=%s seed=%d kit=%s str=%d dex=%d armor=%d left=%d right=%d hp=%d enemy_hp=%d ticks=%d first=%d damage=%d incoming=%d targets=%d kills=%d dead=%d opportunity=%d attempts=%d started=%d press_left=%d press_right=%d spent=%d walk=%.2f enemy_move=%.2f\n",
                opponents[layout],seed,kitname[kit],str,dex,tier+1,left,right,hp,initial,steps,first,dealt,received,faced[0]+faced[1]+faced[2],kills,dead,opportunity,attempts,started,press_left,press_right,spent,walk,foe_dist);
            fflush(log);samples++;
        }
    }
    if(samples!=120)exit(700);
    fprintf(log,"PASS 120 matched Soldier and Elf moving combat samples\n");fflush(log);
}

static void qa_motion(FILE *log,int id){
    const char *opponents[]={"solo","group","dragon"};
    float center[3]={0};qa_ground(log,center);
    int samples=0;
    for(int layout=0;layout<3;layout++){
        int moved=0,retaliated=0,damaged=0,walked=0;
        int count=layout==1 ? 3:1;
        for(int seed=0;seed<5;seed++)for(int kit=0;kit<13;kit++){
            qa_field_clear();
            main_game_frame=1000;global_luck_timer=0;
            unsigned base=719u*(seed+1);
            next_random=base%max_random;
            float start[3]={center[0]-7,center[1],center[2]};
            unsigned char *hero=qa_level_ten(kit,id,start);
            int gun=qa_gun[kit],side=(gun==232 || gun==57)?0:1;
            int ranged=!side || qa_job[kit]==3;
            hero[65]=hero[66]=ACTION_STAND;
            qa_trial_pose(id,0,0);
            int hp=hero[82],stock=qa_shots_left(hero,gun),dex=hero[87],intel=hero[88];
            int foe[3],remain[3],faced[3]={0},initial=0;
            float initial_x[3],initial_y[3];
            int arms[3]={0},off[3]={0};
            for(int i=0;i<count;i++){
                next_random=(base+251+i*149)%max_random;
                float pos[3]={center[0]+6+(i?1:0),center[1]+(i==0?0:i==1?3.8f:-3.8f),center[2]};
                initial_x[i]=pos[0];initial_y[i]=pos[1];
                int who=foe[i]=(id+i+1)%MAX_CHARACTER;
                unsigned char *q=qa_field_spawn(layout==2?"CDRAGON":"CSKULTON",255,TEAM_MONSTER,who,pos);
                if(q!=main_character_data[who])exit(502);
                qa_trial_pose(who,32768,1);
                initial+=remain[i]=q[82];
                arms[i]=q[243];off[i]=q[242];
            }
            character_bone_frame_all();
            next_random=(base+333)%max_random;
            int first=0,received=0,dealt=0,steps=0,attacked=0,kills=0,dead=0,prior=hp,spent=0;
            float hero_dist=0.f,foe_dist=0.f;
            for(int tick=1;tick<=375;tick++){
                int near_id=-1;
                float best=1e9f;
                for(int i=0;i<count;i++)if(remain[i]){
                    float dd=qa_distance_sq(hero,main_character_data[foe[i]]);
                    if(dd<best){best=dd;near_id=foe[i];}
                }
                if(near_id<0)break;
                unsigned char *q=main_character_data[near_id];
                // Supply a movement goal, never a new position. The engine
                // handles speed, facing, knockback, stun, reach and recovery.
                float reach=ranged?9.f:2.5f;
                if(best>reach*reach)memcpy(hero+12,q,8);else memcpy(hero+12,hero,8);
                memset(hero+176,0,2);
                if(tick%3==1 && best<(ranged?256.f:20.25f)){
                    character_button_function(id,BUTTON_PRESS,side,0);attacked=1;
                }else if(tick%3==2 && attacked){
                    character_button_function(id,BUTTON_UNPRESS,side,0);attacked=0;
                }
                if(global_luck_timer>0)global_luck_timer--;
                character_update_all();character_collide_all();particle_update_all();
                character_bone_frame_all();character_refresh_items_all();main_game_frame++;
                steps=tick;
                for(int i=0;i<count;i++)if(remain[i]){
                    unsigned char *victim=main_character_data[foe[i]];
                    int active=main_character_on[foe[i]];
                    int life=active?victim[82]:0;
                    if(active){
                        float xy[2];memcpy(xy,victim,8);
                        float dist=hypotf(xy[0]-initial_x[i],xy[1]-initial_y[i]);
                        if(dist>foe_dist)foe_dist=dist;
                    }
                    if(life<remain[i]){
                        dealt+=remain[i]-life;faced[i]=1;
                        if(!first)first=tick;
                    }
                    if(!life)kills++;
                    remain[i]=life;
                }
                int now=main_character_on[id]?hero[82]:0;
                if(now<prior)received+=prior-now;
                prior=now;
                if(main_character_on[id]){
                    float xy[2];memcpy(xy,hero,8);
                    float dist=hypotf(xy[0]-start[0],xy[1]-start[1]);
                    if(dist>hero_dist)hero_dist=dist;
                    spent=stock-qa_shots_left(hero,gun);
                }
                if(!now){dead=1;break;}
                if(kills==count)break;
            }
            if(foe_dist>.25f)moved++;
            if(hero_dist>.25f)walked++;
            if(received)retaliated++;
            if(dealt)damaged++;
            if(!steps || !isfinite(hero_dist) || !isfinite(foe_dist))exit(503);
            fprintf(log,"MOTION layout=%s seed=%d kit=%d class=%s gun=%d dex=%d int=%d hp=%d enemy_hp=%d arms=%d.%d,%d.%d,%d.%d ticks=%d first=%d damage=%d incoming=%d targets=%d kills=%d dead=%d spent=%d walk=%.2f enemy_move=%.2f\n",
                opponents[layout],seed,kit,qa_kit_name[kit],gun,dex,intel,hp,initial,arms[0],off[0],arms[1],off[1],arms[2],off[2],
                steps,first,dealt,received,faced[0]+faced[1]+faced[2],kills,dead,spent,hero_dist,foe_dist);
            fflush(log);samples++;
        }
        fprintf(log,"LIVE layout=%s trials=65 enemies_moved=%d player_moved=%d received=%d dealt=%d\n",
                opponents[layout],moved,walked,retaliated,damaged);fflush(log);
        if(!moved || !walked || !damaged)exit(504);
    }
    if(samples!=195)exit(505);
    fprintf(log,"PASS 195 live combat samples across eight classes\n");fflush(log);
    qa_druid_motion(log,id);
    qa_soldier_elf_motion(log,id);
}

