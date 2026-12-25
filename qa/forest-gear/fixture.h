// Standalone visual fixture; never linked by the production game.
static void sf_fgear(int choice, const char *path){
 int original=choice>=20&&choice<30,alt=choice>=30;if(original)choice-=20;if(alt)choice-=30;if(choice<2||choice>9)sf_fail("forest weapon choice",path);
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
 if(choice!=13)for(int i=0;i<(original?5:6);i++){
  unsigned char *m=sf_find(mods[i],SDF_FILE_IS_RDY),*t=sf_find(mods[i],SDF_FILE_IS_RGB);
  if(!m||!t)sf_fail("forest preview resource",mods[i]);
  model_slot_set_ptr(a+slots[i],m);for(int k=(i==0||i==2)?1:0;k<4;k++)model_slot_set_ptr(a+slots[i]+4+4*k,t);
 }
 if(alt){sf_guardian_facing(a,choice==7?32768:8192);if(choice==7){unsigned short *acts=(unsigned short*)(model_slot_get_ptr(a+256)+6);if(acts[ACTION_FIRE_READY]!=65535){a[65]=ACTION_FIRE_READY;kz_tame_put16(a+178,acts[ACTION_FIRE_READY]);}}}character_bone_frame_all();float z=room_heightmap_height(roombuffer,0,0);
 sf_eye[0]=alt?(choice==7?5.6f:4.8f):(left?4.25f:-3.9f);sf_eye[1]=alt?-4.4f:-6.9f;sf_eye[2]=z+4.05f;
 sf_eye_target[0]=sf_eye_target[1]=0;sf_eye_target[2]=z+2.3f;sf_view(path);
}

static void sf_forest_icon_inventory(int forest,const char *path){
    static int ids[11]={68,88,108,136,152,216,208,32,56,200,48};
    static char *icons[11]={"=FG00","=FG01","=FG02","=FG03","=FG04","=FG05","=FG06","=FG07","=FG08","=FG09","=FG10"};
    static unsigned char *saved[11];
    sf_core_init(1);
    unsigned char *hero=sf_core_hero(0);unsigned hi=sf_hazard_index(hero);
    hero[204]=0;hero[73]=12;hero[86]=hero[87]=hero[88]=60;hero[83]=50;hero[78]=TEAM_GOOD;hero[80]=hero[82]=50;
    for(int j=224;j<=248;j++)kz_item_set(hero,j,0);
    for(int j=0;j<11;j++){kz_item_set(hero,224+j,ids[j]);saved[j]=item_type_icon[ids[j]];if(forest)item_type_icon[ids[j]]=sf_find(icons[j],SDF_FILE_IS_RGB);}
    fast_run_script(main_character_script_start[hi],FAST_FUNCTION_MODELSETUP,hero);
    sf_hazard_pose(hero,0,0);sf_guardian_facing(hero,49152);character_bone_frame_all();
    sf_core_players=1;sf_shrine_panels();unsigned char *w=sf_shrine_panel(0);intptr_t params[]={ (intptr_t)w };sf_core_call("WSTATUS","CENTERVERTICAL",w,1,params);
    sf_eye[0]=-4;sf_eye[1]=-8;sf_eye[2]=5.0f+room_heightmap_height(roombuffer,0,0);
    sf_eye_target[0]=sf_eye_target[1]=0;sf_eye_target[2]=2.0f+room_heightmap_height(roombuffer,0,0);
    sf_shrine_show_ui=1;sf_view(path);sf_shrine_show_ui=0;
    for(int j=0;j<11;j++)item_type_icon[ids[j]]=saved[j];
}

static void sf_bow_grip(int forest,int ready,int angle,const char *path){
 for(unsigned j=0;j<MAX_CHARACTER;j++)if(main_character_on[j])obj_destroy(main_character_data[j]);
 memset(main_particle_on,0,sizeof main_particle_on);sf_hazard_origin_x=sf_hazard_origin_y=0;
 unsigned char *a=sf_hazard_actor("CPLAYER",TEAM_GOOD,0,0,0);a[204]=0;a[73]=12;a[86]=a[87]=a[88]=60;a[83]=60;
 for(int i=224;i<=248;i++)kz_item_set(a,i,0);
 kz_item_set(a,246,68);kz_item_set(a,247,88);kz_item_set(a,248,108);kz_item_set(a,242,56);kz_item_set(a,224,10);
 fast_run_script(main_character_script_start[sf_hazard_index(a)],FAST_FUNCTION_MODELSETUP,a);
 sf_hazard_pose(a,0,0);sf_guardian_facing(a,49152);character_bone_frame_all();sf_tick(2);sf_hazard_pose(a,0,0);sf_guardian_facing(a,49152);
 int slots[]={400,304,328,280,376,520};char *parts[]={"FHHELM","FHBODY","FHARMS","FHLEGS","FHFEET","FHBOW"};
 for(int i=0;i<(forest?6:5);i++){
  unsigned char *m=sf_find(parts[i],SDF_FILE_IS_RDY),*t=sf_find(parts[i],SDF_FILE_IS_RGB);
  model_slot_set_ptr(a+slots[i],m);for(int k=(i==0||i==2)?1:0;k<(i==5?2:4);k++)model_slot_set_ptr(a+slots[i]+4+4*k,t);
 }
 if(ready){
    unsigned char *data=model_slot_get_ptr(a+256)+3;unsigned nb=*data++;unsigned n=*((unsigned short*)data);data+=2;
    unsigned short *acts=(unsigned short*)data;unsigned first=acts[27];data+=(ACTION_MAX<<1)+MAX_DDD_SHADOW_TEXTURE+nb*20*DETAIL_LEVEL_MAX;
    if(first>=n)sf_fail("CPLAYER bow action missing",path);
    unsigned picked=first;int found=0;
    for(unsigned f=first;f<n;f++){
      unsigned char *frame=*((unsigned char**)(data+f*BONE_FRAME_ENTRY_SIZE));if(frame[0]!=27)break;
      if(frame[1]&FRAME_EVENT_LEFT){picked=f;found=1;break;}
    }
    if(!found)sf_fail("CPLAYER loaded bow frame absent",path);
    a[65]=27;a[66]=ACTION_STAND;kz_tame_put16(a+178,picked);
    model_slot_set_ptr(a+520+16,sf_find("=ARROW",SDF_FILE_IS_RGB));
 }
 character_bone_frame_all();float z=room_heightmap_height(roombuffer,0,0);
 sf_eye[0]=angle?7.f:0.f;sf_eye[1]=angle?-3.3f:-7.2f;sf_eye[2]=z+4.1f;
 sf_eye_target[0]=sf_eye_target[1]=0;sf_eye_target[2]=z+2.3f;sf_view(path);
}
