// Optional Split Screen. Included by input.c, before kz_nav.h.
//
// One simulation, up to four pictures. The ticks run once, as always. Afterwards
// kz_split_draw() lets main_loop() draw the same room again for each hero.
//
// The engine keeps one camera in globals. In Split Screen those globals still hold
// the shared camera at all times, and it keeps following the group unseen. That is
// what sound, saves, the map and door scripts read, and why going back to Shared does
// not jump. The camera of a hero is only loaded for a moment, between an _in and
// an _out: to draw the view, to read that hero's controls or to run their window.
//
// With the option off, or one hero, every function here returns at once.
#include "split_core.h"
#include "minimap_core.h"

void message_add(char* message_text, char* speaker_name, unsigned char sanitize);
extern unsigned short map_current_room;

typedef struct {
    unsigned char on;
    KzRect px;                                          // Place in the window
    float virtual_x, virtual_y, frustum_x, frustum_y;
    unsigned short rotation[2];
    int rotation_add[2];
    float distance, to_distance, target[3], camera[3], side[2];
    unsigned short id;                                  // Hero that it follows
    unsigned generation;
} KzView;

static struct {
    KzView view[MAX_LOCAL_PLAYER];                      // By player slot, also when slots are not contiguous
    int active, count, order[MAX_LOCAL_PLAYER];         // Players with a view, first cell first
    int roster, wide, high;                             // What the layout was made for
    unsigned stamp;                                     // Changes with the layout
    int failed, wanted;                                 // The graphics refused. The setting stays
    const char *notice;                                 // Said on the screen for a few seconds
    int notice_left;
    int drawing, ui, mouse, drag;                       // Player whose view is in use now, or -1
    // A native item drag is a full-screen overlay, not part of its clipped origin view.
    int drag_item, drag_reported, drag_drawn, drop_age, drop_used;
    float drag_size;
    struct { const unsigned char *win; int slot; float l,t,r,b; } hover, last_hover, drop;
    int running;                                        // Window that is being drawn
    int check, fault;                                   // fault is only set by the test driver
    struct {                                            // Shared camera while a view is drawn
        unsigned short rotation[2]; int rotation_add[2];
        float distance, to_distance, target[3], camera[3];
        float virtual_x, virtual_y, mouse_x, mouse_y, mouse_last_x, mouse_last_y;
        unsigned short last_item;
    } shared;
    struct { float virtual_x, virtual_y, mouse_x, mouse_y, last_x, last_y, side[2], matrix[16]; } was;
    struct { int depth; float to_distance; int rotation_add[2]; } cam;
    struct {
        const unsigned char *script;
        unsigned char inside, asked, placed, state, before;     // placed: x and y below come from the shared screen
        signed char owner;
        unsigned stamp;
        float x, y;
        int map_width, map_height;
    } window[MAX_WINDOW];
    struct { unsigned short id; unsigned char alpha; } faded[MAX_CHARACTER];
    int fades;
    unsigned mark[MAX_PARTICLE];                        // Tick in which an aiming ring was made, plus one
    unsigned short hidden[MAX_PARTICLE];
    int hides;
} kz_split={.drawing=-1,.ui=-1,.mouse=-1,.drag=-1};

static KzView *kz_split_view(int player) {
    return kz_split.active && player>=0 && player<MAX_LOCAL_PLAYER && kz_split.view[player].on ? kz_split.view+player : NULL;
}
static unsigned char *kz_split_hero(int player) {
    const int id=local_player_character[player];
    return id<MAX_CHARACTER && main_character_on[id] ? main_character_data[id] : NULL;
}
static int kz_split_player_of(int character) {
    for(int p=0;p<MAX_LOCAL_PLAYER;p++) if(character<MAX_CHARACTER && local_player_character[p]==character) return p;
    return -1;
}
static int kz_split_saved(void) {
    unsigned char *entry=sdf_find_filetype("CONFIG",SDF_FILE_IS_DAT);
    return entry ? ((unsigned char*)sdf_index_get_data(entry))[KZ_SPLIT_BYTE] : KZ_CAMERA_SHARED;
}

static void kz_split_refuse(const char *why) {
    kz_split.failed=1;
    kz_split.notice=why;
    kz_split.notice_left=60*6;
    message_add((char*)why,NULL,FALSE);
}

