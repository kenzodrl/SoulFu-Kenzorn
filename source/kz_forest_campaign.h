/* Native forest generation. No save-schema or persistent state additions. */
#ifndef KZ_FOREST_CAMPAIGN_H
#define KZ_FOREST_CAMPAIGN_H
#define KZ_AREA_FOREST 11
#define KZ_FOREST_ROOMS 18
static const char *kz_forest_normal_names[13]={
 "JUNGLE00","JUNGLE01","JUNGLE02","JUNGLE03","JUNGLE04","JUNGLE05","JUNGLE06",
 "JUNGLE07","JUNGLE08","JUNGLE09","JUNGLE10","JUNGLE11","JUNGLE12"};
typedef struct { unsigned int state; } KzForestRng;
static unsigned int kz_forest_rand(KzForestRng *r){
 unsigned int x=r->state;if(!x)x=0x9e3779b9u;x^=x<<13;x^=x>>17;x^=x<<5;return r->state=x;
}
static void kz_forest_shuffle(int *v,int n,KzForestRng *r){
 for(int i=n-1;i>0;i--){int j=kz_forest_rand(r)%(i+1),t=v[i];v[i]=v[j];v[j]=t;}
}
static unsigned int kz_forest_open_walls(unsigned short room,float *angles){
 unsigned char *srf=model_slot_get_ptr(map_room_data[room]);if(!srf)return 0;
 unsigned char *v=srf+sdf_read_unsigned_int(srf+SRF_VERTEX_OFFSET);v+=2;
 unsigned char *w=srf+sdf_read_unsigned_int(srf+SRF_EXTERIOR_WALL_OFFSET);
 unsigned short count=sdf_read_unsigned_short(w);w+=2;
 float turn=(*((unsigned short*)(map_room_data[room]+8)))*(2.f*PI/65536.f);
 unsigned int n=0;
 for(unsigned int i=0;i<count && i<255;i++){
  if((w[3*i+2]&15)<ROOM_WALL_FLAG_LOW_DOOR)continue;
  int used=0;for(int j=0;j<5;j++)if(map_room_data[room][24+j]==i)used=1;
  if(used)continue;
  unsigned short a=sdf_read_unsigned_short(w+3*((i+count-1)%count)),b=sdf_read_unsigned_short(w+3*i);
  float x=(signed short)sdf_read_unsigned_short(v+6*b)-(signed short)sdf_read_unsigned_short(v+6*a);
  float y=(signed short)sdf_read_unsigned_short(v+6*b+2)-(signed short)sdf_read_unsigned_short(v+6*a+2);
  if(hypotf(x,y)<.1f)continue;
  if(angles && n<5)angles[n]=atan2f(-x,y)+turn;
  n++;
 }
 return n>5?5:n;
}
static int kz_forest_room_named(unsigned short room,const char *name){
 unsigned char *e=sdf_find_filetype((char*)name,SDF_FILE_IS_SRF);
 return e&&model_slot_get_ptr(map_room_data[room])==sdf_index_get_data(e);
}
/* A planned graph is embedded in native world coordinates before adding any room.
   Every actual edge is still produced by map_add_room/map_connect_rooms, and
   every room must satisfy its authored wall normals (including the merge doors).
   IDs are inserted in progression order so existing boss gates remain valid. */
typedef struct { float x,y; const char *name; unsigned char flags; unsigned short rotation; } KzForestNode;
enum { KZF_A,KZF_B,KZF_C,KZF_D,KZF_E,KZF_F,KZF_CITY,KZF_JAG,
       KZF_G,KZF_H,KZF_I,KZF_J,KZF_K,KZF_L,KZF_M,KZF_ROOT,KZF_SHRINE,KZF_EXIT };
/* -1 is the genuine Sewer stair; -2 reserves an outward Grotto wall for Caves.
   Neighbors are in the actual native insertion/closure order, not just a
   degree count. This matters because the native wall chooser is greedy. */
