// Standalone visual fixture; never linked by the production game.
static void dv_fit(int choice, const char *path){
 int ready=choice==17;if(ready)choice=7;int original=choice==13,alt=choice>=30;if(alt)choice-=30;if(choice<0||choice>13)sf_fail("desert weapon choice",path);
 int ids[]={0,0,136,160,216,208,32,60,30,48,0,0,0,0};
 char *weps[14]={"","","DVFANG","DVKHOP","DVAXE","DVMAUL","DVFORK","DVBOW","DVHATCH","DVAEGIS"};
 for(unsigned j=0;j<MAX_CHARACTER;j++)if(main_character_on[j])obj_destroy(main_character_data[j]);
 for(unsigned j=0;j<MAX_PARTICLE;j++)main_particle_on[j]=FALSE;
 sf_hazard_origin_x=sf_hazard_origin_y=0;
 unsigned char *a=sf_hazard_actor("CPLAYER",TEAM_GOOD,0,0,0);
 a[204]=0;a[73]=12;a[86]=a[87]=a[88]=50;a[83]=30;
 for(int i=242;i<=248;i++)kz_item_set(a,i,0);
 kz_item_set(a,246,72);kz_item_set(a,247,92);kz_item_set(a,248,112);
 int left=(choice==7||choice==9),slot=left?520:544;
 if(ids[choice])kz_item_set(a,left?242:243,ids[choice]);
 fast_run_script(main_character_script_start[sf_hazard_index(a)],FAST_FUNCTION_MODELSETUP,a);
 sf_hazard_pose(a,0,0);sf_guardian_facing(a,choice==1?16384:49152);character_bone_frame_all();sf_tick(2);
 sf_hazard_pose(a,0,0);sf_guardian_facing(a,choice==1?16384:49152);
 int slots[]={400,304,328,280,376,slot};
 char *mods[]={"DVHELM","DVBODY","DVARMS","DVLEGS","DVFEET",weps[choice]};
 if(!original){model_slot_set_ptr(a+352,NULL);model_slot_set_ptr(a+424,NULL);}
 if(!original)for(int i=0;i<(choice<2?5:6);i++){
  unsigned char *m=sf_find(mods[i],SDF_FILE_IS_RDY),*t=sf_find("DVALLOY",SDF_FILE_IS_RGB);
  if(!m||!t)sf_fail("desert preview resource",mods[i]);
  model_slot_set_ptr(a+slots[i],m); *(unsigned int*)(a+slots[i]+20)=0xffffff;for(int k=(i==0||i==2)?1:0;k<4;k++)model_slot_set_ptr(a+slots[i]+4+4*k,t);
 }
 if(alt&&choice==0)sf_guardian_facing(a,55296);else if(alt){sf_guardian_facing(a,choice==7?0:8192);if(choice==7){unsigned short *acts=(unsigned short*)(model_slot_get_ptr(a+256)+6);if(acts[ACTION_FIRE_READY]!=65535){a[65]=ACTION_FIRE_READY;kz_tame_put16(a+178,acts[ACTION_FIRE_READY]);}}}
 if(choice>=2&&!original){
  unsigned char*m=model_slot_get_ptr(a+256);
  unsigned char*table=m+6+(ACTION_MAX<<1)+MAX_DDD_SHADOW_TEXTURE+m[3]*20*DETAIL_LEVEL_MAX;
  int best=0;
  for(int j=0;j<kz_tame_u16(m+4);j++){
   unsigned char*f=*(unsigned char**)(table+j*BONE_FRAME_ENTRY_SIZE);
   int score=0;
   if(choice==7&&alt){
    if(f[1]&FRAME_EVENT_LEFT)score=f[0]==ACTION_FIRE_READY?5:f[0]==ACTION_FIRE?4:f[0]==ACTION_FIRE_BEGIN?3:0;
   }else if((f[1]&176)==128)score=f[0]==ACTION_STAND?5:f[0]==ACTION_WALK?4:f[0]==ACTION_BLOCK?2:0;
   if(ready&&(f[1]&144)==128)score=f[0]==ACTION_FIRE_BEGIN?9:f[0]==ACTION_FIRE_READY?8:score;
   if(score>best||(alt&&choice==7&&score>0&&score==best)){a[65]=f[0];kz_tame_put16(a+178,j);best=score;}
  }
 }
 character_bone_frame_all();float z=room_heightmap_height(roombuffer,0,0);
 sf_eye[0]=alt?(choice==7?-1.9f:4.8f):(left?4.25f:-3.9f);sf_eye[1]=alt?(choice==7?-9.4f:-7.3f):-6.9f;sf_eye[2]=z+4.05f;
 if(choice==7&&!alt){sf_eye[0]=7.9;sf_eye[1]=-3.55f;} if(ready){sf_guardian_facing(a,0);character_bone_frame_all();sf_eye[0]=4;sf_eye[1]=-8;} if(choice<2||original){sf_eye[0]=0;sf_eye[1]=-7.9;sf_eye[2]=z+3.1;} sf_eye_target[0]=sf_eye_target[1]=0;sf_eye_target[2]=z+2.3f;sf_view(path);
}

