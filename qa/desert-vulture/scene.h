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
 /* The actor uses world altitude above an open desert room, tucks the
    feet while flying, dives with a single contact frame, lands, walks
    a two-second arc within melee reach, then takes off. QA-only. */
 for(int t=0;t<318;t+=2) {
    float x=0.f,y=-7.f,h=15.5f;int frame=1;unsigned short facing=16384;
    if(t<68){y=-7.f+5.8f*t/60.f;frame=41+t%32;}
    else if(t<122){
       int k=t-68;frame=73+k;
       float u=fminf(1.f,fmaxf(0.f,(k-15)/24.f));u=u*u*(3.f-2.f*u);
       y=-.43f+3.25f*u;h=15.5f*(1.f-u);
       if(k>=40){float w=fminf(1.f,(k-40)/13.f);w=w*w*(3.f-2.f*w);y-=.75f*w;facing=(unsigned short)(16384*(1.f-w));}
    }
    else if(t<242){
       int k=t-122;float theta=1.8f*k/(60.f*2.13f);
       frame=217+k%34;h=0.f;x=2.13f*sinf(theta);y=4.2f-2.13f*cosf(theta);
       facing=(unsigned short)(theta*65536.f/(2.f*PI));
    } else {
       int k=t-242;float theta=1.8f*120/(60.f*2.13f);
       float bx=2.13f*sinf(theta),by=4.2f-2.13f*cosf(theta);
       float d;
       facing=(unsigned short)(theta*65536.f/(2.f*PI));
       if(k<42){frame=251+k;float u=fminf(1.f,fmaxf(0.f,(k-6)/35.f));u=u*u*(3.f-2.f*u);
          h=15.5f*u;d=1.65f*u;}
       else{frame=41+(k-42)%32;h=15.5f;d=1.65f+5.8f*(k-42)/60.f;}
       x=bx+cosf(theta)*d;y=by+sinf(theta)*d;
    }
    sf_hazard_pose(hero,0,4.2f);sf_guardian_facing(hero,49152);
    sf_hazard_pose(sc,x,y);((float*)sc)[2]+=h;
    if(h>.05f)kz_tame_put16(sc+60,kz_tame_u16(sc+60)&~CHAR_ON_GROUND);
    sf_guardian_facing(sc,facing);kz_tame_put16(sc+178,frame);
    character_bone_frame_all();character_refresh_items_all();
    sf_eye[0]=22;sf_eye[1]=-19;sf_eye[2]=room_heightmap_height(roombuffer,0,0)+27.0f;
    sf_eye_target[0]=0;sf_eye_target[1]=0;sf_eye_target[2]=room_heightmap_height(roombuffer,0,0)+8.0f;
    snprintf(path,sizeof path,"%s-%03d",stem,t);sf_view(path);
 }
}
