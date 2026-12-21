#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
enum {MAX_LOCAL_PLAYER=4,MAX_CHARACTER=128,SDF_FILE_IS_RUN=0,TEAM_GOOD=2,
      ACTION_KNOCK_OUT=7, MORE_FLAG_DOOR=128,PART_SLOW_ON=4096,PART_CHAR_COLLISION_ON=1,
      PART_WALL_COLLISION_ON=2,PART_GRAVITY_ON=128,PART_STUCK_ON=256};
static unsigned char main_character_data[MAX_CHARACTER][256],main_character_on[MAX_CHARACTER],local_player_character[]={1,2,3,4};
static char main_character_script_name[MAX_CHARACTER][8];
static int roombuffer;
static float room_heightmap_height(int room,float x,float y){
    (void)y;
    if(x>.65 && x<1.4)return room==1?1:room==2?-2:room==3?NAN:0;
    return 0;
}
static unsigned char scripts[4];
static unsigned char *sdf_find_filetype(char *name,int t){
    assert(t==SDF_FILE_IS_RUN);return scripts+(!strcmp(name,"PCOIN")?0:!strcmp(name,"PHEART")?1:!strcmp(name,"PDROP")?2:3);
}
static unsigned char *sdf_index_get_data(unsigned char *f){return f;}
#include "collector.h"
static void player(int seat,float x) {
    int id=seat+1;
    unsigned char *a=main_character_data[id];memset(a,0,256);
    main_character_on[id]=1;memcpy(main_character_script_name[id],"CPLAYER",8);
    memcpy(a,&x,4);a[204]=3;a[88]=20;a[94]=4;a[95]=4;a[80]=10;a[82]=8;a[78]=TEAM_GOOD;
}
static unsigned resting=PART_CHAR_COLLISION_ON|PART_SLOW_ON;
static int samples;
static float step(float x,int t,int item,int n,unsigned flags){
    unsigned char obj[96]={0},old[96];memcpy(obj,&x,4);obj[51]=n;obj[74]=item;memcpy(old,obj,96);
    KzLoot l=kz_loot_sources();kz_collect(&l,scripts+t,obj,flags);
    assert(!memcmp(old+4,obj+4,92));
    float result;memcpy(&result,obj,4);samples++;return result-x;
}
int main(void){
    player(0,0);
    for(int room=0;room<4;room++){
        roombuffer=room;
        for(int x=1;x<=90;x++){
            float delta=step(x/10.f,0,0,1,resting);
            if(!room)assert((delta<0)==((x/10.f)*(x/10.f)>.01f && x<70));
            if(room && x>=9)assert(!delta);
        }
    }
    roombuffer=0;
    unsigned char *a=main_character_data[1];
    for(int v=0;v<256;v++){
        a[88]=v;assert((step(3,0,0,1,resting)<0)==(v>=20));
        a[88]=20;a[95]=v;assert((step(3,0,0,1,resting)<0)==((v&28)==4));
        a[95]=4;a[94]=v;assert((step(3,0,0,1,resting)<0)==!!(v&4));
        a[94]=4;a[204]=v;assert((step(3,0,0,1,resting)<0)==(v==3));a[204]=3;
    }
    for(int cash=0;cash<=1000;cash++){
        memcpy(a+188,&(unsigned short){cash},2);
        for(int q=1;q<=100;q*=10)assert((step(3,0,0,q,resting)<0)==(cash+q<=1000));
    }
    a[188]=a[189]=0;
    for(int i=0;i<17;i++){
        memset(a+224,34,16);if(i<16)a[224+i]=0;
        for(int v=0;v<256;v++)assert((step(3,2,v,0,resting)<0)==(i<16&&v));
    }
    for(int hp=0;hp<11;hp++){
        a[82]=hp;assert((step(3,1,0,0,resting)<0)==(hp&&hp<10));
        a[96]=4;assert(!step(3,1,0,0,resting));a[96]=0;
    }
    a[82]=8;
    for(int bit=1;bit<=32768;bit*=2)assert((step(3,0,0,1,resting|bit)<0)==(!(bit&(PART_WALL_COLLISION_ON|PART_GRAVITY_ON|PART_STUCK_ON))));
    assert(step(6.5f,0,0,1,resting)<0);
    assert(step(6.5f,1,0,0,resting)<0);
    a[224]=0;
    assert(step(6.5f,2,1,0,resting)<0);
    assert(!step(7,0,0,1,resting));
    main_character_on[5]=1;main_character_data[5][104]=MORE_FLAG_DOOR;
    memcpy(main_character_data[5],&(float){4.f},4);
    assert(!step(6.5f,0,0,1,resting));
    main_character_data[5][66]=ACTION_KNOCK_OUT;
    assert(step(6.5f,0,0,1,resting)<0);
    main_character_on[5]=0;
    player(1,5);assert(step(3,0,0,1,resting)>0);
    main_character_data[2][204]=0;assert(!step(3,0,0,1,resting));
    assert(!step(6.5f,0,0,1,resting)); // Nearby non-Collector retains priority.
    player(2,-3);player(3,-5);assert(step(-4.7f,0,0,10,resting)<0);
    assert(!step(3,3,0,1,resting));
    printf("PASS %d Collector checks, including terrain, height, stock, INT, hat, HP and nearby players\n",samples);
}
