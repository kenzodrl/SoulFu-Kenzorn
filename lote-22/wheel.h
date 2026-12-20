// Transient input only. Each local player has at most one wheel, opened by
// a Tinker press and consumed by that same button's release. Nothing saved.
typedef struct {
    int open, actor, button, sector, direction, releasing;
    unsigned int pressed, step, release_frame;
    float mx,my;
} KzWheel;
static KzWheel kz_wheels[MAX_LOCAL_PLAYER];

// North is sector 1, clockwise. Retain a small angular margin to stop
// flicker on the boundary without moving the release point at rest.
static int kz_wheel_angle(float x,float y,int last) {
    float r=x*x+y*y;
    if(!isfinite(r) || r < .0625f) return 0;
    float t=atan2f(x,-y)*2.54647908947f;
    if(t<0)t+=16;
    float delta=fabsf(t-(last-1));
    if(last && (delta<.58f || delta>15.42f))return last;
    return 1+(((int)(t+.5f))&15);
}
static void kz_wheel_layout(int p,float *x,float *y,float *u) {
    int n=0,index=0;
    for(int k=0;k<MAX_LOCAL_PLAYER;k++)if(kz_wheels[k].open){
        if(k<p)index++;
        n++;
    }
    *x=virtual_x*.5f;*y=133.0f;*u=fminf(8.0f,virtual_x/29.0f);
    if(n>1){
        *x=virtual_x*((index&1)?.75f:.25f);
        *u=fminf(6.5f,virtual_x/58.0f);
        if(n>2){*y=index<2?66.5f:199.5f;*u=fminf(*u,3.98f);}
    }
}
// Query from the active character or status script. Read geometry from
// the same layout as the pointer test, including on widescreen displays.
static int kz_wheel_read(int id,int what) {
    for(int p=0;p<MAX_LOCAL_PLAYER;p++){
        KzWheel *w=kz_wheels+p;
        if(!w->open || w->actor!=id || local_player_character[p]!=id)continue;
        if(what==0)return w->sector;
        if(what==1){
            int result=w->sector;
            *w=(KzWheel){0};
            return result;
        }
        float x,y,u;
        kz_wheel_layout(p,&x,&y,&u);
        if(what==2)return (int)(x*1000);
        if(what==3)return (int)(y*1000);
        if(what==4)return (int)(u*600)-3600;
        if(what==5)return player_device_type[p]==PLAYER_DEVICE_KEYBOARD;
        if(what==6){
            int n=0;
            for(int k=0;k<MAX_LOCAL_PLAYER;k++)n+=kz_wheels[k].open;
            return n;
        }
    }
    return -1;
}
static int kz_wheel_pose(int a){
    return a==ACTION_SPECIAL_10 || a==ACTION_SPECIAL_11;
}
static void kz_wheel_clear(int p) {
    KzWheel *w=kz_wheels+p;
    if(w->open && w->actor<MAX_CHARACTER && main_character_on[w->actor]){
        unsigned char *c=main_character_data[w->actor];
        if(c[204]==3 && (c[242+w->button]==7 || kz_wheel_pose(c[65]))){
            c[198]&=~(17<<w->button);c[199]&=~(16<<w->button);
        }
        if(c[204]==3 && kz_wheel_pose(c[65])){
            c[65]=ACTION_SPECIAL_12;c[66]=ACTION_STAND;
        }
    }
    *w=(KzWheel){0};
}
// Undo the per-axis walk dead zone before measuring an angle. Otherwise
// a partially tilted stick collapses intermediate wedges into the axes.
// Keep zero components at zero, so small motion alone cannot start a craft.
static float kz_wheel_axis(float value) {
    if(!value)return 0.f;
    return (value*(32768.0f-JOY_TOLERANCE)+copysignf(JOY_TOLERANCE,value))/32768.0f;
}
static void kz_wheel_aim(int p,float dx,float dy,int keyboard) {
    KzWheel *w=kz_wheels+p;
    if(!keyboard){
        w->sector=kz_wheel_angle(kz_wheel_axis(dx),kz_wheel_axis(dy),w->sector);
        return;
    }
    // Do not select a recipe under a stale pointer. Take control when
    // the mouse moves. Left and right also reach all 16 items by key.
    if(mouse_x!=w->mx || mouse_y!=w->my){
        float x,y,u;
        kz_wheel_layout(p,&x,&y,&u);
        w->mx=mouse_x;w->my=mouse_y;
        w->sector=kz_wheel_angle((mouse_x-x)/(21*u),(mouse_y-y)/(21*u),w->sector);
    }
    int dir=dy>.5f?2:dy<-.5f?3:dx>.5f?1:dx<-.5f?-1:0;
    if(dir==2)w->sector=0;
    if(dir==3)w->sector=1;
    if(dir==1 || dir==-1){
        if(w->direction!=dir || (int)(main_game_frame-w->step)>=0){
            if(!w->sector)w->sector=dir>0?1:16;
            else w->sector=((w->sector-1+dir+16)&15)+1;
            w->step=main_game_frame+(w->direction==dir?9:22);
        }
    }
    w->direction=dir;
}
static int kz_wheel_input(int p,unsigned char *c){
    int id=local_player_character[p];
    KzWheel *w=kz_wheels+p;
    unsigned short mount,petrified;
    memcpy(&mount,c+164,2);memcpy(&petrified,c+42,2);
    if(c[204]==3 && (pause_active || player_device_inventory_toggle[p])){
        for(int b=0;b<4;b++)if(c[242+b]==7){
            player_device_button_pressed[p][b]=player_device_button_unpressed[p][b]=0;
        }
        kz_wheel_clear(p);return 0;
    }
    if(c[204]!=3 || !c[82] || mount<MAX_CHARACTER || petrified || !player_device_type[p]){
        kz_wheel_clear(p);return 0;
    }
    // Never retain a pending release past a simulation step. A rendered
    // frame with no simulation step can legitimately defer the callback.
    if(w->open && (w->actor!=id || c[242+w->button]!=7 ||
        (w->releasing && w->release_frame!=main_game_frame) ||
        (main_game_frame!=w->pressed && !kz_wheel_pose(c[65])))){
        kz_wheel_clear(p);return 0;
    }
    if(!w->open){
        if(c[65]!=ACTION_STAND && c[65]!=ACTION_WALK && c[65]!=ACTION_JUMP &&
           c[65]!=ACTION_DOUBLE && c[65]!=ACTION_SPECIAL_12)return 0;
        for(int b=0;b<4;b++){
            if(c[242+b]==7 && player_device_button_pressed[p][b]){
                *w=(KzWheel){.open=1,.actor=id,.button=b,.pressed=main_game_frame,.mx=mouse_x,.my=mouse_y};
                break;
            }
        }
    }
    if(!w->open)return 0;
    if(!w->releasing){
        kz_wheel_aim(p,player_device_xy[p][0],player_device_xy[p][1],
                     player_device_type[p]==PLAYER_DEVICE_KEYBOARD);
        w->releasing=player_device_button_unpressed[p][w->button]!=0;
        if(w->releasing)w->release_frame=main_game_frame;
    }
    return 1;
}
