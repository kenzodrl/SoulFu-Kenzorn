// Transient state only. There is one instance per local player.
#ifndef KZ_PRIEST_GESTURE_H
#define KZ_PRIEST_GESTURE_H
#include <math.h>
typedef struct {
    int actor, button, selected, hover, phase, direction, prayer;
    unsigned int pressed, repeat_at;
    float mouse_x, mouse_y;
} KzPriestGesture;
enum { KZ_PRIEST_IDLE, KZ_PRIEST_PENDING, KZ_PRIEST_OPEN };
enum { KZ_PRIEST_HOLD_FRAMES = 14 };
static inline void kz_priest_reset(KzPriestGesture *s) {
    *s = (KzPriestGesture){.actor=-1,.button=-1,.selected=1};
}
static inline void kz_priest_cancel(KzPriestGesture *s) {
    s->phase=KZ_PRIEST_IDLE; s->button=-1; s->hover=0; s->direction=0;
}
static inline void kz_priest_press(KzPriestGesture *s,int button,unsigned int now,float x,float y) {
    if(s->phase!=KZ_PRIEST_IDLE)return;
    s->phase=KZ_PRIEST_PENDING; s->button=button; s->pressed=now; s->hover=0;
    s->mouse_x=x; s->mouse_y=y; s->direction=0;
}
static inline void kz_priest_tick(KzPriestGesture *s,unsigned int now) {
    if(s->phase==KZ_PRIEST_PENDING && now-s->pressed>=KZ_PRIEST_HOLD_FRAMES)
        s->phase=KZ_PRIEST_OPEN;
}
static inline int kz_priest_sector(float x,float y,int last) {
    if(!isfinite(x) || !isfinite(y) || x*x+y*y<.09f)return 0;
    float t=atan2f(x,-y)*.95492965855f;
    if(t<0.f)t+=6.f;
    if(last){
        float d=fabsf(t-(float)(last-1));
        if(d<.57f || d>5.43f)return last;
    }
    return 1+((int)(t+.5f)%6);
}
static inline void kz_priest_keys(KzPriestGesture *s,float x,float y,unsigned int now) {
    int direction=y<-.55f?2:y>.55f?-2:x>.55f?1:x<-.55f?-1:0;
    if(direction==2 || direction==-2)
        s->hover=kz_priest_sector(x,y,s->hover);
    else if(direction && (direction!=s->direction || (int)(now-s->repeat_at)>=0)){
        int n=s->hover?s->hover:s->selected;
        s->hover=1+((n-1+direction+6)%6);
        s->repeat_at=now+(s->direction==direction?9:22);
    }
    s->direction=direction;
}
// A tap repeats the last Rite. Hold, aim and release casts that Rite directly.
// Center and locked sectors cancel without changing the last Rite.
static inline int kz_priest_release(KzPriestGesture *s,unsigned int now,unsigned int unlocked) {
    int result=0;
    kz_priest_tick(s,now);
    if(s->phase==KZ_PRIEST_OPEN){
        if(s->hover>=1 && s->hover<=6 && (unlocked&(1u<<(s->hover-1))))
            result=s->selected=s->hover;
    } else if(s->phase==KZ_PRIEST_PENDING && s->selected>=1 && s->selected<=6 &&
              (unlocked&(1u<<(s->selected-1)))) result=s->selected;
    kz_priest_cancel(s);
    return result;
}
#endif
