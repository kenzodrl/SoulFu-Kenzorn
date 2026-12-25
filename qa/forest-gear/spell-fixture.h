// Native diagnostic fixture only. Include in the private renderer after helpers.
static unsigned char *sf_fspell_part(unsigned mode,unsigned start){
    unsigned char *script=sf_find("PFOREST",SDF_FILE_IS_RUN);
    for(unsigned n=start;n<MAX_PARTICLE;n++)if(main_particle_on[n]&&main_particle_script_start[n]==script&&main_particle_data[n][68]==mode)return main_particle_data[n];
    return NULL;
}
static unsigned sf_fspell_count(unsigned mode){
    unsigned count=0;for(unsigned i=0;i<MAX_PARTICLE;i++)if(main_particle_on[i]&&main_particle_script_start[i]==sf_find("PFOREST",SDF_FILE_IS_RUN)&&main_particle_data[i][68]==mode)count++;
    return count;
}
static void sf_fspell_reset(void){
    for(unsigned i=0;i<MAX_PARTICLE;i++)if(main_particle_on[i])obj_destroy(main_particle_data[i]);
}
static void sf_fspell_button(unsigned char *a,unsigned item){
    global_item_index=item;current_object_data=a;
    fast_run_script(item_type_script[item],FAST_FUNCTION_EVENT,a);
}
static void sf_fspell_event(unsigned char *p,unsigned e,unsigned target){
    p[67]=e;kz_tame_put16(p+62,target);
    fast_run_script(sf_find("PFOREST",SDF_FILE_IS_RUN),FAST_FUNCTION_EVENT,p);
}
static void sf_fspell_ready(unsigned char *a,int mana,int intelligence,int classid){
    a[65]=a[66]=ACTION_STAND;a[82]=a[80]=30;a[83]=10;a[85]=mana;a[88]=intelligence;a[204]=classid;
    kz_tame_put16(a+194,0);kz_tame_put16(a+42,0);
}
static void sf_fspell_need(int ok,const char *reason){if(!ok)sf_fail("forest spell test failed",reason);}
static void sf_fspell_test(const char *path){
    FILE *out=fopen(path,"w");if(!out)sf_fail("cannot write",path);
    for(unsigned i=0;i<MAX_CHARACTER;i++)if(main_character_on[i])obj_destroy(main_character_data[i]);
    sf_fspell_reset();sf_hazard_origin_x=sf_hazard_origin_y=0;
    int found=0;
    for(int y=-36;y<=36&&!found;y+=3)for(int x=-36;x<=36&&!found;x+=3){
        float h=room_heightmap_height(roombuffer,(float)x,(float)y);
        if(h<room_water_level+.3f||h>25.f||h< -20.f)continue;
        int pass=1;for(int dx=-2;dx<=6;dx++)if(fabsf(room_heightmap_height(roombuffer,x+dx,y)-h)>.3f)pass=0;
        if(pass){sf_hazard_origin_x=x;sf_hazard_origin_y=y;found=1;}
    }
    sf_fspell_need(found,"flat room fixture");
    unsigned char *a=sf_hazard_actor("CPLAYER",TEAM_GOOD,0,0,0);
    unsigned char *foe=sf_hazard_actor("CWUFF",TEAM_MONSTER,0,2,0);
    unsigned char *ally=sf_hazard_actor("CPLAYER",TEAM_GOOD,0,1,0);
    unsigned char *far=sf_hazard_actor("CWUFF",TEAM_MONSTER,0,5,0);
    unsigned victim=sf_hazard_index(foe);
    foe[78]=far[78]=TEAM_MONSTER;a[78]=ally[78]=TEAM_GOOD;
    foe[82]=foe[80]=80;foe[97]=foe[99]=0;
    ally[82]=ally[80]=80;far[82]=far[80]=80;
    for(unsigned i=352;i<=354;i++)sf_fspell_need(item_type_script[i]==sf_find("IFOREST",SDF_FILE_IS_RUN)&&item_type_int[i]==20&&item_type_mana[i]==2,"registry");
    for(unsigned i=352;i<=354;i++){
        sf_fspell_ready(a,1,20,1);sf_fspell_button(a,i);sf_fspell_need(a[85]==1&&!sf_fspell_count(1),"mana reject");
        sf_fspell_ready(a,10,19,1);sf_fspell_button(a,i);sf_fspell_need(a[85]==10&&!sf_fspell_count(1),"INT reject");
        sf_fspell_ready(a,10,20,2);sf_fspell_button(a,i);sf_fspell_need(a[85]==10&&!sf_fspell_count(1),"Priest reject");
        sf_fspell_ready(a,10,20,8);sf_fspell_button(a,i);sf_fspell_need(a[85]==10&&!sf_fspell_count(1),"Druid reject");
        sf_fspell_ready(a,10,20,1);sf_fspell_button(a,i);sf_fspell_need(a[85]==8&&a[65]==ACTION_MAGIC&&sf_fspell_count(1)==1,"native cast");
        unsigned char *p=sf_fspell_part(1,0);a[65]=ACTION_STUN;
        sf_fspell_event(p,EVENT_TIMER,MAX_CHARACTER);sf_fspell_need(!sf_fspell_count(1)&&!sf_fspell_count(2)&&!sf_fspell_count(3),"cancel");
        sf_fspell_reset();
    }
    sf_fspell_ready(a,10,20,1);sf_guardian_facing(a,0);
    sf_fspell_button(a,352);
    sf_fspell_event(sf_fspell_part(1,0),EVENT_TIMER,MAX_CHARACTER);
    sf_fspell_need(sf_fspell_count(2)==3&&sf_fspell_count(4)==1,"three projectiles, one ledger");
    unsigned prior=foe[82];
    for(int i=0;i<3;i++)sf_fspell_event(sf_fspell_part(2,0),EVENT_HIT_CHARACTER,victim);
    sf_fspell_need(prior-foe[82]>=2&&prior-foe[82]<=4&&!sf_fspell_count(2),"two same-target max");
    fprintf(out,"PASS Thorn Volley: 3 native collision projectiles, max 2 contacts, %u HP\n",prior-foe[82]);sf_fspell_reset();
    sf_fspell_ready(a,10,20,1);sf_hazard_pose(foe,2,0);sf_hazard_pose(ally,1,0);sf_hazard_pose(far,5,0);
    foe[205]&=~6;foe[82]=80;prior=foe[82];sf_fspell_button(a,353);sf_fspell_event(sf_fspell_part(1,0),EVENT_TIMER,MAX_CHARACTER);
    sf_fspell_need(prior-foe[82]>=1&&prior-foe[82]<=2&&ally[82]==80&&far[82]==80&&foe[66]==ACTION_STUN&&kz_tame_u16(foe+54)>=36,"Briar radius, root, friendly safety");
    fprintf(out,"PASS Briar Ring: native radius 3, 1–2 HP, root, no allied or distant damage\n");sf_fspell_reset();
    sf_fspell_ready(a,10,20,1);sf_hazard_pose(foe,2,0);foe[82]=80;prior=foe[82];
    sf_fspell_button(a,354);sf_fspell_event(sf_fspell_part(1,0),EVENT_TIMER,MAX_CHARACTER);
    unsigned char *p=sf_fspell_part(3,0);sf_fspell_need(p&&kz_tame_u16(p+54)==42&&foe[82]==prior,"42 frames seed fuse");
    memcpy(p,foe,12); /* target point exactly; allies are intentionally within radius. */
    sf_fspell_event(p,EVENT_TIMER,MAX_CHARACTER);
    sf_fspell_need(prior-foe[82]>=2&&prior-foe[82]<=3&&ally[82]==80&&far[82]==80,"seed blast radius and damage");
    fprintf(out,"PASS Seed Burst: 42-frame fuse and one radius-2 2–3 acid damage blast; no allied or distant damage\n");
    fprintf(out,"PASS all 3: INT20, 2 mana, Priest/Druid denial, interrupted windup no effect\n");fclose(out);
}