// ----------------------------------------------------------------- camera ----
// The same steps as display_camera_position(), for one hero instead of the group.
static void kz_split_follow(int player, int frames, float weight, float z_weight) {
    KzView *v=kz_split.view+player;
    const unsigned char *hero=kz_split_hero(player);
    if(hero) {
        // A defeated hero leaves a free slot, and a monster may take it. The camera waits where it was.
        const unsigned short id=local_player_character[player];
        if(id==v->id && kz_tame_generation[id]!=v->generation && hero[78]!=TEAM_GOOD &&
           strncmp(main_character_script_name[id],"CPLAYER",7)) hero=NULL;
        else { v->id=id; v->generation=kz_tame_generation[id]; }
    }
    float to[3]={v->target[X],v->target[Y],v->target[Z]}, extra=0.f;
    if(hero) {
        unsigned short mount;
        memcpy(to,hero,sizeof to);
        to[Z]+=4.f;
        memcpy(&mount,hero+164,2);
        if(mount<MAX_CHARACTER) extra=20.f;
    }
    for(int i=0;i<=frames;i++) {
        v->target[X]=v->target[X]*weight+to[X]*(1.f-weight);
        v->target[Y]=v->target[Y]*weight+to[Y]*(1.f-weight);
        v->target[Z]=v->target[Z]*z_weight+to[Z]*(1.f-z_weight);
        v->distance=v->distance*.90f+v->to_distance*.05f+(v->distance+extra)*.05f;
        v->to_distance=v->to_distance*.99f+35.f*.01f;
        for(int a=0;a<2;a++) {
            v->rotation[a]+=v->rotation_add[a]>>4;
            v->rotation_add[a]-=v->rotation_add[a]>>4;
        }
    }
    if((signed short)v->rotation[Y]<MIN_CAMERA_Y) v->rotation[Y]=MIN_CAMERA_Y;
    if(v->rotation[Y]>MAX_CAMERA_Y) v->rotation[Y]=MAX_CAMERA_Y;
    for(int a=0;a<3;a++) v->target[a]+=kz_split_shake[a];
    const float turn=v->rotation[X]*2*PI/65536.f, tilt=v->rotation[Y]*2*PI/65536.f;
    v->camera[X]=v->target[X]+sinf(turn)*cosf(tilt)*v->distance;
    v->camera[Y]=v->target[Y]+cosf(turn)*cosf(tilt)*v->distance;
    v->camera[Z]=v->target[Z]+sinf(tilt)*v->distance;
}
// SYS_CAMERARESET: the party is in another place now.
static void kz_split_reset(void) {
    if(!kz_split.active) return;
    for(int n=0;n<kz_split.count;n++) {
        KzView *v=kz_split.view+kz_split.order[n];
        v->target[X]=v->target[Y]=0.f; v->target[Z]=5.f;
        kz_split_follow(kz_split.order[n],1,0.f,0.f);
    }
}
// A door turns the world around the party. Every hero keeps their own angle to it.
static void kz_split_spin(unsigned short before, unsigned short after) {
    if(kz_split.active) for(int n=0;n<kz_split.count;n++) kz_split.view[kz_split.order[n]].rotation[X]+=(unsigned short)(after-before);
}
// Scripts only use the zoom to step back in large places: "at least this far".
static int kz_split_zoom(void) {
    float least=camera_to_distance;
    if(kz_split.active) for(int n=0;n<kz_split.count;n++) least=fminf(least,kz_split.view[kz_split.order[n]].to_distance);
    return (int)least;
}
static void kz_split_zoom_out(void) {
    if(kz_split.active) for(int n=0;n<kz_split.count;n++) {
        KzView *v=kz_split.view+kz_split.order[n];
        v->to_distance=fmaxf(v->to_distance,camera_to_distance);
    }
}
// Camera seen by the object whose script runs: a hero, what the hero rides, or an
// effect that belongs to the hero. NULL is the shared camera.
static KzView *kz_split_object_view(const unsigned char *object) {
    if(!kz_split.active || !object) return NULL;
    unsigned short other, mount;
    if(object>=main_character_data[0] && object<=main_character_data[MAX_CHARACTER-1]) {
        const int id=(int)((object-main_character_data[0])/CHARACTER_SIZE);
        const int player=kz_split_player_of(id);
        if(player>=0) return kz_split_view(player);
        memcpy(&other,object+106,2);
        const int rider=kz_split_player_of(other);
        if(rider<0) return NULL;
        memcpy(&mount,main_character_data[other]+164,2);
        return mount==id ? kz_split_view(rider) : NULL;
    }
    if(object>=main_particle_data[0] && object<=main_particle_data[MAX_PARTICLE-1]) {
        memcpy(&other,object+76,2);
        return kz_split_view(kz_split_player_of(other));
    }
    return NULL;
}

// ------------------------------------------------------------------ mouse ----
static void kz_split_to_view(const KzView *v, float *x, float *y) {
    // Full window units to units of the view. May be outside of it.
    *x=(*x*screen_x/virtual_x-v->px.x)*v->virtual_x/v->px.w;
    *y=(*y*screen_y/virtual_y-v->px.y)*v->virtual_y/v->px.h;
}
// World camera ownership follows the keyboard when present. Inventory mouse
// ownership is always the view under the cursor, regardless of assigned device.
static int kz_split_mouse_camera_allowed(int player) {
    int keyboard=0;
    for(int n=0;n<kz_split.count;n++) keyboard|=player_device_type[kz_split.order[n]]==PLAYER_DEVICE_KEYBOARD;
    return !keyboard || player_device_type[player]==PLAYER_DEVICE_KEYBOARD;
}
static int kz_split_under_mouse(void) {
    const float x=mouse_x*screen_x/virtual_x, y=mouse_y*screen_y/virtual_y;
    for(int n=0;n<kz_split.count;n++) {
        const int p=kz_split.order[n];
        const KzRect r=kz_split.view[p].px;
        // The cursor may rest on the last pixel line of the window.
        const float px=x>=screen_x ? screen_x-1.f : x, py=y>=screen_y ? screen_y-1.f : y;
        if(kz_split_inside(r,px,py)) return p;
    }
    return -1;
}

