#include "kz_light.h"
#include <assert.h>
#include <stdlib.h>
#include <stdio.h>
int main(void) {
    unsigned char last[3]={0}, rgb[3];
    kz_town_light=1;
    for(int i=0;i<256;i++) {
        kz_daylight(rgb,i);
        for(int j=0;j<3;j++) {
            assert(rgb[j]>=last[j] && abs(rgb[j]-i)<=15);
            if (i==0 || i==168) assert(rgb[j]==i);
            last[j]=rgb[j];
        }
        if (i<168) assert(rgb[0]<=rgb[1] && rgb[1]<=rgb[2]);
        if (i>168) assert(rgb[0]>=rgb[1] && rgb[1]>=rgb[2]);
    }
    puts("256 daylight levels verified");
}