static const int kz_forest_parent[18]={-1,0,1,2,1,4,5,3,7,8,9,10,11,9,13,12,15,16};
static const signed char kz_forest_neighbors[18][4]={
 {-1,1,-3,-3},{0,2,4,-3},{1,3,-3,-3},{2,5,7,-3},{1,5,-3,-3},{4,3,6,-3},
 {5,-3,-3,-3},{3,8,-3,-3},{7,9,-3,-3},{8,10,13,-3},{9,11,-3,-3},{10,12,-3,-3},
 {11,14,15,-3},{9,14,-3,-3},{13,12,-3,-3},{12,16,-3,-3},{15,17,-3,-3},{16,-2,-3,-3}
};
static void kz_forest_xy(KzForestNode *p,float ox,float oy,float axis,float spacing,float x,float y){
 float cs=cosf(axis),sn=sinf(axis);
 /* Match native map storage quantization before evaluating wall directions. */
 float ax=ox+spacing*(x*cs-y*sn),ay=oy+spacing*(x*sn+y*cs);
 p->x=((unsigned short)(ax*.1f+32768.f)-32768.f)*10.f;
 p->y=((unsigned short)(ay*.1f+32768.f)-32768.f)*10.f;
}
static void kz_forest_plan_names(KzForestNode *p,KzForestRng *rng){
 /* Each pre junction (B,D,F) needs three physical gates; the two narrow
    corridor templates are restricted to the remaining degree-two nodes. */
 int forks[4]={0,4,7,11};kz_forest_shuffle(forks,4,rng);
 p[KZF_B].name=kz_forest_normal_names[forks[0]];
 p[KZF_D].name=kz_forest_normal_names[forks[1]];
 p[KZF_F].name=kz_forest_normal_names[forks[2]];
 int single[3]={2,6,forks[3]};kz_forest_shuffle(single,3,rng);
 p[KZF_A].name=kz_forest_normal_names[single[0]];
 p[KZF_C].name=kz_forest_normal_names[single[1]];
 p[KZF_E].name=kz_forest_normal_names[single[2]];
 /* Put one necessary core golem on each alternate branch, never behind the
    Guardian. The third golem and all other post rooms remain shuffled. */
 int cores[3]={1,3,10};kz_forest_shuffle(cores,3,rng);
 int a=KZF_I+(kz_forest_rand(rng)%2),b=KZF_L+(kz_forest_rand(rng)%2);
 p[a].name=kz_forest_normal_names[cores[0]];p[b].name=kz_forest_normal_names[cores[1]];
 int rest[5]={5,8,9,12,cores[2]},k=0;kz_forest_shuffle(rest,5,rng);
 for(int i=KZF_G;i<=KZF_M;i++)if(!p[i].name)p[i].name=kz_forest_normal_names[rest[k++]];
 p[KZF_CITY].name="ELFTWN0";p[KZF_CITY].flags=MAP_ROOM_FLAG_TOWN;
 p[KZF_JAG].name="JUNGBOS0";p[KZF_JAG].flags=MAP_ROOM_FLAG_BOSS;
 p[KZF_ROOT].name="JUNGBOS1";p[KZF_ROOT].flags=MAP_ROOM_FLAG_BOSS;
 p[KZF_SHRINE].name="JUNGSHRN";p[KZF_SHRINE].flags=MAP_ROOM_FLAG_VIRTUE;
 p[KZF_EXIT].name="JUNGCAV0";p[KZF_EXIT].flags=MAP_ROOM_FLAG_DUAL_LEVEL;
}
static int kz_forest_plan_rotation(KzForestNode *p,int id,float sx,float sy,float ex,float ey,KzForestRng *rng){
 unsigned char *e=sdf_find_filetype((char*)p[id].name,SDF_FILE_IS_SRF);if(!e)return FALSE;
 unsigned char *srf=sdf_index_get_data(e);unsigned short start=(unsigned short)kz_forest_rand(rng);
 for(int t=0;t<128;t++){
  unsigned short rot=(unsigned short)(start+t*512);
  unsigned char used[5]={255,255,255,255,255};int ok=TRUE;
  for(int k=0;k<4&&kz_forest_neighbors[id][k]!=-3;k++){
   int peer=kz_forest_neighbors[id][k];
   float dx=(peer==-1?sx:peer==-2?ex:p[peer].x)-p[id].x;
   float dy=(peer==-1?sy:peer==-2?ey:p[peer].y)-p[id].y;
   float len=hypotf(dx,dy)+.0001f,dir[2]={dx/len,dy/len};
   unsigned char wall=room_find_best_wall(srf,TRUE,rot,dir,used);
   /* The bridge/south entrance is the approved city arrival. North gate is
      unused and the existing portal readiness foliage closes it at runtime. */
   if(wall==255||(id==KZF_CITY&&wall!=13)){ok=FALSE;break;}
   used[k]=wall;
  }
  if(ok){p[id].rotation=rot;return TRUE;}
 }
 return FALSE;
}
static void kz_forest_rollback(unsigned short base){while(num_map_room>base)map_remove_room();}
static int kz_forest_try_extra(unsigned short a,unsigned short b){
 for(int k=0;k<5;k++)if(*((unsigned short*)(map_room_data[a]+14+k*2))==b)return FALSE;
 if(!kz_forest_open_walls(a,NULL)||!kz_forest_open_walls(b,NULL))return FALSE;
 return map_connect_rooms(a,b);
}
static int kz_forest_native_hallways(unsigned short start,unsigned short last){
 for(unsigned short a=start;a<=last;a++)for(int j=0;j<5;j++){
  unsigned short b=*((unsigned short*)(map_room_data[a]+14+2*j));
  if(b<=a||b>last)continue;
  unsigned char wall_a=map_room_data[a][24+j],wall_b=255;
  for(int k=0;k<5;k++)if(*((unsigned short*)(map_room_data[b]+14+2*k))==a)wall_b=map_room_data[b][24+k];
  if(wall_b==255||map_doors_overlap(a,wall_a,b,wall_b))return FALSE;
 }
 return TRUE;
}
static int kz_forest_region_attempt(KzForestRng *rng,unsigned short start,unsigned char flags,
 unsigned char players,int fallback,float axis){
 KzForestNode p[18]={{0}},exit_hint;
 float sx=((*((unsigned short*)(map_room_data[start]+4)))-32768.f)*10.f;
 float sy=((*((unsigned short*)(map_room_data[start]+6)))-32768.f)*10.f;
 const unsigned short base=num_map_room;
 kz_forest_plan_names(p,rng);
 float spacing=fallback?240.f:180.f+(kz_forest_rand(rng)%51);
 float side=(kz_forest_rand(rng)&1)?1.f:-1.f;
 float other=(kz_forest_rand(rng)&1)?1.f:-1.f;
 float bend=other*(fallback?35.f:30.f+(kz_forest_rand(rng)%31))*(PI/180.f);
 float tilt=fallback?0.f:((int)(kz_forest_rand(rng)%25)-12)*.01f;
 /* The city is an optional cul-de-sac off F, five connections from Sewer.
    B forks into the B-C-D and B-E-F-D trails, and D merges before Jaguar. */
 kz_forest_xy(p+KZF_A,sx,sy,axis,spacing,1.f,0.f);
 kz_forest_xy(p+KZF_B,sx,sy,axis,spacing,2.f,0.f);
 kz_forest_xy(p+KZF_C,sx,sy,axis,spacing,3.f,tilt);
 kz_forest_xy(p+KZF_D,sx,sy,axis,spacing,4.f,0.f);
 kz_forest_xy(p+KZF_E,sx,sy,axis,spacing,2.55f,side*.95f);
 kz_forest_xy(p+KZF_F,sx,sy,axis,spacing,3.45f,side*.95f);
 kz_forest_xy(p+KZF_CITY,sx,sy,axis,spacing,3.45f,side*1.95f);
 kz_forest_xy(p+KZF_JAG,sx,sy,axis,spacing,5.f,0.f);
 /* Turn the second circuit relative to the first, retaining actual wall
    compatibility at Jaguar. Both routes carry at least one core. */
 float jx=p[KZF_JAG].x,jy=p[KZF_JAG].y,post_axis=axis+bend;
 kz_forest_xy(p+KZF_G,jx,jy,post_axis,spacing,1.f,0.f);
 kz_forest_xy(p+KZF_H,jx,jy,post_axis,spacing,2.f,0.f);
 kz_forest_xy(p+KZF_I,jx,jy,post_axis,spacing,3.f,tilt);
 kz_forest_xy(p+KZF_J,jx,jy,post_axis,spacing,4.f,-tilt);
 kz_forest_xy(p+KZF_K,jx,jy,post_axis,spacing,5.f,0.f);
 kz_forest_xy(p+KZF_L,jx,jy,post_axis,spacing,2.8f,-side*1.f);
 kz_forest_xy(p+KZF_M,jx,jy,post_axis,spacing,4.2f,-side*1.f);
 kz_forest_xy(p+KZF_ROOT,jx,jy,post_axis,spacing,6.f,0.f);
 kz_forest_xy(p+KZF_SHRINE,jx,jy,post_axis,spacing,7.f,tilt);
 kz_forest_xy(p+KZF_EXIT,jx,jy,post_axis,spacing,8.f,tilt*2.f);
 kz_forest_xy(&exit_hint,jx,jy,post_axis,spacing,9.f,tilt*3.f);

 for(int i=0;i<KZ_FOREST_ROOMS;i++)if(!kz_forest_plan_rotation(p,i,sx,sy,exit_hint.x,exit_hint.y,rng))return FALSE;
 for(int i=0;i<KZ_FOREST_ROOMS;i++){
  unsigned char *entry=sdf_find_filetype((char*)p[i].name,SDF_FILE_IS_SRF);
  if(!entry)return FALSE;
  unsigned char dif=(unsigned char)(((players>0?players-1:0)*42)+1+kz_forest_rand(rng)%50);
  if(i==KZF_CITY)dif=0;
  unsigned short parent=kz_forest_parent[i]<0?start:base+kz_forest_parent[i];
  if(!map_add_room(sdf_index_get_data(entry),p[i].x,p[i].y,p[i].rotation,(unsigned char)kz_forest_rand(rng),
     0,3,flags|p[i].flags|MAP_ROOM_FLAG_OUTSIDE,dif,KZ_AREA_FOREST,parent,FALSE))return FALSE;
  if(i==KZF_F&&!map_connect_rooms(base+KZF_F,base+KZF_D))return FALSE;
  if(i==KZF_M&&!map_connect_rooms(base+KZF_M,base+KZF_K))return FALSE;
 }
 if(map_room_data[base+KZF_CITY][24]!=13)return FALSE;
 /* More than the two guaranteed cycles only if two native unused walls and
    the actual hallway test allow it. Never connect across either boss cut. */
 if(!fallback){
  if(kz_forest_rand(rng)&1){
   if(!kz_forest_try_extra(base+KZF_I,base+KZF_L))kz_forest_try_extra(base+KZF_J,base+KZF_M);
  }else{
   if(!kz_forest_try_extra(base+KZF_J,base+KZF_M))kz_forest_try_extra(base+KZF_I,base+KZF_L);
  }
 }
 /* Native map_add checks each new hallway. Re-check earlier links as well
    after all rooms are in place, including the actual Sewer entry hallway. */
 return kz_forest_native_hallways(start,base+KZF_EXIT);
}
/* New MAPGEN only. Existing saved graphs are never remodeled. All trials and
   fallbacks are bounded and roll back the complete new region on failure. */
