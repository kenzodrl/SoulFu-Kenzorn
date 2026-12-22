#include "gesture.h"
#include <assert.h>
#include <limits.h>
#include <stdio.h>
int main(void) {
    KzPriestGesture p[4];
    for(int i=0;i<4;i++)kz_priest_reset(p+i);
    const unsigned int open=10+KZ_PRIEST_HOLD_FRAMES;
    for(int i=0;i<4;i++)kz_priest_press(p+i,i,10,0,0);
    kz_priest_tick(p,open-1);
    assert(p[0].phase==KZ_PRIEST_PENDING);
    assert(kz_priest_release(p,open-1,3)==1);
    kz_priest_tick(p+1,open);
    assert(p[1].phase==KZ_PRIEST_OPEN);
    p[1].hover=kz_priest_sector(.87f,-.50f,0);
    assert(p[1].hover==2 && kz_priest_release(p+1,open+1,3)==2 && p[1].selected==2);
    assert(p[0].selected==1 && p[2].selected==1 && p[3].selected==1);
    kz_priest_press(p+1,2,open+2,0,0);
    assert(kz_priest_release(p+1,open+3,3)==2);
    kz_priest_tick(p+2,open); p[2].hover=6;
    assert(kz_priest_release(p+2,open+1,3)==0 && p[2].selected==1);
    assert(kz_priest_release(p+3,open,3)==0 && p[3].selected==1);
    kz_priest_press(p+3,0,UINT_MAX-4,0,0);
    assert(kz_priest_release(p+3,KZ_PRIEST_HOLD_FRAMES-5,3)==0);
    kz_priest_press(p,0,30,0,0); kz_priest_cancel(p);
    assert(kz_priest_release(p,31,3)==0);
    kz_priest_press(p,0,40,0,0); kz_priest_tick(p,40+KZ_PRIEST_HOLD_FRAMES);
    kz_priest_keys(p,1,0,40+KZ_PRIEST_HOLD_FRAMES); assert(p[0].hover==2);
    kz_priest_keys(p,1,0,41+KZ_PRIEST_HOLD_FRAMES); assert(p[0].hover==2);
    kz_priest_keys(p,0,1,42+KZ_PRIEST_HOLD_FRAMES); assert(p[0].hover==4);
    const float coords[6][2]={{0,-1},{.87f,-.5f},{.87f,.5f},{0,1},{-.87f,.5f},{-.87f,-.5f}};
    for(int i=0;i<6;i++)assert(kz_priest_sector(coords[i][0],coords[i][1],0)==i+1);
    assert(!kz_priest_sector(0,0,4) && !kz_priest_sector(NAN,0,0));
    puts("PRIEST_WHEEL_GESTURES_OK: 4 players, hold and release casts, tap repeats, locked, cancel, 6 sectors");
}
