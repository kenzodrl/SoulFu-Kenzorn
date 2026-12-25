/* Diagnostic native renderer only. No runtime debug entry point. */
static void sf_forest_armor_press(unsigned char *w,int bag,int button){
 int p=w[16],cell=bag-KZ_BAG;
 player_device_inventory_down[p]=player_device_inventory_toggle[p]=0;
 player_device_xy[p][0]=player_device_xy[p][1]=0;
 w[28]=w[29]=0;w[30]=0;
 w[12]=w[13]=0;w[14]=1;w[15]=0;w[18]=w[19]=w[23]=0;
 w[43]=1;w[44]=5+(cell<12?cell/6:2);w[45]=cell<12?cell%6:cell-11;
 w[47]=50;w[48]=w[49]=w[51]=0;w[34]=w[35]=255;
 player_device_controls_active[p]=0;
 memset(player_device_button_pressed_copy[p],0,4);
 if(button>=0)player_device_button_pressed_copy[p][button]=1;
 drawing_world=FALSE;glLoadMatrixf(window_camera_matrix);display_zbuffer_off();
 display_texture_on();display_blend_trans();display_cull_on();
 kz_nav_enter_window(w);
 fast_run_script(sf_find("WSTATUS",SDF_FILE_IS_RUN),FAST_FUNCTION_REFRESH,w);
 memset(player_device_button_pressed_copy[p],0,4);
}
static void sf_forest_armor_test(const char *prefix){
 char path[1200]; snprintf(path,sizeof path,"%s.txt",prefix);
 FILE *f=fopen(path,"w");if(!f)sf_fail("cannot write forest armor report",prefix);
 const int ids[]={1536,1540,1544,1548},family[]={68,88,108,48},slot[]={246,247,248,242};
 const char *icons[]={"=FG00","=FG01","=FG02","=FG10"};
 const char *names[]={"CANOPY HELM","BARKSCALE CUIRASS","TRAILGUARD GREAVES","GUARDIAN SHIELD"};
 const int flags[]={8,16,32,2},req[]={15,15,15,10};
 for(int n=0;n<4;n++){
   int id=ids[n];
   if(!item_type_script[id]||item_type_icon[id]!=sf_find((char*)icons[n],SDF_FILE_IS_RGB)||item_type_flags[id]!=flags[n]||item_type_str[id]!=req[n]||kz_item_family(id)!=family[n])
     sf_fail("wrong registry or family",names[n]);
   item_get_type_name(id);
   if(!strstr(NAME_STRING,names[n]))sf_fail("native GetName mismatch",NAME_STRING);
   for(int b=0;b<4;b++)if(kz_item_variant(id,b)!=id)sf_fail("unexpected brand variant",names[n]);
 }
 sf_core_clear();sf_campaign_spawn_players(1);sf_shrine_panels();
 unsigned char *a=sf_core_hero(0),*w=sf_shrine_panel(0);
 const unsigned ix=sf_hazard_index(a);
 a[86]=a[87]=a[88]=50; a[73]=12;
 for(int n=224;n<240;n++)kz_item_set(a,n,0);
 for(int n=242;n<249;n++)kz_item_set(a,n,0);
 for(int n=0;n<4;n++)kz_item_set(a,224+n,ids[n]);
 fast_run_script(main_character_script_start[ix],FAST_FUNCTION_MODELSETUP,a);
 fast_run_script(main_character_script_start[ix],FAST_FUNCTION_DEFENSERATING,a);
 for(int n=0;n<4;n++){
   sf_forest_armor_press(w,224+n,-1);
   // Legacy WSTATUS has an armor comparison panel, not a shield comparison panel.
   if(n<3){
     if(kz_item_get(w,KZ_COMPARE)!=ids[n])sf_fail("wrong high item comparison",names[n]);
     intptr_t arg[]={ids[n]};
     sf_core_call("WSTATUS","ARMORRATINGS",w,1,arg);
     if(return_int!=143165834)sf_fail("defense comparator mismatch",names[n]);
   }
   sf_forest_armor_press(w,224+n,PLAYER_DEVICE_BUTTON_LEFT);
   if(kz_item_get(a,slot[n])!=ids[n]||kz_item_get(a,224+n)!=0)sf_fail("native WSTATUS equip failed",names[n]);
 }
 fast_run_script(main_character_script_start[ix],FAST_FUNCTION_DEFENSERATING,a);
 if(a[97]!=7||a[98]!=1||a[99]!=4||a[100]||a[101]||a[102]||a[103])sf_fail("armor defense values incorrect","forest gear");
 fast_run_script(main_character_script_start[ix],FAST_FUNCTION_MODELSETUP,a);
 const char *meshes[]={"FHHELM","FHBODY","FHARMS","FHLEGS","FHFEET","FHSHLD"};
 int model[]={400,304,328,280,376,520},start[]={1,0,1,0,0,0};
 for(int n=0;n<6;n++){
   if(model_slot_get_ptr(a+model[n])!=sf_find((char*)meshes[n],SDF_FILE_IS_RDY))sf_fail("wrong fitted model",meshes[n]);
   for(int k=start[n];k<4;k++)if(model_slot_get_ptr(a+model[n]+4+4*k)!=sf_find((char*)meshes[n],SDF_FILE_IS_RGB))sf_fail("wrong fitted texture",meshes[n]);
 }
 fprintf(f,"PASS 4 unique registry names, art, STR requirements, families, variant rejection; WSTATUS native equip, comparison and fitted mesh pointers; defense cut7 impact1 acid4.\n");
 a[65]=a[66]=ACTION_STAND;a[67]=0;
 fast_run_script(main_character_script_start[ix],FAST_FUNCTION_BUTTONEVENT,a);
 if(a[65]!=ACTION_BLOCK_BEGIN||a[66]!=ACTION_BLOCK)sf_fail("shield failed native block","Guardian Shield");
 a[67]=8;fast_run_script(main_character_script_start[ix],FAST_FUNCTION_BUTTONEVENT,a);
 if(a[65]!=ACTION_BLOCK_END||a[66]!=ACTION_STAND)sf_fail("shield failed native release","Guardian Shield");
 fprintf(f,"PASS standard shield begin and release without mirror deflect.\n");
 sf_hazard_pose(a,0,0);sf_guardian_facing(a,49152);character_bone_frame_all();
 float z=room_heightmap_height(roombuffer,0,0);
 sf_eye[0]=4.25f;sf_eye[1]=-6.9f;sf_eye[2]=z+4.05f;
 sf_eye_target[0]=sf_eye_target[1]=0;sf_eye_target[2]=z+2.3f;
 sf_view(prefix);
 /* Existing chain remains distinct when swapped back through normal input. */
 for(int n=0;n<4;n++)kz_item_set(a,224+n,family[n]);
 for(int n=0;n<4;n++){
   sf_forest_armor_press(w,224+n,PLAYER_DEVICE_BUTTON_LEFT);
   if(kz_item_get(a,slot[n])!=family[n]||kz_item_get(a,224+n)!=ids[n])sf_fail("legacy swap not conserved",names[n]);
 }
 fast_run_script(main_character_script_start[ix],FAST_FUNCTION_MODELSETUP,a);
 for(int n=0;n<6;n++)if(model_slot_get_ptr(a+model[n])==sf_find((char*)meshes[n],SDF_FILE_IS_RDY))sf_fail("legacy art overridden",meshes[n]);
 fprintf(f,"PASS swap back to legacy chain and steel shield through native WSTATUS, full high IDs returned to bag, originals rendered unchanged.\n");
 fclose(f);
}
