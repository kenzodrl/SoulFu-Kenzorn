/* Private native scale marker. Use actual CPLAYER with native original
   model assembly, normal Spawn/ModelSetup and bone/render item update. */
static void sf_rock_hero(float x,float y,int facing,const char *path){
 /* Preserve all native CDOOR actors; remove only the previous private hero. */
 if(local_player_character[0]<MAX_CHARACTER && main_character_on[local_player_character[0]] && !strncmp((const char*)main_character_script_name[local_player_character[0]],"CPLAYER",8))obj_destroy(main_character_data[local_player_character[0]]);
 for(int i=0;i<MAX_LOCAL_PLAYER;i++){local_player_character[i]=65535;player_device_type[i]=0;}
 sf_hazard_origin_x=sf_hazard_origin_y=0;global_spawn_class=0;
 unsigned char *h=sf_hazard_actor("CPLAYER",TEAM_GOOD,0,x,y);
 unsigned id=sf_hazard_index(h);h[78]=TEAM_GOOD;h[80]=h[82]=50;
 h[204]=0;h[240]=0x21;h[241]=0xB5;h[247]=84;h[248]=104;
 h[KZ_ITEM_HIGH+247-224]=0;h[KZ_ITEM_HIGH+248-224]=0;
 kz_tame_put16(h+106,65535);kz_tame_put16(h+164,65535);
 local_player_character[0]=id;main_character_reserve_on[id]=TRUE;player_device_type[0]=PLAYER_DEVICE_KEYBOARD;
 fast_run_script(main_character_script_start[id],FAST_FUNCTION_MODELSETUP,h);
 sf_hazard_pose(h,x,y);sf_guardian_facing(h,(unsigned short)facing);sf_tick(4);
 sf_hazard_pose(h,x,y);sf_guardian_facing(h,(unsigned short)facing);
 character_bone_frame_all();character_refresh_items_all();
 /* The fixture's scale actor must use stock torso and legs models, not a
    mannequin or invented mesh. Original textures remain on each model slot. */
 if(!model_slot_get_ptr(h+MODEL_CHEST_FILE)||!model_slot_get_ptr(h+MODEL_LEGS_FILE))
    sf_fail("native PLAYER chest/legs absent","desert style hero");
 FILE *f=fopen(path,"w");if(!f)sf_fail("style model report",path);
 fprintf(f,"PLAYER native actor height=%u body=%s legs=%s at %.3f %.3f %.3f\n",h[175],
     sf_script_name(model_slot_get_ptr(h+MODEL_CHEST_FILE)),sf_script_name(model_slot_get_ptr(h+MODEL_LEGS_FILE)),
     ((float*)h)[0],((float*)h)[1],((float*)h)[2]);fclose(f);
}

/* Visual draw-only door suppression: exact selected CDOOR IDs remain alive,
   and closed CDOOR controls are still rendered. Alpha=255 makes comparison
   independent of the original camera-based outdoor-door alpha rule. */
