// Shared automap overlay placement: no GL, independent of hero count or IDs.
#ifndef KZ_MINIMAP_CORE_H
#define KZ_MINIMAP_CORE_H
#include <math.h>
typedef struct { float x,y,scale; } KzMiniMapLayout;
static KzMiniMapLayout kz_minimap_layout(int drawable_w,int drawable_h,float full_x,float full_y,float wanted) {
    // Frameless map at top center; allow 24% of full height and leave
    // separate room for labelled camera arrows at the sides.
    (void)drawable_h;
    float scale=full_y*.24f/15.f;
    const float narrow=full_x*.24f/23.f;
    if(narrow<scale) scale=narrow;
    if(wanted<scale) scale=wanted;
    KzMiniMapLayout r={(drawable_w/2)*full_x/drawable_w,0.f,scale};
    return r;
}
// Native view rotation is camera BEHIND the player. With north up, forward
// has world (-sin,-cos); screen Y is inverted.
static void kz_minimap_forward(unsigned short turn,float *x,float *y) {
    const float a=turn*6.283185307179586f/65536.f;
    *x=-sinf(a);*y=cosf(a);
}
// Character facing comes from atan2(world_y,world_x), not camera rotation.
static void kz_minimap_actor_forward(unsigned short turn,float *x,float *y) {
    const float a=turn*6.283185307179586f/65536.f;
    *x=cosf(a);*y=sinf(a);
}
#endif