// ------------------------------------------------------------------ frame ----
// Decides the layout once, before the ticks. Death, mounts and lost pads do not change the roster.
static void kz_split_begin_frame(void) {
    int roster=0, heroes=0;
    if(play_game_active) for(int p=0;p<MAX_LOCAL_PLAYER;p++) if(local_player_character[p]<MAX_CHARACTER) { roster|=1<<p; heroes++; }
    const int saved=kz_split_mode(kz_split_saved());
    if(saved!=kz_split.wanted || screen_x!=kz_split.wide || screen_y!=kz_split.high) kz_split.failed=0;
    kz_split.wanted=saved;
    int views=kz_split_views(saved,heroes);
    if(views>1 && !kz_split.failed && !kz_split_fits(views,screen_x,screen_y)) {
        kz_split_refuse("Window too small for Split Screen. Using Shared.");
    }
    if(kz_split.failed) views=1;
    if(views<2) {
        if(kz_split.active) {
            kz_split.active=0; kz_split.stamp++; kz_split.count=0; memset(kz_split.view,0,sizeof kz_split.view);
            // Leaving the game must restore the real window, not the last viewport.
            glDisable(GL_SCISSOR_TEST);
            display_handle_resize(screen_x,screen_y);
        }
        kz_split.wide=screen_x; kz_split.high=screen_y; kz_split.roster=0;
        kz_split.mouse=kz_split.drag=-1;
        kz_split.drag_item=kz_split.drag_reported=kz_split.drag_drawn=0;
        kz_split.hover.win=kz_split.last_hover.win=kz_split.drop.win=NULL;
        return;
    }
    if(!kz_split.active || roster!=kz_split.roster || screen_x!=kz_split.wide || screen_y!=kz_split.high) {
        kz_split.active=1; kz_split.stamp++; kz_split.check=1;
        kz_split.hover.win=kz_split.last_hover.win=kz_split.drop.win=NULL;
        kz_split.roster=roster; kz_split.wide=screen_x; kz_split.high=screen_y;
        kz_split.count=0;
        for(int p=0;p<MAX_LOCAL_PLAYER;p++) {
            KzView *v=kz_split.view+p;
            if(!((roster>>p)&1)) { v->on=0; continue; }
            v->px=kz_split_rect(kz_split.count,views,screen_x,screen_y);
            kz_split_virtual(v->px,screen_y,&v->virtual_x,&v->virtual_y);
            kz_split_frustum(v->px,&v->frustum_x,&v->frustum_y);
            if(!v->on) {
                // Starts as the shared camera, looking at this hero.
                v->on=1;
                v->id=MAX_CHARACTER;
                memcpy(v->rotation,camera_rotation_xy,sizeof v->rotation);
                v->rotation_add[X]=v->rotation_add[Y]=0;
                v->distance=camera_distance>50.f ? 50.f : camera_distance; v->to_distance=camera_to_distance;
                memcpy(v->target,target_xyz,sizeof v->target);
                const unsigned char *hero=kz_split_hero(p);
                if(hero) { memcpy(v->target,hero,sizeof v->target); v->target[Z]+=4.f; }
                memcpy(v->side,map_side_xy,sizeof v->side);
            }
            kz_split.order[kz_split.count++]=p;
        }
    }
    kz_split.mouse=kz_split_under_mouse();
}

// ------------------------------------------------------------------ world ----
static void kz_split_lens(const KzView *v) {
    // OpenGL counts from the lower left corner.
    const int y=screen_y-v->px.y-v->px.h;
    glViewport(v->px.x,y,v->px.w,v->px.h);
    glScissor(v->px.x,y,v->px.w,v->px.h);
    glEnable(GL_SCISSOR_TEST);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    screen_frustum_x=v->frustum_x; screen_frustum_y=v->frustum_y;
    glFrustum(-screen_frustum_x,screen_frustum_x,-screen_frustum_y,screen_frustum_y,ZNEAR,MAX_TERRAIN_DISTANCE);
    glMatrixMode(GL_MODELVIEW);
}
static void kz_split_full_lens(void) {
    glDisable(GL_SCISSOR_TEST);
    glViewport(0,0,screen_x,screen_y);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    screen_frustum_x=virtual_x/1000; screen_frustum_y=virtual_y/1000;
    glFrustum(-screen_frustum_x,screen_frustum_x,-screen_frustum_y,screen_frustum_y,ZNEAR,MAX_TERRAIN_DISTANCE);
    glMatrixMode(GL_MODELVIEW);
}
static void kz_split_block(int x, int y, int w, int h, unsigned rgb) {
    glScissor(x,screen_y-y-h,w,h);
    glClearColor((rgb>>16)/255.f,((rgb>>8)&255)/255.f,(rgb&255)/255.f,1.f);
    glClear(GL_COLOR_BUFFER_BIT);
}
static int kz_split_line(void) { return screen_y>=1000 ? 3 : 2; }    // Half of the divider, in pixels
static void kz_split_divider(void) {
    const int half=kz_split_line();
    const KzRect first=kz_split.view[kz_split.order[0]].px;
    glEnable(GL_SCISSOR_TEST);
    if(kz_split.count==3) {
        const KzRect r=kz_split_rect(3,3,screen_x,screen_y);
        kz_split_block(r.x,r.y,r.w,r.h,0x0a0608);
    }
    // Dark edge and an old gold thread, the colours of the window frames.
    for(int pass=0;pass<2;pass++) {
        const int g=pass ? half-1 : half;
        const unsigned rgb=pass ? 0x7a4d12 : 0x0a0206;
        kz_split_block(first.w-g,0,g*2,screen_y,rgb);
        if(kz_split.count>2) kz_split_block(0,first.h-g,screen_x,g*2,rgb);
    }
    glDisable(GL_SCISSOR_TEST);
}
// Some scripts fade an object by the angle of the camera, so that a door in front
// never hides the hero. Each view needs its own answer, for the drawing only.
static void kz_split_fade_in(void) {
    const unsigned char *run[2]={NULL,NULL};
    static const char *const name[2]={"CDOOR","CTREE"};
    for(int k=0;k<2;k++) {
        unsigned char *entry=sdf_find_filetype((char*)name[k],SDF_FILE_IS_RUN);
        if(entry) run[k]=sdf_index_get_data(entry);
    }
    kz_split.fades=0;
    for(int i=0;i<MAX_CHARACTER;i++) {
        if(!main_character_on[i] || !main_character_script_start[i]) continue;
        const int kind=main_character_script_start[i]==run[0] ? 0 : main_character_script_start[i]==run[1] ? 1 : -1;
        if(kind<0) continue;
        unsigned char *c=main_character_data[i];
        float front[2];
        memcpy(front,c+120,sizeof front);
        int alpha=(int)((front[Y]*camera_side_xyz[X]-front[X]*camera_side_xyz[Y])*200.f+192.f);
        const int least=kind ? 128 : 64;
        alpha=alpha>255 ? 255 : alpha<least ? least : alpha;
        kz_split.faded[kz_split.fades].id=i;
        kz_split.faded[kz_split.fades++].alpha=c[79];
        c[79]=alpha;
    }
}
static void kz_split_fade_out(void) {
    while(kz_split.fades) { kz_split.fades--; main_character_data[kz_split.faded[kz_split.fades].id][79]=kz_split.faded[kz_split.fades].alpha; }
}
// The aiming ring of a hero is a private guide. Nobody else can take it for their own.
static void kz_split_note_mark(const unsigned char *particle) {
    const int i=(int)((particle-main_particle_data[0])/PARTICLE_SIZE);
    if(i>=0 && i<MAX_PARTICLE) kz_split.mark[i]=main_game_frame+1;
}
static void kz_split_hide_marks(int player) {
    kz_split.hides=0;
    for(int i=0;i<MAX_PARTICLE;i++) {
        if(!kz_split.mark[i]) continue;
        if(!main_particle_on[i] || main_game_frame+1-kz_split.mark[i]>8) { kz_split.mark[i]=0; continue; }
        unsigned short owner;
        memcpy(&owner,main_particle_data[i]+76,2);
        const int p=kz_split_player_of(owner);
        if(p<0 || p==player) continue;
        main_particle_on[i]=FALSE;
        kz_split.hidden[kz_split.hides++]=i;
    }
}
static void kz_split_show_marks(void) { while(kz_split.hides) main_particle_on[kz_split.hidden[--kz_split.hides]]=TRUE; }

