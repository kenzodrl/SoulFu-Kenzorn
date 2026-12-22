// Interface actions, press edges, direction repeat and focus geometry.
// No SDL and no engine globals: nav_test.c builds this file by itself.
#ifndef KZ_NAV_CORE_H
#define KZ_NAV_CORE_H
#include <string.h>
#include <math.h>

enum {
    KZ_UI_UP, KZ_UI_DOWN, KZ_UI_LEFT, KZ_UI_RIGHT,
    KZ_UI_CONFIRM, KZ_UI_BACK, KZ_UI_MENU, KZ_UI_PREV, KZ_UI_NEXT,
    KZ_UI_DEL, KZ_UI_ALT, KZ_UI_ACTIONS
};
#define KZ_UI_BIT(a) (1u<<(a))
#define KZ_UI_DIRS (KZ_UI_BIT(KZ_UI_UP)|KZ_UI_BIT(KZ_UI_DOWN)|KZ_UI_BIT(KZ_UI_LEFT)|KZ_UI_BIT(KZ_UI_RIGHT))
#define KZ_UI_WAIT 380      // Milliseconds before a held direction repeats
#define KZ_UI_RATE 130      // Milliseconds between repeats

typedef struct {
    unsigned held;          // Physical state on the previous frame
    unsigned block;         // Held while a screen changed: ignored until released
    unsigned next;          // Time of the next repeat
} KzNavSource;

// A diagonal is one direction only. The one already held wins.
static unsigned kz_nav_one_way(unsigned dirs, unsigned before) {
    dirs&=KZ_UI_DIRS;
    if((dirs & (dirs-1)) == 0) return dirs;
    if(dirs & before) dirs&=before;
    return dirs & (0u-dirs);
}

// Returns the actions that fire on this frame. pressed holds the presses seen
// since the last frame, so a tap shorter than one frame is not lost.
static unsigned kz_nav_step(KzNavSource *s, unsigned held, unsigned pressed, unsigned now) {
    held=(held & ~KZ_UI_DIRS) | kz_nav_one_way(held,s->held);
    pressed=(pressed & ~KZ_UI_DIRS) | kz_nav_one_way(pressed,0);
    s->block&=held;
    unsigned fire=(pressed | (held & ~s->held)) & ~s->block;
    const unsigned dir=held & KZ_UI_DIRS & ~s->block;
    if(dir && dir==(s->held & KZ_UI_DIRS) && !(pressed & KZ_UI_DIRS)) {
        if((int)(now-s->next)>=0) { fire|=dir; s->next=now+KZ_UI_RATE; }
    } else if(dir) s->next=now+KZ_UI_WAIT;
    s->held=held;
    return fire;
}

// Everything held now belongs to the previous screen.
static void kz_nav_block(KzNavSource *s) { s->block|=s->held; }

// Stick to direction, with separate engage and release limits.
static unsigned kz_nav_stick(float x, float y, unsigned before) {
    static const float on=.55f, off=.35f;
    unsigned d=0;
    if(-y>((before&KZ_UI_BIT(KZ_UI_UP))?off:on)) d|=KZ_UI_BIT(KZ_UI_UP);
    if( y>((before&KZ_UI_BIT(KZ_UI_DOWN))?off:on)) d|=KZ_UI_BIT(KZ_UI_DOWN);
    if(-x>((before&KZ_UI_BIT(KZ_UI_LEFT))?off:on)) d|=KZ_UI_BIT(KZ_UI_LEFT);
    if( x>((before&KZ_UI_BIT(KZ_UI_RIGHT))?off:on)) d|=KZ_UI_BIT(KZ_UI_RIGHT);
    if((d & (d-1)) && !(d & before)) {
        // First push on a diagonal follows the longer axis.
        const unsigned v=KZ_UI_BIT(KZ_UI_UP)|KZ_UI_BIT(KZ_UI_DOWN);
        d=fabsf(y)>=fabsf(x) ? d&v : d&~v;
    }
    return d;
}

// Menu button of one pad. A saved choice wins. Otherwise Start, then
// Back/View, and only when no other action of that player already uses it.
static int kz_nav_menu_button(int saved, const unsigned short *used, int count, int start, int select) {
    if(saved) return saved;
    const int option[2]={start,select};
    for(int o=0;o<2;o++) {
        int taken=!option[o];
        for(int i=0;i<count;i++) if(used[i]==option[o]) taken=1;
        if(!taken) return option[o];
    }
    return 0;
}

enum { KZ_BOX_BUTTON, KZ_BOX_LIST, KZ_BOX_SLIDER, KZ_BOX_SCROLL, KZ_BOX_TEXT };
typedef struct {
    const unsigned char *win;
    const unsigned char *script;    // A closed window's slot can be reused by another screen
    int item, kind, prefer;
    float l,t,r,b;
} KzNavBox;

