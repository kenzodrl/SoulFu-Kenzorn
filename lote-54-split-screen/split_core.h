// Split Screen geometry. No engine or OpenGL here, so split_test.c can check it alone.
#ifndef KZ_SPLIT_CORE_H
#define KZ_SPLIT_CORE_H

// CONFIG.DAT byte. It was 0 and unused in every earlier version.
enum { KZ_SPLIT_BYTE=103 };
enum { KZ_CAMERA_SHARED=0, KZ_CAMERA_SPLIT=1 };
enum { KZ_SPLIT_MIN_W=150, KZ_SPLIT_MIN_H=120 };        // Smaller than this no panel can be read

typedef struct { int x,y,w,h; } KzRect;                 // Pixels from the top left corner

// Anything but the one known value is the classic camera.
static int kz_split_mode(int saved) { return saved==KZ_CAMERA_SPLIT ? KZ_CAMERA_SPLIT : KZ_CAMERA_SHARED; }

// One hero always has the whole window.
static int kz_split_views(int saved,int heroes) {
    return kz_split_mode(saved)==KZ_CAMERA_SPLIT && heroes>=2 && heroes<=4 ? heroes : 1;
}
static int kz_split_cells(int views) { return views<2 ? 1 : views==2 ? 2 : 4; }

// Cells cover every pixel once, also when the size is odd. Cell 3 of three views stays empty.
static KzRect kz_split_rect(int cell,int views,int w,int h) {
    KzRect r={0,0,w,h};
    const int cells=kz_split_cells(views);
    if(cells>1) {
        const int half=w/2;
        r.x=cell&1 ? half : 0;
        r.w=cell&1 ? w-half : half;
    }
    if(cells>2) {
        const int half=h/2;
        r.y=cell&2 ? half : 0;
        r.h=cell&2 ? h-half : half;
    }
    return r;
}
static int kz_split_fits(int views,int w,int h) {
    for(int i=0;i<kz_split_cells(views);i++) {
        const KzRect r=kz_split_rect(i,views,w,h);
        if(r.w<KZ_SPLIT_MIN_W || r.h<KZ_SPLIT_MIN_H) return 0;
    }
    return 1;
}
static int kz_split_inside(KzRect r,float x,float y) { return x>=r.x && y>=r.y && x<r.x+r.w && y<r.y+r.h; }

// Interface units of one view. The full window is 300 units high. A view of half
// that height has 200, so its letters keep three quarters of their usual size.
static void kz_split_virtual(KzRect r,int full_h,float *x,float *y) {
    const float part=(float)r.h/full_h;
    *y=part<.75f ? 400.f*part : 300.f;
    *x=*y*r.w/r.h;
}
// Half sizes of the near plane. Same vertical angle as the full window. A view taller
// than wide opens a little, or the hero would see almost nothing to the sides.
static void kz_split_frustum(KzRect r,float *x,float *y) {
    const float shape=(float)r.w/r.h;
    float open=1.1f/shape;
    open=open<1.f ? 1.f : open>1.25f ? 1.25f : open;
    *y=.3f*open;
    *x=*y*shape;
}
// Largest text that keeps an inventory of 17 columns and its shop inside the view.
static float kz_split_text(float wanted,float x,float y,float columns,float rows) {
    const float a=x/columns, b=y/rows, most=a<b ? a : b;
    return wanted<most ? wanted : most;
}
#endif