static int kz_map_add_forest(unsigned char players,unsigned char flags){
 unsigned short base=num_map_room;if(!base || base+KZ_FOREST_ROOMS>255 || !kz_forest_room_named(base-1,"SEWERST0"))return FALSE;
 unsigned int sa,sb;sa=random_number;sb=random_number;
 KzForestRng rng={((unsigned int)next_random<<16)^(sa<<8)^sb^0x9e3779b9u};
 if(players<1)players=1;if(players>4)players=4;
 if(map_room_data[base-1][12]!=2 || !(map_room_data[base-1][13]&MAP_ROOM_FLAG_DUAL_LEVEL))return FALSE;
 float axes[5];unsigned int count=kz_forest_open_walls(base-1,axes);if(!count)return FALSE;
 for(int retry=0;retry<20;retry++){
  float axis=axes[kz_forest_rand(&rng)%count]+((int)(kz_forest_rand(&rng)%49)-24)*(PI/180.f);
  if(kz_forest_region_attempt(&rng,base-1,flags,players,FALSE,axis)&&num_map_room==base+KZ_FOREST_ROOMS)return TRUE;
  kz_forest_rollback(base);
 }
 /* Wider deterministic embeddings still use both loops and a one-door city;
    unlike the old fallback, successful fallback is never a linear route. */
 KzForestRng safe={0x12345678u};
 for(unsigned int k=0;k<count;k++)for(int j=0;j<5;j++)for(int variant=0;variant<4;variant++){
  float axis=axes[k]+(j-2)*(PI/18.f);
  if(kz_forest_region_attempt(&safe,base-1,flags,players,TRUE,axis)&&num_map_room==base+KZ_FOREST_ROOMS)return TRUE;
  kz_forest_rollback(base);
 }
 log_message("ERROR: Forest exploration generation failed; all new rooms rolled back");
 return FALSE;
}
#endif
