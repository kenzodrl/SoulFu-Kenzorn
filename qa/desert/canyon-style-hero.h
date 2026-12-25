/* Private native scale marker. Use actual CPLAYER with native original
   model assembly, normal Spawn/ModelSetup and bone/render item update. */
static void sf_desert_stylehero(float x,float y,int facing,const char *path){
 sf_core_clear();sf_hazard_origin_x=sf_hazard_origin_y=0;global_spawn_class=0;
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
