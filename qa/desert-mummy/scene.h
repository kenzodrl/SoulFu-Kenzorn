/* QA-only native mummy model/animation staging. No live enemy AI or damage. */
static void mummy_stage(const char *stem) {
 char path[1100];sf_hazard_origin_x=sf_hazard_origin_y=0;
 for(int k=0;k<MAX_LOCAL_PLAYER;k++)local_player_character[k]=65535;
 for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i])obj_destroy(main_character_data[i]);
 unsigned char *hero=sf_hazard_actor("CPLAYER",TEAM_GOOD,0,0,4.2f);
 unsigned char *sc=sf_hazard_actor("CCRATE",TEAM_NEUTRAL,0,0,-2.8f);
 hero[78]=TEAM_GOOD;hero[80]=hero[82]=50;hero[79]=255;
 kz_tame_put16(hero+106,65535);kz_tame_put16(hero+164,65535);hero[205]&=~8;
 sf_tick(1);
 for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&main_character_data[i]!=hero&&main_character_data[i]!=sc)obj_destroy(main_character_data[i]);
 memset(sc+MODEL_BASE_FILE,0,15*24);
 model_slot_set_ptr(sc+MODEL_BASE_FILE,sf_find("DMUMMY",SDF_FILE_IS_RDY));
 for(int k=0;k<4;k++)model_slot_set_ptr(sc+MODEL_BASE_FILE+4+k*4,sf_find("DMUMMY",SDF_FILE_IS_RGB));
 *(unsigned int*)(sc+MODEL_BASE_FILE+20)=0xffffff;
 sf_guardian_host_index=sf_hazard_index(sc);sf_guardian_hero_index=sf_hazard_index(hero);sc[79]=255;
 for(int t=0;t<206;t+=2){
   float y=-2.8f;int frame=1;
   if(t<64){frame=53+t%42;y=-2.8f+4.299f*t/60.f;}
   else if(t<107){frame=95+t-64;y=1.7856f;}
   else if(t<150){frame=138+t-107;y=1.7856f;}
   else if(t<193){int k=t-150;frame=205+k;y=1.7856f-1.3756f*fminf(1.f,k/22.f);}
   else{frame=248;y=.41f;}
   sf_hazard_pose(hero,0,4.2f);sf_guardian_facing(hero,49152);
   sf_hazard_pose(sc,0,y);sf_guardian_facing(sc,16384);kz_tame_put16(sc+178,frame);
   character_bone_frame_all();character_refresh_items_all();
   sf_eye[0]=11;sf_eye[1]=-8;sf_eye[2]=room_heightmap_height(roombuffer,0,0)+10;
   sf_eye_target[0]=0;sf_eye_target[1]=1.0f;sf_eye_target[2]=room_heightmap_height(roombuffer,0,0)+2.3f;
   snprintf(path,sizeof path,"%s-%03d",stem,t);sf_view(path);
 }
}