static float kz_nav_gap(float a0, float a1, float b0, float b1) {
    return b0>a1 ? b0-a1 : a0>b1 ? a0-b1 : 0.f;
}

static int kz_nav_same(const KzNavBox *a, const KzNavBox *b, float slack) {
    return a->win==b->win && a->script==b->script && a->kind==b->kind &&
           fabsf((a->l+a->r)-(b->l+b->r))<2*slack && fabsf((a->t+a->b)-(b->t+b->b))<2*slack;
}

// Next box in one direction. Rows and columns are preferred over diagonals.
// At the edge of the screen the selection wraps to the far side of its lane.
static int kz_nav_pick(const KzNavBox *list, int n, const KzNavBox *from, int dir) {
    const int vertical=dir==KZ_UI_UP || dir==KZ_UI_DOWN;
    const float sign=(dir==KZ_UI_UP || dir==KZ_UI_LEFT) ? -1.f : 1.f;
    const float cx=(from->l+from->r)*.5f, cy=(from->t+from->b)*.5f;
    int best=-1;
    float score=1e9f;
    for(int pass=0;pass<2 && best<0;pass++) for(int i=0;i<n;i++) {
        const KzNavBox *q=list+i;
        if(kz_nav_same(q,from,.5f)) continue;
        const float qx=(q->l+q->r)*.5f, qy=(q->t+q->b)*.5f;
        const float ahead=sign*(vertical ? qy-cy : qx-cx);
        const float side=vertical ? kz_nav_gap(from->l,from->r,q->l,q->r) : kz_nav_gap(from->t,from->b,q->t,q->b);
        const float drift=vertical ? fabsf(q->l-from->l) : fabsf(qy-cy);
        float cost;
        if(!pass) {
            const float half=vertical ? (from->b-from->t)*.5f : (from->r-from->l)*.5f;
            if(ahead<=half*.6f) continue;
            const float gap=vertical ? kz_nav_gap(from->t,from->b,q->t,q->b) : kz_nav_gap(from->l,from->r,q->l,q->r);
            cost=gap+side*3.f+drift*.05f;
            if(!vertical && side>0) continue;       // Left and right stay on the row
        } else {
            if(side>0 || ahead>=0) continue;        // Wrap inside the same lane only
            cost=ahead+drift*.05f;
        }
        if(cost<score) { score=cost; best=i; }
    }
    return best;
}

// A focused box vanished. Prefer its own window, then distance.
static int kz_nav_near(const KzNavBox *list, int n, const KzNavBox *from) {
    int best=-1;
    float score=1e9f;
    for(int i=0;i<n;i++) {
        const float dx=(list[i].l+list[i].r-from->l-from->r)*.5f, dy=(list[i].t+list[i].b-from->t-from->b)*.5f;
        const float cost=sqrtf(dx*dx+dy*dy)+(list[i].win==from->win?0.f:1000.f)+(list[i].kind==from->kind?0.f:2.f);
        if(cost<score) { score=cost; best=i; }
    }
    return best;
}

// First option of the next or previous window, in reading order.
// With step 0 and no window given, the first option of the screen.
static int kz_nav_group(const KzNavBox *list, int n, const unsigned char *from, int step) {
    const unsigned char *win[16];
    float key[16];
    int count=0, here=0;
    for(int i=0;i<n;i++) {
        int k=0;
        while(k<count && win[k]!=list[i].win) k++;
        const float at=floorf(list[i].t/60.f)*1000.f+list[i].l;
        if(k==count) {
            if(count==16) continue;
            win[count]=list[i].win; key[count++]=at;
        } else if(at<key[k]) key[k]=at;
    }
    if(!count || (step && count<2)) return -1;
    for(int a=1;a<count;a++) for(int b=a;b>0 && key[b]<key[b-1];b--) {
        const unsigned char *w=win[b]; win[b]=win[b-1]; win[b-1]=w;
        const float t=key[b]; key[b]=key[b-1]; key[b-1]=t;
    }
    for(int k=0;k<count;k++) if(win[k]==from) here=k;
    here=(here+step+count)%count;
    int best=-1;
    for(int i=0;i<n;i++) if(list[i].win==win[here] &&
        (best<0 || list[i].t<list[best].t-.5f || (fabsf(list[i].t-list[best].t)<=.5f && list[i].l<list[best].l))) best=i;
    return best;
}

// Slider positions stay on a grid of sixteenths and reach both ends.
static int kz_nav_slide(int value, int steps) {
    int at=(value+8)/16+steps;
    at=at<0 ? 0 : at>16 ? 16 : at;
    return at==16 ? 255 : at*16;
}
#endif
