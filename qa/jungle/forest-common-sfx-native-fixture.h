/* Private native fixture, compiled only into sfpreview. The recorder is
   inserted immediately before the native positional PlaySound call. */
static void sf_sfx28_assets(const char *path){
 FILE *f=fopen(path,"w");if(!f)sf_fail("SFX asset report",path);
 const unsigned expected[28]={22050,8820,6615,17640,22050,11025,6615,15435,13230,11025,6615,17640,11025,22050,11025,17640,13230,8820,6615,17640,13230,11025,6615,19845,8820,13230,8820,26460};
 for(int n=0;n<28;n++){
  unsigned char *raw=sf_find((char*)kz_qa_sfx28_names[n],SDF_FILE_IS_RAW);
  unsigned count=*(unsigned int*)raw,peak=0;long long sq=0;
  if(count+4<expected[n]||count>expected[n]+4)sf_fail("native mono sample duration",kz_qa_sfx28_names[n]);
  for(unsigned i=0;i<count;i++){int v=((signed short*)(raw+4))[i];unsigned a=abs(v);if(a>peak)peak=a;sq+=(long long)v*v;}
  if(!sq||peak<1000||peak>=32768)sf_fail("silent or clipped supplied RAW",kz_qa_sfx28_names[n]);
  fprintf(f,"PASS %s mono 22050 samples=%u peak=%u\n",kz_qa_sfx28_names[n],count,peak);
 }
 fclose(f);
}
static void sf_sfx28_reset(void){
 memset(kz_qa_sfx28_hits,0,sizeof kz_qa_sfx28_hits);memset(kz_qa_sfx28_last,0,sizeof kz_qa_sfx28_last);
 kz_qa_sfx28_bad=0;sound_reset_channels();master_sfx_volume=255;
}
static void sf_sfx28_check(int n,int min,int max,const char *phase,FILE *f){
 if(n<0)return;
 fprintf(f,"%s %s count=%u required=%d..%d\n",phase,kz_qa_sfx28_names[n],kz_qa_sfx28_hits[n],min,max);fflush(f);
 if(kz_qa_sfx28_hits[n]<(unsigned)min||kz_qa_sfx28_hits[n]>(unsigned)max||kz_qa_sfx28_bad)
  sf_fail("unexpected per-instance native audio requests",kz_qa_sfx28_names[n]);
}
static void sf_sfx28_hero_front(unsigned char *a,unsigned char *h,float dist){
 float *p=(float*)a;sf_frog_hold(h,p[0]-sf_hazard_origin_x+dist,p[1]-sf_hazard_origin_y);
 sf_guardian_facing(a,0);sf_guardian_facing(h,32768);
}
static void sf_sfx28_death(unsigned char *a,int hurt,int dead,FILE *f){
 unsigned id=sf_hazard_index(a);unsigned hp=a[82];global_attacker=local_player_character[0];global_attack_spin=32768;
 damage_character(id,DAMAGE_EDGE,2,0,a[78]); /* actual 0 friendly damage */
 if(a[82]!=hp)sf_fail("friendly damage changed HP","SFX");
 sf_sfx28_check(hurt,0,0,"zero friendly damage quiet",f);
 damage_character(id,DAMAGE_EDGE,3,0,TEAM_GOOD);
 if(!a[82]||a[82]>=hp)sf_fail("valid nonlethal HP not reduced","SFX");
 sf_sfx28_check(hurt,1,1,"valid pain",f);
 damage_character(id,DAMAGE_EDGE,3,0,TEAM_GOOD);
 if(!a[82])sf_fail("second hit unexpectedly lethal","SFX");
 sf_sfx28_check(hurt,1,1,"rapid pain debounced",f);
 damage_character(id,DAMAGE_EDGE,255,0,TEAM_GOOD);
 sf_sfx28_check(dead,1,1,"native lethal death",f);
 if(main_character_on[id]&&!a[82]){
   a[67]=EVENT_DAMAGED;
   fast_run_script(main_character_script_start[id],FAST_FUNCTION_EVENT,a);
 }
 sf_sfx28_check(dead,1,1,"terminal event does not replay",f);
 sf_tick(100);
 sf_sfx28_check(dead,1,1,"corpse/removal does not replay",f);
 if(kz_qa_sfx28_bad)sf_fail("duplicate or wrong actor cue","SFX");
}
static void sf_sfx28_common(int party,const char *path){
 FILE *f=fopen(path,"w");if(!f)sf_fail("SFX common report",path);
 SDL_PauseAudio(1);
 const char *actors[6]={"CJPCENT","CJPDRAG","CJPMONK","CJPTATU","CJPJAG","CJPPLANT"};
 const int motion[6]={0,4,-1,13,-1,-1},attack[6]={1,5,9,14,17,21},
   hurt[6]={2,6,10,-1,18,22},dead[6]={3,7,11,15,19,23},other[6]={-1,-1,8,12,16,20};
 for(int n=0;n<6;n++){
   sf_mix_clear();sf_core_clear();sf_frog_flat();
   unsigned char *h[4],*a=sf_hazard_actor(actors[n],TEAM_MONSTER,0,0,0);
   unsigned id=sf_hazard_index(a);sf_guardian_facing(a,0);
   sf_sfx28_reset();
   sf_tick(4); /* no heroes yet: no attack or locomotion request */
   for(int k=0;k<28;k++)if(kz_qa_sfx28_hits[k])sf_fail("idle monster sound spam",actors[n]);
   for(int k=0;k<party;k++){
     h[k]=sf_mix_player(TEAM_GOOD,k?9.f:((n==5)?3.0f:8.f),k?((float)k-2.f)*1.8f:0.f);
     unsigned pi=sf_hazard_index(h[k]);local_player_character[k]=pi;player_device_type[k]=PLAYER_DEVICE_KEYBOARD;main_character_reserve_on[pi]=TRUE;
   }
   sf_guardian_facing(a,0);kz_tame_put16(a+176,1);
   if(motion[n]>=0){
      for(int t=0;t<100&&!kz_qa_sfx28_hits[motion[n]];t++){sf_tick(1);}
      sf_sfx28_check(motion[n],1,2,"real approach displacement",f);
   }
   if(!kz_qa_sfx28_hits[attack[n]]){
     float reach=n==5?2.4f:n==3?1.9f:2.6f;
     sf_sfx28_hero_front(a,h[0],reach);
     kz_tame_put16(a+176,1);
     for(int t=0;t<180&&!kz_qa_sfx28_hits[attack[n]];t++)sf_tick(1);
   }
   sf_sfx28_check(attack[n],1,1,"real native committed contact frame",f);
   sf_sfx28_check(other[n],1,n==3?3:1,"real alert/curl/plant anticipation",f);
   sf_sfx28_death(a,hurt[n],dead[n],f);
   fprintf(f,"PASS %s all supplied cues party=%d\n",actors[n],party);fflush(f);
   (void)id;
 }
 // Only the actual authored sentinel, with authenticated quest state.
 sf_core_init(party);unsigned char *g=sf_core_find("CJPGOLEM",0),*h=sf_core_hero(0);
 if(!g)sf_fail("actual guardian missing","SFX");
 int found=0;float x0=0,y0=0;
 for(int r=0;r<30&&!found;r+=3)for(int y=-r;y<=r&&!found;y+=3)for(int x=-r;x<=r&&!found;x+=3){
    if(abs(x)!=r&&abs(y)!=r)continue;float z=room_heightmap_height(roombuffer,x,y);
    if(z<room_water_level+.12f||z>20)continue;
    int ok=1;for(int dx=-3;dx<=10&&ok;dx++)for(int dy=-4;dy<=4;dy++)if(fabsf(room_heightmap_height(roombuffer,x+dx,y+dy)-z)>.4f){ok=0;break;}
    if(ok){found=1;x0=x;y0=y;}
 }
 if(!found)sf_fail("no broad dry sentinel route","SFX");
 sf_core_pose(g,x0,y0);sf_guardian_facing(g,0);sf_core_pose(h,x0+7.f,y0);sf_guardian_facing(h,32768);
 for(int n=1;n<party;n++)sf_core_pose(sf_core_hero(n),x0+8.f,y0+(n-2)*2.f);
 sf_sfx28_reset();kz_tame_put16(g+176,1);
 for(int t=0;t<120&&!kz_qa_sfx28_hits[25];t++)sf_tick(1);
 sf_sfx28_check(24,1,4,"real sentinel heavy walk",f);sf_sfx28_check(25,1,1,"actual sentinel native fist contact",f);
 sf_sfx28_death(g,26,27,f);
 fprintf(f,"PASS authored sentinel four cues party=%d\n",party);fclose(f);
}
