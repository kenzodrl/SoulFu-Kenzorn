#include <assert.h>
#include <math.h>
#include "../../source/minimap_core.h"
int main(void) {
    float x,y;
    const float cardinal[4][2]={{1,0},{0,1},{-1,0},{0,-1}};
    for(int i=0;i<4;i++){
        kz_minimap_actor_forward((unsigned short)(i*16384),&x,&y);
        assert(fabsf(x-cardinal[i][0])<.0001f && fabsf(y-cardinal[i][1])<.0001f);
    }
    return 0;
}
