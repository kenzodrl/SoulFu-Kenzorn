#include <stdlib.h>
#include <assert.h>
#include <stdio.h>
#include "../lote-11/kz_light.h"
#include "stone.h"
int main(void){
    unsigned char room[40]={0};
    for(int n=1;n<=7;n++){
        room[12]=n;room[31]=n;
        for(int wall=0;wall<2;wall++){
            room[11]=wall;
            assert(kz_room_region(room,4)==n);
        }
        room[13]=4;
        assert(!kz_room_region(room,4));
        room[13]=0;room[12]=0;
        assert(!kz_room_region(room,4));
    }
    room[12]=7;room[31]=0;
    assert(!kz_room_region(room,4));
    room[31]=8;
    assert(!kz_room_region(room,4));
    int samples=0;
    unsigned char c[3],warm[3],cold[3];
    kz_town_light=0;
    kz_daylight(c,0);
    for(kz_region=0;kz_region<=8;kz_region++){
        for(int lava=0;lava<=1;lava++)for(int h=-2;h<=10;h++){
            int last[3]={0};
            for(int i=0;i<256;i++){
                kz_stone(c,i,kz_region,lava,h);
                for(int j=0;j<3;j++){
                    assert(c[j]>=last[j] && abs(c[j]-i)<=51);
                    if(!i || i==255 || !kz_region || kz_region>7)assert(c[j]==i);
                    last[j]=c[j];
                }
                samples++;
            }
        }
    }
    kz_stone(c,127,7,0,0.f);kz_stone(warm,127,7,1,0.f);kz_stone(cold,127,7,1,8.f);
    assert(c[2]>c[0] && warm[0]>c[0] && warm[1]>c[1] && cold[0]==c[0]);
    printf("PASS %d lighting samples across room sets and lava heights\n",samples);
}
