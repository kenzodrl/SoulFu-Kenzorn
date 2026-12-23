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
            CHECK(fabsf(r.y-vy*.015f)<.01f);
            CHECK(23.f*r.scale<=vx*.24f+.001f);
            CHECK(15.f*r.scale<=vy*.24f+.001f);
            CHECK(r.x-7.5f*r.scale>=0 && r.x+7.5f*r.scale<=vx);
            CHECK(r.y>=0 && r.y+15.f*r.scale<=vy);
        }
    }
    const KzMiniMapLayout r=kz_minimap_layout(1280,720,533.333333f,300.f,6.f);
    CHECK(r.scale>4.7f && r.scale<4.9f && r.x>266.f && r.x<267.f);
    float x,y; kz_minimap_forward(0,&x,&y);CHECK(fabsf(x)<.001f && y>.999f);
    kz_minimap_forward(16384,&x,&y);CHECK(x<-.999f && fabsf(y)<.001f);
    kz_minimap_forward(32768,&x,&y);CHECK(fabsf(x)<.001f && y<-.999f);
    kz_minimap_forward(49152,&x,&y);CHECK(x>.999f && fabsf(y)<.001f);
    puts("compact split minimap geometry: ok");
    return 0;
}
