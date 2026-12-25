/* QA-only native visual sequence. Real room, player, pose and dust; not live AI/damage. */
static void antlion_dust(float x,float y,float z,int amount) {
 unsigned char *run=sf_find("PDUST",SDF_FILE_IS_RUN);
 int entry=src_find_function_entry(run,"FULLEFFECT");
 if(!entry)sf_fail("missing dust effect","PDUST");
 intptr_t args[7]={amount,0xCBAB76,24,155,0,0,0};
 float f[6]={x,y,z,.042f,.42f,.17f};
 run_script(run+sdf_read_unsigned_short(run+entry),run,7,args,6,f);
}
static void antlion_stage(const char *stem) {
 char path[1100];sf_hazard_origin_x=sf_hazard_origin_y=0;
 for(int k=0;k<MAX_LOCAL_PLAYER;k++)local_player_character[k]=65535;
 for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i])obj_destroy(main_character_data[i]);
 unsigned char *hero=sf_hazard_actor("CPLAYER",TEAM_GOOD,0,0,4.2f);
 unsigned char *sc=sf_hazard_actor("CCRATE",TEAM_NEUTRAL,0,0,-5.8f);
 hero[78]=TEAM_GOOD;hero[80]=hero[82]=50;hero[79]=255;
 kz_tame_put16(hero+106,65535);kz_tame_put16(hero+164,65535);hero[205]&=~8;
 sf_tick(1);
 for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&main_character_data[i]!=hero&&main_character_data[i]!=sc)obj_destroy(main_character_data[i]);
 memset(sc+MODEL_BASE_FILE,0,15*24);
 model_slot_set_ptr(sc+MODEL_BASE_FILE,sf_find("DANTLION",SDF_FILE_IS_RDY));
 for(int k=0;k<4;k++)model_slot_set_ptr(sc+MODEL_BASE_FILE+4+k*4,sf_find("DANTLION",SDF_FILE_IS_RGB));
 *(unsigned int*)(sc+MODEL_BASE_FILE+20)=0xffffff;
 sf_guardian_host_index=sf_hazard_index(sc);sf_guardian_hero_index=sf_hazard_index(hero);sc[79]=255;
 for(int t=0;t<216;t+=2){
   float y=-5.8f,depth=0.f;int frame=1,dust=0;
   if(t<48){frame=49+t%30;y=-5.8f+2.85f*t/60.f;}
   else if(t<80){int k=t-48;frame=117+k;y=-3.52f;float u=k/32.f;depth=-1.65f*u*u*(3.f-2.f*u);dust=(k%8==0)?5:0;}
   else if(t<104){frame=148;y=-3.52f+3.92f*(t-80)/24.f;depth=-1.65f;}
   else if(t<128){int k=t-104;frame=149+k;y=.4f;float u=k/24.f;depth=-1.65f*(1.f-u*u*(3.f-2.f*u));dust=k%6==0?6:0;}
   else if(t<166){int k=t-128;frame=79+k;float u=fminf(1.f,fmaxf(0.f,(k-14)/8.f));y=.4f+1.5f*u;}
   else if(t<206){frame=192+t-166;y=1.9f;}
   else{frame=232;y=1.9f;}
   sf_hazard_pose(hero,0,4.2f);sf_guardian_facing(hero,49152);sf_hazard_pose(sc,0,y);((float*)sc)[2]+=depth;
   sf_guardian_facing(sc,16384);kz_tame_put16(sc+178,frame);
   if(dust){current_object_data=sc;antlion_dust(0,y,room_heightmap_height(roombuffer,0,y)+.09f,dust);}
   // Native sand particles advance without running passive host or player AI.
   for(int k=0;k<2;k++){particle_update_all();main_game_frame++;main_frame_skip=1;}
   character_bone_frame_all();character_refresh_items_all();
   sf_eye[0]=12;sf_eye[1]=-10;sf_eye[2]=room_heightmap_height(roombuffer,0,0)+11;
   sf_eye_target[0]=0;sf_eye_target[1]=0;sf_eye_target[2]=room_heightmap_height(roombuffer,0,0)+1.5f;
   snprintf(path,sizeof path,"%s-%03d",stem,t);sf_view(path);
 }
}
