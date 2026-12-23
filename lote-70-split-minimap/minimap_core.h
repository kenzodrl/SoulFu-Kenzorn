// Shared automap overlay placement: no GL, independent of hero count or IDs.
#ifndef KZ_MINIMAP_CORE_H
#define KZ_MINIMAP_CORE_H
typedef struct { float x,y,scale; } KzMiniMapLayout;

// The map has a title and a 15x15-unit square body beginning at y+1.5.
static KzMiniMapLayout kz_minimap_layout(int drawable_w, int drawable_h,
                                       float full_x, float full_y, float wanted)
{
    // 22% of full height including title; narrow windows also limit the width.
    // This leaves only ~7% of each viewport at the central divider in 16:9.
    float scale=full_y*.22f/16.5f;
    const float narrow=full_x*.24f/15.f;
    if(narrow<scale) scale=narrow;
    if(wanted<scale) scale=wanted;
    KzMiniMapLayout r={
        (drawable_w/2)*full_x/drawable_w,
        (drawable_h/2)*full_y/drawable_h-8.25f*scale,
        scale
    };
    return r;
}
#endif
