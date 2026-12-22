// Compile the actual diagnostic route counter with small, directed map fixtures.
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define SRF_EXTERIOR_WALL_OFFSET 52
#define ROOM_WALL_FLAG_LOW_DOOR 3
static unsigned char map_room_data[255][40],walls[255][76];
static int num_map_room;
static unsigned char *model_slot_get_ptr(const unsigned char *r){return walls[r[0]];}
static int kz_name(unsigned char *r,unsigned char name[9],int type){
    (void)type;
    strcpy((char *)name,(r[0]==num_map_room-1)?"BOSS000":"TOWN000");
    return 1;
}
#define SDF_FILE_IS_SRF 8
static unsigned short kz_word(const unsigned char *p){return p[0]+256*p[1];}
static unsigned int sdf_read_unsigned_int(const unsigned char *p){return p[3];}
static unsigned short sdf_read_unsigned_short(const unsigned char *p){return p[1];}
#include "keyroute.h"
static void graph(int n){
    num_map_room=n;
    memset(map_room_data,0,sizeof map_room_data);
    memset(walls,0,sizeof walls);
    for(int i=0;i<n;i++){
        map_room_data[i][0]=i;walls[i][55]=56;walls[i][57]=5;
        memset(map_room_data[i]+14,255,10);
    }
}
static void connect_slot(int src,int slot,int dst,int type){
    unsigned char *p=map_room_data[src];
    p[14+2*slot]=dst;p[15+2*slot]=0;p[24+slot]=slot;
    walls[src][60+3*slot]=type;
}
static void check(int fast,int need,int cheap,int keys){
    FILE *f=tmpfile();assert(f);
    assert(qa_key_route(f,99)==need);
    rewind(f);
    int a,b,c,d;
    assert(fscanf(f,"KEYPATH seed=99 fast_steps=%d fast_keys=%d cheap_steps=%d cheap_keys=%d",&a,&b,&c,&d)==4);
    assert(a==fast && b==need && c==cheap && d==keys);
    fclose(f);
}
int main(void){
    graph(5);
    connect_slot(0,0,1,3);connect_slot(1,0,4,3);
    connect_slot(0,1,2,4);connect_slot(2,0,3,5);connect_slot(3,0,4,5);
    connect_slot(2,1,0,3);
    check(2,2,3,0);
    map_room_data[0][29]|=1;check(2,1,3,0);
    map_room_data[1][29]|=1;check(2,0,2,0);
    graph(4);
    connect_slot(0,0,1,3);connect_slot(0,1,2,4);
    connect_slot(1,0,3,3);connect_slot(2,0,3,3);
    map_room_data[0][29]=96;check(2,2,2,1);
    graph(255);
    for(int i=0;i<254;i++)connect_slot(i,4,i+1,3);
    check(254,254,254,254);
    for(int i=0;i<254;i++)map_room_data[i][29]=112;
    check(254,0,254,0);
    puts("PASS six route cost fixtures including alternate paths, high bits and 255 rooms");
}