static void kz_split_leave_view(void) {
    KzView *v=kz_split.view+kz_split.drawing;
    kz_split_show_marks();
    kz_split_fade_out();
    if(kz_split.drawing!=kz_split.mouse) mouse_last_item=kz_split.shared.last_item;
    memcpy(v->side,camera_side_xyz,sizeof v->side);
    kz_split.drawing=-1;
}
// for(n=0; kz_split_draw(n); n++) draws the room once for each view, or once.
static int kz_split_draw(int n) {
    if(!kz_split.active) return n==0;
    if(n==0) {
        #define KZ_KEEP(to,from) memcpy(kz_split.shared.to,from,sizeof kz_split.shared.to)
        KZ_KEEP(rotation,camera_rotation_xy); KZ_KEEP(rotation_add,camera_rotation_add_xy);
        KZ_KEEP(target,target_xyz); KZ_KEEP(camera,camera_xyz);
        #undef KZ_KEEP
        kz_split.shared.distance=camera_distance; kz_split.shared.to_distance=camera_to_distance;
        kz_split.shared.virtual_x=virtual_x; kz_split.shared.virtual_y=virtual_y;
        kz_split.shared.mouse_x=mouse_x; kz_split.shared.mouse_y=mouse_y;
        kz_split.shared.mouse_last_x=mouse_last_x; kz_split.shared.mouse_last_y=mouse_last_y;
        kz_split.shared.last_item=mouse_last_item;
    } else kz_split_leave_view();
    // Every view starts from the state that a single picture would find.
    // After the last one it stays as a single picture would leave it.
    if(n>0 && n<kz_split.count) glPopAttrib();
    if(n<kz_split.count-1) glPushAttrib(GL_ALL_ATTRIB_BITS);
    virtual_x=kz_split.shared.virtual_x; virtual_y=kz_split.shared.virtual_y;
    mouse_x=kz_split.shared.mouse_x; mouse_y=kz_split.shared.mouse_y;
    mouse_last_x=kz_split.shared.mouse_last_x; mouse_last_y=kz_split.shared.mouse_last_y;
    if(n==kz_split.count) {
        memcpy(camera_rotation_xy,kz_split.shared.rotation,sizeof camera_rotation_xy);
        memcpy(camera_rotation_add_xy,kz_split.shared.rotation_add,sizeof camera_rotation_add_xy);
        memcpy(target_xyz,kz_split.shared.target,sizeof target_xyz);
        memcpy(camera_xyz,kz_split.shared.camera,sizeof camera_xyz);
        camera_distance=kz_split.shared.distance; camera_to_distance=kz_split.shared.to_distance;
        kz_split_full_lens();
        display_look_at(camera_xyz,target_xyz);
        kz_split_divider();
        return 0;
    }
    const int player=kz_split.order[n];
    KzView *v=kz_split.view+player;
    kz_split_follow(player,main_frame_skip,.95f,.99f);
    memcpy(camera_rotation_xy,v->rotation,sizeof camera_rotation_xy);
    memcpy(target_xyz,v->target,sizeof target_xyz);
    memcpy(camera_xyz,v->camera,sizeof camera_xyz);
    camera_distance=v->distance; camera_to_distance=v->to_distance;
    kz_split.drawing=player;
    // Only the view under the cursor can answer it: names, clicks and spell targets.
    if(player==kz_split.mouse) {
        kz_split_to_view(v,&mouse_x,&mouse_y);
        kz_split_to_view(v,&mouse_last_x,&mouse_last_y);
    } else {
        mouse_x=mouse_y=mouse_last_x=mouse_last_y=-100000.f;
        mouse_last_item=NO_ITEM;
    }
    virtual_x=v->virtual_x; virtual_y=v->virtual_y;
    if(kz_split.check) while(glGetError()!=GL_NO_ERROR);
    kz_split_lens(v);
    if(kz_split.check) {
        // A driver that cannot place a view gets the classic camera, and the player is told.
        GLint at[4]={0};
        glGetIntegerv(GL_VIEWPORT,at);
        if(glGetError()!=GL_NO_ERROR || at[2]!=v->px.w || at[3]!=v->px.h || kz_split.fault) {
            kz_split_refuse("Split Screen is not available here. Using Shared.");
        }
        kz_split.check=kz_split.fault=0;
    }
    display_look_at(camera_xyz,target_xyz);
    kz_split_fade_in();
    kz_split_hide_marks(player);
    return 1;
}

