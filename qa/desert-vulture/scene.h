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
 /* High cruise, telegraphed dive, exactly 72 ticks of recovery at low
    altitude, then vertical ascent and flight away. Real actor Z is used
    (not offsetting the collision mesh); damage/AI are integration work. */
 for(int t=0;t<242;t+=2) {
    float y=-7.f,h=4.25f;int frame=1;unsigned short facing=16384;
    if(t<68){y=-7.f+5.8f*t/60.f;frame=41+t%32;}
    else if(t<196){
      int k=t-68;frame=73+k;
      float u=fminf(1.f,fmaxf(0.f,(k-15)/13.f));u=u*u*(3.f-2.f*u);
      y=-.43f+3.25f*u;h=4.25f*(1.f-u);
      if(k>=28){float b=fminf(1.f,(k-28)/9.f);b=b*b*(3.f-2.f*b);y-=.75f*b;}
      if(k>=101){
         float c=fminf(1.f,(k-101)/26.f);c=c*c*(3.f-2.f*c);
         h=4.25f*c;y=2.07f-.67f*c;
         facing=(unsigned short)(16384+32768*c);
      }
    }
    else {frame=41+(t-196)%32;y=1.40f-5.8f*(t-196)/60.f;h=4.25f;facing=49152;}
    sf_hazard_pose(hero,0,4.2f);sf_guardian_facing(hero,49152);
    sf_hazard_pose(sc,0,y);((float*)sc)[2]+=h;
    kz_tame_put16(sc+60,kz_tame_u16(sc+60)&~CHAR_ON_GROUND);
    sf_guardian_facing(sc,facing);kz_tame_put16(sc+178,frame);
    character_bone_frame_all();character_refresh_items_all();
    sf_eye[0]=12;sf_eye[1]=-10;sf_eye[2]=room_heightmap_height(roombuffer,0,0)+13.0f;
    sf_eye_target[0]=0;sf_eye_target[1]=0;sf_eye_target[2]=room_heightmap_height(roombuffer,0,0)+3.0f;
    snprintf(path,sizeof path,"%s-%03d",stem,t);sf_view(path);
 }
}
