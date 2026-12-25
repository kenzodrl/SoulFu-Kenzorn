/* QA-only native Sand Spirit animation and particle choreography.
   Actual SoulFu actor, room, camera and PDUST effect; no live enemy damage/AI. */
static void spirit_dust(float x,float y,float z,int amount,float size,float speed,int alpha,int time) {
 unsigned char *run=sf_find("PDUST",SDF_FILE_IS_RUN);
 int entry=src_find_function_entry(run,"FULLEFFECT");
 if(!entry)sf_fail("missing dust effect","PDUST");
 intptr_t args[7]={amount,0xD0A66B,time,alpha,0,0,0};
 float f[6]={x,y,z,.025f,size,speed};
 run_script(run+sdf_read_unsigned_short(run+entry),run,7,args,6,f);
}
static void spirit_stage(const char *stem) {
 char path[1100];sf_hazard_origin_x=sf_hazard_origin_y=0;
 for(int k=0;k<MAX_LOCAL_PLAYER;k++)local_player_character[k]=65535;
 for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i])obj_destroy(main_character_data[i]);
 unsigned char *hero=sf_hazard_actor("CPLAYER",TEAM_GOOD,0,0,6.0f);
 unsigned char *sp=sf_hazard_actor("CCRATE",TEAM_NEUTRAL,0,0,-3.f);
 hero[78]=TEAM_GOOD;hero[80]=hero[82]=50;hero[79]=255;
 kz_tame_put16(hero+106,65535);kz_tame_put16(hero+164,65535);hero[205]&=~8;
 sf_tick(1);
 for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&main_character_data[i]!=hero&&main_character_data[i]!=sp)obj_destroy(main_character_data[i]);
 memset(sp+MODEL_BASE_FILE,0,15*24);
 model_slot_set_ptr(sp+MODEL_BASE_FILE,sf_find("DSPIRIT",SDF_FILE_IS_RDY));
 for(int k=0;k<4;k++)model_slot_set_ptr(sp+MODEL_BASE_FILE+4+k*4,sf_find("DSPIRIT",SDF_FILE_IS_RGB));
 *(unsigned int*)(sp+MODEL_BASE_FILE+20)=0xffffff;
 sf_guardian_host_index=sf_hazard_index(sp);sf_guardian_hero_index=sf_hazard_index(hero);sp[79]=255;
 int peak=0;
 for(int t=0;t<286;t+=2){
  float x=0,y=-3.f;int frame=1,alpha=255;
  if(t<48){frame=1+t;}
  else if(t<112){int k=t-48;frame=49+k%42;y=-3.f+4.2f*k/60.f;x=.36f*sinf(k*2.f*PI/42.f);}
  else if(t<166){frame=91+t-112;y=1.48f;}
  else if(t<208){int k=t-166;frame=145+k;float u=k/42.f;x=1.9f*(u*u*(3.f-2.f*u));y=1.48f-1.25f*u;}
  else if(t<256){int k=t-208;frame=208+k;x=1.9f;y=.23f;if(k>32)alpha=(int)(255*(48-k)/16.f);}
  else {frame=256;x=1.9f;y=.23f;alpha=0;}
  sf_hazard_pose(hero,0,6.0f);sf_guardian_facing(hero,49152);
  sf_hazard_pose(sp,x,y);sf_guardian_facing(sp,16384);kz_tame_put16(sp+178,frame);sp[79]=(unsigned char)alpha;
  current_object_data=sp;
  float floor=room_heightmap_height(roombuffer,x,y);
  if(t<112&&t%12==0)spirit_dust(x+.22f*sinf(t*.2f),y,floor+.55f,2,.23f,.06f,95,18);
  // A directed sand projectile plume, progressing toward the hero along the attack axis.
  if(t>=134&&t<156&&t%4==2){
   float k=(t-134)/22.f;
   spirit_dust(x,y+1.02f+3.25f*k,floor+2.65f-.64f*k,5,.46f+.40f*k,.10f,165,26);
  }
  if(t>=224&&t<262&&t%4==0)spirit_dust(x,y,floor+.42f+.60f*(262-t)/38.f,6,.37f,.19f,145,29);
  for(int k=0;k<2;k++){particle_update_all();main_game_frame++;main_frame_skip=1;}
  int live=sf_hazard_particles("PDUST");if(live>peak)peak=live;
  character_bone_frame_all();character_refresh_items_all();
  sf_eye[0]=12;sf_eye[1]=9;sf_eye[2]=room_heightmap_height(roombuffer,0,0)+11;
  sf_eye_target[0]=.25f;sf_eye_target[1]=1.7f;sf_eye_target[2]=room_heightmap_height(roombuffer,0,0)+2.1f;
  snprintf(path,sizeof path,"%s-%03d",stem,t);sf_view(path);
 }
 snprintf(path,sizeof path,"%s-summary.txt",stem);FILE *log=fopen(path,"w");if(log){fprintf(log,"PASS native visual sequence; dust particles peak=%d; no damage or live monster AI\n",peak);fclose(log);}
 if(peak<=0)sf_fail("no native sand particles","spiritstage");
}