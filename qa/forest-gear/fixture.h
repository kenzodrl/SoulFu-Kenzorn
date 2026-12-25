// Standalone visual fixture; never linked by the production game.
static void sf_fgear(int choice, const char *path){
 if(choice<0||choice>13||(choice>=10&&choice<=12))sf_fail("forest gear choice",path);
 int ids[]={0,0,136,152,216,208,32,56,200,48,0,0,0,152};
 char *weps[]={"","","FHDAGR","FHSWORD","FHAXE","FHMACE","FHSPEAR","FHBOW","FHHATCH","FHSHLD","FHTHORN","FHBRIAR","FHSEED",""};
 for(unsigned j=0;j<MAX_CHARACTER;j++)if(main_character_on[j])obj_destroy(main_character_data[j]);
 for(unsigned j=0;j<MAX_PARTICLE;j++)main_particle_on[j]=FALSE;
 sf_hazard_origin_x=sf_hazard_origin_y=0;
 unsigned char *a=sf_hazard_actor("CPLAYER",TEAM_GOOD,0,0,0);
 a[204]=0;a[73]=12;a[86]=a[87]=a[88]=50;a[83]=30;
 for(int i=242;i<=248;i++)kz_item_set(a,i,0);
 kz_item_set(a,246,68);kz_item_set(a,247,88);kz_item_set(a,248,108);
 int left=(choice==7||choice==9),slot=left?520:544;
 if(ids[choice])kz_item_set(a,left?242:243,ids[choice]);
 fast_run_script(main_character_script_start[sf_hazard_index(a)],FAST_FUNCTION_MODELSETUP,a);
 sf_hazard_pose(a,0,0);sf_guardian_facing(a,choice==1?16384:49152);character_bone_frame_all();sf_tick(2);
 sf_hazard_pose(a,0,0);sf_guardian_facing(a,choice==1?16384:49152);
 int slots[]={400,304,328,280,376,slot};
 char *mods[]={"FHHELM","FHBODY","FHARMS","FHLEGS","FHFEET",weps[choice]};
 if(choice!=13)for(int i=0;i<(choice<2?5:6);i++){
  unsigned char *m=sf_find(mods[i],SDF_FILE_IS_RDY),*t=sf_find(mods[i],SDF_FILE_IS_RGB);
  if(!m||!t)sf_fail("forest preview resource",mods[i]);
  model_slot_set_ptr(a+slots[i],m);for(int k=(i==0||i==2)?1:0;k<4;k++)model_slot_set_ptr(a+slots[i]+4+4*k,t);
 }
 character_bone_frame_all();float z=room_heightmap_height(roombuffer,0,0);
 sf_eye[0]=left?4.25f:-3.9f;sf_eye[1]=-6.9f;sf_eye[2]=z+4.05f;
 sf_eye_target[0]=sf_eye_target[1]=0;sf_eye_target[2]=z+2.3f;sf_view(path);
}
