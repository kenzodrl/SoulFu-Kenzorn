// Drive two native adapters concurrently using keyboard and simulated gamepad
// axes, then verify both slots and view coordinates remain independent.
static void qa_priest_duo(FILE *trace,int p,int id,int ally,unsigned char *a,unsigned char *b) {
    int q=p^1;
    KzPriestGesture prior[2]={kz_priest_state[p],kz_priest_state[q]};
    int device[2]={player_device_type[p],player_device_type[q]};
    int previous[2]={local_player_character[p],local_player_character[q]};
    int init[2]={kz_priest_init[p],kz_priest_init[q]};
    int room[2]={kz_priest_room[p],kz_priest_room[q]};
    int pause=pause_active;
    int bags[2]={player_device_inventory_toggle[p],player_device_inventory_toggle[q]};
    float oldaxis[2]={player_device_xy[q][0],player_device_xy[q][1]};
    unsigned char ea[4],eb[4];
    unsigned char oa=a[65],da=a[66],ob=b[65],db=b[66],bc=b[204],bl=b[73],bi=b[88];
    unsigned short am,bm,no=MAX_CHARACTER;
    memcpy(&am,a+164,2);memcpy(&bm,b+164,2);
    memcpy(a+164,&no,2);memcpy(b+164,&no,2);
    memcpy(ea,a+242,4);memcpy(eb,b+242,4);
    memset(a+242,0,4);memset(b+242,0,4);
    a[245]=KZ_PRIEST_RITE;b[242]=KZ_PRIEST_RITE; // Both are remapped.
    b[204]=KZ_PRIEST_CLASS;b[73]=8;b[88]=50;
    a[65]=a[66]=b[65]=b[66]=ACTION_STAND;
    player_device_type[p]=PLAYER_DEVICE_KEYBOARD;
    player_device_type[q]=PLAYER_DEVICE_JOYSTICK_1;
    player_device_inventory_toggle[p]=player_device_inventory_toggle[q]=0;
    local_player_character[p]=id;local_player_character[q]=ally;
    pause_active=0;
    kz_priest_sync(p,id,1);kz_priest_sync(q,ally,1);
    unsigned int mana_a=a[85],mana_b=b[85];
    // Neutral gamepad axes until both menus are open.
    player_device_xy[q][0]=player_device_xy[q][1]=0.f;
    player_device_button_pressed[p][3]=player_device_button_pressed[q][0]=1;
    kz_priest_input(p,a);kz_priest_input(q,b);
    if(kz_priest_state[p].phase!=KZ_PRIEST_PENDING ||
       kz_priest_state[q].phase!=KZ_PRIEST_PENDING)exit(677);
    kz_priest_state[p].pressed=kz_priest_state[q].pressed=main_game_frame-KZ_PRIEST_HOLD_FRAMES;
    player_device_xy[q][0]=-.87f;player_device_xy[q][1]=.5f;
    kz_priest_input(p,a);kz_priest_input(q,b);
    if(kz_priest_read(id,0)<0 || kz_priest_read(ally,0)!=5)exit(678);
    float x1,y1,u1,x2,y2,u2;
    kz_priest_layout(p,&x1,&y1,&u1);kz_priest_layout(q,&x2,&y2,&u2);
    if(fabsf(x1-x2)<13.3f*(u1+u2) || y1!=y2)exit(679);
    kz_priest_state[p].hover=0;
    player_device_xy[q][0]=player_device_xy[q][1]=0.f;
    player_device_button_unpressed[p][3]=player_device_button_unpressed[q][0]=1;
    kz_priest_input(p,a);kz_priest_input(q,b);
    if(kz_priest_state[p].selected!=1 || kz_priest_state[q].selected!=1 ||
       a[85]!=mana_a || b[85]!=mana_b)exit(680);
    // Both players can own a distinct targeting cursor without changing
    // each other's selected spell, position or mana.
    float oldcam[2]={map_side_xy[0],map_side_xy[1]};
    map_side_xy[0]=1;map_side_xy[1]=0;
    kz_aim_start(p,id,3,3);kz_aim_start(q,ally,0,5);
    player_device_xy[p][0]=1;player_device_xy[p][1]=0;
    player_device_xy[q][0]=-1;player_device_xy[q][1]=0;
    kz_priest_input(p,a);kz_priest_input(q,b);
    if(kz_aims[p].dx<=0 || kz_aims[q].dx>=0 || a[85]!=mana_a || b[85]!=mana_b)exit(739);
    // Another gameplay action cancels; no stale input reaches the actor.
    player_device_button_pressed[p][0]=1;kz_priest_input(p,a);
    if(kz_aims[p].kind || !kz_aims[q].kind || player_device_button_pressed[p][0])exit(739);
    kz_aim_clear(q);
    map_side_xy[0]=oldcam[0];map_side_xy[1]=oldcam[1];
    player_device_xy[p][0]=player_device_xy[p][1]=0.f;
    fprintf(trace,"PASS Priest simultaneous remapped wheels use independent keyboard and simulated gamepad, neutral release cancels\n");fflush(trace);
    fprintf(trace,"PASS Priest independent aim cursors and cancellation\n");fflush(trace);
    memcpy(a+242,ea,4);memcpy(b+242,eb,4);
    memcpy(a+164,&am,2);memcpy(b+164,&bm,2);
    a[65]=oa;a[66]=da;b[65]=ob;b[66]=db;b[204]=bc;b[73]=bl;b[88]=bi;
    pause_active=pause;
    player_device_xy[q][0]=oldaxis[0];player_device_xy[q][1]=oldaxis[1];
    int slots[2]={p,q};
    for(int j=0;j<2;j++){
        int t=slots[j];
        kz_priest_state[t]=prior[j];kz_priest_init[t]=init[j];kz_priest_room[t]=room[j];
        local_player_character[t]=previous[j];player_device_type[t]=device[j];
        player_device_inventory_toggle[t]=bags[j];
    }
}
// Invoke shipped particle callbacks using the event/target fields normally set
// by the collision engine. This does not exercise physical projectile travel.
static int qa_rite_particle(const char *name,int owner) {
    unsigned char *script=kz_priest_damage_asset(name);
    for(int i=0;script && i<MAX_PARTICLE;i++){
        unsigned short oi;
        memcpy(&oi,main_particle_data[i]+76,2);
        if(main_particle_on[i] && main_particle_script_start[i]==script && oi==owner)return i;
    }
    return -1;
}
static int qa_rite_glow(int owner,int role) {
    unsigned char *script=kz_priest_damage_asset("KZPGLOW");
    int found=-1;
    for(int i=0;script && i<MAX_PARTICLE;i++){
        unsigned short oi;
        memcpy(&oi,main_particle_data[i]+76,2);
        if(main_particle_on[i] && main_particle_script_start[i]==script &&
           oi==owner && main_particle_data[i][72]==role){
            if(found>=0)exit(721);
            found=i;
        }
    }
    return found;
}
static void qa_rite_particle_event(FILE *trace,int i,unsigned char event,unsigned short target){
    unsigned char *part=main_particle_data[i];
    part[67]=event;
    memcpy(part+62,&target,2);
    fprintf(trace,"PRIEST_EVENT particle=%d event=%u target=%u data=%p script=%p actor=%p\n",i,event,target,(void*)part,(void*)main_particle_script_start[i],target<MAX_CHARACTER?(void*)main_character_data[target]:NULL);fflush(trace);
    kz_qa_vm_trace=trace;kz_qa_vm_budget=130;
    fast_run_script(main_particle_script_start[i],FAST_FUNCTION_EVENT,part);
    kz_qa_vm_trace=NULL;
}
static void qa_priest_undead_damage(FILE *trace,int id,int p) {
    unsigned char *a=main_character_data[id], *foes[2];
    unsigned char old_level=a[73],old_mana=a[85],old_action=a[65],old_desired=a[66];
    unsigned short old_target;memcpy(&old_target,a+62,2);
    a[73]=8;a[85]=20;a[65]=a[66]=ACTION_STAND;
    float xyz[3];memcpy(xyz,a,12);
    const char *names[]={"CZOMBI","CWRAITHE"};
    unsigned short ids[2];
    for(int j=0;j<2;j++){
        unsigned char *script=kz_priest_damage_asset(names[j]);
        if(!script)exit(751);
        global_spawn_class=255;global_spawn_owner=MAX_CHARACTER;
        global_spawn_team=TEAM_EVIL;global_spawn_subtype=192;
        foes[j]=obj_spawn(CHARACTER,xyz[0]+1.5f+j*.5f,xyz[1],xyz[2],script,MAX_CHARACTER);
        if(!foes[j])exit(751);
        ids[j]=(unsigned short)((foes[j]-main_character_data[0])/CHARACTER_SIZE);
        // Scripted hit math uses signed resistances, irrespective of backstab or attached hit effects.
        unsigned short flags;memcpy(&flags,foes[j]+60,2);
        flags|=CHAR_NO_BACKSTAB|CHAR_NO_STUCK_PARTS;memcpy(foes[j]+60,&flags,2);
        foes[j][65]=foes[j][66]=ACTION_STAND;
        foes[j][80]=foes[j][82]=100;foes[j][81]=0;
        if(foes[j][78]!=TEAM_EVIL || (signed char)foes[j][97+DAMAGE_BASH]<50 ||
           (signed char)foes[j][97+DAMAGE_FIRE]>0)exit(751);
    }
    for(int j=0;j<2;j++){
        a[65]=a[66]=ACTION_STAND;kz_priest_casting[p]=1;
        fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,a);
        kz_priest_casting[p]=0;
        int bolt=qa_rite_particle("KZPBOLT",id);
        if(bolt<0 || a[85]!=19-j)exit(752);
        foes[j][78]=a[78];
        qa_rite_particle_event(trace,bolt,EVENT_HIT_CHARACTER,ids[j]);
        if(foes[j][82]!=100 || !main_particle_on[bolt])exit(753);
        foes[j][78]=TEAM_NEUTRAL;
        qa_rite_particle_event(trace,bolt,EVENT_HIT_CHARACTER,ids[j]);
        if(foes[j][82]!=100 || !main_particle_on[bolt])exit(753);
        foes[j][78]=TEAM_EVIL;
        qa_rite_particle_event(trace,bolt,EVENT_HIT_CHARACTER,ids[j]);
        int weakness=-(signed char)foes[j][97+DAMAGE_FIRE];
        int loss=100-foes[j][82];
        if(loss!=10+(weakness<10?weakness:10))exit(754);
        fprintf(trace,"PRIEST_UNDEAD_BOLT type=%s fire_weakness=%d lost=%d\n",names[j],weakness,loss);
        foes[j][82]=100;
    }
    foes[0][78]=a[78];foes[1][78]=TEAM_NEUTRAL;
    a[65]=a[66]=ACTION_STAND;kz_priest_casting[p]=6;
    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,a);
    if(a[85]!=18 || foes[0][82]!=100 || foes[1][82]!=100)exit(755);
    foes[0][78]=foes[1][78]=TEAM_EVIL;
    a[65]=a[66]=ACTION_STAND;
    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,a);
    kz_priest_casting[p]=0;
    if(a[85]!=14)exit(755);
    for(int j=0;j<2;j++){
        int weakness=-(signed char)foes[j][97+DAMAGE_FIRE];
        int loss=100-foes[j][82];
        if(loss!=7+(weakness<7?weakness:7))exit(756);
        fprintf(trace,"PRIEST_UNDEAD_AREA type=%s fire_weakness=%d lost=%d\n",names[j],weakness,loss);
        obj_destroy(foes[j]);
    }
    a[73]=old_level;a[85]=old_mana;a[65]=old_action;a[66]=old_desired;
    memcpy(a+62,&old_target,2);
    fprintf(trace,"PASS Priest holy damage defeats undead bash immunity; allies and neutrals excluded, mana costs unchanged\n");fflush(trace);
}
// Use before the Ward tests mutate caster HP, after starter callbacks.
static void qa_rite_starter_effects(FILE *trace,int id,int owner_slot,unsigned char *hero) {
    unsigned char *a=main_character_data[id],*foes[3];
    int ids[3];
    fprintf(trace,"PRIEST_EFFECT_FIXTURE begin\n");fflush(trace);
    int bolt=qa_rite_particle("KZPBOLT",id);
    int sanctuary=qa_rite_particle("KZPSANC",id);
    if(bolt<0 || sanctuary<0)exit(664);
    unsigned char *ring=main_particle_data[sanctuary];
    unsigned short ring_flags;
    unsigned int ring_image;
    float ring_width;
    memcpy(&ring_flags,ring+60,2);memcpy(&ring_image,ring+44,4);memcpy(&ring_width,ring+40,4);
    if(!(ring_flags&PART_FLAT_ON) || !ring_image || ring[79]<180 || ring_width<9.0f)exit(716);
    fprintf(trace,"PASS Sanctuary has visible flat ground ring, separate from heal ticks\n");fflush(trace);
    unsigned char prior[3]={a[80],a[81],a[82]};
    float oldxyz[3];memcpy(oldxyz,a,sizeof oldxyz);
    float front[2];memcpy(front,a+120,sizeof front);
    unsigned char old_action=a[65],old_desired=a[66],old_mana=a[85];
    // Keep fixtures inside the native room: CPLAYER Spawn queries room geometry.
    float xyz[3];memcpy(xyz,oldxyz,sizeof xyz);
    const float east[2]={1.0f,0.0f};
    memcpy(a+120,east,sizeof east);
    unsigned char active[MAX_CHARACTER],oldteam[MAX_CHARACTER];
    for(int j=0;j<MAX_CHARACTER;j++){
        active[j]=main_character_on[j];oldteam[j]=main_character_data[j][78];
        if(j!=id && active[j])main_character_data[j][78]=TEAM_NEUTRAL;
    }
    fprintf(trace,"PRIEST_EFFECT_FIXTURE particles=%d,%d\n",bolt,sanctuary);fflush(trace);
    for(int j=0;j<3;j++){
        global_spawn_class=0;
        global_spawn_owner=MAX_CHARACTER;global_spawn_subtype=0;
        global_spawn_team=(j==0 ? a[78] : j==1 ? TEAM_NEUTRAL : TEAM_MONSTER);
        fprintf(trace,"PRIEST_EFFECT_FIXTURE spawning actor %d\n",j);fflush(trace);
        foes[j]=obj_spawn(CHARACTER,xyz[0]+1+j*.25f,xyz[1],xyz[2],hero,MAX_CHARACTER);
        if(!foes[j])exit(665);
        ids[j]=(int)((foes[j]-main_character_data[0])/CHARACTER_SIZE);
        foes[j][78]=(j==0 ? a[78] : j==1 ? TEAM_NEUTRAL : TEAM_MONSTER);
        foes[j][79]=255;foes[j][65]=ACTION_STAND;foes[j][66]=ACTION_STAND;
        const float fx=xyz[0]+1+j*.25f;memcpy(foes[j],&fx,4);foes[j][80]=40;foes[j][81]=0;foes[j][82]=30;
        foes[j][97+DAMAGE_BASH]=0;
    }
    fprintf(trace,"PRIEST_EFFECT_FIXTURE actors=%d,%d,%d\n",ids[0],ids[1],ids[2]);fflush(trace);
    qa_rite_particle_event(trace,bolt,EVENT_HIT_CHARACTER,ids[0]);
    if(!main_particle_on[bolt] || foes[0][82]!=30)exit(666);
    fprintf(trace,"PRIEST_EFFECT_FIXTURE ally untouched\n");fflush(trace);
    qa_rite_particle_event(trace,bolt,EVENT_HIT_CHARACTER,ids[1]);
    if(!main_particle_on[bolt] || foes[1][82]!=30)exit(667);
    fprintf(trace,"PRIEST_EFFECT_FIXTURE neutral untouched\n");fflush(trace);
    qa_rite_particle_event(trace,bolt,EVENT_HIT_CHARACTER,ids[2]);
    if(foes[2][82]!=23)exit(668);
    fprintf(trace,"PRIEST_EFFECT_FIXTURE bolt confirmed\n");fflush(trace);
    a[80]=40;a[81]=8;a[82]=24;
    foes[0][81]=8;foes[0][82]=24;
    for(int j=0;j<7 && main_particle_on[sanctuary];j++)
        qa_rite_particle_event(trace,sanctuary,EVENT_TIMER,MAX_CHARACTER);
    fprintf(trace,"PRIEST_STARTER_EFFECTS enemy=%u neutral=%u own=%u ally=%u own_wound=%u ally_wound=%u\n",foes[2][82],foes[1][82],a[82],foes[0][82],a[81],foes[0][81]);fflush(trace);
    if(a[82]+foes[0][82]!=56 || a[81]!=8 || foes[0][81]!=8 || foes[1][82]!=30 || foes[2][82]!=23)exit(669);
    qa_priest_duo(trace,owner_slot,id,ids[0],a,foes[0]);
    // Bless prefers a valid ally. Neither the caster nor a nearby hostile
    // receives that cast. Feed a real PARROW event
    // identity through the native damage pipeline used by players' attacks.
    a[65]=ACTION_STAND;a[66]=ACTION_STAND;
    kz_priest_casting[owner_slot]=5;
    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,a);
    kz_priest_casting[owner_slot]=0;
    const unsigned int ally=ids[0], enemy=ids[2];
    if(a[85]!=old_mana-2 || kz_priest_live_buff(ally)->bless_amount!=2 ||
       kz_priest_live_buff(id)->bless_amount || kz_priest_live_buff(enemy)->bless_amount)exit(672);
    unsigned char *arrow_script=kz_priest_damage_asset("PARROW");
    if(!arrow_script)exit(673);
    unsigned char *arrow=obj_spawn(PARTICLE,xyz[0],xyz[1],xyz[2],arrow_script,MAX_PARTICLE);
    if(!arrow)exit(674);
    const int arrow_index=(int)((arrow-main_particle_data[0])/PARTICLE_SIZE);
    if(main_particle_script_start[arrow_index]!=arrow_script)exit(675);
    arrow[67]=EVENT_HIT_CHARACTER;
    global_attacker=(unsigned short)ally;
    current_object_data=arrow;
    if(kz_priest_damage_mod(enemy,7,0,DAMAGE_BASH,a[78])!=9 ||
       kz_priest_damage_mod(enemy,7,0,DAMAGE_BASH,a[78])!=7)exit(676);
    foes[0][78]=TEAM_NEUTRAL;
    a[85]=8;
    kz_priest_casting[owner_slot]=5;
    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,a);
    kz_priest_casting[owner_slot]=0;
    if(a[85]!=6 || kz_priest_live_buff(id)->bless_amount!=2 ||
       (kz_priest_buff_apply(id,id,0)>>2)!=8u)exit(710);
    global_attacker=(unsigned short)id;
    current_object_data=arrow;
    if(kz_priest_damage_mod(enemy,7,0,DAMAGE_BASH,a[78])!=9)exit(711);
    if(qa_rite_glow(ally,2)<0)exit(722);
    const int gold=qa_rite_glow(id,2);
    if(gold<0 || qa_rite_glow(id,1)>=0)exit(723);
    kz_priest_casting[owner_slot]=3;
    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,a);
    kz_priest_casting[owner_slot]=0;
    const int blue=qa_rite_glow(id,1);
    if(a[85]!=4 || blue<0 || (kz_priest_buff_apply(id,id,0)&3u)!=3u)exit(712);
    unsigned char *bp=main_particle_data[blue],*gp=main_particle_data[gold];
    float moved;
    memcpy(&moved,a,sizeof moved); moved+=0.65f;
    memcpy(a,&moved,sizeof moved);
    fast_run_script(main_particle_script_start[blue],FAST_FUNCTION_REFRESH,bp);
    fast_run_script(main_particle_script_start[gold],FAST_FUNCTION_REFRESH,gp);
    float bxy[2],gxy[2],axy[2];
    memcpy(bxy,bp,sizeof bxy);memcpy(gxy,gp,sizeof gxy);memcpy(axy,a,sizeof axy);
    const float dx=bxy[0]-gxy[0],dy=bxy[1]-gxy[1];
    const float ex=bxy[0]+gxy[0]-2.0f*axy[0],ey=bxy[1]+gxy[1]-2.0f*axy[1];
    if(!main_particle_on[blue] || !main_particle_on[gold] ||
       !memcmp(bp+44,gp+44,4) || dx*dx+dy*dy<0.25f || ex*ex+ey*ey>0.0025f)exit(724);
    unsigned short bflags,gflags;
    float bw,bl,gw,gl;
    memcpy(&bflags,bp+60,2);memcpy(&gflags,gp+60,2);
    memcpy(&bl,bp+36,4);memcpy(&bw,bp+40,4);
    memcpy(&gl,gp+36,4);memcpy(&gw,gp+40,4);
    if(bflags!=PART_SPIN_ON || gflags!=PART_SPIN_ON ||
       bw<1.1f || gw<1.1f || bw!=bl || gw!=gl || dx*dx+dy*dy<5.0f)exit(727);
    const unsigned short old_spin=camera_rotation_xy[0];
    for(int quarter=0;quarter<4;quarter++){
        camera_rotation_xy[0]=(unsigned short)(quarter*16384);
        fast_run_script(main_particle_script_start[blue],FAST_FUNCTION_REFRESH,bp);
        fast_run_script(main_particle_script_start[gold],FAST_FUNCTION_REFRESH,gp);
        memcpy(bxy,bp,8);memcpy(gxy,gp,8);
        const float dir[4]={bxy[0]-gxy[0],gxy[1]-bxy[1],gxy[0]-bxy[0],bxy[1]-gxy[1]};
        if(dir[quarter]<2.25f || dir[(quarter+1)&3] * dir[(quarter+1)&3]>0.0025f)exit(728);
    }
    camera_rotation_xy[0]=old_spin;
    fprintf(trace,"PASS Priest spherical billboards stay separated across four camera headings\n");fflush(trace);
    if(kz_ward_absorb(kz_priest_live_buff(id),main_game_frame,7,1)!=2u ||
       (kz_priest_buff_apply(id,id,0)&3u)!=2u)exit(713);
    unsigned int old_frames=main_game_frame;
    main_game_frame+=KZ_BLESS_FRAMES;
    if(kz_priest_buff_apply(id,id,0)!=2u)exit(714);
    fast_run_script(main_particle_script_start[gold],FAST_FUNCTION_REFRESH,gp);
    if(qa_rite_glow(id,2)>=0 || qa_rite_glow(id,1)!=blue)exit(725);
    main_game_frame=old_frames+KZ_WARD_FRAMES;
    if(kz_priest_buff_apply(id,id,0))exit(715);
    fast_run_script(main_particle_script_start[blue],FAST_FUNCTION_REFRESH,bp);
    if(qa_rite_glow(id,1)>=0)exit(726);
    fprintf(trace,"PASS Priest Ward blue and Bless gold orbit markers follow on opposite sides and expire separately\n");fflush(trace);
    main_game_frame=old_frames;
    kz_priest_clear_buff(id);
    obj_destroy(arrow);
    // Use the native arrow hit handler against the same enemy.
    unsigned char oldstr=a[86],olddex=a[87];
    unsigned char *target=foes[2];
    unsigned short target_flags;
    memcpy(&target_flags,target+60,2);
    target_flags|=CHAR_NO_BACKSTAB|CHAR_NO_STUCK_PARTS;
    memcpy(target+60,&target_flags,2);
    const unsigned char stats[6][4]={{50,0,8,0},{0,50,8,0},{50,0,0,0},{0,50,8,7},{20,50,8,4},{20,50,24,4}};
    const int minimum[6]={1,6,6,9,7,9};
    for(int t=0;t<6;t++){
        a[86]=stats[t][0]; a[87]=stats[t][1];
        memset(target+97,0,7);
        target[80]=40; target[81]=0; target[82]=40;
        target[65]=target[66]=ACTION_STAND;
        global_spawn_target=MAX_CHARACTER;
        global_spawn_owner=(unsigned short)id;
        global_spawn_team=a[78];
        unsigned char *shot=obj_spawn(PARTICLE,xyz[0],xyz[1],xyz[2],arrow_script,MAX_PARTICLE);
        if(!shot)exit(733);
        shot[74]=stats[t][2];shot[75]=stats[t][3];
        const int idx=(int)((shot-main_particle_data[0])/PARTICLE_SIZE);
        qa_rite_particle_event(trace,idx,EVENT_HIT_CHARACTER,enemy);
        const int lost=40-target[82];
        const int floor=minimum[t];
        fprintf(trace,"BOW_DEX_TEST case=%d STR=%u DEX=%u bowflag=%u kind=%u lost=%d\n",
                t,a[86],a[87],stats[t][2],stats[t][3],lost);fflush(trace);
        if(lost<floor || lost>floor+3)exit(734+t);
        if(main_particle_on[idx])obj_destroy(shot);
    }
    a[86]=oldstr;a[87]=olddex;
    fprintf(trace,"PASS Bow native impacts use DEX for normal and ice Long Bow, preserve other arrows\n");fflush(trace);
    fprintf(trace,"PASS Priest self Bless boosts physical attacks; HUD charges and timer expire correctly\n");fflush(trace);
    fprintf(trace,"PASS Priest Holy Bolt hostile-only and Sanctuary shared heal; Bless boosts ally archery once\n");fflush(trace);
    a[65]=old_action;a[66]=old_desired;a[85]=old_mana;
    a[80]=prior[0];a[81]=prior[1];a[82]=prior[2];
    memcpy(a,oldxyz,sizeof oldxyz);
    memcpy(a+120,front,sizeof front);
    for(int j=0;j<3;j++)obj_destroy(foes[j]);
    qa_priest_undead_damage(trace,id,owner_slot);
    for(int j=0;j<MAX_CHARACTER;j++)if(active[j] && main_character_on[j])
        main_character_data[j][78]=oldteam[j];
}

