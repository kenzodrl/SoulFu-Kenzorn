// Rules of the interface layer, without SDL or a window.
#include <assert.h>
#include <stdio.h>
#include "nav_core.h"
#define B(a) KZ_UI_BIT(KZ_UI_##a)

static void edges(void) {
    KzNavSource s={0};
    assert(kz_nav_step(&s,B(MENU),0,0)==B(MENU));
    for(unsigned t=16;t<20000;t+=16) assert(!kz_nav_step(&s,B(MENU),0,t));      // Held Menu or Confirm never repeats
    assert(!kz_nav_step(&s,0,0,20000));
    assert(kz_nav_step(&s,B(MENU),0,20016)==B(MENU));
    assert(!kz_nav_step(&s,0,0,20032));
    assert(kz_nav_step(&s,0,B(CONFIRM),20048)==B(CONFIRM));                     // Tap shorter than a frame
    assert(!kz_nav_step(&s,0,0,20064));
}
static void repeat(void) {
    KzNavSource s={0};
    int fired=0;
    unsigned first=0, second=0;
    for(unsigned t=0;t<1000;t+=10) if(kz_nav_step(&s,B(DOWN),0,t)==B(DOWN)) {
        fired++;
        if(fired==2) first=t;
        if(fired==3) second=t;
    }
    assert(first==KZ_UI_WAIT && second==KZ_UI_WAIT+KZ_UI_RATE && fired==6);
    assert(kz_nav_step(&s,B(UP),0,1000)==B(UP));                                // A new direction is immediate
    // The clock wraps after 49 days.
    KzNavSource w={0};
    const unsigned near=0xffffff00u;
    assert(kz_nav_step(&w,B(LEFT),0,near)==B(LEFT));
    assert(!kz_nav_step(&w,B(LEFT),0,near+300));
    assert(kz_nav_step(&w,B(LEFT),0,near+KZ_UI_WAIT)==B(LEFT));
}
static void block(void) {
    KzNavSource s={0};
    assert(kz_nav_step(&s,B(CONFIRM)|B(DOWN),0,0)==(B(CONFIRM)|B(DOWN)));
    kz_nav_block(&s);                                                           // A dialog opened
    for(unsigned t=16;t<3000;t+=16) assert(!kz_nav_step(&s,B(CONFIRM)|B(DOWN),0,t));
    assert(!kz_nav_step(&s,0,0,3000));
    assert(kz_nav_step(&s,B(CONFIRM),0,3016)==B(CONFIRM));
}
static void sticks(void) {
    assert(!kz_nav_stick(.3f,.3f,0) && !kz_nav_stick(0,.54f,0));                // Drift
    assert(kz_nav_stick(0,.6f,0)==B(DOWN) && kz_nav_stick(0,-.6f,0)==B(UP));
    assert(kz_nav_stick(0,.4f,B(DOWN))==B(DOWN) && !kz_nav_stick(0,.3f,B(DOWN)));
    assert(kz_nav_stick(.7f,.9f,0)==B(DOWN) && kz_nav_stick(.9f,-.7f,0)==B(RIGHT));
    KzNavSource s={0};
    assert(kz_nav_step(&s,B(UP)|B(LEFT),0,0)==B(UP));                           // One step on a diagonal
    assert(!kz_nav_step(&s,B(UP)|B(LEFT),0,16));
}
static void menu(void) {
    const unsigned short free_start[9]={1,2,3,4,5,25,28,24,27}, items_on_start[9]={1,2,3,8,8}, both[9]={8,7};
    assert(kz_nav_menu_button(0,free_start,9,8,7)==8);
    assert(kz_nav_menu_button(0,items_on_start,9,8,7)==7);                      // Shipped P3 and P4
    assert(kz_nav_menu_button(0,both,9,8,7)==0);                                // Nothing is taken in silence
    assert(kz_nav_menu_button(6,both,9,8,7)==6);
    assert(kz_nav_menu_button(0,free_start,9,0,0)==0);                          // Pad without a known layout
}
static KzNavBox box(int win, int item, float l, float t, float r, float b) {
    static unsigned char w[4];
    KzNavBox x={w+win,w+win,item,KZ_BOX_BUTTON,0,l,t,r,b};
    return x;
}
static void focus(void) {
    KzNavBox list[8];
    int n=0;
    for(int i=0;i<4;i++) list[n++]=box(0,i,100,100+i*10,200,109+i*10);
    list[n++]=box(1,0,10,200,90,210); list[n++]=box(1,1,95,200,200,210);
    assert(kz_nav_pick(list,n,list,KZ_UI_DOWN)==1);
    assert(kz_nav_pick(list,n,list+3,KZ_UI_DOWN)==5);
    assert(kz_nav_pick(list,n,list,KZ_UI_UP)==5);                               // Wraps inside its lane
    assert(kz_nav_pick(list,n,list+4,KZ_UI_RIGHT)==5 && kz_nav_pick(list,n,list+5,KZ_UI_LEFT)==4);
    assert(kz_nav_pick(list,n,list+1,KZ_UI_RIGHT)<0);                           // Nothing on this row
    assert(kz_nav_pick(list,1,list,KZ_UI_DOWN)<0 && kz_nav_pick(list,0,list,KZ_UI_DOWN)<0);
    assert(kz_nav_group(list,n,list[0].win,1)==4 && kz_nav_group(list,n,list[4].win,1)==0);
    assert(kz_nav_group(list,4,list[0].win,1)<0 && kz_nav_group(list,n,NULL,0)==0 && kz_nav_group(list,0,NULL,0)<0);
    KzNavBox gone=box(0,9,100,141,200,150);
    assert(kz_nav_near(list,n,&gone)==3);                                       // The option vanished: stay close
    // Every option of the screen can be reached from every other one.
    for(int from=0;from<n;from++) {
        unsigned seen=1u<<from;
        for(int loop=0;loop<n;loop++) for(int i=0;i<n;i++) if((seen>>i)&1) {
            for(int d=KZ_UI_UP;d<=KZ_UI_RIGHT;d++) { const int at=kz_nav_pick(list,n,list+i,d); if(at>=0) seen|=1u<<at; }
        }
        assert(seen==(1u<<n)-1);
    }
}
static void slide(void) {
    int v=0, steps=0;
    while(v<255) { const int next=kz_nav_slide(v,1); assert(next>v); v=next; steps++; }
    assert(steps==16 && kz_nav_slide(255,1)==255 && kz_nav_slide(0,-1)==0);
    while(v>0) { const int next=kz_nav_slide(v,-1); assert(next<v); v=next; }
    for(int i=0;i<256;i++) assert(kz_nav_slide(i,1)>=i && kz_nav_slide(i,-1)<=i);
}
int main(void) {
    edges(); repeat(); block(); sticks(); menu(); focus(); slide();
    puts("Interface actions, repeat, focus, Menu button and slider rules passed");
}
