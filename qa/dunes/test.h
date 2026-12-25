static void dunes_review(int b,int n,const char *stem){
 char path[1100]; snprintf(path,sizeof path,"%s.csv",stem);FILE*f=fopen(path,"w");
 sf_hazard_origin_x=sf_hazard_origin_y=0;
 for(int k=0;k<4;k++)local_player_character[k]=65535;
 for(int k=0;k<n;k++){
  unsigned char *h=sf_hazard_actor("CPLAYER",TEAM_GOOD,0,k*2,-5);
  local_player_character[k]=sf_hazard_index(h);h[80]=h[82]=220;h[78]=TEAM_GOOD;h[204]=0;
  fast_run_script(main_character_script_start[local_player_character[k]],FAST_FUNCTION_MODELSETUP,h);
  sf_hazard_pose(h,k*2,-5);
 }
 sf_tick(1);
 if(!kz_jungle_actor(dune.id,b?"CDTOMB":"CDWEAVE"))sf_fail("activation",stem);
 unsigned char*c=main_character_data[dune.id];float*p=(float*)c;
 unsigned char*h=main_character_data[local_player_character[0]];
 fprintf(f,"state,tick,action,frame,hp,hero,x,y,z,heroX,heroY,heroZ,resistance,mask\n");
 for(int s=0;s<=11;s++){
  if(s==0&&n!=1)continue;
  if(s==1){
    unsigned char *w=sf_hazard_actor("CWUFF",TEAM_MONSTER,0,-5,0);sf_tick(3);sf_hazard_pose(w,-5,3);sf_guardian_facing(w,41000);w[79]=255;
    unsigned char*r=sf_hazard_actor("CCRATE",TEAM_NEUTRAL,0,10,3);
    memset(r+256,0,15*24);model_slot_set_ptr(r+256,sf_find("JROOTBOS",SDF_FILE_IS_RDY));
    for(int q=0;q<4;q++)model_slot_set_ptr(r+260+4*q,sf_find("JROOTCOL",SDF_FILE_IS_RGB));
    *(unsigned int*)(r+276)=0xffffff;sf_hazard_pose(r,10,3);dz_pose(r,1,0);dz_face(r,-1.57);r[79]=255;
    sf_hazard_pose(h,5,3);sf_guardian_facing(h,49152);
    sf_hazard_pose(c,0,3);dz_pose(c,1,3);dz_face(c,-1.57);
    character_bone_frame_all();character_refresh_items_all();
    sf_eye[0]=3;sf_eye[1]=-26;sf_eye[2]=p[2]+9;sf_eye_target[0]=3;sf_eye_target[1]=3;sf_eye_target[2]=p[2]+4;
    snprintf(path,sizeof path,"%s-scale",stem);sf_view(path);obj_destroy(w);obj_destroy(r);continue;
  }
  int stage=s==0?3:s==3?2:s;
  if(s==10)stage=1;
  if(s==11)stage=10;
  float dist=s==2?12:s==6?4.4:s==5?(b?3.8:2.9):s==10?4.4:3.9;
  sf_hazard_pose(c,0,0);dune.angle=s==3?1.55:-1.57;c[79]=255;
  for(int k=0;k<n;k++){unsigned char*u=main_character_data[local_player_character[k]];sf_hazard_pose(u,k*1.7+((s==6||s==10)&&b?1.5:0),-dist);u[82]=200;u[78]=TEAM_GOOD;kz_tame_put16(u+166,0);}
  dz_begin(stage,-.0,-dist);
  if(s==8||s==9||s==11){
    dz_begin(1,0,0);dune.hurt=0;global_attacker=local_player_character[0];global_attack_spin=16384;kz_tame_put16(c+166,0);
    damage_character(dune.id,DAMAGE_BASH,s==11?250:s==9?12:4,0,TEAM_GOOD);
  }
  int count=s==10?525:s==11?96:s==0?78:s<4?78:s<8?132:s==8?26:70;
  for(int t=0;t<count;t++){
    if(s==10&&((b&&dune.state==6&&dune.age==94)||(!b&&t==181))){
     global_attacker=local_player_character[0];global_attack_spin=16384;
     damage_character(dune.id,DAMAGE_BASH,4,0,TEAM_GOOD);
    }
    if(s==5&&t==58)sf_hazard_pose(h,0,b?-4.15:-3.35);
    if(b&&s==6&&t==58)sf_hazard_pose(h,1.54,-4.34);
    if(s==7&&!b&&t==51)sf_hazard_pose(h,p[0]+2.85,p[1]);
    sf_tick(1);
    if(n>1&&s==6&&t==69)for(int k=0;k<n;k++){
     float*u=(float*)main_character_data[local_player_character[k]];
     sf_eye[0]=u[0]+7;sf_eye[1]=u[1]-16;sf_eye[2]=u[2]+12;
     sf_eye_target[0]=u[0];sf_eye_target[1]=u[1]+2;sf_eye_target[2]=u[2]+2;
     snprintf(path,sizeof path,"%s-p%d",stem,k);sf_view(path);
    }
    fprintf(f,"%d,%d,%d,%d,%d,%d,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%d,%d\n",s,t,dune.state,kz_tame_u16(c+178),c[82],h[82],p[0],p[1],p[2],((float*)h)[0],((float*)h)[1],((float*)h)[2],c[97],dune.hit);
    if(s>=4&&s<=7&&t<66&&dune.hit)sf_fail("early hit",stem);
    if(n==1&&t%(s==10?9:6)==0){
     sf_eye[0]=9;sf_eye[1]=-19;sf_eye[2]=dz_floor(0,0)+12;
     sf_eye_target[0]=0;sf_eye_target[1]=-2;sf_eye_target[2]=dz_floor(0,0)+2.4;
     snprintf(path,sizeof path,"%s-%d-%03d",stem,s,t);sf_view(path);
    }
  }
 }
 if(!(map_room_data[0][39]&128)||dz_path(0,0,100,100,1))sf_fail("room state",stem);
 if(b)obj_destroy(c);
 sf_tick(3);
 for(int j=0;j<MAX_CHARACTER;j++)if(kz_jungle_actor(j,b?"CDTOMB":"CDWEAVE"))sf_fail("duplicate",stem);
 fprintf(f,"terminal,%d,blocked,%d\n",!!(map_room_data[0][39]&128),!dz_path(0,0,100,100,1));
 fclose(f);
}