static void sf_rock_door_report(int hidden,const char *path){
    FILE *f=fopen(path,"w");if(!f)sf_fail("door report",path);
    unsigned char *found[3]={0,0,0};int n=0;
    for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&!strncmp((const char*)main_character_script_name[i],"CDOOR",8)){
        unsigned char *d=main_character_data[i];int id=d[240]&15;
        if((d[240]>>6)==0&&id<3){if(found[id])sf_fail("duplicate selected door","rock door");found[id]=d;n++;d[79]=255;}
    }
    if(n!=3)sf_fail("exactly 3 native selected open doors expected","rock door");
    character_draw_all_prime();
    for(int id=0;id<3;id++){
        unsigned char *d=found[id];int ix=sf_hazard_index(d);float *q=(float*)d;
        if(character_draw_on_pass[ix]!=(hidden?255:7))sf_fail("door draw pass unexpected","rock door");
        if(!(d[104]&MORE_FLAG_DOOR)||d[66]!=ACTION_KNOCK_OUT || d[175]!=12)sf_fail("native open door actor/trigger state unexpected","rock door");
        fprintf(f,"id=%d pass=%u xy=%.4f %.4f z=%.4f spin=%u flags=%u more=%u height=%u action=%u daction=%u box=%.3f\n",id,character_draw_on_pass[ix],q[0],q[1],q[2],kz_tame_u16(d+56),kz_tame_u16(d+60),d[104],d[175],d[65],d[66],*((float*)(d+160)));
    }
    /* Native closed wooden door: test real actor in same room, not a fake
       draw-pass value; its display must not be suppressed by the new condition. */
    global_spawn_team=TEAM_NEUTRAL;global_spawn_subtype=64|4;
    unsigned char *closed=obj_spawn(CHARACTER,0,0,room_heightmap_height(roombuffer,0,0),sf_find("CDOOR",SDF_FILE_IS_RUN),MAX_CHARACTER);
    if(!closed || (closed[240]>>6)!=1)sf_fail("closed door control spawn","rock door");
    closed[79]=255;character_draw_all_prime();
    if(character_draw_on_pass[sf_hazard_index(closed)]!=7)sf_fail("closed door wrongly hidden","rock door");
    fprintf(f,"PASS closed wooden CDOOR remains rendered in pass 7\n");obj_destroy(closed);fclose(f);
}
/* Private isolated one-edge map: no production graph added. For each of
   the three actual wall IDs, activate the real CDOOR EVENT_HIT_CHARACTER
   entry point, with normal native ChangeRoom and destination room spawn. */
static void sf_rock_trigger(int slot,const char *path){
    FILE *f=fopen(path,"w");if(!f)sf_fail("door trigger report",path);
    if(slot<0||slot>2||num_map_room!=1||map_current_room!=0)sf_fail("bad private staging state","rock door");
    unsigned char *srf=sf_find("CELLR003",SDF_FILE_IS_SRF);
    if(!map_add_room(srf,200.f,0.f,0,17,FALSE,0,0,0,1,65535,FALSE)||num_map_room!=2)sf_fail("native test room add failed","rock door");
    unsigned char *wall=srf+sdf_read_unsigned_int(srf+SRF_EXTERIOR_WALL_OFFSET);unsigned short n=sdf_read_unsigned_short(wall);wall+=2;int first=-1;
    for(int k=0;k<n;k++)if((wall[k*3+2]&15)>=ROOM_WALL_FLAG_LOW_DOOR){first=k;break;}
    if(first<0)sf_fail("reference has no native door","rock door");
    /* QA-only reciprocal selected native wall metadata. Production map
       graph remains wholly untouched. */
    kz_tame_put16(map_room_data[0]+14+slot*2,1);kz_tame_put16(map_room_data[1]+14,0);map_room_data[1][24]=(unsigned char)first;
    unsigned char *door=sf_campaign_door(0,1);
    float *p=(float*)door,*front=(float*)(door+120);
    global_spawn_class=0;unsigned char *h=sf_hazard_actor("CPLAYER",TEAM_GOOD,0,p[0],p[1]);
    unsigned int ix=sf_hazard_index(h);local_player_character[0]=ix;main_character_reserve_on[ix]=TRUE;player_device_type[0]=PLAYER_DEVICE_KEYBOARD;
    sf_hazard_pose(h,p[0],p[1]);((float*)h)[2]=p[2];((float*)(h+120))[0]=-front[0];((float*)(h+120))[1]=-front[1];
    global_bump_char=ix;door[67]=EVENT_HIT_CHARACTER;
    fast_run_script(main_character_script_start[sf_hazard_index(door)],FAST_FUNCTION_EVENT,door);
    if(map_current_room!=1)sf_fail("real CDOOR hit callback blocked","rock door");
    (void)sf_campaign_door(1,0);
    fprintf(f,"PASS actual CDOOR id=%d native hit event changed room; reciprocal actor in destination\n",slot);fclose(f);
}