// Drive the shipped WSTATUS inventory with keyboard/controller inputs, not raw equip writes.
static void qa_priest_inventory(FILE *trace,unsigned char *a,unsigned char *s,int id,unsigned char hammer) {
    const int p=s[16];
    if(p<0 || p>=MAX_LOCAL_PLAYER || local_player_character[p]!=id)exit(717);
    unsigned char *idx=sdf_find_filetype("WSTATUS",SDF_FILE_IS_RUN);
    if(!idx)exit(717);
    unsigned char *status=sdf_index_get_data(idx);
    unsigned char old_window[WINDOW_SIZE],old_items[26],old_input[4];
    memcpy(old_window,s,sizeof old_window);
    memcpy(old_items,a+224,sizeof old_items);
    memcpy(old_input,player_device_button_pressed_copy[p],4);
    int old_controls=player_device_controls_active[p],old_items_down=player_device_inventory_down[p];
    int old_items_toggle=player_device_inventory_toggle[p];
    float x=player_device_xy[p][0],y=player_device_xy[p][1];
    unsigned char *old_object=current_object_data;
    player_device_inventory_down[p]=player_device_inventory_toggle[p]=0;
    player_device_xy[p][0]=player_device_xy[p][1]=0;
    // DEFINE.TXT stat16h (44) is joy_y; stat16l (45) is joy_x.
    enum { JOY_MODE = 43, JOY_Y = 44, JOY_X = 45 };
    int failures=0;
    for(int t=0;t<3;t++){
        memcpy(a+224,old_items,sizeof old_items);
        s[28]=s[29]=s[31]=0;s[30]=217;
        s[12]=s[13]=0;s[14]=1;s[15]=0; // Items tab.
        s[18]=s[19]=s[23]=0;s[JOY_MODE]=1;s[JOY_X]=0;s[JOY_Y]=5; // first bag column and row.
        s[47]=50;s[48]=s[49]=s[51]=0;
        s[34]=s[35]=255;
        player_device_controls_active[p]=0;
        memset(player_device_button_pressed_copy[p],0,4);
        if(t==0){a[224]=3;a[244]=1;a[245]=KZ_PRIEST_RITE;}
        if(t==1){a[224]=KZ_PRIEST_RITE;a[244]=3;a[245]=2;}
        if(t==2){a[224]=hammer; a[243]=0;}
        player_device_button_pressed_copy[p][t==0?2:t==1?3:1]=1;
        fast_run_script(status,FAST_FUNCTION_REFRESH,s);
        fprintf(trace,"PRIEST_INVENTORY_PROBE case=%d stage=%u bound_class=%u index_or_slot=%u gem3=%u shop=%u drag=%u controls=%u actor=%d status_actor=%u flags=%u/%u\n",t,s[29],s[28],s[31],s[14],s[23],s[19],player_device_controls_active[p],id,(unsigned)(s[220] | (s[221]<<8)),item_type_flags[a[224]],item_type_flags[a[244]]);
        if((t==0 && (a[244]!=3 || a[245]!=KZ_PRIEST_RITE || a[224]!=1)) ||
           (t==1 && (a[244]!=3 || a[245]!=KZ_PRIEST_RITE || a[224]!=2)) ||
           (t==2 && (a[243]!=hammer || !hammer || a[224]!=0))){
            fprintf(trace,"PRIEST_INVENTORY_FAILED case=%d bag=%u hand=%u left=%u right=%u joy_hit=%u joy_mode=%u joy_x=%u joy_y=%u\n",
                t,a[224],a[243],a[244],a[245],s[42],s[JOY_MODE],s[JOY_X],s[JOY_Y]);
            failures |= 1<<t;
            fflush(trace);
        }
    }
    memcpy(s,old_window,sizeof old_window);
    memcpy(a+224,old_items,sizeof old_items);
    memcpy(player_device_button_pressed_copy[p],old_input,4);
    player_device_controls_active[p]=old_controls;
    player_device_inventory_down[p]=old_items_down;
    player_device_inventory_toggle[p]=old_items_toggle;
    player_device_xy[p][0]=x;player_device_xy[p][1]=y;
    current_object_data=old_object;
    if(failures)exit(718);
    fprintf(trace,"PASS Priest equips Pray, Rites and normal weapon through WSTATUS inventory input\n");fflush(trace);
}

