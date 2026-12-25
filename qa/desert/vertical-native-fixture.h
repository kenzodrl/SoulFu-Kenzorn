/* Private native fixture: measure actual CPLAYER/IJUMP from the normal
   script and gravity/collision update, then try the real ledge and crate. */
static unsigned char *sf_desert_hero(float x,float y,int dex){
 sf_core_clear();sf_hazard_origin_x=sf_hazard_origin_y=0;
 unsigned char *h=sf_mix_player(TEAM_GOOD,x,y);
 unsigned id=sf_hazard_index(h);local_player_character[0]=id;main_character_reserve_on[id]=TRUE;player_device_type[0]=PLAYER_DEVICE_KEYBOARD;
 h[87]=dex;sf_hazard_pose(h,x,y);sf_guardian_facing(h,0);character_bone_frame_all();return h;
}
static void sf_desert_jump_press(unsigned char *h){
 sf_core_call("IJUMP","EVENT",h,0,NULL);
 if(h[66]!=ACTION_JUMP&&h[66]!=ACTION_DOUBLE)sf_fail("native IJUMP did not initiate","desert vertical");
}
static float sf_desert_measure(float x,float y,int dex,int double_jump){
 unsigned char *h=sf_desert_hero(x,y,dex);float *p=(float*)h;
 float ground=p[2],peak=ground;int did_double=0;
 sf_desert_jump_press(h);
 for(int t=0;t<100;t++){
   sf_tick(1);if(p[2]>peak)peak=p[2];
   if(double_jump&&!did_double&&p[8]<=0.f&&h[66]==ACTION_JUMP){sf_desert_jump_press(h);did_double=1;}
   if(t>6&&p[2]<ground+.08f&&(kz_tame_u16(h+60)&CHAR_ON_GROUND))break;
 }
 if(double_jump&&!did_double)sf_fail("native double jump never armed","desert vertical");
 return peak-ground;
}
static int sf_desert_try_jump(unsigned char *h,float ux,float uy,float highx,float highy,float top,int double_jump,float *peak_out){
 float *p=(float*)h,peak=p[2],at0x=p[0],at0y=p[1];int did_double=0;
 float travel=(highx-at0x)*ux+(highy-at0y)*uy;
 sf_desert_jump_press(h);
 for(int t=0;t<90;t++){
   float along=(p[0]-at0x)*ux+(p[1]-at0y)*uy;
   if(along<travel+1.1f){p[6]=ux*.26f;p[7]=uy*.26f;}
   else {p[6]=0;p[7]=0;}
   p[3]=highx+ux*1.1f;p[4]=highy+uy*1.1f;
   sf_tick(1);if(p[2]>peak)peak=p[2];
   if(double_jump&&!did_double&&p[8]<=0.f&&h[66]==ACTION_JUMP){sf_desert_jump_press(h);did_double=1;}
   if(t>4&&p[2]>=top-.12f&&(kz_tame_u16(h+60)&CHAR_ON_GROUND)&&
      (p[0]-highx)*ux+(p[1]-highy)*uy>=-.75f){*peak_out=peak;return 1;}
 }
 *peak_out=peak;return 0;
}
static void sf_desert_vertical(const char *params,const char *path){
 FILE *in=fopen(params,"r"),*f=fopen(path,"w");if(!in||!f)sf_fail("vertical fixture files",path);
 int mode;float hx,hy,cx,cy,lx,ly,tx,ty,sx,sy,ex,ey;
 if(fscanf(in,"%d %f %f %f %f %f %f %f %f %f %f %f %f",&mode,&hx,&hy,&cx,&cy,&lx,&ly,&tx,&ty,&sx,&sy,&ex,&ey)!=13)sf_fail("vertical params",params);fclose(in);
 float low=room_heightmap_height(roombuffer,lx,ly),top=room_heightmap_height(roombuffer,tx,ty),drop=top-low;
 float normal=sf_desert_measure(hx,hy,50,0),weak=sf_desert_measure(hx,hy,2,0),doublemax=sf_desert_measure(hx,hy,50,1);
 fprintf(f,"actual IJUMP+character_update_all: DEX2 %.3f, DEX50 %.3f, DOUBLE50 %.3f, CLIMB_HEIGHT %.2f, ledge %.3f\n",weak,normal,doublemax,CLIMB_HEIGHT,drop);fflush(f);
 if(normal<4.f||normal>7.f||weak<3.f||doublemax<normal+3.f)sf_fail("native jump range invalid","vertical");
 if(drop<normal+CLIMB_HEIGHT+.25f)sf_fail("cliff directly climbable by ordinary jump","vertical");
 if(mode==0&&drop<doublemax+CLIMB_HEIGHT+.2f)sf_fail("mandatory cliff climbable by double jump","vertical");
 float ux=tx-lx,uy=ty-ly;float len=sqrtf(ux*ux+uy*uy);ux/=len;uy/=len;
 unsigned char *h=sf_desert_hero(lx-ux*2.7f,ly-uy*2.7f,50);
 float peak;
 if(sf_desert_try_jump(h,ux,uy,tx,ty,top,mode==0,&peak))sf_fail("direct jump actually landed on raised shelf","vertical");
 fprintf(f,"PASS direct %s jump cannot land at %.2f; observed apex %.3f\n",mode==0?"double":"single",top,peak);fflush(f);
 if(mode==1){
   h=sf_desert_hero(hx,hy,2);
   unsigned char *box=sf_hazard_actor("CCRATE",TEAM_NEUTRAL,0,cx,cy);
   if(!(box[104]&MORE_FLAG_PUSHABLE)||!(kz_tame_u16(box+60)&CHAR_PLATFORM_ON)||box[175]!=3)sf_fail("native crate is not pushable platform","vertical");
   // Stage the hero above the crate, then let real collision settle on
   // its actual platform. Jump with DEX2, no double-jump, toward the ledge.
   sf_hazard_pose(h,cx,cy);float *p=(float*)h,*b=(float*)box;
   p[2]=b[2]+3.10f;p[8]=-.10f;kz_tame_put16(h+60,kz_tame_u16(h+60)&~CHAR_ON_GROUND);
   for(int t=0;t<6;t++)sf_tick(1);
   float platform=p[2]-b[2];
   fprintf(f,"crate platform %.3f flags %u\n",platform,kz_tame_u16(h+60));fflush(f);
   if(fabsf(platform-2.9f)>.23f||!(kz_tame_u16(h+60)&CHAR_ON_PLATFORM))sf_fail("native crate did not support hero","vertical");
   if(drop>weak+platform+CLIMB_HEIGHT-.2f)sf_fail("single native crate insufficient for low DEX","vertical");
   if(!sf_desert_try_jump(h,ux,uy,tx,ty,top,0,&peak)){
      fprintf(f,"failed landing pos %.3f %.3f %.3f peak %.3f goal %.3f %.3f %.3f\n",p[0],p[1],p[2],peak,tx,ty,top);fflush(f);
      sf_fail("actual low-DEX crate jump did not land","vertical");
   }
   fprintf(f,"PASS pushable original CCRATE (height 3, platform %.3f) + DEX2 SINGLE jump reaches ledge %.3f; landed %.3f\n",platform,top,p[2]);fflush(f);
   // Visual fixture only, nothing written to the SRF object group.
   h=sf_desert_hero(hx,hy,10);sf_hazard_actor("CCRATE",TEAM_NEUTRAL,0,cx,cy);
 }else{
   h=sf_desert_hero(sx,sy,10);float *p=(float*)h;float z0=p[2],zmax=z0;
   float dx=ex-sx,dy=ey-sy,L=sqrtf(dx*dx+dy*dy);dx/=L;dy/=L;
   sf_guardian_facing(h,(unsigned short)(atan2f(dy,dx)*65536.f/(2.f*PI)));
   p[3]=ex;p[4]=ey;h[65]=h[66]=ACTION_WALK;
   for(int t=0;t<650;t++){
      p[6]=dx*.13f;p[7]=dy*.13f;p[3]=ex;p[4]=ey;
      if(h[65]==ACTION_STAND)h[65]=h[66]=ACTION_WALK;
      sf_tick(1);if(p[2]>zmax)zmax=p[2];
      if(p[2]>=top-.1f&&hypotf(p[0]-ex,p[1]-ey)<2.0f)break;
   }
   fprintf(f,"stair walk z %.3f -> %.3f at %.3f %.3f, goal %.3f %.3f\n",z0,zmax,p[0],p[1],ex,ey);fflush(f);
   if(zmax<top-.2f)sf_fail("actual normal walk failed to climb stairs","vertical");
   fprintf(f,"PASS CPLAYER walked native stairs without jump to raised platform %.3f\n",zmax);fflush(f);
   h=sf_desert_hero(hx,hy,10);
 }
 // Visual fixture only: dress the native CPLAYER in stock armor/leggings,
 // bright original dye, after physics measurements, not in the room data.
 h[240]=0x21;h[241]=0xB5;h[247]=84;h[248]=104;
 h[KZ_ITEM_HIGH+247-224]=0;h[KZ_ITEM_HIGH+248-224]=0;
 fast_run_script(main_character_script_start[sf_hazard_index(h)],FAST_FUNCTION_MODELSETUP,h);
 if(!model_slot_get_ptr(h+MODEL_CHEST_FILE))sf_fail("visual PLAYER chest model missing","vertical preview");
 character_bone_frame_all();fclose(f);
}