static void dv_icons(int desert,const char *path){
    static int ids[14]={72,92,112,136,160,216,208,32,60,30,48,144,152,184};
    static char *icons[14]={"=DV00","=DV01","=DV02","=DV03","=DV04","=DV05","=DV06","=DV07","=DV08","=DV09","=DV10","=DV11","=DV12","=DV13"};
    static unsigned char *saved[14];
    sf_core_init(1);
    unsigned char *hero=sf_core_hero(0);unsigned hi=sf_hazard_index(hero);
    hero[204]=0;hero[73]=12;hero[86]=hero[87]=hero[88]=60;hero[83]=50;hero[78]=TEAM_GOOD;hero[80]=hero[82]=50;
    for(int j=224;j<=248;j++)kz_item_set(hero,j,0);
    for(int j=0;j<14;j++){kz_item_set(hero,224+j,ids[j]);saved[j]=item_type_icon[ids[j]];if(desert)item_type_icon[ids[j]]=sf_find(icons[j],SDF_FILE_IS_RGB);}
    fast_run_script(main_character_script_start[hi],FAST_FUNCTION_MODELSETUP,hero);
    sf_hazard_pose(hero,0,0);sf_guardian_facing(hero,49152);character_bone_frame_all();
    sf_core_players=1;sf_shrine_panels();unsigned char *w=sf_shrine_panel(0);intptr_t params[]={ (intptr_t)w };sf_core_call("WSTATUS","CENTERVERTICAL",w,1,params);
    sf_eye[0]=-7;sf_eye[1]=-14;sf_eye[2]=9.0f+room_heightmap_height(roombuffer,0,0);
     sf_eye_target[0]=sf_eye_target[1]=0;sf_eye_target[2]=2.0f+room_heightmap_height(roombuffer,0,0);
    sf_hazard_pose(hero,0,24);character_bone_frame_all();sf_shrine_show_ui=1;sf_view(path);sf_shrine_show_ui=0;
    for(int j=0;j<14;j++)item_type_icon[ids[j]]=saved[j];
}

