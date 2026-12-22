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
                float reach=form==2 && side==1?5.5f:form==5 && side==1?3.0f:2.5f;
                if(best>reach*reach)memcpy(hero+12,q,8);else memcpy(hero+12,hero,8);
                memset(hero+176,0,2);
                if(tick%3==1 && best<(form==2 && side==1?64.f:20.25f)){
                    character_button_function(id,BUTTON_PRESS,side,0);attacked=1;
                }else if(tick%3==2 && attacked){
                    character_button_function(id,BUTTON_UNPRESS,side,0);attacked=0;
                }
                if(global_luck_timer>0)global_luck_timer--;
                // The normal input loop delivers deferred animal hit contacts.
                // This synthetic motion loop calls that same contact routine before updating actors.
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
            if(foe_dist>.25f)moved++;
            if(hero_dist>.25f)walked++;
            if(received)retaliated++;
            if(dealt)damaged++;
            if(!steps || !isfinite(hero_dist) || !isfinite(foe_dist))exit(503);
            fprintf(log,"DRUID_MOTION layout=%s seed=%d form=%d attack=%d str=%d dex=%d hp=%d enemy_hp=%d ticks=%d first=%d damage=%d incoming=%d targets=%d kills=%d dead=%d walk=%.2f enemy_move=%.2f\n",
                opponents[layout],seed,form,side,str,dex,hp,initial,steps,first,dealt,received,
                faced[0]+faced[1]+faced[2],kills,dead,hero_dist,foe_dist);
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
}
