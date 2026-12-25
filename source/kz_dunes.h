/* Isolated room encounters. Native frames are sampled on the simulation clock. */
typedef struct {
 int id,kind,age,state,last,cd[4],hp,hit,turn,hurt,phase,used[4],effects[6];
 float x,y,dx,dy,tx,ty,angle;
} Dunes;
static Dunes dune;
static float dz_floor(float x,float y){return room_heightmap_height(roombuffer,x,y);}
static int dz_path(float x,float y,float u,float v,float w){
 int n=1+(int)(hypotf(u-x,v-y)*3);
 float last=dz_floor(x,y);
 for(int i=1;i<=n;i++){
  float a=x+(u-x)*i/n,b=y+(v-y)*i/n,z=dz_floor(a,b);
  if(fabsf(z-last)>1.6f||z< -12)return 0;
  for(int k=0;k<8;k++)if(fabsf(dz_floor(a+w*cosf(k*.785398f),b+w*sinf(k*.785398f))-z)>1.7f)return 0;
  last=z;
 }
 return 1;
}
static unsigned char *dz_file(char *s,int type){
 unsigned char *e=sdf_find_filetype(s,type);return e?sdf_index_get_data(e):NULL;
}
static int dz_spawn(char *name,float x,float y,int team){
 unsigned owner=global_spawn_owner,sub=global_spawn_subtype,tm=global_spawn_team;
 global_spawn_owner=MAX_CHARACTER;global_spawn_subtype=0;global_spawn_team=team;
 unsigned char *c=obj_spawn(CHARACTER,x,y,dz_floor(x,y),dz_file(name,SDF_FILE_IS_RUN),MAX_CHARACTER);
 global_spawn_owner=owner;global_spawn_subtype=sub;global_spawn_team=tm;
 if(c)for(int i=0;i<MAX_CHARACTER;i++)if(main_character_data[i]==c)return i;
 return -1;
}
static void dz_face(unsigned char *c,float t){
 unsigned short a=(int)(t*10430.378f);memcpy(c+56,&a,2);
 float u=cosf(t),v=sinf(t),m[]={v,-u,0,u,v,0,0,0,1};memcpy(c+108,m,sizeof m);
}
static void dz_pose(unsigned char*c,int a,int frame){
 unsigned short f=1+(a-1)*13+frame;c[65]=c[66]=ACTION_STAND;memcpy(c+178,&f,2);
}
static void dz_clear(void){
 for(int i=0;i<6;i++){
  int j=dune.effects[i]-1;
  if(j>=0&&kz_jungle_actor(j,"CDSHADE"))obj_destroy(main_character_data[j]);
  dune.effects[i]=0;
 }
}
static int dz_fx(int slot,char *name,float x,float y,float z,float t,int alpha){
 int i=dune.effects[slot]-1;
 if(i<0||!kz_jungle_actor(i,"CDSHADE")){
  i=dz_spawn("CDSHADE",x,y,TEAM_NEUTRAL);if(i<0)return -1;
  dune.effects[slot]=i+1;
 }
 unsigned char*c=main_character_data[i];float*p=(float*)c;
 model_slot_set_ptr(c+256,dz_file(name,SDF_FILE_IS_RDY));
 model_slot_set_ptr(c+256+4,dz_file(name,SDF_FILE_IS_RGB));
 p[0]=x;p[1]=y;p[2]=z;c[79]=alpha;dz_face(c,t);
 memset(c+178,0,2);return i;
}
static int dz_player(int k){
 int i=local_player_character[k];return i<MAX_CHARACTER&&main_character_on[i]&&main_character_data[i][82]&&main_character_data[i][78]==TEAM_GOOD?i:-1;
}
static void dz_hit(float x,float y,float radius,int damage,float ceiling){
 for(int k=0;k<4;k++){
  int i=dz_player(k);if(i<0||(dune.hit&(1<<k)))continue;
  float*p=(float*)main_character_data[i];
  float body=(dune.state==5||(dune.kind&&dune.state==6))?fminf(1.25f,p[40]):0;
  if(hypotf(p[0]-x,p[1]-y)>radius+body||p[2]-dz_floor(x,y)>ceiling||p[2]<dz_floor(x,y)-2||!dz_path(x,y,p[0],p[1],0))continue;
  global_attacker=dune.id;global_attack_spin=*(unsigned short*)(main_character_data[dune.id]+56);
  damage_character(i,DAMAGE_BASH,damage,0,TEAM_MONSTER);dune.hit|=1<<k;
 }
}
static void dz_begin(int s,float u,float v){
 dz_clear();dune.state=s;dune.age=0;dune.hit=0;
 float*p=(float*)main_character_data[dune.id];dune.x=p[0];dune.y=p[1];
 dune.tx=u;dune.ty=v;dune.dx=cosf(dune.angle);dune.dy=sinf(dune.angle);
 if(s>=4&&s<=7){dune.cd[s-4]=280;dune.last=s;dune.used[s-4]++;}
}
static void dunes_update(void){
 if(map_current_room>=num_map_room)return;
 unsigned char *room=map_room_data[map_current_room],*file=model_slot_get_ptr(room);
 if(!file)return;
 int b=file==dz_file("DESBOSS1",SDF_FILE_IS_SRF);
 if(!b&&file!=dz_file("DESBOSS0",SDF_FILE_IS_SRF))return;
 if(room[39]&128){
  if(b&&dune.kind==1&&dune.state==10&&kz_jungle_actor(dune.id,"CDTOMB"))dz_pose(main_character_data[dune.id],10,12);
  return;
 }
 char *script=b?"CDTOMB":"CDWEAVE";
 int n=0,near=-1,id=-1;float range=1e6;
 for(int i=0;i<MAX_CHARACTER;i++)if(kz_jungle_actor(i,script)){id=i;break;}
 for(int k=0;k<4;k++)if(dz_player(k)>=0)n++;
 if(!n)return;
 if(id<0){
  if(!dz_file(script,SDF_FILE_IS_RUN))return;
  id=dz_spawn(script,0,0,TEAM_MONSTER);if(id<0)return;
  memset(&dune,0,sizeof dune);main_character_data[id][249]=63;dune.kind=b;dune.id=id;dune.angle=-1.570796f;
  dune.hp=main_character_data[id][80]=main_character_data[id][82]=52+14*(n-1)+8*b;
  dz_begin(3,0,0);
 }
 if(dune.id!=id)return;
 unsigned char*c=main_character_data[id];float*p=(float*)c;
 for(int k=0;k<4;k++){
  int j=dz_player(k);if(j<0)continue;float*h=(float*)main_character_data[j];float d=hypotf(h[0]-p[0],h[1]-p[1]);
  if(d<range){range=d;near=j;}
 }
 if(near<0)return;
 float*h=(float*)main_character_data[near];
 for(int i=0;i<4;i++)if(dune.cd[i])dune.cd[i]--;
 if(dune.hurt)dune.hurt--;
 if(!c[82]&&dune.state!=10)dz_begin(10,0,0);
 else if(c[82]&&c[82]<dune.hp&&!dune.hurt){
  dune.hurt=110;dz_begin(dune.hp-c[82]>=7?9:8,0,0);
 }
 dune.hp=c[82]; if(dune.state!=7&&dune.state!=10)c[79]=255;
 int s=dune.state,t=dune.age++,duration=s==1?52:s==2?80:s==3?78:s==8?26:s==9?70:s==10?96:132;
 int frame=t*12/(duration-1);if(frame>12)frame=12;
 dz_pose(c,s,frame);
 p[6]=p[7]=0;
 float x=p[0],y=p[1],dx=dune.dx,dy=dune.dy;
 if(s<4){
  float d=atan2f(h[1]-y,h[0]-x)-dune.angle;
  dune.angle+=fmaxf(-.055f,fminf(.055f,atan2f(sinf(d),cosf(d))));
  if(s==2&&range>4){
   float u=.079f*cosf(dune.angle),v=.079f*sinf(dune.angle);
   if(dz_path(x,y,x+u,y+v,1.2)){p[6]=u;p[7]=v;}
  }
 }
 dz_face(c,dune.angle);
 if(s==10){
  if(!b)c[79]=255-255*t/96;
  if(t>=95){room[39]|=128;c[249]=255;dz_clear();if(!b)obj_destroy(c);else dz_pose(c,10,12);}
  return;
 }
 if(!b){
  if(s==4){
   float r=fmaxf(0,(t-66)*.19f),u=x+dx*r,v=y+dy*r;
   if(t<103&&dz_path(x,y,u,v,.2)){
    dz_fx(0,"DDUST",u,v,dz_floor(u,v),t*.06f,t<66?145:255);
    if(t>=66)dz_hit(u,v,2.85f,5,.83f);
   }else dz_clear();
  }
  if(s==5&&t<104){
   for(int j=-1;j<=1;j+=2){
    float u=x+j*5*dy,v=y-j*5*dx;
    if(dz_path(x,y,u,v,1)){
     int q=dz_fx(j+1,"DWEAVER",u,v,dz_floor(u,v),dune.angle,134);
     if(q>=0)dz_pose(main_character_data[q],s,frame);
    }
   }
   if(t>=66&&t<78)dz_hit(x,y,3.55f,4,3);
  }
  if(s==6&&t<105){
   float u=dune.tx,v=dune.ty;
   for(int j=0;j<(t<66?1:4);j++)dz_fx(j,j?"DSWIRL":"DDUST",u,v,dz_floor(u,v)+(j-1)*.94f+(j?0:.94f),j*2+t*.13f,200);
   if(t>=66)dz_hit(u,v,2.85f,5,3);
  }
  if(s==7){
   if(t==1)for(int j=0;j<12;j++){
    float a=j*2.4f,u=dune.tx+4*cosf(a),v=dune.ty+4*sinf(a);int safe=dz_path(x,y,u,v,1.6);
    for(int k=0;k<4;k++){int l=dz_player(k);if(l>=0){float*w=(float*)main_character_data[l];if(hypotf(w[0]-u,w[1]-v)<3.8f)safe=0;}}
    if(safe){p[0]=u;p[1]=v;p[2]=dz_floor(u,v);break;}
   }
   c[79]=t<14?0:255;
   if(t<89)dz_fx(0,"DDUST",p[0],p[1],p[2],t*.12f,t<66?178:255);
   if(t==66)dz_hit(x,y,3,6,2);
  }
  if(t>=105||(s==7&&t>=89))dz_clear();
 }
 if(b){
  int open=(s==6||s==7)&&t>=35&&t<=107;
  for(int j=0;j<6;j++)c[97+j]=(open||s==9)?0:1;
  if(s==4){
   if(t<66)dz_fx(0,"DDUST",x,y,p[2],t*.08f,156);
   if(t>=66&&t<106){
    float speed=.39f*fminf(1,(106-t)/17.f);
    if(dz_path(x,y,x+dx*speed*2,y+dy*speed*2,2.65f)){p[6]=dx*speed;p[7]=dy*speed;}
    dz_hit(x+dx*2.55f,y+dy*2.55f,2.24f,6,3);
    dz_clear();
   }
  }
  if(s==5){
   if(t<83)dz_fx(0,"DDUST",x,y,p[2],.04f*t,t<66?124:255);
   else dz_clear();
   if(t>=66&&t<77)dz_hit(x,y,4.35f,6,.94f);
  }
  if(s==6&&frame>=6&&frame<=7){
   // Hand joints in the plate's local frame, using the same extension as the mesh.
   float reach=frame==6?1:.999f;
   for(int j=-1;j<=1;j+=2)dz_hit(x+dx*4.34f*reach+dy*j*1.54f,y+dy*4.34f*reach-dx*j*1.54f,1.28f,5,4.3f);
  }
  if(s==7){
   for(int j=-1;j<=1;j++){
    float a=dune.angle+.267f*j,r=2+fmaxf(0,t-66)*.22f;
    float u=x+cosf(a)*r,v=y+sinf(a)*r;
    if(t>=38&&t<=119&&dz_path(x,y,u,v,.32f)){
     dz_fx(j+1,"DRELIC",u,v,dz_floor(u,v)+1.5f,a,t<66?150:255);
     if(t>=66)dz_hit(u,v,.96f,4,2);
    }else if(t>66&&dune.effects[j+1]){
     int q=dune.effects[j+1]-1;
     if(kz_jungle_actor(q,"CDSHADE"))obj_destroy(main_character_data[q]);dune.effects[j+1]=0;
    }
   }
  }
 }

 if(t+1>=duration){
  if(s==1||s==2){
   int pick=range>8?(b?4:6):range<5?(b?6:4):5;
   for(int j=0;j<4;j++){
    int a=4+(pick-4+j)%4;
    if(a==dune.last||dune.cd[a-4]||(range>7&&((!b&&a<=5)||(b&&(a==5||a==6)))))continue;
    dz_begin(a,h[0],h[1]);return;
   }
   dz_begin(2,0,0);
  }else dz_begin(range>5?2:1,0,0);
 }
}