// Native renderer only: visual storyboards, no combat, no item IDs.
static int sf_fx_count;
static void sf_fx_particle(char *tex,float x,float y,float z,float ex,float ey,float ez,float length,float width,int flags,int spin,int alpha){
 int i=sf_fx_count++;if(i>=MAX_PARTICLE)sf_fail("particle limit","sunforge");
 unsigned char *p=main_particle_data[i];memset(p,0,PARTICLE_SIZE);main_particle_on[i]=TRUE;
 float a[]={x,y,z,ex,ey,ez,0,0,0,length,width};memcpy(p,a,sizeof a);
 model_slot_set_ptr(p+44,sf_find(tex,SDF_FILE_IS_RGB));
 p[48]=p[49]=p[50]=255;p[79]=alpha;kz_tame_put16(p+60,flags);kz_tame_put16(p+56,spin);
}
static unsigned char *sf_magic_actor,*echoes[2];
static void sf_magic_preview(int kind,int frame,const char *path){
 float t=frame/23.f;float z=room_heightmap_height(roombuffer,0,0);
 if(frame==0){
  for(unsigned j=0;j<MAX_CHARACTER;j++)if(main_character_on[j])obj_destroy(main_character_data[j]);
  for(unsigned j=0;j<MAX_PARTICLE;j++)main_particle_on[j]=FALSE;
  sf_hazard_origin_x=sf_hazard_origin_y=0;
  sf_magic_actor=sf_hazard_actor("CPLAYER",TEAM_GOOD,0,0,0);
  unsigned char *a=sf_magic_actor;a[204]=0;a[73]=12;a[86]=a[87]=a[88]=50;a[83]=30;
  for(int i=242;i<=248;i++)kz_item_set(a,i,0);
  fast_run_script(main_character_script_start[sf_hazard_index(a)],FAST_FUNCTION_MODELSETUP,a);
  sf_hazard_pose(a,0,0);sf_guardian_facing(a,0);
  if(kind==1)for(int i=0;i<2;i++){
   unsigned char *b=echoes[i]=sf_hazard_actor("CPLAYER",TEAM_GOOD,0,0,0);
   b[204]=0;b[73]=12;
   fast_run_script(main_character_script_start[sf_hazard_index(b)],FAST_FUNCTION_MODELSETUP,b);
  }
  character_bone_frame_all();
 }
 unsigned char *a=sf_magic_actor;
 sf_hazard_pose(a,0,0);sf_guardian_facing(a,0);
 unsigned short *acts=(unsigned short*)(model_slot_get_ptr(a+256)+6);
 unsigned first=acts[ACTION_MAGIC],end=65535;
 for(int n=0;n<ACTION_MAX;n++)if(acts[n]>first&&acts[n]<end)end=acts[n];
 if(first!=65535&&end>first&&t<.78f){a[65]=ACTION_MAGIC;a[66]=ACTION_STAND;kz_tame_put16(a+178,first+(unsigned)((end-first-1)*t/.78f));}
 else{kz_tame_put16(a+178,acts[ACTION_STAND]);a[65]=ACTION_STAND;}
 character_bone_frame_all(); 
 memset(main_particle_on,0,sizeof main_particle_on);sf_fx_count=0;
 float f=fmaxf(0,(t-.17f)/.83f);
 float fade=fminf(1,(1-f)*4),grow=fminf(1,f*5),power=grow*fade;
 float cx=kind==0?3.75f:kind==1?1.85f:1;
 if(kind==0&&f>0){
  float x=1+6.25f*f,h=z+2.14f;
  sf_fx_particle("=DVSAND",x,0,h,x-1.1f,0,h,2.37f*grow,.96f*grow,0,0,255*fade);
  for(int i=1;i<=15;i++){
   float u=x-i*.206f;
   if(u>.65f)sf_fx_particle("=DVCHIP",u,.21f*sinf(i*3.7f),h+.22f*sinf(i*7+f*11)-.062f*i,0,0,0,.32f,.26f,PART_SPIN_ON,(int)(i*12012+t*55000),power*(245-i*13));
  }
 }
 if(kind==1){
  float x=4.2f*f;
  sf_hazard_pose(a,x,0);sf_guardian_facing(a,0);
  for(int i=0;i<2;i++){
   unsigned char*b=echoes[i];
   sf_hazard_pose(b,x-(i+1)*1.48f*grow,.32f*(i+1));sf_guardian_facing(b,0);
   b[65]=a[65];kz_tame_put16(b+178,kz_tame_u16(a+178));b[79]=(i?76:155)*power;
   for(int j=0;j<15;j++)*(unsigned int*)(b+276+j*24)=0x69d3df;
  }
  character_bone_frame_all();
  if(power>0)for(int i=0;i<3;i++){
   float u=x-.65f-i*1.12f;
   sf_fx_particle("=DVWAVE",u,-.52,z+3.3+.22*sinf(f*14+i),u+.28,-.52,z+.18,1,1.16,PART_LIGHT_ON,0,136*power);
  }
  if(f>0)for(int i=0;i<16;i++){
   float v=i/16.f,u=x-3.3f*v;
   sf_fx_particle("=DVCHIP",u,.34f*cosf(i*3),z+.22f+.36f*sinf(v*3.14),0,0,0,.15,.12,PART_SPIN_ON,i*4521,power*150);
   sf_fx_particle("SPARK2",u,0,z+1.7f+.21f*sinf(v*13+f*11),0,0,0,.39,.105,PART_SPIN_ON|PART_LIGHT_ON,0,power*96);
  }
 }
 if(kind==2&&power>0){
  float r=5.25f*grow;
  sf_fx_particle("=DVSUN",0,0,z+.09,0,0,0,r,r,PART_FLAT_ON|PART_SPIN_ON,(int)(f*9000),255*fade);
  for(int j=0;j<8;j++){
   float th=j*.7854f+f*1.1f,x=1.51f*cosf(th),y=1.51f*sinf(th);
   sf_fx_particle("=DVRAY",x,y,z+power*(2.25f+.71*sinf(j*3+f*4)),x,y,z,1,.62f,PART_LIGHT_ON,0,210*power);
  }
  sf_fx_particle("=DVRAY",0,0,z+5.6f*power,0,0,z,1,2.6f,PART_LIGHT_ON,0,196*power);
 }
 if(kind==3||kind==4){
  float x=kind==3?1+6.4f*sinf(t*3.14159f):3.2f+5.2f*t,zz=z+1.8f+.6f*sinf(t*3.14f);
  if(kind==3)sf_fx_particle("=DVFLAX",x,0,zz,0,0,0,1.4,1.4,PART_SPIN_ON,frame*8192,255);
  else sf_fx_particle("=DVFLSP",x,0,zz,x-3,0,zz,3,.65,PART_FIT_LENGTH_ON,0,255);
  cx=3.65f;
 }
 sf_eye[0]=cx+1;sf_eye[1]=-10.7f;sf_eye[2]=z+7.2f;sf_eye_target[0]=cx;sf_eye_target[1]=0;sf_eye_target[2]=z+1.65f;sf_view(path);
}