// --------------------------------------------------------------- controls ----
// Movement, aiming and wheels of one hero, inside a tick.
static void kz_split_swap_in(const KzView *v) {
    kz_split.was.virtual_x=virtual_x; kz_split.was.virtual_y=virtual_y;
    kz_split.was.mouse_x=mouse_x; kz_split.was.mouse_y=mouse_y;
    kz_split.was.last_x=mouse_last_x; kz_split.was.last_y=mouse_last_y;
    kz_split_to_view(v,&mouse_x,&mouse_y);
    kz_split_to_view(v,&mouse_last_x,&mouse_last_y);
    virtual_x=v->virtual_x; virtual_y=v->virtual_y;
}
static void kz_split_swap_out(void) {
    virtual_x=kz_split.was.virtual_x; virtual_y=kz_split.was.virtual_y;
    mouse_x=kz_split.was.mouse_x; mouse_y=kz_split.was.mouse_y;
    mouse_last_x=kz_split.was.last_x; mouse_last_y=kz_split.was.last_y;
}
static void kz_split_player_in(int player) {
    const KzView *v=kz_split_view(player);
    if(!v) return;
    kz_split_swap_in(v);
    memcpy(kz_split.was.side,map_side_xy,sizeof kz_split.was.side);
    memcpy(map_side_xy,v->side,sizeof v->side);
}
static void kz_split_player_out(int player) {
    if(!kz_split_view(player)) return;
    kz_split_swap_out();
    memcpy(map_side_xy,kz_split.was.side,sizeof kz_split.was.side);
}
// Zoom and rotation of one player. The code between works on the engine globals.
static void kz_split_cam_in(int player) {
    if(!kz_split.active) return;
    kz_split.cam.to_distance=camera_to_distance;
    memcpy(kz_split.cam.rotation_add,camera_rotation_add_xy,sizeof kz_split.cam.rotation_add);
    const KzView *v=kz_split_view(player);
    if(v) { camera_to_distance=v->to_distance; memcpy(camera_rotation_add_xy,v->rotation_add,sizeof v->rotation_add); }
}
static void kz_split_cam_out(int player) {
    if(!kz_split.active) return;
    KzView *v=kz_split_view(player);
    if(v) { v->to_distance=camera_to_distance; memcpy(v->rotation_add,camera_rotation_add_xy,sizeof v->rotation_add); }
    camera_to_distance=kz_split.cam.to_distance;
    memcpy(camera_rotation_add_xy,kz_split.cam.rotation_add,sizeof kz_split.cam.rotation_add);
}
// A drag keeps turning the view in which it began.
static int kz_split_mouse_camera(void) {
    if(!kz_split.active) return -1;
    if(!mouse_camera_active) {
        int p=kz_split_under_mouse();
        kz_split.drag=p>=0 && kz_split_mouse_camera_allowed(p) ? p : -1;
    }
    return kz_split.drag;
}
static int kz_split_key_camera(void) {
    if(!kz_split.active) return -1;
    for(int n=0;n<kz_split.count;n++) if(player_device_type[kz_split.order[n]]==PLAYER_DEVICE_KEYBOARD) return kz_split.order[n];
    const int p=kz_split_under_mouse();
    return p>=0 ? p : kz_split.order[0];
}