// Real spell callbacks in a separate disposable game process, never in the portable build.
static void qa_priest_foundation(FILE *trace,int id) {
    unsigned char *a=main_character_data[id], *s=qa_window("WSTATUS");
    unsigned char *hero=kz_lookup((const KzByte*)"CPLAYER\0",SDF_FILE_IS_RUN);
    if(!hero || !s)exit(641);
    global_spawn_class=2;global_spawn_team=TEAM_GOOD;
    unsigned char *fresh=obj_spawn(CHARACTER,0,0,20,hero,MAX_CHARACTER);
    if(!fresh || fresh[204]!=2 || fresh[83]!=8 || fresh[84] || fresh[85]!=8 ||
       fresh[225]!=2 || fresh[230]==4 || fresh[244]!=1 || fresh[245]!=KZ_PRIEST_RITE ||
       fresh[86]<10 || fresh[86]>14 || fresh[87]<4 || fresh[87]>8 || fresh[88]<12 || fresh[88]>16 ||
       fresh[80]<7 || fresh[80]>11)exit(642);
    unsigned char *icon=kz_lookup((const KzByte*)"=IPRITES",SDF_FILE_IS_RGB);
    if(!icon || item_type_icon[KZ_PRIEST_RITE]!=icon)exit(705);
    const char *ui_textures[]={"=IPRITES","=KPBOLT","=KPSANC","=KPWARD","=KPCLNS","=KPBLES","=KPCONS","=KPLOCK","=KPSRING","=KPFRAME","=KPFOCUS","=KPWGLO","=KPBGLO"};
    const unsigned sizes[]={64,32,32,64,32,32,32,32,64,128,64,32,32};
    for(unsigned g=0;g<sizeof ui_textures/sizeof ui_textures[0];g++){
        unsigned char *rgb=kz_lookup((const KzByte*)ui_textures[g],SDF_FILE_IS_RGB);
        unsigned int tex=0, want=sizes[g];
        if(rgb)memcpy(&tex,rgb+2,sizeof tex);
        if(!rgb || sdf_read_unsigned_short(rgb+6)!=want || sdf_read_unsigned_short(rgb+8)!=want ||
           !(rgb[1]&TEXTURE_ON_CARD) || !tex || !glIsTexture(tex)){
            fprintf(trace,"PRIEST_TEXTURE_FAILED %s wanted size %u GPU ID %u\n",ui_textures[g],want,tex);
            fflush(trace);exit(706);
        }
    }
    fprintf(trace,"PASS Priest wheel frame, focus, six glyphs, lock badge and inventory icon accepted by renderer\n");fflush(trace);
    fprintf(trace,"PASS Priest Rites native inventory glyph and starting loadout HP=%u mana=%u STR=%u DEX=%u INT=%u\n",
        fresh[80],fresh[83],fresh[86],fresh[87],fresh[88]);fflush(trace);
    const unsigned char starter_hammer=fresh[243];
    obj_destroy(fresh);
    // Exercise the live player callback with an old save's zero-sized mana pool.
    a[204]=2;a[83]=0;a[84]=0;a[85]=0;
    a[225]=KZ_PRIEST_RITE;a[230]=4;a[245]=2;
    fast_run_script(main_character_script_start[id],FAST_FUNCTION_REFRESH,a);
    fprintf(trace,"PRIEST_MIGRATE hp=%u max=%u mana=%u lock=%u\n",a[82],a[83],a[85],a[84]);fflush(trace);
    if(a[83]!=8 || a[84] || a[85]!=8 || a[225]!=2 || a[230]!=0 || a[245]!=KZ_PRIEST_RITE)exit(647);
    fprintf(trace,"PASS Priest legacy Kiss removed, Talk preserved, Rites equipped\n");fflush(trace);
    a[85]=0;
    fast_run_script(main_character_script_start[id],FAST_FUNCTION_REFRESH,a);
    if(a[83]!=8 || a[85]!=0 || a[245]!=KZ_PRIEST_RITE)exit(648);
    a[204]=2; a[88]=50; a[73]=5; a[83]=20; a[84]=0; a[85]=20;
    qa_priest_inventory(trace,a,s,id,starter_hammer);
    a[65]=1;a[66]=1; memset(a+194,0,4);
    unsigned char inv[16];memcpy(inv,a+224,sizeof inv);
    const int list[]={244,234,241,248,240,250};
    for(unsigned i=0;i<sizeof list/sizeof list[0];i++){
        int orb=list[i];
        if(!item_type_script[orb])exit(643);
        global_item_index=(unsigned short)orb;
        fast_run_script(item_type_script[orb],FAST_FUNCTION_EVENT,a);
        fast_run_script(item_type_script[orb],FAST_FUNCTION_UNPRESSED,a);
        if(a[85]!=20 || a[84] || a[65]!=1 || enchant_cursor_active || memcmp(inv,a+224,sizeof inv))exit(644);
    }
    global_item_index=241;
    fast_run_script(item_type_script[241],FAST_FUNCTION_DIRECTUSAGE,s);
    if(a[85]!=20 || a[84] || enchant_cursor_active || memcmp(inv,a+224,sizeof inv))exit(645);
    fprintf(trace,"PASS Priest spawns with support attributes, blocks Fireball, Animate Dead, Enchant, Portal, Teleport and Firestorm without mutation\n");fflush(trace);

    // Real compiled Rite callbacks; use the real local owner/room binding.
    int p=-1;
    for(int t=0;t<MAX_LOCAL_PLAYER;t++)if(local_player_character[t]==id){p=t;break;}
    if(p<0 || !item_type_script[KZ_PRIEST_RITE])exit(649);
    kz_priest_sync(p,id,1);
    const unsigned int masks[]={3,7,15,15,31,31,31,63};
    for(int level=1;level<=8;level++){
        a[73]=(unsigned char)level;
        if(kz_priest_unlocked(a)!=masks[level-1])exit(670);
    }
    a[88]=9;
    if(kz_priest_unlocked(a)!=27)exit(671);
    a[88]=50;a[73]=5;
    kz_priest_casting[p]=1;
    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,a);
    fprintf(trace,"PRIEST_BOLT mana=%u action=%u\n",a[85],a[65]);fflush(trace);
    if(a[85]!=19 || a[84])exit(650);
    a[65]=1;a[66]=1;
    kz_priest_casting[p]=2;
    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,a);
    fprintf(trace,"PRIEST_SANCTUARY mana=%u action=%u\n",a[85],a[65]);fflush(trace);
    if(a[85]!=17 || a[84])exit(651);
    a[65]=1;a[66]=1;
    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,a);
    if(a[85]!=17 || a[84])exit(652);
    kz_priest_casting[p]=0;
    fprintf(trace,"PASS Priest starter Rites reserve mana only for a successful cast, no duplicate Sanctuary\n");fflush(trace);

    qa_rite_starter_effects(trace,id,p,hero);

    // Verify the equipped gesture path against the real native input adapter.
    unsigned char olddev=player_device_type[p], oldeq=a[244];
    int oldpause=pause_active,oldinventory=player_device_inventory_toggle[p];
    pause_active=0;player_device_inventory_toggle[p]=0;
    unsigned short oldmount;
    memcpy(&oldmount,a+164,2);
    unsigned short no_mount=MAX_CHARACTER;
    memcpy(a+164,&no_mount,2);
    player_device_type[p]=PLAYER_DEVICE_KEYBOARD;
    a[244]=KZ_PRIEST_RITE; a[65]=ACTION_STAND; a[66]=ACTION_STAND;
    player_device_button_pressed[p][2]=1;
    kz_priest_input(p,a);
    if(kz_priest_state[p].phase!=KZ_PRIEST_PENDING || a[85]!=17 || a[65]!=ACTION_STAND)exit(653);
    const unsigned char hp_before_pose=a[82], faith_before_pose=a[92], prayer_heal_before_pose=a[105];
    kz_priest_state[p].pressed=main_game_frame-KZ_PRIEST_HOLD_FRAMES;
    kz_priest_input(p,a);
    if(kz_priest_state[p].phase!=KZ_PRIEST_OPEN || kz_priest_read(id,0)<0 ||
       a[65]!=ACTION_SPECIAL_1 || a[82]!=hp_before_pose || a[92]!=faith_before_pose || a[105]!=prayer_heal_before_pose || a[85]!=17)exit(654);
    kz_priest_state[p].hover=3;
    player_device_button_unpressed[p][2]=1;
    kz_priest_input(p,a);
    if(kz_priest_state[p].selected!=3 || a[85]!=17 || kz_priest_state[p].phase || a[65]!=ACTION_STAND ||
       kz_aims[p].kind!=3)exit(655);
    // The wheel only selects. Explicit world-cursor confirmation is
    // required before spending mana; default centre aims at self.
    player_device_xy[p][0]=player_device_xy[p][1]=0.f;
    player_device_button_pressed[p][2]=1;kz_priest_input(p,a);
    if(a[85]!=17 || !kz_aims[p].confirm)exit(655);
    player_device_button_unpressed[p][2]=1;kz_priest_input(p,a);
    if(a[85]!=15 || kz_aims[p].kind)exit(655);
    fprintf(trace,"PASS Priest cursor: wheel selection only; explicit confirm casts selected Rite once\n");fflush(trace);
    fprintf(trace,"PASS Priest wheel uses original Pray pose without prayer effects or delayed casting\n");fflush(trace);
    fprintf(trace,"PRIEST_WARD_GESTURE slot=%d mana=%u charges=%u\n",kz_priest_state[p].selected,a[85],kz_priest_buffs[id].ward_left);fflush(trace);
    if(a[85]!=15 || kz_priest_buffs[id].ward_left!=3)exit(656);
    pause_active=oldpause;player_device_inventory_toggle[p]=oldinventory;
    player_device_type[p]=olddev;
    a[244]=oldeq;
    memcpy(a+164,&oldmount,2);

    // Cleanse works at full HP and spends no mana without a valid poison target.
    a[82]=a[80]; a[81]=0;
    unsigned short poison=500;
    memcpy(a+40,&poison,2);
    kz_priest_casting[p]=4;
    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,a);
    memcpy(&poison,a+40,2);
    fprintf(trace,"PRIEST_CLEANSE hp=%u max=%u poison=%u mana=%u\n",a[82],a[80],poison,a[85]);fflush(trace);
    if(poison || a[82]!=a[80] || a[85]!=14)exit(657);
    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,a);
    if(a[85]!=14)exit(658);

    // Real damage path must consume one Ward charge per hit. The fourth
    // strike costs full damage; an adjacent hostile player actor is a fixture.
    float ax,ay,az;
    memcpy(&ax,a,4);memcpy(&ay,a+4,4);memcpy(&az,a+8,4);
    global_spawn_class=0;global_spawn_team=TEAM_MONSTER;
    unsigned char *enemy=obj_spawn(CHARACTER,ax+2,ay,az,hero,MAX_CHARACTER);
    if(!enemy)exit(659);
    int enemy_id=(int)((enemy-main_character_data[0])/CHARACTER_SIZE);
    a[80]=50;a[82]=50;a[81]=0;a[97+DAMAGE_BASH]=0;
    const int afterhits[]={48,46,44,37};
    for(int t=0;t<4;t++){
        global_attacker=(unsigned short)enemy_id;
        current_object_data=enemy;
        damage_character((unsigned short)id,DAMAGE_BASH,7,0,TEAM_MONSTER);
        if(a[82]!=afterhits[t])exit(660);
    }
    fprintf(trace,"PRIEST_WARD_DAMAGE hp=%u charges=%u\n",a[82],kz_priest_buffs[id].ward_left);fflush(trace);
    if(kz_priest_buffs[id].ward_left)exit(661);

    // Consecration cannot fire below level 8 even with the INT requirement met.
    a[73]=7;a[85]=20;a[65]=ACTION_STAND;a[66]=ACTION_STAND;
    kz_priest_casting[p]=6;
    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,a);
    if(a[85]!=20)exit(662);
    a[73]=8;
    memcpy(enemy,a,12);
    float next=ax+2.f;memcpy(enemy,&next,4);
    enemy[78]=TEAM_MONSTER;enemy[80]=30;enemy[81]=0;enemy[82]=30;enemy[97+DAMAGE_BASH]=0;
    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,a);
    fprintf(trace,"PRIEST_AREA enemy_hp=%u own_hp=%u mana=%u\n",enemy[82],a[82],a[85]);fflush(trace);
    if(enemy[82]!=26 || a[82]!=37 || a[85]!=16)exit(663);
    kz_priest_casting[p]=0;
    obj_destroy(enemy);
    fprintf(trace,"PASS Priest support gestures, Ward absorption, Cleanse and late-game Consecration\n");fflush(trace);

    // Same high-INT Fireball callback must work unchanged for Wizard and Mystic.
    const int classes[]={1,5};
    for(unsigned i=0;i<sizeof classes/sizeof classes[0];i++){
        a[204]=(unsigned char)classes[i];a[85]=20;a[65]=1;a[66]=1;
        memset(a+194,0,4); // Native left/right reload timers.
        global_item_index=244;
        fast_run_script(item_type_script[244],FAST_FUNCTION_EVENT,a);
        fprintf(trace,"PRIEST_CONTROL class=%u mana=%u action=%u\n",a[204],a[85],a[65]);fflush(trace);
        if(a[85]!=18)exit(646);
    }
    fprintf(trace,"PASS Wizard and Mystic legacy Fireball unchanged\n");fflush(trace);
}
