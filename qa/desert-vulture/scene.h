/* QA-only visual stage: native room, actual CPLAYER, passive host, staged trajectory. */
static void vulture_stage(const char *stem) {
 char path[1100];sf_hazard_origin_x=sf_hazard_origin_y=0;
 for(int k=0;k<MAX_LOCAL_PLAYER;k++)local_player_character[k]=65535;
 for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i])obj_destroy(main_character_data[i]);
 unsigned char *hero=sf_hazard_actor("CPLAYER",TEAM_GOOD,0,0,4.2f);
 unsigned char *sc=sf_hazard_actor("CCRATE",TEAM_NEUTRAL,0,0,-7.0f);
 hero[78]=TEAM_GOOD;hero[80]=hero[82]=50;hero[79]=255;
 kz_tame_put16(hero+106,65535);kz_tame_put16(hero+164,65535);hero[205]&=~8;
 sf_tick(1);
 for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&main_character_data[i]!=hero&&main_character_data[i]!=sc)obj_destroy(main_character_data[i]);
 memset(sc+MODEL_BASE_FILE,0,15*24);
 model_slot_set_ptr(sc+MODEL_BASE_FILE,sf_find("DVULTUR",SDF_FILE_IS_RDY));
 for(int k=0;k<4;k++)model_slot_set_ptr(sc+MODEL_BASE_FILE+4+k*4,sf_find("DVULTUR",SDF_FILE_IS_RGB));
 *(unsigned int*)(sc+MODEL_BASE_FILE+20)=0xffffff;
 sf_guardian_host_index=sf_hazard_index(sc);
 sf_guardian_hero_index=sf_hazard_index(hero);
 sc[79]=255;
 for(int t=0;t<244;t+=2) {
    float y=-7.f, h=0.f; int frame=1;unsigned short facing=16384;
    if(t<68){y=-7.f+5.8f*t/60.f;frame=41+t%32;}
    else if(t<124){int k=t-68;frame=73+k;float u=fminf(1.f,fmaxf(0.f,(k-15)/13.f));y=-.43f+3.25f*u;}
    else if(t<156){int k=t-124;frame=129+k;y=2.82f+.12f*sinf(3.14159f*k/32.f);}
    else if(t<180){int k=t-156;frame=1+k%40;y=2.82f-3.17f*k/24.f;}
    else if(t<216){frame=181+t-180;y=-.35f;}
    else{frame=217;y=-.35f;}
    sf_hazard_pose(hero,0,4.2f);sf_guardian_facing(hero,49152);
    sf_hazard_pose(sc,0,y);sf_guardian_facing(sc,facing);kz_tame_put16(sc+178,frame);
    character_bone_frame_all();character_refresh_items_all();
    sf_eye[0]=12;sf_eye[1]=-10;sf_eye[2]=room_heightmap_height(roombuffer,0,0)+11;
    sf_eye_target[0]=0;sf_eye_target[1]=0;sf_eye_target[2]=room_heightmap_height(roombuffer,0,0)+1.5;
    snprintf(path,sizeof path,"%s-%03d",stem,t);sf_view(path);
 }
}
