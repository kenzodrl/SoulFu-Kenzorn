// Native adapter for a remappable equipped Rite skill (item registry ID 5).
#include "kz_priest_gesture.h"
#define KZ_PRIEST_RITE 5
#define KZ_PRIEST_CLASS 2
static KzPriestGesture kz_priest_state[MAX_LOCAL_PLAYER];
static int kz_priest_room[MAX_LOCAL_PLAYER];
static int kz_priest_init[MAX_LOCAL_PLAYER];
static int kz_priest_casting[MAX_LOCAL_PLAYER];
static int kz_priest_cooling[MAX_LOCAL_PLAYER];
static unsigned int kz_priest_last_cast[MAX_LOCAL_PLAYER];
static int kz_priest_area_cast[MAX_LOCAL_PLAYER];
static unsigned int kz_priest_last_area[MAX_LOCAL_PLAYER];

static unsigned int kz_priest_unlocked(const unsigned char *c) {
    unsigned int slots=1u|2u; // Holy Bolt and Sanctuary at creation.
    if(c[73]>=2 && c[88]>=10)slots|=4u;
    if(c[73]>=3)slots|=8u;
    if(c[73]>=5)slots|=16u;
    if(c[73]>=8 && c[88]>=35)slots|=32u;
    return slots;
}
static void kz_priest_layout(int p,float *x,float *y,float *u) {
    *u=fminf(kz_split_view(p) && virtual_y<250.f?4.4f:3.06f,virtual_x/76.f);
    *x=(p&1)?virtual_x-17.f*(*u):17.f*(*u);
    *y=p<2 || kz_split_view(p)?84.f:182.f;
}
static int kz_priest_read(int id,int what) {
    for(int p=0;p<MAX_LOCAL_PLAYER;p++){
        KzPriestGesture *s=kz_priest_state+p;
        if(!kz_priest_init[p] || s->actor!=id || local_player_character[p]!=id ||
           !main_character_on[id] || kz_priest_room[p]!=map_current_room)
            continue;
        if(what==6)return kz_priest_casting[p];
        if(what==7)return kz_priest_unlocked(main_character_data[id]);
        if(what==8)return !kz_priest_area_cast[p] || main_game_frame-kz_priest_last_area[p]>=360u;
        KzAim *aim=kz_aims+p;
        if(what>=9 && what<=13){
            if(!aim->kind || aim->kind!=kz_priest_casting[p] || !kz_aim_live(p,id))return -1;
            const unsigned char *a=main_character_data[id];
            float x=kz_tame_float(a)+aim->dx,y=kz_tame_float(a+4)+aim->dy;
            if(what==9)return kz_tame_alive(aim->target)?aim->target.slot:MAX_CHARACTER;
            if(what==10)return (int)(x*1000.f);
            if(what==11)return (int)(y*1000.f);
            if(what==12)return (int)(room_heightmap_height_slow(roombuffer,x,y)*1000.f);
            return 1; // explicit targeting cast, never fallback on invalid target
        }
        if(s->phase!=KZ_PRIEST_OPEN)return -1;
        if(what==0)return s->hover;
        if(what==1)return s->selected;
        float x,y,u;
        kz_priest_layout(p,&x,&y,&u);
        if(what==2)return (int)(x*1000.f);
        if(what==3)return (int)(y*1000.f);
        if(what==4)return (int)(u*600.f)-3600;
    }
    return -1;
}
// Borrow the original Pray pose only. Never call IPRAY (healing, faith, virtues).
static void kz_priest_end_pose(KzPriestGesture *s,unsigned char *c) {
    if(s->prayer && c && c[82] && c[204]==KZ_PRIEST_CLASS && c[65]==ACTION_SPECIAL_1)
        c[65]=c[66]=ACTION_STAND;
    s->prayer=0;
}
static void kz_priest_abort(int p) {
    KzPriestGesture *s=kz_priest_state+p;
    const int id=s->actor;
    kz_priest_end_pose(s,id>=0 && id<MAX_CHARACTER && main_character_on[id] ?
        main_character_data[id]:NULL);
    kz_priest_cancel(s);
    if(kz_aims[p].kind && kz_aims[p].kind!=KZ_AIM_TAME)kz_aim_clear(p);
}
static void kz_priest_sync(int p,int id,int live) {
    KzPriestGesture *s=kz_priest_state+p;
    if(!live || !kz_priest_init[p] || s->actor!=id){
        if(kz_priest_init[p])kz_priest_abort(p);
        kz_priest_reset(s); s->actor=id; kz_priest_init[p]=live; kz_priest_cooling[p]=0; kz_priest_area_cast[p]=0;
    } else if(kz_priest_room[p]!=map_current_room) kz_priest_abort(p);
    kz_priest_room[p]=map_current_room;
}
static float kz_priest_aim_range(int n) {
    return n==1?18.f:n==5?8.f:n==6?5.5f:6.f;
}
static int kz_priest_aim_ground(int n){return n==2 || n==6;}
static int kz_priest_cursor_filter(unsigned p,KzTameIdentity actor,KzTameIdentity target,int n) {
    if(kz_priest_aim_ground(n) || !kz_tame_alive(actor) || !kz_tame_alive(target))return 0;
    const unsigned char *a=main_character_data[actor.slot],*b=main_character_data[target.slot];
    float r=kz_priest_aim_range(n);
    if((b[104]&MORE_FLAG_DOOR) || b[79]<64 || kz_tame_range_sq(a,b)>r*r ||
       fabsf(kz_tame_float(b+8)-kz_tame_float(a+8))>(n==1?6.f:3.f))return 0;
    if(!kz_aim_visible(a,kz_tame_float(b),kz_tame_float(b+4),kz_tame_float(b+8)))return 0;
    if(n==1)return a[78]!=b[78] && b[78]!=TEAM_NEUTRAL;
    if(b[78]!=a[78] || b[78]==TEAM_NEUTRAL)return 0;
    return n!=4 || kz_tame_u16(b+40)>0;
}
static void kz_priest_cast(int p,unsigned char *c,int n) {
    if(!item_type_script[KZ_PRIEST_RITE] ||
       (kz_priest_cooling[p] && main_game_frame-kz_priest_last_cast[p]<16u))return;
    const int mana=c[85];
    kz_priest_casting[p]=n;
    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,c);
    kz_priest_casting[p]=0;
    if(c[85]<mana){
        kz_priest_last_cast[p]=main_game_frame;kz_priest_cooling[p]=1;
        if(n==6){kz_priest_last_area[p]=main_game_frame;kz_priest_area_cast[p]=1;}
    }
}
static int kz_priest_input(int p,unsigned char *c) {
    KzPriestGesture *s=kz_priest_state+p;
    unsigned short mount,petrified;
    memcpy(&mount,c+164,2); memcpy(&petrified,c+42,2);
    if(c[204]!=KZ_PRIEST_CLASS || !c[82])return 0;
    const int eligible=!pause_active && !player_device_inventory_toggle[p] &&
        player_device_type[p] && mount>=MAX_CHARACTER && !petrified &&
        (c[65]==ACTION_STAND || c[65]==ACTION_WALK || c[65]==ACTION_JUMP || c[65]==ACTION_DOUBLE ||
         (s->prayer && c[65]==ACTION_SPECIAL_1));
    if(!eligible || (s->phase!=KZ_PRIEST_IDLE && kz_item_get(c,KZ_LEFT+s->button)!=KZ_PRIEST_RITE))
        kz_priest_abort(p);
    KzAim *aim=kz_aims+p;
    if(aim->kind && aim->kind!=KZ_AIM_TAME){
        if(!eligible || !kz_aim_live(p,s->actor) || aim->button<0 || aim->button>=4 ||
           kz_item_get(c,KZ_LEFT+aim->button)!=KZ_PRIEST_RITE){
            kz_aim_clear(p);return 0;
        }
        const int button=aim->button, n=aim->kind;
        int pressed=player_device_button_pressed[p][button];
        int released=player_device_button_unpressed[p][button];
        int cancel=0;
        for(int b=0;b<4;b++){
            if(b!=button && player_device_button_pressed[p][b])cancel=1;
            player_device_button_pressed[p][b]=player_device_button_unpressed[p][b]=0;
        }
        if(cancel){kz_aim_clear(p);return 1;}
        if(pressed)aim->confirm=1;
        int valid=kz_aim_tick(p,s->actor,kz_priest_aim_range(n),kz_priest_cursor_filter,kz_priest_aim_ground(n));
        if(released && aim->confirm){
            if(valid)kz_priest_cast(p,c,n);
            else message_add("No valid target.",NULL,0);
            kz_aim_clear(p);
        }
        return 1;
    }
    for(int b=0;b<4;b++)if(kz_item_get(c,KZ_LEFT+b)==KZ_PRIEST_RITE){
        if(eligible && player_device_button_pressed[p][b])
            kz_priest_press(s,b,main_game_frame,mouse_x,mouse_y);
        player_device_button_pressed[p][b]=0;
    }
    const int was_open=s->phase==KZ_PRIEST_OPEN;
    kz_priest_tick(s,main_game_frame);
    const int open=s->phase==KZ_PRIEST_OPEN;
    if(open && !was_open && (c[65]==ACTION_WALK || c[65]==ACTION_STAND)){
        s->prayer=1;
        c[65]=ACTION_SPECIAL_1;
        c[66]=ACTION_STAND;
    }
    if(open){
        float dx=player_device_xy[p][0],dy=player_device_xy[p][1];
        if(player_device_type[p]==PLAYER_DEVICE_KEYBOARD){
            if(mouse_x!=s->mouse_x || mouse_y!=s->mouse_y){
                float x,y,u;
                kz_priest_layout(p,&x,&y,&u);
                s->hover=kz_priest_sector((mouse_x-x)/(9.f*u),(mouse_y-y)/(9.f*u),s->hover);
                s->mouse_x=mouse_x; s->mouse_y=mouse_y;
            }
            kz_priest_keys(s,dx,dy,main_game_frame);
        } else s->hover=kz_priest_sector(dx,dy,s->hover);
    }
    for(int b=0;b<4;b++)if(kz_item_get(c,KZ_LEFT+b)==KZ_PRIEST_RITE && player_device_button_unpressed[p][b]){
        player_device_button_unpressed[p][b]=0;
        if(s->phase!=KZ_PRIEST_IDLE && s->button==b){
            int locked=s->phase==KZ_PRIEST_OPEN && s->hover>0 &&
                !(kz_priest_unlocked(c)&(1u<<(s->hover-1)));
            kz_priest_end_pose(s,c);
            int n=kz_priest_release(s,main_game_frame,kz_priest_unlocked(c));
            if(locked){
                kz_priest_casting[p]=-1;
                if(item_type_script[KZ_PRIEST_RITE])
                    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,c);
                kz_priest_casting[p]=0;
            }
            if(n){
                int cost=(n==1 || n==4)?1:n==6?4:2;
                if(c[85]<cost || (n==6 && kz_priest_area_cast[p] && main_game_frame-kz_priest_last_area[p]<360u)){
                    kz_priest_cast(p,c,n); // existing no-mana/recharge feedback, never a valid cast
                } else {
                    kz_aim_start(p,s->actor,b,n);
                    message_add("Aim, then press Rite to cast. Other action cancels.",NULL,0);
                }
            }
        }
    }
    return open || (kz_aims[p].kind && kz_aims[p].kind!=KZ_AIM_TAME);
}
