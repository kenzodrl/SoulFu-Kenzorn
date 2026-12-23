// Rules of Split Screen that need no game: which layout, which pixels, which units.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "split_core.h"
#define CHECK(c) do { if(!(c)) { printf("line %d: %s\n",__LINE__,#c); return 1; } } while(0)

int main(void) {
    // Shared is the answer for a new profile, an old one and a damaged one.
    for(int v=0;v<256;v++) CHECK(kz_split_mode(v)==(v==1));
    for(int heroes=0;heroes<=4;heroes++) {
        CHECK(kz_split_views(0,heroes)==1);
        CHECK(kz_split_views(77,heroes)==1);
        CHECK(kz_split_views(1,heroes)==(heroes<2?1:heroes));   // One camera would fail here
    }
    static const int sizes[][2]={{1280,720},{1920,1080},{1920,1200},{1280,800},{1024,768},{1365,767},{641,481},{801,601}};
    for(unsigned s=0;s<sizeof sizes/sizeof *sizes;s++) for(int views=1;views<=4;views++) {
        const int w=sizes[s][0], h=sizes[s][1], cells=kz_split_cells(views);
        unsigned char *hit=calloc(w,h);
        CHECK(hit!=NULL);
        for(int c=0;c<cells;c++) {
            const KzRect r=kz_split_rect(c,views,w,h);
            CHECK(r.x>=0 && r.y>=0 && r.x+r.w<=w && r.y+r.h<=h);
            for(int y=r.y;y<r.y+r.h;y++) for(int x=r.x;x<r.x+r.w;x++) hit[y*w+x]++;
            const KzRect first=kz_split_rect(0,views,w,h);
            CHECK(abs(r.w-first.w)<=1 && abs(r.h-first.h)<=1);  // Nobody gets a larger view
            float vx,vy,fx,fy;
            kz_split_virtual(r,h,&vx,&vy);
            kz_split_frustum(r,&fx,&fy);
            CHECK(abs((int)(vx*r.h-vy*r.w))<2);                 // No stretching
            CHECK(abs((int)((fx*r.h-fy*r.w)*1000))<2);
            CHECK(kz_split_text(6.f,vx,vy,18.6f,33.f)>=5.9f || w<700);
        }
        for(int i=0;i<w*h;i++) CHECK(hit[i]==1);                // No hole and no overlap
        free(hit);
    }
    KzRect r=kz_split_rect(1,2,1280,720);
    CHECK(r.x==640 && r.y==0 && r.w==640 && r.h==720);          // P2 on the right
    r=kz_split_rect(2,3,1280,720);
    CHECK(r.x==0 && r.y==360 && r.w==640 && r.h==360);          // P3 below P1
    r=kz_split_rect(3,4,1281,721);
    CHECK(r.x==640 && r.y==360 && r.w==641 && r.h==361);        // P4 takes the odd pixel
    float vx,vy;
    kz_split_virtual(kz_split_rect(0,1,1280,720),720,&vx,&vy);
    CHECK(vy==300.f && (int)vx==533);                           // The classic screen
    CHECK(kz_split_fits(4,640,480) && !kz_split_fits(4,320,200));
    CHECK(kz_split_inside(kz_split_rect(1,2,1280,720),640,0) && !kz_split_inside(kz_split_rect(0,2,1280,720),640,0));
    puts("split screen geometry: ok");
    return 0;
}