// ---------------------------------------------------------------- windows ----
// Everything drawn between _in and _out uses the units, the cursor and the pixels of that hero's view.
static int kz_split_ui_in(int player) {
    const KzView *v=kz_split_view(player);
    if(!v || !play_game_active || kz_split.ui>=0) return 0;
    kz_split_swap_in(v);
    memcpy(kz_split.was.matrix,window_camera_matrix,sizeof window_camera_matrix);
    kz_split.ui=player;
    const int edge=kz_split_line(), y=screen_y-v->px.y-v->px.h;
    glViewport(v->px.x,y,v->px.w,v->px.h);
    // Nothing of a panel is drawn over the divider.
    const int l=v->px.x>0 ? edge : 0, t=v->px.y>0 ? edge : 0;
    const int r=v->px.x+v->px.w<screen_x ? edge : 0, b=v->px.y+v->px.h<screen_y ? edge : 0;
    glScissor(v->px.x+l,y+b,v->px.w-l-r,v->px.h-t-b);
    glEnable(GL_SCISSOR_TEST);
    // As display_handle_resize() does for the whole window.
    screen_frustum_x=virtual_x/1000; screen_frustum_y=virtual_y/1000;
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glFrustum(-screen_frustum_x,screen_frustum_x,-screen_frustum_y,screen_frustum_y,ZNEAR,MAX_TERRAIN_DISTANCE);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
    glScalef(1.f,-1.f,1.f);
    glTranslatef(-2*screen_frustum_x,-2*screen_frustum_y,-2*ZNEAR);
    glScalef(.004f,.004f,1.f);
    glGetFloatv(GL_MODELVIEW_MATRIX,window_camera_matrix);
    return 1;
}
static void kz_split_ui_out(void) {
    if(kz_split.ui<0) return;
    kz_split.ui=-1;
    kz_split_swap_out();
    memcpy(window_camera_matrix,kz_split.was.matrix,sizeof window_camera_matrix);
    kz_split_full_lens();
    glLoadMatrixf(window_camera_matrix);
}

