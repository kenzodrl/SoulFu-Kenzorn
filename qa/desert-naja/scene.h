/* QA-only stage: real native room/character model, not enemy AI or damage simulation. */
static void naja_stage(const char *stem){
 char path[1100];sf_hazard_origin_x=sf_hazard_origin_y=0;
 for(int k=0;k<MAX_LOCAL_PLAYER;k++)local_player_character[k]=65535;
 for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i])obj_destroy(main_character_data[i]);
 unsigned char *hero=sf_hazard_actor("CPLAYER",TEAM_GOOD,0,0,4.2f);
 unsigned char *sc=sf_hazard_actor("CCRATE",TEAM_NEUTRAL,0,0,-6.0f);
 hero[78]=TEAM_GOOD;hero[80]=hero[82]=50;hero[79]=255;
 kz_tame_put16(hero+106,65535);kz_tame_put16(hero+164,65535);hero[205]&=~8;
 sf_tick(1);
 for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&main_character_data[i]!=hero&&main_character_data[i]!=sc)obj_destroy(main_character_data[i]);
 memset(sc+MODEL_BASE_FILE,0,15*24);
 model_slot_set_ptr(sc+MODEL_BASE_FILE,sf_find("DNAJA",SDF_FILE_IS_RDY));
 for(int k=0;k<4;k++)model_slot_set_ptr(sc+MODEL_BASE_FILE+4+k*4,sf_find("DNAJA",SDF_FILE_IS_RGB));
 *(unsigned int*)(sc+MODEL_BASE_FILE+20)=0xffffff;
 sf_guardian_host_index=sf_hazard_index(sc);
 sf_guardian_hero_index=sf_hazard_index(hero);
 sf_hazard_pose(hero,0,4.2f);sf_guardian_facing(hero,49152);
 sc[79]=255;
 /* Visual staging, not AI or damage. Native poison sprite is placed along the spit arc. */
 for(int t=0;t<185;t+=3){
   float y=-6.f,hy=4.2f;int frame=1;
   for(int j=0;j<MAX_PARTICLE;j++)if(main_particle_on[j])obj_destroy(main_particle_data[j]);
   if(t<48){y=-6.f+(float)t*4.f/48.f;frame=31+(t*4/3)%36;}
   else if(t<92){
     y=-2.f;int k=t-48;frame=186+k;
     if(k>=19&&k<=39){
       float u=(k-19)/20.f;
       unsigned char*run=sf_find("NAJQAT",SDF_FILE_IS_RUN);int entry=src_find_function_entry(run,"VENOM");
       if(!entry)sf_fail("missing native venom visual fixture","naja_stage");
       intptr_t args[3]={0,(intptr_t)((-.55f+4.70f*u)*100),(intptr_t)((room_heightmap_height(roombuffer,0,0)+2.37f-u*.9f)*100)};
       current_object_data=sc;run_script(run+sdf_read_unsigned_short(run+entry),run,3,args,0,NULL);
       int shown=0;for(int j=0;j<MAX_PARTICLE;j++)if(main_particle_on[j]&&model_slot_get_ptr(main_particle_data[j]+44)==sf_find("POISON0",SDF_FILE_IS_RGB))shown++;
       if(!shown)sf_fail("poison visual fixture did not instantiate sprite","naja_stage");
     }
   }else if(t<128){y=-2.f+3.2f*(t-92)/36.f;frame=31+((t-92)*4/3)%36;}
   else if(t<164){y=1.2f;frame=150+t-128;}
   else{y=1.2f;frame=1+(t-164)%30;}
   sf_hazard_pose(hero,0,hy);sf_guardian_facing(hero,49152);
   sf_hazard_pose(sc,0,y);sf_guardian_facing(sc,16384);kz_tame_put16(sc+178,frame);
   character_bone_frame_all();character_refresh_items_all();
   sf_eye[0]=12;sf_eye[1]=-10;sf_eye[2]=room_heightmap_height(roombuffer,0,0)+11;
   sf_eye_target[0]=0;sf_eye_target[1]=0;sf_eye_target[2]=room_heightmap_height(roombuffer,0,0)+1.5;
   snprintf(path,sizeof path,"%s-%03d",stem,t);sf_view(path);
 }
}
