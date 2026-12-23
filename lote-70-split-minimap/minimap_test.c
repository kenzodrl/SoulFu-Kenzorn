#include <stdio.h>
#include <math.h>
#include "minimap_core.h"
#define CHECK(c) do { if(!(c)) { printf("line %d: %s\n",__LINE__,#c); return 1; } } while(0)
int main(void) {
    const int sizes[][2]={{300,120},{640,480},{641,481},{1280,720},{1365,767},{1920,1080},{3440,1440},{600,1200}};
    for(unsigned i=0;i<sizeof sizes/sizeof *sizes;i++) {
        const int w=sizes[i][0],h=sizes[i][1];
        const float vy=300.f, vx=vy*w/h;
        for(int wanted=2;wanted<=10;wanted++) {
            const KzMiniMapLayout r=kz_minimap_layout(w,h,vx,vy,wanted);
            CHECK(r.scale>0 && r.scale<=wanted);
            CHECK(fabsf(r.x*w/vx-(w/2))<.01f);
            CHECK(fabsf((r.y+8.25f*r.scale)*h/vy-(h/2))<.01f);
            CHECK(15.f*r.scale<=vx*.24f+.001f);
            CHECK(16.5f*r.scale<=vy*.22f+.001f);
            CHECK(r.x-7.5f*r.scale>=0 && r.x+7.5f*r.scale<=vx);
            CHECK(r.y>=0 && r.y+16.5f*r.scale<=vy);
        }
    }
    const KzMiniMapLayout r=kz_minimap_layout(1280,720,533.333333f,300.f,6.f);
    CHECK(r.scale==4.f && r.x>266.f && r.x<267.f);
    puts("compact split minimap geometry: ok");
    return 0;
}