static const unsigned char *kz_split_script(const char *name) {
    unsigned char *entry=sdf_find_filetype((char*)name,SDF_FILE_IS_RUN);
    return entry ? sdf_index_get_data(entry) : NULL;
}
// Player whose view shows a window, or -1 for the whole screen. Bytes: 16 player, 37 reader plus one, 43 opened by the pad.
static int kz_split_owner(int id) {
    const unsigned char *win=main_window_data[id], *script=main_window_script_start[id];
    // KZTALK uses the same native per-player field as WSTATUS.
    if(script==kz_split_script("WSTATUS") || script==kz_split_script("KZTALK")) return win[16]<MAX_LOCAL_PLAYER ? win[16] : -1;
    if(script==kz_split_script("WBOOK")) return win[37] ? (win[37]-1)&(MAX_LOCAL_PLAYER-1) : -1;
    if(script!=kz_split_script("WHELPER")) return -1;
    if(win[43]) return win[16]&(MAX_LOCAL_PLAYER-1);
    if(kz_split.window[id].owner>=0) return kz_split.window[id].owner;
    // Opened with the mouse: the view where the companion was clicked.
    int p=kz_split.mouse;
    if(p<0) {
        unsigned short pet, master;
        memcpy(&pet,win+220,2);
        if(pet<MAX_CHARACTER) { memcpy(&master,main_character_data[pet]+76,2); p=kz_split_player_of(master); }
    }
    return kz_split.window[id].owner=p;
}
// Text size inside a view: the one from Settings, or less if the open pages need it.
static float kz_split_text_size(const unsigned char *script) {
    float columns=18.6f, rows=35.f;                     // A companion's window with its list of actions
    if(script==kz_split_script("WBOOK")) { columns=42.f; rows=32.f; }
    else if(script==kz_split_script("WSTATUS")) {
        // The pages of JustifyVertical() in WSTATUS.SRC, plus the name above them and the help line.
        const unsigned char *win=main_window_data[kz_split.running];
        rows=(win[13] ? 8.75f : 2.75f)+(win[12] ? 7.75f : 0.f)+(win[15] ? 11.75f : 0.f)
            +(win[14] ? win[23] ? 26.9f : 19.15f : 0.f)+4.35f;
    }
    return kz_split_text(script_window_scale,virtual_x,virtual_y,columns,rows);
}
static void kz_split_windows_begin(void) {
    memcpy(&kz_split.last_hover,&kz_split.hover,sizeof kz_split.last_hover);
    kz_split.hover.win=NULL;
    kz_split.drag_reported=kz_split.drag_drawn=kz_split.drop_used=0;
    if(kz_split.drop.win && ++kz_split.drop_age>2) kz_split.drop.win=NULL;
    unsigned char seen[MAX_WINDOW]={0};
    for(int n=0;n<main_used_window_count;n++) seen[main_window_order[n]]=1;
    for(int id=0;id<MAX_WINDOW;id++) if(!seen[id] || kz_split.window[id].script!=main_window_script_start[id]) {
        memset(kz_split.window+id,0,sizeof *kz_split.window);
        kz_split.window[id].script=seen[id] ? main_window_script_start[id] : NULL;
        kz_split.window[id].owner=-1;
    }
}
// An automap belongs to the party, never to the player beneath the mouse.
static KzMiniMapLayout kz_split_map_layout(void) {
    return kz_minimap_layout(screen_x,screen_y,virtual_x,virtual_y,script_window_scale);
}
static int kz_split_map_window(int id) {
    if(main_window_script_start[id]!=kz_split_script("WAUTOMAP")) return 0;
    unsigned char *win=main_window_data[id];
    float at[2]; memcpy(at,win,sizeof at);
    if(kz_split.active && play_game_active && !win[32]) { // from_pause at stat10l
        if(!kz_split.window[id].inside) {
            kz_split.window[id].inside=1;
            kz_split.window[id].x=at[X]; kz_split.window[id].y=at[Y];
            kz_split.window[id].map_width=screen_x;
            kz_split.window[id].map_height=screen_y;
        }
        const KzMiniMapLayout r=kz_split_map_layout();
        at[X]=r.x; at[Y]=r.y;
        memcpy(win,at,sizeof at);
    } else if(kz_split.window[id].inside) {
        // Restore the exact previous position as Shared resumes.
        at[X]=kz_split.window[id].x; at[Y]=kz_split.window[id].y;
        if(kz_split.window[id].map_width!=screen_x || kz_split.window[id].map_height!=screen_y) {
            // If resized while split, don't restore an off-screen classic map.
            const float s=script_window_scale;
            const float lo=7.5f*s, hi=virtual_x-lo;
            at[X]=hi<lo ? virtual_x*.5f : fminf(hi,fmaxf(lo,at[X]));
            at[Y]=fmaxf(0.f,fminf(virtual_y-16.5f*s,at[Y]));
        }
        memcpy(win,at,sizeof at);
        kz_split.window[id].inside=0;
    }
    return 1;
}
static void kz_split_window_in(int id) {
    kz_split.running=id;
    // Refresh scripts can destroy a WSTATUS and spawn WMAIN in its slot during
    // the same frame, after windows_begin scanned the table. Never restore
    // coordinates (or the owner) saved for a different script.
    if(kz_split.window[id].script!=main_window_script_start[id]) {
        memset(kz_split.window+id,0,sizeof *kz_split.window);
        kz_split.window[id].script=main_window_script_start[id];
        kz_split.window[id].owner=-1;
    }
    if(kz_split_map_window(id)) return;
    if(!play_game_active && main_window_script_start[id]==kz_split_script("WMAIN")) {
        // The full menu may appear before begin_frame runs again. Explicitly
        // restore the canonical full-screen UI and its centre; this also
        // handles a resize in the menu. Never change the saved camera choice.
        kz_split_ui_out();
        glDisable(GL_SCISSOR_TEST);
        display_handle_resize(screen_x,screen_y);
        const float centre[2]={virtual_x*.5f,virtual_y*.5f};
        memcpy(main_window_data[id],centre,sizeof centre);
        kz_split.window[id].inside=0;
        kz_split.window[id].placed=1;
        return;
    }
    if(!kz_split.active && !kz_split.window[id].inside) { kz_split.window[id].placed=1; return; }
    float at[2];
    unsigned char *win=main_window_data[id];
    memcpy(at,win,sizeof at);
    const int player=kz_split.active ? kz_split_owner(id) : -1;
    const KzView *v=kz_split_view(player);
    if(!v) {
        if(!kz_split.window[id].inside) return;
        // Back on the shared screen, where it was.
        kz_split.window[id].inside=0;
        kz_split.window[id].asked=kz_split.window[id].placed && kz_split.window[id].state==kz_split.window[id].before ? 1 : 2;
        kz_split.window[id].placed=1;
        at[X]=kz_split.window[id].x;
        if(kz_split.window[id].asked==1) at[Y]=kz_split.window[id].y;
        memcpy(win,at,sizeof at);
        return;
    }
    if(!kz_split_ui_in(player)) return;
    // A click outside the view, or by somebody without the mouse, is not for this window. A drag that began here goes on.
    if(player!=kz_split.mouse && !(mouse_down[0] && mouse_last_click_object==win)) mouse_x=mouse_y=mouse_last_x=mouse_last_y=-1000.f;
    if(!kz_split.window[id].inside) {
        kz_split.window[id].inside=1;
        kz_split.window[id].x=at[X]; kz_split.window[id].y=at[Y];
        kz_split.window[id].before=kz_split.window[id].state;
        kz_split.window[id].stamp=0;
    }
    const int book=main_window_script_start[id]==kz_split_script("WBOOK");
    if(kz_split.window[id].stamp!=kz_split.stamp) {
        kz_split.window[id].stamp=kz_split.stamp;
        kz_split.window[id].asked=2;
        if(book) at[Y]=virtual_y*.5f;
    }
    at[X]=virtual_x*.5f;
    if(at[Y]<6.f) at[Y]=6.f;
    if(at[Y]>virtual_y-12.f) at[Y]=virtual_y-12.f;
    if(main_window_script_start[id]==kz_split_script("WHELPER")) {
        // The list of actions opens below the pack.
        const float most=virtual_y-29.4f*kz_split_text_size(main_window_script_start[id]);
        if(at[Y]>most) at[Y]=most;
    }
    memcpy(win,at,sizeof at);
}
static void kz_split_window_out(void) { kz_split_ui_out(); }

