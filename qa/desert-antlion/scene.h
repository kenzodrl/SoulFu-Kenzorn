/* QA-only native visual sequence. Real room, player, pose and dust; not live AI/damage. */
static void antlion_dust(float x,float y,float z,int amount) {
 unsigned char *run=sf_find("PDUST",SDF_FILE_IS_RUN);
 int entry=src_find_function_entry(run,"FULLEFFECT");
 if(!entry)sf_fail("missing dust effect","PDUST");
 intptr_t args[7]={amount,0xCBAB76,24,155,0,0,0};
 float f[6]={x,y,z,.042f,.42f,.17f};
 run_script(run+sdf_read_unsigned_short(run+entry),run,7,args,6,f);
}
static unsigned short antlion_player_pose(unsigned char *p,int act,int tick){
 unsigned char *data=model_slot_get_ptr(p+MODEL_BASE_FILE);
 unsigned num_base=data[3],num=*(unsigned short*)(data+4);
 unsigned short *actions=(unsigned short*)(data+6);
 unsigned first=actions[act];
 if(first>=num)return 0;
 unsigned char *table=data+6+(ACTION_MAX<<1)+MAX_DDD_SHADOW_TEXTURE+num_base*20*DETAIL_LEVEL_MAX;
 unsigned count=1;
 while(first+count<num){
   unsigned char *fd=*(unsigned char**)(table+(first+count)*BONE_FRAME_ENTRY_SIZE);
   if(*fd!=act)break;count++;
 }
 return (unsigned short)(first+tick%count);
}
static void antlion_stage(const char *stem) {
 char path[1100];sf_hazard_origin_x=sf_hazard_origin_y=0;
 for(int k=0;k<MAX_LOCAL_PLAYER;k++)local_player_character[k]=65535;
 for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i])obj_destroy(main_character_data[i]);
 unsigned char *hero=sf_hazard_actor("CPLAYER",TEAM_GOOD,0,0,8.8f);
 unsigned char *sc=sf_hazard_actor("CCRATE",TEAM_NEUTRAL,0,0,0.f);
 hero[78]=TEAM_GOOD;hero[80]=hero[82]=50;hero[79]=255;
 kz_tame_put16(hero+106,65535);kz_tame_put16(hero+164,65535);hero[205]&=~8;
 sf_tick(1);
 for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&main_character_data[i]!=hero&&main_character_data[i]!=sc)obj_destroy(main_character_data[i]);
 memset(sc+MODEL_BASE_FILE,0,15*24);
 model_slot_set_ptr(sc+MODEL_BASE_FILE,sf_find("DANTLION",SDF_FILE_IS_RDY));
 for(int k=0;k<4;k++)model_slot_set_ptr(sc+MODEL_BASE_FILE+4+k*4,sf_find("DANTLION",SDF_FILE_IS_RGB));
 *(unsigned int*)(sc+MODEL_BASE_FILE+20)=0xffffff;
 sf_guardian_host_index=sf_hazard_index(sc);sf_guardian_hero_index=sf_hazard_index(hero);sc[79]=255;
 /* Hidden actor remains stationary until actual proximity threshold.
    This fixture demonstrates the intended state machine, not live AI. */
 float hx=0.f,hy=8.8f,mx=0.f,my=0.f,trigger_dist=-1.f,prev_dist=-1.f;
 int trigger=-1,attack=-1,chase_first=-1,dust_before=0;
 unsigned short hface=49152,mface=16384;
 for(int t=0;t<268;t+=2){
   int moving=0,dust=0,frame=148;float depth=-1.65f;
   if(trigger<0){hy-=3.6f*2.f/60.f;moving=1;hface=49152;}
   else if(t-trigger>16 && t-trigger<96){hx+=1.7f*2.f/60.f;hy+=.4f*2.f/60.f;moving=1;hface=2410;}
   float dx=hx-mx,dy=hy-my,dist=sqrtf(dx*dx+dy*dy);
   if(trigger<0&&dist<=4.2f){trigger=t;trigger_dist=dist;moving=0;}
   if(trigger>=0){
      int k=t-trigger;
      if(k<24){frame=149+k;float u=k/24.f;depth=-1.65f*(1.f-u*u*(3.f-2.f*u));dust=k%6==0?7:0;}
      else {
        depth=0.f;
        if(attack<0 && dist<=2.55f)attack=t;
        if(attack<0){
           if(chase_first<0)chase_first=t;
           float d=fminf(2.85f*2.f/60.f,fmaxf(0.f,dist-2.55f));
           if(dist>.001f){mx+=dx/dist*d;my+=dy/dist*d;mface=(unsigned short)(atan2f(dy,dx)*65536.f/(2.f*PI));}
           frame=49+(t-chase_first)%30;
        } else if(t-attack<38){
           int k=t-attack;frame=79+k;
           if(k>=14&&k<22&&dist>2.15f){float d=fminf(.18f*2.f,dist-2.15f);mx+=dx/dist*d;my+=dy/dist*d;}
           mface=(unsigned short)(atan2f(dy,dx)*65536.f/(2.f*PI));
        } else {frame=1+(t-attack)%48;}
      }
   } else {
       if(mx!=0.f||my!=0.f||dust)sf_fail("buried hunter moved or emitted dust before proximity","antlion");
       dust_before+=dust;
   }
   sf_hazard_pose(hero,hx,hy);sf_guardian_facing(hero,hface);
   hero[65]=hero[66]=moving?ACTION_WALK:ACTION_STAND;
   kz_tame_put16(hero+178,antlion_player_pose(hero,hero[65],t));
   sf_hazard_pose(sc,mx,my);((float*)sc)[2]+=depth;
   sf_guardian_facing(sc,mface);kz_tame_put16(sc+178,frame);
   if(dust){current_object_data=sc;antlion_dust(mx,my,room_heightmap_height(roombuffer,mx,my)+.09f,dust);}
   prev_dist=dist;
   // Native sand particles advance without running passive host or player AI.
   for(int k=0;k<2;k++){particle_update_all();main_game_frame++;main_frame_skip=1;}
   character_bone_frame_all();character_refresh_items_all();
   sf_eye[0]=12;sf_eye[1]=-7;sf_eye[2]=room_heightmap_height(roombuffer,0,0)+11;
   sf_eye_target[0]=0;sf_eye_target[1]=3.0f;sf_eye_target[2]=room_heightmap_height(roombuffer,0,0)+1.5f;
   snprintf(path,sizeof path,"%s-%03d",stem,t);sf_view(path);
 }
 if(trigger<0||chase_first<0||attack<0||trigger_dist>4.2f||dust_before)sf_fail("proximity chase failed","antlion");
 snprintf(path,sizeof path,"%s-proximity.txt",stem);FILE *log=fopen(path,"w");if(log){fprintf(log,"PASS trigger=%d distance=%.3f chase=%d attack=%d dust_before=%d\n",trigger,trigger_dist,chase_first,attack,dust_before);fclose(log);}
}
