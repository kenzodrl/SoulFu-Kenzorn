// Native renderer only: visual storyboards, no combat, no item IDs.
static int sf_fx_count;
static void sf_fx_particle(char *tex,float x,float y,float z,float ex,float ey,float ez,float length,float width,int flags,int spin,int alpha){
 int i=sf_fx_count++;if(i>=MAX_PARTICLE)sf_fail("particle limit","forestmagic");
 unsigned char *p=main_particle_data[i];memset(p,0,PARTICLE_SIZE);main_particle_on[i]=TRUE;
 float a[]={x,y,z,ex,ey,ez,0,0,0,length,width};memcpy(p,a,sizeof a);
 model_slot_set_ptr(p+44,sf_find(tex,SDF_FILE_IS_RGB));
 p[48]=p[49]=p[50]=255;p[79]=alpha;kz_tame_put16(p+60,flags);kz_tame_put16(p+56,spin);
}
static unsigned char *sf_magic_actor;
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
  sf_hazard_pose(a,0,0);sf_guardian_facing(a,32768);
  character_bone_frame_all();
 }
 unsigned char *a=sf_magic_actor;
 sf_hazard_pose(a,0,0);sf_guardian_facing(a,32768);
 unsigned short *acts=(unsigned short*)(model_slot_get_ptr(a+256)+6);
 unsigned first=acts[ACTION_MAGIC],end=65535;
 for(int n=0;n<ACTION_MAX;n++)if(acts[n]>first&&acts[n]<end)end=acts[n];
 if(first!=65535&&end>first&&t<.78f){a[65]=ACTION_MAGIC;a[66]=ACTION_STAND;kz_tame_put16(a+178,first+(unsigned)((end-first-1)*t/.78f));}
 else{kz_tame_put16(a+178,acts[ACTION_STAND]);a[65]=ACTION_STAND;}
 character_bone_frame_all(); 
 memset(main_particle_on,0,sizeof main_particle_on);sf_fx_count=0;
 float f=fmaxf(0,(t-.17f)/.83f);
 if(t<.23f){for(int n=0;n<5;n++){float th=n*6.2831853f/5+t*8;sf_fx_particle("SPARK2",.4f*cosf(th),.35f*sinf(th),z+1.7f+.25f*sinf(th*2),0,0,0,.20f,.20f,PART_SPIN_ON|PART_LIGHT_ON,n*6000,180);}}
 if(kind==0&&t>.17f){for(int j=-1;j<=1;j++){float th=j*.31f;float d=.9f+f*10.5f,x=d*cosf(th),y=d*sinf(th);float zz=z+1.85f-.4f*f;int al=255*(1-fmaxf(0,(f-.82f)/.18f));sf_fx_particle("=FSPINE",x,y,zz,x-.85f*cosf(th),y-.85f*sinf(th),zz,1.55f,.57f,0,0,al);for(int n=1;n<4;n++){float dd=d-n*.55f;if(dd>0)sf_fx_particle("SPARK2",dd*cosf(th),dd*sinf(th),zz,0,0,0,.13f,.13f,PART_SPIN_ON|PART_LIGHT_ON,0,al/(n+1));}}}
 if(kind==1&&t>.17f){float grow=fminf(1,f*4);float r=1.25f+2.35f*grow;for(int j=0;j<15;j++){float th=j*6.2831853f/15;float x=r*cosf(th),y=r*sinf(th),ground=room_heightmap_height(roombuffer,x,y);int spin=(int)(th*65536/6.2831853f);int al=255*(1-fmaxf(0,(f-.83f)/.17f));sf_fx_particle("=FBRIAR",x,y,ground+.15f,0,0,0,2.05f*grow,1.45f*grow,PART_SPIN_ON|PART_FLAT_ON,spin,al);if(grow>.3f&&j%3==0)sf_fx_particle("=FSPINE",x,y,ground+.70f*grow,x,y,ground+.1f,.95f*grow,.4f*grow,0,0,al);}}
 if(kind==2&&t>.17f){if(f<.48f){float q=f/.48f,x=.7f+q*5.9f,zz=z+1.7f*(1-q)+3.f*sinf(q*3.1415926f);sf_fx_particle("=FSEED",x,0,zz,0,0,0,.68f,.55f,PART_SPIN_ON,(int)(q*60000),255);}
 else{float q=(f-.48f)/.52f;float ground=room_heightmap_height(roombuffer,6.6f,0);for(int j=0;j<13;j++){float th=j*6.2831853f/13,rad=(.35f+2.35f*q)*(j%2?.80f:1.f);float x=6.6f+rad*cosf(th),y=rad*sinf(th);float zz=ground+.25f+2.0f*sinf(q*3.1415926f)*(j%2?.7f:1.f);sf_fx_particle(j%3?"=FFLEAF":"=FSEED",x,y,zz,0,0,0,.45f,.55f,PART_SPIN_ON,(int)(j*5000+q*45000),255*(1-q));}sf_fx_particle("SPARK2",6.6f,0,ground+.3f,0,0,0,1.5f*q,1.5f*q,PART_SPIN_ON|PART_LIGHT_ON,0,140*(1-q));}}
 // Existing native ICE0/ICE1 sprite as visual-scale comparator, not a new spell.
 if(kind==3&&t>.17f){float d=.9f+f*9.f;sf_fx_particle("ICE0",d,0,z+1.7f,0,0,0,1.25f,1.25f,PART_SPIN_ON|PART_LIGHT_ON,(int)(f*50000),255);}
 sf_eye[0]=4.5f;sf_eye[1]=-16.5f;sf_eye[2]=z+13.2f;sf_eye_target[0]=3.7f;sf_eye_target[1]=0;sf_eye_target[2]=z+1.1f;sf_view(path);
}
