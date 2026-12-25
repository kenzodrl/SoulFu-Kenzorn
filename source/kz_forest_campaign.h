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
static int kz_forest_place_room(KzForestRng *rng,unsigned short parent,const char *name,
 unsigned char flags,unsigned char players,int linear,float axis,int needs_forward){
 unsigned char *index=sdf_find_filetype((char*)name,SDF_FILE_IS_SRF);
 if(!index||parent>=num_map_room)return -1;
 unsigned char *srf=sdf_index_get_data(index);
 float angles[5],px=((*((unsigned short*)(map_room_data[parent]+4)))-32768.f)*10.f;
 float py=((*((unsigned short*)(map_room_data[parent]+6)))-32768.f)*10.f;
 unsigned int n=kz_forest_open_walls(parent,angles);if(!n)return -1;
 const unsigned char level=3;
 unsigned char dif=(unsigned char)(((players>0?players-1:0)*42)+1+kz_forest_rand(rng)%50);
 unsigned char seed=(unsigned char)kz_forest_rand(rng);
 if(flags&MAP_ROOM_FLAG_TOWN)dif=0;
 /* Native map positions are stored in 10-unit increments. A deterministic
    fallback lays a straight spine; its selected incoming/outgoing normals
    must BOTH satisfy native wall selection before any attempt is committed. */
 int attempts=linear?32:144;
 for(int t=0;t<attempts;t++){
  float angle=linear?axis:angles[kz_forest_rand(rng)%n]+((int)(kz_forest_rand(rng)%61)-30)*(PI/180.f);
  float distance=linear?260.f:(180.f+(kz_forest_rand(rng)%91));
  float x=px+cosf(angle)*distance,y=py+sinf(angle)*distance;
  unsigned short rot=linear?(unsigned short)(t*2048):(unsigned short)kz_forest_rand(rng);
  if(linear){
   float backwards[2]={-cosf(axis),-sinf(axis)},forward[2]={cosf(axis),sinf(axis)};
   unsigned char used[5]={255,255,255,255,255};
   used[0]=room_find_best_wall(srf,TRUE,rot,backwards,used);
   if(used[0]==255 || (needs_forward&&room_find_best_wall(srf,TRUE,rot,forward,used)==255))continue;
  }
  unsigned short new_id=num_map_room;
  if(map_add_room(srf,x,y,rot,seed,0,level,flags|MAP_ROOM_FLAG_OUTSIDE,dif,KZ_AREA_FOREST,parent,FALSE))
      return new_id;
 }
 return -1;
}
static void kz_forest_rollback(unsigned short base){while(num_map_room>base)map_remove_room();}
static int kz_forest_region_attempt(KzForestRng *rng,unsigned short start,unsigned char flags,
 unsigned char players,int linear,float axis){
 static const int pre_set[6]={0,2,4,6,7,11},post_set[7]={1,3,5,8,9,10,12};
 int pre[6],post[7],parent,city,pre_spine[6],post_spine[7],jaguar,guardian,shrine;
 for(int i=0;i<6;i++)pre[i]=pre_set[i];for(int i=0;i<7;i++)post[i]=post_set[i];
 if(!linear){kz_forest_shuffle(pre,6,rng);kz_forest_shuffle(post,7,rng);}
 int pre_n=linear?6:4+(kz_forest_rand(rng)%2);
 int post_n=linear?7:5+(kz_forest_rand(rng)%2);
 city=kz_forest_place_room(rng,start,"ELFTWN0",flags|MAP_ROOM_FLAG_TOWN,players,linear,axis,TRUE);
 if(city<0)return FALSE;parent=city;
 for(int i=0;i<pre_n;i++){
  int id=kz_forest_place_room(rng,parent,kz_forest_normal_names[pre[i]],flags,players,linear,axis,TRUE);
  if(id<0)return FALSE;pre_spine[i]=parent=id;
 }
 /* Extra rooms are branches within their own component, never across a boss cut.
    Reserve the last spine room's remaining portal for the obligatory boss. */
 for(int i=pre_n;i<6;i++){
  int order[6];for(int k=0;k<pre_n-1;k++)order[k]=k;kz_forest_shuffle(order,pre_n-1,rng);
  int id=-1;
  for(int k=0;k<pre_n-1&&id<0;k++)
    id=kz_forest_place_room(rng,pre_spine[order[k]],kz_forest_normal_names[pre[i]],flags,players,FALSE,axis,FALSE);
  if(id<0)return FALSE;
 }
 jaguar=kz_forest_place_room(rng,parent,"JUNGBOS0",flags|MAP_ROOM_FLAG_BOSS,players,linear,axis,TRUE);
 if(jaguar<0)return FALSE;parent=jaguar;
 for(int i=0;i<post_n;i++){
  int id=kz_forest_place_room(rng,parent,kz_forest_normal_names[post[i]],flags,players,linear,axis,TRUE);
  if(id<0)return FALSE;post_spine[i]=parent=id;
 }
 for(int i=post_n;i<7;i++){
  int order[7];for(int k=0;k<post_n-1;k++)order[k]=k;kz_forest_shuffle(order,post_n-1,rng);
  int id=-1;
  for(int k=0;k<post_n-1&&id<0;k++)
    id=kz_forest_place_room(rng,post_spine[order[k]],kz_forest_normal_names[post[i]],flags,players,FALSE,axis,FALSE);
  if(id<0)return FALSE;
 }
 guardian=kz_forest_place_room(rng,parent,"JUNGBOS1",flags|MAP_ROOM_FLAG_BOSS,players,linear,axis,TRUE);
 if(guardian<0)return FALSE;
 shrine=kz_forest_place_room(rng,guardian,"JUNGSHRN",flags|MAP_ROOM_FLAG_VIRTUE,players,linear,axis,TRUE);
 if(shrine<0)return FALSE;
 return kz_forest_place_room(rng,shrine,"JUNGCAV0",flags|MAP_ROOM_FLAG_DUAL_LEVEL,players,linear,axis,TRUE)>=0;
}
/* Called once, from MAPGEN.Setup only. No mutation on failure beyond discarded
   new rooms. Bound all attempts; never accept a partial region. */
static int kz_map_add_forest(unsigned char players,unsigned char flags){
 unsigned short base=num_map_room;if(!base || base+KZ_FOREST_ROOMS>255 || !kz_forest_room_named(base-1,"SEWERST0"))return FALSE;
 unsigned int sa,sb;
 sa=random_number;
 sb=random_number;
 KzForestRng rng={((unsigned int)next_random<<16)^(sa<<8)^sb^0x9e3779b9u};
 if(players<1)players=1;if(players>4)players=4;
 if(map_room_data[base-1][12]!=2 || !(map_room_data[base-1][13]&MAP_ROOM_FLAG_DUAL_LEVEL))return FALSE;
 for(int retry=0;retry<8;retry++){
    if(kz_forest_region_attempt(&rng,base-1,flags,players,FALSE,0.f) && num_map_room==base+KZ_FOREST_ROOMS)return TRUE;
    kz_forest_rollback(base);
 }
 float angles[5];unsigned int n=kz_forest_open_walls(base-1,angles);
 for(unsigned int k=0;k<n;k++)for(int j=0;j<3;j++){
    float axis=angles[k]+(j-1)*(PI/18.f);
    if(kz_forest_region_attempt(&rng,base-1,flags,players,TRUE,axis) && num_map_room==base+KZ_FOREST_ROOMS)return TRUE;
    kz_forest_rollback(base);
 }
 log_message("ERROR: Forest campaign generation failed; all new rooms rolled back");
 return FALSE;
}
#endif