// The active personal inventory remains mouse-enabled while a different pad
// moves in the world. Other pads still send their own normal gameplay events.
static int kz_split_mouse_engaged(void) {
    if(!kz_split.active || kz_split.mouse<0) return 0;
    if(mouse_down[0] || mouse_pressed[0] || mouse_unpressed[0] || mouse_down[1] || mouse_pressed[1]) return 1;
    for(int n=0;n<main_used_window_count;n++) {
        int id=main_window_order[n];
        const unsigned char *win=main_window_data[id];
        if(main_window_script_start[id]==kz_split_script("WSTATUS") && win[17]==kz_split.mouse &&
           (win[12] || win[13] || win[14] || win[15])) return 1;
        if(main_window_script_start[id]==kz_split_script("WHELPER") && kz_split.window[id].owner==kz_split.mouse && win[12]) return 1;
    }
    return 0;
}
static void kz_split_note_drag(int item) {
    const KzView *v=kz_split_view(kz_split.ui);
    if(!v || !mouse_down[0] || item<=0) return;
    kz_split.drag_item=item; kz_split.drag_reported=1;
    kz_split.drag_size=4.f*script_window_scale*v->px.h/v->virtual_y*kz_split.was.virtual_y/screen_y;
}
// Capture the exact native inventory slot that was highlighted. A release may
// arrive before the next frame; don't retarget it merely because the cursor
// moves after releasing. Coordinates are in full-window virtual units.
static void kz_split_note_hover(const unsigned char *win, int slot, int xy) {
    const KzView *v=kz_split_view(kz_split.ui);
    if(!v || kz_split.ui!=kz_split.mouse) return;
    const float x=script_window_x+((short)(xy&65535))*.01f*script_window_scale;
    const float y=script_window_y+((short)((unsigned)xy>>16))*.01f*script_window_scale;
    kz_split.hover.win=win; kz_split.hover.slot=slot;
    kz_split.hover.l=(v->px.x+x*v->px.w/v->virtual_x)*kz_split.was.virtual_x/screen_x;
    kz_split.hover.t=(v->px.y+y*v->px.h/v->virtual_y)*kz_split.was.virtual_y/screen_y;
    kz_split.hover.r=kz_split.hover.l+3.f*script_window_scale*v->px.w/v->virtual_x*kz_split.was.virtual_x/screen_x;
    kz_split.hover.b=kz_split.hover.t+3.f*script_window_scale*v->px.h/v->virtual_y*kz_split.was.virtual_y/screen_y;
}
static int kz_split_queue_drop(void) {
    if(!kz_split.active || !mouse_last_object || mouse_down[0]) return 0;
    // The last hit-test, from the visible frame, is the source of truth.
    // Last hover already came from the native per-slot mouseover test in
    // the visible frame. Do not compare transformed view coordinates a
    // second time: local script scale and global screen scale can differ.
    if(kz_split.last_hover.win!=mouse_last_object) return 0;
    memcpy(&kz_split.drop,&kz_split.last_hover,sizeof kz_split.drop);
    kz_split.drop_age=0;
    return 1;
}
static int kz_split_drop_slot(const unsigned char *win, int slot) {
    if(!kz_split.active || kz_split.drop.win!=win || kz_split.drop.slot!=slot) return 0;
    kz_split.drop.win=NULL; kz_split.drop_used=1;
    return slot;
}
static void kz_split_finish_drag(unsigned short (*read_item)(const unsigned char *,intptr_t)) {
    // Source-window state remains authoritative even across the divider.
    if(kz_split.active && mouse_down[0] && !kz_split.drag_reported) {
        for(int n=0;n<main_used_window_count;n++) {
            int id=main_window_order[n];
            unsigned char *win=main_window_data[id];
            if(main_window_script_start[id]!=kz_split_script("WSTATUS")) continue;
            const int p=win[17], slot=win[18];
            if(p>=MAX_LOCAL_PLAYER || !slot) continue;
            unsigned char *actor=kz_split_hero(p);
            if(!actor) continue;
            int item=0;
            if((slot>=224 && slot<240) || (slot>=242 && slot<=248)) item=read_item(actor,slot);
            else if(slot>=140 && slot<146) item=read_item(win,slot);
            const KzView *v=kz_split_view(p);
            if(item<=0 || !v) continue;
            kz_split.drag_item=item;
            kz_split.drag_reported=1;
            kz_split.drag_size=4.f*script_window_scale*v->px.h/v->virtual_y*virtual_y/screen_y;
            break;
        }
    }
    if(!kz_split.active || (!kz_split.drag_reported && !kz_split.drop.win && !kz_split.drop_used)) kz_split.drag_item=0;
}
static void kz_split_draw_item_icon(const unsigned char *image, const unsigned char *overlay) {
    if(!kz_split.active || !image || kz_split.drag_size<=0) return;
    // Called with full-screen projection restored and after the per-view UI.
    const float s=kz_split.drag_size;
    const float x=fmaxf(0.f,fminf(mouse_x-s*.5f,virtual_x-s));
    const float y=fmaxf(0.f,fminf(mouse_y-s*.5f,virtual_y-s));
    unsigned int tex;
    memcpy(&tex,image+2,4);
    glPushAttrib(GL_ENABLE_BIT|GL_COLOR_BUFFER_BIT|GL_CURRENT_BIT|GL_TEXTURE_BIT);
    display_texture_on(); display_blend_trans(); display_color(white);
    display_image(x,y,x+s,y+s,tex);
    if(overlay) {
        memcpy(&tex,overlay+2,4);
        display_image(x+s*.1f,y+s*.1f,x+s*.40f,y+s*.40f,tex);
    }
    glPopAttrib();
    kz_split.drag_drawn=1;
}

// WSTATUS asks before it is drawn: 0 stay, 1 keep it on the screen, 2 back to the lower edge.
static int kz_split_arrange(int player, int state) {
    for(int id=0;id<MAX_WINDOW;id++) if(main_window_data[id]==current_object_data) {
        int ask=kz_split.window[id].asked;
        kz_split.window[id].asked=0;
        if(kz_split_view(player) && kz_split.window[id].inside) {
            if(kz_split.window[id].state!=state) ask=2;
            else if(!ask) ask=1;
        }
        kz_split.window[id].state=state;
        return ask;
    }
    return 0;
}
// Height of the screen on which this player's window stands.
static int kz_split_height(int player) {
    const KzView *v=kz_split_view(player);
    return v ? (int)v->virtual_y : 300;
}
