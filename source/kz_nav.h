// Interface navigation shared by every menu. Included by input.c.
//
// Flow of one drawn frame:
//   kz_nav_begin()   turns the devices into actions and moves the focus
//   window scripts   each widget opcode reports its box through kz_nav_widget()
//   kz_nav_end()     draws the focus, prompts and the on-screen keyboard
//   input_update()   ends with kz_nav_gate(), which keeps what a menu used
//                    away from the characters
//
// Source 0 is the keyboard, source n is pad n-1. Mouse is driver -1.
#include "kz_nav_core.h"

#define KZ_NAV_SOURCES (MAX_JOYSTICK+1)
#define KZ_NAV_BOXES 256
#define KZ_NAV_ANYONE (-1)
#define KZ_NAV_MOUSE (-1)

// SYS_UINAV commands. Keep in step with DEFINE.TXT.
enum { KZ_SET_MODAL=1, KZ_SET_HOLD, KZ_SET_SKIP, KZ_SET_PREFER, KZ_SET_MEMORY, KZ_SET_LISTEN,
       KZ_SET_CONFIG, KZ_SET_WAITPAD, KZ_SET_MANUAL, KZ_SET_PROMPT, KZ_SET_RESET,
       KZ_SET_DEFAULTS, KZ_SET_NOTE, KZ_SET_MARK, KZ_SET_HELP, KZ_SET_POPUP, KZ_SET_UNCAST, KZ_SET_NAMING, KZ_SET_EQUIP_LABEL=21 };
enum { KZ_GET_TAKE=1, KZ_GET_PLAYER, KZ_GET_DEVICE, KZ_GET_NAME, KZ_GET_MEMORY, KZ_GET_ANYKEY,
       KZ_GET_PADNAME, KZ_GET_OWNER, KZ_GET_MENUKEY, KZ_GET_UNUSEDPAD,
       KZ_GET_CANCEL, KZ_GET_AXIS, KZ_GET_NOTE, KZ_GET_USABLE, KZ_GET_CASTER, KZ_GET_ONLINE, KZ_GET_HELD, KZ_GET_ARRIVED,
       KZ_GET_ARRANGE, KZ_GET_HEIGHT, KZ_GET_SPLIT = 50 };

// The Split Screen lote uses GET 19 and 20. Gameplay binding names are
// independent of the menu-navigation button names.
#define KZ_GET_BINDING_NAME 21

enum { KZ_NAV_FOCUS=1, KZ_NAV_CONFIRM=2, KZ_NAV_OFF=4 };

enum { KZ_PAD_A, KZ_PAD_B, KZ_PAD_X, KZ_PAD_Y, KZ_PAD_LB, KZ_PAD_RB, KZ_PAD_START, KZ_PAD_SELECT,
       KZ_PAD_UP, KZ_PAD_DOWN, KZ_PAD_LEFT, KZ_PAD_RIGHT, KZ_PAD_COUNT };

// ------------------------------------------------------------------ pads ----
static unsigned char kz_pad_map[MAX_JOYSTICK][KZ_PAD_COUNT];    // Engine button index, 0 is absent
static unsigned char kz_pad_kind[MAX_JOYSTICK];                 // 0 no SDL layout, 1 Xbox names, 2 PlayStation names
static SDL_JoystickGUID kz_pad_guid[MAX_JOYSTICK];
static unsigned char kz_pad_lost[MAX_LOCAL_PLAYER];             // 1 same model expected, 2 any free pad
static SDL_JoystickGUID kz_pad_lost_guid[MAX_LOCAL_PLAYER];

// Raw button numbers and even the kind of D-pad change with the driver, so the
// meaning of each button comes from the SDL layout. Without a layout, buttons
// 1 and 2 confirm and go back, and Menu waits for a choice in Controls.
static void kz_nav_open_pad(int pad, int device) {
    static const unsigned char plain[KZ_PAD_COUNT]={1,2,3,4,5,6,0,0,20,21,22,23};
    static const SDL_GameControllerButton from[KZ_PAD_COUNT]={
        SDL_CONTROLLER_BUTTON_A, SDL_CONTROLLER_BUTTON_B, SDL_CONTROLLER_BUTTON_X, SDL_CONTROLLER_BUTTON_Y,
        SDL_CONTROLLER_BUTTON_LEFTSHOULDER, SDL_CONTROLLER_BUTTON_RIGHTSHOULDER,
        SDL_CONTROLLER_BUTTON_START, SDL_CONTROLLER_BUTTON_BACK,
        SDL_CONTROLLER_BUTTON_DPAD_UP, SDL_CONTROLLER_BUTTON_DPAD_DOWN,
        SDL_CONTROLLER_BUTTON_DPAD_LEFT, SDL_CONTROLLER_BUTTON_DPAD_RIGHT };
    memcpy(kz_pad_map[pad],plain,sizeof plain);
    kz_pad_kind[pad]=0;
    kz_pad_guid[pad]=SDL_JoystickGetGUID(joystick_structure[pad]);
    if(!SDL_IsGameController(device)) return;
    SDL_GameController *c=SDL_GameControllerOpen(device);
    if(!c) return;
    const SDL_GameControllerType type=SDL_GameControllerGetType(c);
    kz_pad_kind[pad]=(type==SDL_CONTROLLER_TYPE_PS3 || type==SDL_CONTROLLER_TYPE_PS4 || type==SDL_CONTROLLER_TYPE_PS5) ? 2 : 1;
    for(int i=0;i<KZ_PAD_COUNT;i++) {
        const SDL_GameControllerButtonBind b=SDL_GameControllerGetBindForButton(c,from[i]);
        int at=0;
        if(b.bindType==SDL_CONTROLLER_BINDTYPE_BUTTON && b.value.button<19) at=b.value.button+1;
        if(b.bindType==SDL_CONTROLLER_BINDTYPE_HAT && b.value.hat.hat==0)
            at=b.value.hat.hat_mask==SDL_HAT_UP ? 20 : b.value.hat.hat_mask==SDL_HAT_DOWN ? 21 :
               b.value.hat.hat_mask==SDL_HAT_LEFT ? 22 : b.value.hat.hat_mask==SDL_HAT_RIGHT ? 23 : 0;
        // Keep the hat for a layout that does not mention the D-pad.
        kz_pad_map[pad][i]=(at || i<KZ_PAD_UP) ? at : plain[i];
    }
    SDL_GameControllerClose(c);
}

static SDL_JoystickGUID kz_pad_old_guid[MAX_JOYSTICK];
static void kz_nav_keep_guids(void) { memcpy(kz_pad_old_guid,kz_pad_guid,sizeof kz_pad_guid); }
static void kz_nav_pad_lost(int player, int previous_pad) {
    if(previous_pad<0 || previous_pad>=MAX_JOYSTICK) return;
    kz_pad_lost[player]=1;
    kz_pad_lost_guid[player]=kz_pad_old_guid[previous_pad];
}

static const char *kz_nav_pad_name(int pad, int button) {
    static const char *names[2][KZ_PAD_COUNT]={
        {"A","B","X","Y","LB","RB","Start","Back","Up","Down","Left","Right"},
        {"Cross","Circle","Square","Triang","L1","R1","Option","Share","Up","Down","Left","Right"}};
    if(pad<0 || pad>=num_joystick || !kz_pad_kind[pad] || button<1) return "";
    for(int i=0;i<KZ_PAD_UP;i++) if(kz_pad_map[pad][i]==button) return names[kz_pad_kind[pad]-1][i];
    return "";
}

// ----------------------------------------------------------------- state ----
static struct {
    KzNavSource src[KZ_NAV_SOURCES], hand[MAX_LOCAL_PLAYER];
    unsigned edge[KZ_NAV_SOURCES];                  // Actions of this frame, cleared when used
    unsigned hand_edge[MAX_LOCAL_PLAYER];           // The same for each keyboard player
    int driver;                                     // Device used last
    float rest_x, rest_y;                           // Cursor position when another device took over
    int ready;

    KzNavBox old[KZ_NAV_BOXES], box[KZ_NAV_BOXES], focus;
    int old_count, count, has_focus, missing, drawn;
    unsigned char skip, manual, prefer, trap, trap_next, stale;     // stale: the rest of this frame is the old screen
    const unsigned char *running;                   // Window whose script runs now
    struct { const unsigned char *script; KzNavBox box; } memory[24];
    int memory_next;
    int value[8];                                   // Small notes for scripts

    const unsigned char *modal, *claim;             // Window that owns every action
    int owner, scoped;                              // Source that opened the pause
    unsigned char hold, hold_next;                  // Players whose input belongs to a window
    const unsigned char *holder[MAX_LOCAL_PLAYER];  // That window
    unsigned char listen, listen_next, listen_stop, prompt, prompt_next;  // listen is player+1
    int list_pick;

    unsigned char state[MAX_LOCAL_PLAYER];          // 0 playing, 1 own inventory, 2 menu
    unsigned char swallow[MAX_LOCAL_PLAYER][5];     // Wait for the button to come up
    unsigned char owed[MAX_LOCAL_PLAYER][4];        // Released inside a menu, still held by the hero
    // Personal inventory windows, one set for each player.
    int note[MAX_LOCAL_PLAYER][16];                 // Focus notes of KZBAG
    unsigned char popup, popup_next;                // Players with an open list: Escape goes back
    unsigned char mark_next;                        // Style of the next widget box: 1 focus, 2 origin
    unsigned char naming, key_for;                  // Player+1 who types a companion's name
    unsigned char arrived;                          // The party has just entered another room
    unsigned char quiet;                            // Pads only and the mouse is at rest: no cursor
    struct { int style, player; const unsigned char *win; float l,t,r,b; } mark[MAX_LOCAL_PLAYER*2];
    int marks;
    struct { unsigned char mode; float x, y; } help[MAX_LOCAL_PLAYER];

    struct { unsigned char on, player, shift, op, x, y, cap; KzNavBox box; char before[128], text[128]; } key;
} kz_nav={.driver=-2,.owner=KZ_NAV_ANYONE};

static int kz_nav_equip_drawn[MAX_LOCAL_PLAYER][4]; // Last rendered label for each equipped slot

// Three or four heroes share the screen: their windows shrink until each inventory fits
// its own column. One or two heroes keep the size chosen in Settings.
static int kz_nav_crowd;                            // Most heroes seen in this game
static float kz_nav_scale;
static float kz_nav_crowd_scale(const unsigned char *script) {
    int heroes=0;
    if(!play_game_active) { kz_nav_crowd=0; return script_window_scale; }
    if(kz_split.ui>=0) return kz_split_text_size(script);
    if(kz_split.active && script==kz_split_script("WAUTOMAP") && !main_window_data[kz_split.running][32]) return kz_split_map_layout().scale;
    for(int p=0;p<MAX_LOCAL_PLAYER;p++) if(local_player_character[p]<MAX_CHARACTER) heroes++;
    if(heroes>kz_nav_crowd) kz_nav_crowd=heroes;
    if(kz_nav_crowd<3) return script_window_scale;
    unsigned char *status=sdf_find_filetype("WSTATUS",SDF_FILE_IS_RUN), *helper=sdf_find_filetype("WHELPER",SDF_FILE_IS_RUN);
    if(!(status && script==sdf_index_get_data(status)) && !(helper && script==sdf_index_get_data(helper))) return script_window_scale;
    const float most=virtual_x/(kz_nav_crowd*18.6f);
    return script_window_scale<most ? script_window_scale : most;
}

static void kz_nav_scale_in(const unsigned char *script) {
    const float size=kz_nav_crowd_scale(script);
    kz_nav_scale=size<script_window_scale ? script_window_scale : 0.f;
    script_window_scale=size;
}
static void kz_nav_scale_out(void) { if(kz_nav_scale>0.f) script_window_scale=kz_nav_scale; kz_nav_scale=0.f; }

static int kz_nav_scope(void) { return !play_game_active || kz_nav.modal; }
static int kz_nav_shown(void) { return kz_nav_scope() && kz_nav.driver!=KZ_NAV_MOUSE; }
// The cursor points at widgets unless another device drives the open menu.
static int kz_nav_cursor(void) {
    if(kz_split.active && !kz_nav.modal && kz_split.ui>=0) return kz_split.ui==kz_split.mouse;
    return !kz_nav_shown() && !kz_nav.quiet;
}

static int kz_nav_source(int player) {
    const int type=player_device_type[player&(MAX_LOCAL_PLAYER-1)];
    if(type==PLAYER_DEVICE_KEYBOARD) return 0;
    return type>=PLAYER_DEVICE_JOYSTICK_1 && type-PLAYER_DEVICE_JOYSTICK_1<num_joystick ? type-1 : -1;
}
static int kz_nav_player(int source) {
    for(int p=0;p<MAX_LOCAL_PLAYER;p++) if(player_device_type[p] && kz_nav_source(p)==source) return p;
    return -1;
}

// Effective Menu input of one player. Keyboard: scancode. Pad: engine button.
static int kz_nav_menu_key(int player) {
    const unsigned short *b=player_device_button[player];
    const int src=kz_nav_source(player), saved=b[PLAYER_DEVICE_BUTTON_MENU];
    if(src==0) return saved && saved<MAX_KEY ? saved : SDL_SCANCODE_ESCAPE;
    if(src<0) return 0;
    return kz_nav_menu_button(saved<MAX_JOYSTICK_BUTTON?saved:0,b,PLAYER_DEVICE_BUTTON_MENU,
                              kz_pad_map[src-1][KZ_PAD_START],kz_pad_map[src-1][KZ_PAD_SELECT]);
}

static int kz_nav_allowed(int source) {
    return !kz_nav.modal || !play_game_active || kz_nav.owner==KZ_NAV_ANYONE || kz_nav.owner==source;
}

// Uses up one action. Escape and Start stand for both Menu and Back.
static int kz_nav_take_from(unsigned *edge, int action) {
    if(!(*edge & KZ_UI_BIT(action))) return 0;
    *edge&=~KZ_UI_BIT(action);
    if(action==KZ_UI_BACK || action==KZ_UI_MENU) *edge&=~(KZ_UI_BIT(KZ_UI_BACK)|KZ_UI_BIT(KZ_UI_MENU));
    return 1;
}
static void kz_nav_drop_escape(void) {
    kz_nav.edge[0]&=~(KZ_UI_BIT(KZ_UI_BACK)|KZ_UI_BIT(KZ_UI_MENU));
    for(int p=0;p<MAX_LOCAL_PLAYER;p++) kz_nav.hand_edge[p]&=~KZ_UI_BIT(KZ_UI_MENU);
}
// A nearby merchant's Menu belongs to the requesting player, not pause.
// WSTATUS player byte 16, shop_on byte 23, recruit proximity byte 69.
static int kz_nav_shop_context(int p) {
    if(p<0 || p>=MAX_LOCAL_PLAYER || local_player_character[p]>=MAX_CHARACTER) return 0;
    unsigned char *entry=sdf_find_filetype("WSTATUS",SDF_FILE_IS_RUN);
    if(!entry) return 0;
    for(int n=0;n<main_used_window_count;n++) {
        const int id=main_window_order[n];
        const unsigned char *win=main_window_data[id];
        if(main_window_script_start[id]!=sdf_index_get_data(entry) || win[16]!=p) continue;
        unsigned short actor;
        memcpy(&actor,win+220,2);
        if(actor!=local_player_character[p] || !main_character_on[actor]) continue;
        if(((kz_nav.hold>>p)&1) && kz_nav.holder[p]!=win) return 0;
        return win[23] || win[69];
    }
    return 0;
}
static int kz_nav_take(int action) {
    if(action<0 || action>=KZ_UI_ACTIONS || (kz_nav.key.on && !kz_nav.key.player) || kz_nav.listen) return 0;
    const unsigned char *win=kz_nav.running;
    const int here=kz_nav.modal ? kz_nav.modal==win : !play_game_active;
    if(!here && (kz_nav.modal || action!=KZ_UI_MENU)) return 0;
    for(int s=0;s<KZ_NAV_SOURCES;s++) {
        // Escape always closes what it opened. Other pads never touch the owner's menu.
        if(!kz_nav_allowed(s) && !(s==0 && action==KZ_UI_MENU)) continue;
        if(s>0 && action==KZ_UI_MENU && play_game_active && !kz_nav.modal &&
           kz_nav_shop_context(kz_nav_player(s))) continue;
        if(!kz_nav_take_from(kz_nav.edge+s,action)) continue;
        if(s==0 && (action==KZ_UI_MENU || action==KZ_UI_BACK)) kz_nav_drop_escape();
        if(!kz_nav.modal && play_game_active) kz_nav.owner=s;
        return 1;
    }
    return 0;
}
// LB opens the inventory on the default pad layout, so it cannot also turn pages.
static int kz_nav_page_free(int player, int action) {
    const int s=kz_nav_source(player);
    if(s<=0 || ((kz_nav.hold>>player)&1)) return 1;
    const int button=kz_pad_map[s-1][action==KZ_UI_PREV ? KZ_PAD_LB : KZ_PAD_RB];
    return button && button!=player_device_button[player][PLAYER_DEVICE_BUTTON_ITEMS];
}
// Actions of one player, for the inventory and other personal windows.
static int kz_nav_take_player(int player, int action) {
    if(player<0 || player>=MAX_LOCAL_PLAYER || action<0 || action>=KZ_UI_ACTIONS || kz_nav.modal) return 0;
    const int s=kz_nav_source(player);
    if(s<0 || (((kz_nav.hold>>player)&1) && kz_nav.holder[player]!=kz_nav.running)) return 0;
    if(!kz_nav_take_from(s ? kz_nav.edge+s : kz_nav.hand_edge+player,action)) return 0;
    if(!s && action==KZ_UI_MENU) kz_nav_drop_escape();
    return action!=KZ_UI_PREV && action!=KZ_UI_NEXT ? 1 : kz_nav_page_free(player,action);
}

// ---------------------------------------------------------------- devices ----
static unsigned kz_nav_pad_bits(int pad, unsigned char (*state)[MAX_JOYSTICK_BUTTON]) {
    static const unsigned char use[KZ_PAD_COUNT]={KZ_UI_CONFIRM,KZ_UI_BACK,KZ_UI_DEL,KZ_UI_ALT,KZ_UI_PREV,KZ_UI_NEXT,
        255,255,KZ_UI_UP,KZ_UI_DOWN,KZ_UI_LEFT,KZ_UI_RIGHT};
    unsigned bits=0;
    for(int i=0;i<KZ_PAD_COUNT;i++) if(use[i]!=255 && kz_pad_map[pad][i] && state[pad][kz_pad_map[pad][i]]) bits|=KZ_UI_BIT(use[i]);
    const int player=kz_nav_player(pad+1);
    const int menu=player<0 ? kz_pad_map[pad][KZ_PAD_START] : kz_nav_menu_key(player);
    if(menu && state[pad][menu]) bits|=KZ_UI_BIT(KZ_UI_MENU);
    return bits;
}
static unsigned kz_nav_key_bits(const unsigned char *state) {
    static const struct { unsigned short scan; unsigned char use; } keys[]={
        {SDL_SCANCODE_UP,KZ_UI_UP},{SDL_SCANCODE_DOWN,KZ_UI_DOWN},{SDL_SCANCODE_LEFT,KZ_UI_LEFT},{SDL_SCANCODE_RIGHT,KZ_UI_RIGHT},
        {SDL_SCANCODE_RETURN,KZ_UI_CONFIRM},{SDL_SCANCODE_KP_ENTER,KZ_UI_CONFIRM},
        {SDL_SCANCODE_PAGEUP,KZ_UI_PREV},{SDL_SCANCODE_PAGEDOWN,KZ_UI_NEXT}};
    unsigned bits=0;
    for(unsigned i=0;i<sizeof keys/sizeof *keys;i++) if(state[keys[i].scan]) bits|=KZ_UI_BIT(keys[i].use);
    return bits;
}
static int kz_nav_first_keyboard(void) {
    for(int p=0;p<MAX_LOCAL_PLAYER;p++) if(player_device_type[p]==PLAYER_DEVICE_KEYBOARD) return p;
    return -1;
}
// The movement keys of each keyboard player also move that player's selection.
static unsigned kz_nav_hand_bits(int p, const unsigned char *state) {
    unsigned bits=0;
    for(int d=0;d<4;d++) {
        const int key=player_device_button[p][PLAYER_DEVICE_BUTTON_MOVE_UP+d]%MAX_KEY;
        if(key && state[key]) bits|=KZ_UI_BIT(KZ_UI_UP+d);
    }
    if(p==kz_nav_first_keyboard()) {
        bits|=kz_nav_key_bits(state);
        if(state[SDL_SCANCODE_BACKSPACE]) bits|=KZ_UI_BIT(KZ_UI_BACK);
        if(state[SDL_SCANCODE_ESCAPE]) bits|=KZ_UI_BIT(KZ_UI_MENU);
    }
    return bits;
}
static void kz_nav_block_all(void) {
    for(int s=0;s<KZ_NAV_SOURCES;s++) { kz_nav_block(kz_nav.src+s); kz_nav.edge[s]=0; }
    for(int p=0;p<MAX_LOCAL_PLAYER;p++) { kz_nav_block(kz_nav.hand+p); kz_nav.hand_edge[p]=0; }
}

static void kz_nav_devices(void) {
    const unsigned now=SDL_GetTicks();
    const unsigned quit=KZ_UI_BIT(KZ_UI_BACK)|KZ_UI_BIT(KZ_UI_MENU);
    unsigned held=kz_nav_key_bits(key_down), hit=kz_nav_key_bits(window_key_pressed);
    if(key_down[SDL_SCANCODE_ESCAPE]) held|=quit;
    if(window_key_pressed[SDL_SCANCODE_ESCAPE]) hit|=quit;
    for(int p=0;p<MAX_LOCAL_PLAYER;p++) if(player_device_type[p]==PLAYER_DEVICE_KEYBOARD) {
        const int key=kz_nav_menu_key(p);
        if(key_down[key]) held|=KZ_UI_BIT(KZ_UI_MENU);
        if(window_key_pressed[key]) hit|=KZ_UI_BIT(KZ_UI_MENU);
    }
    // Letters typed in a field, or in the book game, are not menu commands.
    const unsigned typing=global_block_keyboard_timer>0 ? ~0u :
        input_active>0 ? KZ_UI_BIT(KZ_UI_CONFIRM)|KZ_UI_BIT(KZ_UI_LEFT)|KZ_UI_BIT(KZ_UI_RIGHT)|quit : 0;
    if(input_active>0 && window_key_pressed[SDL_SCANCODE_ESCAPE]) { last_input_object=NULL; last_input_item=NO_ITEM; }
    kz_nav.src[0].block|=typing;
    hit&=~typing;
    kz_nav.edge[0]=kz_nav_step(kz_nav.src,held,hit,now);
    for(int p=0;p<MAX_LOCAL_PLAYER;p++) {
        const int on=player_device_type[p]==PLAYER_DEVICE_KEYBOARD, quiet=typing!=0;
        if(quiet) kz_nav.hand[p].block=~0u;
        kz_nav.hand_edge[p]=kz_nav_step(kz_nav.hand+p,on?kz_nav_hand_bits(p,key_down):0,on && !quiet?kz_nav_hand_bits(p,window_key_pressed):0,now);
    }
    for(int pad=0;pad<MAX_JOYSTICK;pad++) {
        unsigned down=0, tap=0;
        if(pad<num_joystick) {
            down=kz_nav_pad_bits(pad,joystick_button_down);
            tap=kz_nav_pad_bits(pad,joystick_button_pressed);
            down|=kz_nav_stick(joystick_position_xy[pad][X],joystick_position_xy[pad][Y],kz_nav.src[pad+1].held);
        }
        kz_nav.edge[pad+1]=kz_nav_step(kz_nav.src+pad+1,down,tap,now);
    }
    const int first=kz_nav_first_keyboard();
    if(first>=0 && !kz_nav.modal && ((kz_nav.popup>>first)&1) && (kz_nav.hand_edge[first]&KZ_UI_BIT(KZ_UI_MENU))) {
        // Escape leaves the list of this player first. The next one opens the pause.
        kz_nav.hand_edge[first]=(kz_nav.hand_edge[first]&~KZ_UI_BIT(KZ_UI_MENU))|KZ_UI_BIT(KZ_UI_BACK);
        kz_nav.edge[0]&=~quit;
    }
    // One button used for both must not confirm and close at once.
    if(kz_nav.modal) for(int s=0;s<KZ_NAV_SOURCES;s++)
        if(kz_nav.edge[s] & KZ_UI_BIT(KZ_UI_CONFIRM)) kz_nav.edge[s]&=~quit;
}

// A pad came or went. Sources follow the SDL instance, not the slot.
static void kz_nav_pads_moved(const int *previous, int old_count) {
    int moved[KZ_NAV_SOURCES]={0};
    for(int n=0;n<old_count && n<MAX_JOYSTICK;n++) {
        const int pad=input_map_joystick_instance_id(previous[n]);
        moved[n+1]=pad<num_joystick ? pad+1 : -2;
    }
    if(kz_nav.owner>0) kz_nav.owner=moved[kz_nav.owner]>0 ? moved[kz_nav.owner] : KZ_NAV_ANYONE;
    if(kz_nav.driver>0) kz_nav.driver=moved[kz_nav.driver]>0 ? moved[kz_nav.driver] : -2;
    for(int s=1;s<KZ_NAV_SOURCES;s++) { kz_nav.src[s].block=~0u; kz_nav.edge[s]=0; }
}

static int kz_nav_pad_free(int pad) { return kz_nav_player(pad+1)<0; }
// Only a pad that has just been connected is handed out. fresh has one bit per pad.
static void kz_nav_give_pads_back(unsigned fresh) {
    for(int rule=1;rule<=2;rule++) for(int p=0;p<MAX_LOCAL_PLAYER;p++) {
        if(kz_pad_lost[p]!=rule) continue;
        if(player_device_type[p]) { kz_pad_lost[p]=0; continue; }
        for(int pad=0;pad<num_joystick;pad++) {
            if(!((fresh>>pad)&1) || !kz_nav_pad_free(pad)) continue;
            if(rule==1 && memcmp(kz_pad_guid+pad,kz_pad_lost_guid+p,sizeof *kz_pad_guid)) continue;
            player_device_type[p]=PLAYER_DEVICE_JOYSTICK_1+pad;
            kz_pad_lost[p]=0;
            break;
        }
    }
}

// ------------------------------------------------------------------ focus ----
static const unsigned char *kz_nav_script_of(const unsigned char *win) {
    const int i=(int)((win-main_window_data[0])/WINDOW_SIZE);
    for(int n=0;n<main_used_window_count;n++) if(main_window_order[n]==i) return main_window_script_start[i];
    return NULL;
}
static void kz_nav_remember(void) {
    // Screens outside the game always open on their first option. WMAIN keeps its own.
    if(!kz_nav.has_focus || !play_game_active) return;
    int at=-1;
    for(int i=0;i<24;i++) if(kz_nav.memory[i].script==kz_nav.focus.script) at=i;
    if(at<0) { at=kz_nav.memory_next; kz_nav.memory_next=(at+1)%24; }
    kz_nav.memory[at].script=kz_nav.focus.script;
    kz_nav.memory[at].box=kz_nav.focus;
}
static void kz_nav_first_focus(void) {
    int at=-1;
    const KzNavBox *list=kz_nav.old;
    for(int i=0;i<kz_nav.old_count && at<0;i++) if(list[i].prefer>1) at=i;
    for(int m=0;m<24 && at<0;m++) for(int i=0;i<kz_nav.old_count && at<0;i++) {
        if(!kz_nav.memory[m].script || kz_nav.memory[m].script!=list[i].script) continue;
        KzNavBox was=kz_nav.memory[m].box;
        was.win=list[i].win;
        if(kz_nav_same(&was,list+i,2.f)) at=i;
    }
    for(int i=0;i<kz_nav.old_count && at<0;i++) if(list[i].prefer) at=i;
    if(at<0) at=kz_nav_group(list,kz_nav.old_count,NULL,0);
    kz_nav.has_focus=at>=0;
    if(at>=0) kz_nav.focus=list[at];
}
static void kz_nav_find_focus(void) {
    const KzNavBox *list=kz_nav.old;
    const int n=kz_nav.old_count;
    if(kz_nav.has_focus) {
        for(int i=0;i<n;i++) if(kz_nav_same(list+i,&kz_nav.focus,1.5f)) {
            kz_nav.focus=list[i]; kz_nav.missing=0; return;
        }
        const int alive=kz_nav_script_of(kz_nav.focus.win)==kz_nav.focus.script &&
                        (!kz_nav.modal || kz_nav.modal==kz_nav.focus.win);
        if(alive && kz_nav.missing++<12) return;       // A pressed button is not drawn as a widget
        if(alive) {
            // The text size setting moves everything, but keeps the order.
            int nearest=-1;
            for(int i=0;i<n && nearest<0;i++) if(list[i].win==kz_nav.focus.win && list[i].kind==kz_nav.focus.kind && list[i].item==kz_nav.focus.item) nearest=i;
            if(nearest<0) nearest=kz_nav_near(list,n,&kz_nav.focus);
            if(nearest>=0) { kz_nav.focus=list[nearest]; kz_nav.missing=0; return; }
        }
        kz_nav_remember();
        kz_nav.has_focus=0;
    }
    if(n) { kz_nav.missing=0; kz_nav_first_focus(); kz_nav_block_all(); }
}

static void kz_nav_keyboard_step(unsigned hit);

extern unsigned short map_current_room;
static void kz_nav_begin(void) {
    memset(kz_nav_equip_drawn,0,sizeof kz_nav_equip_drawn);
    // True for one frame after the party enters another room.
    static int room=-1;
    const int now_in=play_game_active ? map_current_room : -1;
    kz_nav.arrived=room>=0 && now_in>=0 && now_in!=room;
    room=now_in;
    if(!kz_nav.ready) { kz_nav.ready=1; kz_nav.rest_x=mouse_x; kz_nav.rest_y=mouse_y; }
    memcpy(kz_nav.old,kz_nav.box,sizeof(KzNavBox)*kz_nav.count);
    kz_nav.old_count=kz_nav.count;
    kz_nav.count=0;
    kz_nav.drawn=kz_nav.stale=0;
    kz_nav.trap=kz_nav.trap_next; kz_nav.trap_next=0;
    kz_nav.running=NULL;
    const int was=kz_nav.driver;
    kz_nav_devices();
    if(kz_nav.modal && kz_nav.owner>0 && kz_nav.owner>num_joystick) kz_nav.owner=KZ_NAV_ANYONE;

    // Last device used on purpose. A resting or jittering cursor does not count.
    if(mouse_pressed[0] || mouse_pressed[1] || fabsf(mouse_x-kz_nav.rest_x)+fabsf(mouse_y-kz_nav.rest_y)>3.f) kz_nav.driver=KZ_NAV_MOUSE;
    int source=-1;
    if(kz_nav_scope()) for(int s=0;s<KZ_NAV_SOURCES;s++) if(kz_nav.edge[s] && kz_nav_allowed(s)) source=s;
    if(source>=0) kz_nav.driver=source;
    // In the game the cursor stays for a keyboard player, who aims with it.
    if(kz_nav_scope() || kz_nav.driver==KZ_NAV_MOUSE) kz_nav.quiet=0;
    if(!kz_nav_scope()) {
        int pads=1;
        for(int p=0;p<MAX_LOCAL_PLAYER;p++) if(kz_nav_source(p)==0 && local_player_character[p]<MAX_CHARACTER) pads=0;
        for(int s=1;s<KZ_NAV_SOURCES;s++) if(kz_nav.edge[s] && pads) { kz_nav.quiet=1; kz_nav.driver=s; }
        if(!pads || kz_split_mouse_engaged()) {
            kz_nav.quiet=0;
            if(kz_split_mouse_engaged()) kz_nav.driver=KZ_NAV_MOUSE;
        }
        if(kz_nav.quiet) { kz_nav.rest_x=mouse_x; kz_nav.rest_y=mouse_y; }
    }
    if(kz_nav.driver==KZ_NAV_MOUSE || source>=0) { kz_nav.rest_x=mouse_x; kz_nav.rest_y=mouse_y; }

    kz_nav.listen_stop=0;
    if(kz_nav.listen) {
        // The device being configured may send any button. Escape or another pad's Back cancels.
        const int own=kz_nav_source(kz_nav.listen-1);
        kz_nav.listen_stop=window_key_pressed[SDL_SCANCODE_ESCAPE]!=0;
        for(int s=1;s<KZ_NAV_SOURCES;s++) if(s!=own && (kz_nav.edge[s] & KZ_UI_BIT(KZ_UI_BACK))) kz_nav.listen_stop=1;
        memset(kz_nav.edge,0,sizeof kz_nav.edge); 
        memset(kz_nav.hand_edge,0,sizeof kz_nav.hand_edge);
    }
    if(!kz_nav_scope()) {
        // The last focus was on a screen outside the game. It opens on its first option again.
        kz_nav.has_focus=0;
        const int typist=kz_nav.key.player ? kz_nav_source(kz_nav.key.player-1) : -1;
        if(typist<1) kz_nav.key.on=0;
        if(kz_nav.key.on) { kz_nav_keyboard_step(kz_nav.edge[typist]); kz_nav.edge[typist]=0; }
        return;
    }
    if(kz_nav.key.player) kz_nav.key.on=kz_nav.key.player=0;
    if(kz_nav.key.on) {
        unsigned hit=0;
        for(int s=0;s<KZ_NAV_SOURCES;s++) { if(kz_nav_allowed(s)) hit|=kz_nav.edge[s]; kz_nav.edge[s]=0; }
        kz_nav_keyboard_step(hit);
        return;
    }
    const int had=kz_nav.has_focus;
    kz_nav_find_focus();
    if(!kz_nav.has_focus) return;
    if(!had) return;

    if(was==KZ_NAV_MOUSE && source>=0) {
        // Continue from the widget under the cursor. The first press only shows it.
        for(int i=0;i<kz_nav.old_count;i++)
            if(kz_nav.old[i].win==mouse_last_object && kz_nav.old[i].item==mouse_last_item) kz_nav.focus=kz_nav.old[i];
        kz_nav.edge[source]&=~(KZ_UI_DIRS|KZ_UI_BIT(KZ_UI_CONFIRM));
        return;
    }
    if(kz_nav.trap) return;
    for(int s=0;s<KZ_NAV_SOURCES;s++) {
        if(!kz_nav_allowed(s)) continue;
        for(int d=KZ_UI_UP;d<=KZ_UI_RIGHT;d++) {
            if(!(kz_nav.edge[s]&KZ_UI_BIT(d))) continue;
            if(kz_nav.focus.kind==KZ_BOX_SLIDER && d>=KZ_UI_LEFT) continue;
            if(kz_nav.focus.kind==KZ_BOX_SCROLL && d<=KZ_UI_DOWN) continue;
            kz_nav.edge[s]&=~KZ_UI_BIT(d);
            const int at=kz_nav_pick(kz_nav.old,kz_nav.old_count,&kz_nav.focus,d);
            if(at<0) continue;
            kz_nav.focus=kz_nav.old[at];
            if(input_active>0) { last_input_object=NULL; last_input_item=NO_ITEM; }
        }
        const int step=((kz_nav.edge[s]>>KZ_UI_NEXT)&1)-((kz_nav.edge[s]>>KZ_UI_PREV)&1);
        const int at=step ? kz_nav_group(kz_nav.old,kz_nav.old_count,kz_nav.focus.win,step) : -1;
        if(at>=0) { kz_nav.focus=kz_nav.old[at]; kz_nav.edge[s]&=~(KZ_UI_BIT(KZ_UI_PREV)|KZ_UI_BIT(KZ_UI_NEXT)); }
    }
}

static void kz_nav_enter_window(const unsigned char *win) {
    kz_nav.running=win;
    kz_nav.skip=kz_nav.manual=kz_nav.prefer=kz_nav.mark_next=0;
}

// Reports one widget and says how to treat it on this frame.
static unsigned kz_nav_widget(int kind, const unsigned char *win, int item, float l, float t, float r, float b) {
    if(win!=kz_nav.running || !win) return 0;
    if(kz_nav.mark_next && (kind==KZ_BOX_BUTTON || kind==KZ_BOX_TEXT)) {
        if(kz_nav.marks<MAX_LOCAL_PLAYER*2) {
            kz_nav.mark[kz_nav.marks].style=kz_nav.mark_next&3;
            kz_nav.mark[kz_nav.marks].player=kz_nav.mark_next>>2; kz_nav.mark[kz_nav.marks].win=win;
            kz_nav.mark[kz_nav.marks].l=l; kz_nav.mark[kz_nav.marks].t=t;
            kz_nav.mark[kz_nav.marks].r=r; kz_nav.mark[kz_nav.marks++].b=b;
        }
        kz_nav.mark_next=0;
    }
    if(kz_nav.naming && kind==KZ_BOX_TEXT) {
        kz_nav.key_for=kz_nav.naming; kz_nav.naming=0;
        kz_nav.focus=(KzNavBox){win,kz_nav_script_of(win),item,kind,0,l,t,r,b};
        return KZ_NAV_CONFIRM;
    }
    if(kz_nav.modal && (kz_nav.modal!=win || kz_nav.claim!=win)) return KZ_NAV_OFF;
    if(kz_nav.stale || (kz_nav.key.on && !kz_nav.key.player && kind!=KZ_BOX_TEXT)) return KZ_NAV_OFF;
    if(!kz_nav_scope() || kz_nav.skip || kz_nav.manual || r-l<1.f || b-t<1.f) return 0;
    const KzNavBox now={win,kz_nav_script_of(win),item,kind,kz_nav.prefer,l,t,r,b};
    kz_nav.prefer=0;
    if(kz_nav.count<KZ_NAV_BOXES) kz_nav.box[kz_nav.count++]=now;
    if(!kz_nav.has_focus || kz_nav.drawn || !kz_nav_same(&now,&kz_nav.focus,1.5f)) return 0;
    kz_nav.drawn=1;
    kz_nav.focus=now;
    if(!kz_nav_shown()) return 0;
    return KZ_NAV_FOCUS | (kz_nav_take(KZ_UI_CONFIRM) ? KZ_NAV_CONFIRM : 0);
}
static int kz_nav_axis(int less, int more) { return kz_nav_take(more)-kz_nav_take(less); }

// ------------------------------------------------------ on-screen keyboard ----
static const char *const kz_nav_rows[3]={"ABCDEFGHIJ","KLMNOPQRST","UVWXYZ'- ^"};
enum { KZ_KEY_ADD=1, KZ_KEY_DELETE, KZ_KEY_CANCEL, KZ_KEY_DONE };
// TRUE when the text field was chosen with a pad.  A keyboard types into it directly.
static int kz_nav_pad_types(void) {
    if(!kz_nav.key_for) return kz_nav.driver>0;
    const int pad=kz_nav_source(kz_nav.key_for-1)>0;
    if(!pad) kz_nav.key_for=0;
    return pad;
}
static void kz_nav_keyboard_open(const unsigned char *bytes, int size) {
    const char *text=(const char*)bytes;
    memset(&kz_nav.key,0,sizeof kz_nav.key);
    kz_nav.key.on=1;
    kz_nav.key.player=kz_nav.key_for; kz_nav.key_for=0;
    kz_nav.key.cap=size>120 ? 120 : size;
    kz_nav.key.box=kz_nav.focus;
    snprintf(kz_nav.key.before,sizeof kz_nav.key.before,"%s",text);
    snprintf(kz_nav.key.text,sizeof kz_nav.key.text,"%s",text);
    kz_nav.key.shift=!text[0];
    kz_nav.missing=0;
}
static void kz_nav_keyboard_step(unsigned hit) {
    if(kz_nav.missing++>3 || kz_nav_script_of(kz_nav.key.box.win)!=kz_nav.key.box.script) { kz_nav.key.on=0; return; }
    if(mouse_pressed[0] && !kz_nav.key.player) { kz_nav.key.op=KZ_KEY_DONE; return; }
    int x=kz_nav.key.x, y=kz_nav.key.y;     // The last row has three wide keys: 0, 4 and 7
    if(hit&KZ_UI_BIT(KZ_UI_UP)) y=(y+3)&3;
    if(hit&KZ_UI_BIT(KZ_UI_DOWN)) y=(y+1)&3;
    if(y==3) x=x<4 ? 0 : x<7 ? 4 : 7;
    if(hit&KZ_UI_BIT(KZ_UI_LEFT)) x=y==3 ? (x==0?7:x==4?0:4) : (x+9)%10;
    if(hit&KZ_UI_BIT(KZ_UI_RIGHT)) x=y==3 ? (x==0?4:x==4?7:0) : (x+1)%10;
    kz_nav.key.x=x; kz_nav.key.y=y;
    if(hit&KZ_UI_BIT(KZ_UI_ALT)) kz_nav.key.shift^=1;
    if(hit&KZ_UI_BIT(KZ_UI_DEL)) kz_nav.key.op=KZ_KEY_DELETE;
    if(hit&KZ_UI_BIT(KZ_UI_BACK)) kz_nav.key.op=KZ_KEY_CANCEL;
    else if(hit&KZ_UI_BIT(KZ_UI_MENU)) kz_nav.key.op=KZ_KEY_DONE;
    if(hit&KZ_UI_BIT(KZ_UI_CONFIRM)) {
        if(y<3 && kz_nav_rows[y][x]=='^') kz_nav.key.shift^=1;
        else kz_nav.key.op=y<3 ? KZ_KEY_ADD : x==0 ? KZ_KEY_DELETE : x==4 ? KZ_KEY_CANCEL : KZ_KEY_DONE;
    }
}
// Runs inside the text field itself, so a closed window is never written to.
static int kz_nav_keyboard_apply(unsigned char *bytes) {
    char *text=(char*)bytes;
    const int op=kz_nav.key.op;
    int len=strlen(text), done=0;
    kz_nav.key.op=0;
    kz_nav.missing=0;
    if(op==KZ_KEY_ADD && len<kz_nav.key.cap-1) {
        char c=kz_nav_rows[kz_nav.key.y][kz_nav.key.x];
        if(c>='A' && c<='Z' && !kz_nav.key.shift) c+=32;
        text[len++]=c; text[len]=0;
        kz_nav.key.shift=c==' ' || c=='-';
    }
    if(op==KZ_KEY_DELETE && len) { text[--len]=0; kz_nav.key.shift=!len; }
    if(op==KZ_KEY_CANCEL) { strcpy(text,kz_nav.key.before); kz_nav.key.on=0; }
    if(op==KZ_KEY_DONE) { kz_nav.key.on=0; done=1; }
    if(!kz_nav.key.on) kz_nav_block_all();
    snprintf(kz_nav.key.text,sizeof kz_nav.key.text,"%s",text);
    return done;
}

// ---------------------------------------------------------------- drawing ----
static void kz_nav_fill(float l, float t, float r, float b, unsigned rgb, int alpha) {
    unsigned char c[4]={(unsigned char)(rgb>>16),(unsigned char)(rgb>>8),(unsigned char)rgb,(unsigned char)alpha};
    display_texture_off();
    display_color_alpha(c);
    display_start_fan();
      display_vertex_xy(l,t); display_vertex_xy(r,t); display_vertex_xy(r,b); display_vertex_xy(l,b);
    display_end();
    display_texture_on();
}
static void kz_nav_print(const char *text, float x, float y, float size, unsigned rgb) {
    unsigned char c[4]={(unsigned char)(rgb>>16),(unsigned char)(rgb>>8),(unsigned char)rgb,255};
    display_color_alpha(c);
    display_pick_texture(texture_ascii);
    display_string((unsigned char*)text,x,y,size);
}
static void kz_nav_frame(float l, float t, float r, float b) {
    kz_nav_fill(l-3.2f,t-3.2f,r+3.2f,b+3.2f,0x0a0206,255);
    kz_nav_fill(l-2.6f,t-2.6f,r+2.6f,b+2.6f,0xa5670b,255);
    kz_nav_fill(l-2.2f,t-2.2f,r+2.2f,b+2.2f,0xffdd8a,255);
    kz_nav_fill(l-1.4f,t-1.4f,r+1.4f,b+1.4f,0x5b2a09,255);
    kz_nav_fill(l-.7f,t-.7f,r+.7f,b+.7f,0x1a0b1a,255);
}
// Gold corner brackets and two pointers. Shape and motion, not only colour.
static void kz_nav_mark(float l, float t, float r, float b) {
    const float w=.55f, pulse=.6f*fabsf(((main_video_frame_skipped>>1)&31)/15.5f-1.f);
    l-=.8f; t-=.8f; r+=.8f; b+=.8f;
    for(int pass=0;pass<2;pass++) {
        const unsigned rgb=pass ? 0xffdd5a : 0x1a0602;
        const float g=pass ? 0.f : .45f;
        kz_nav_fill(l-g,t-g,r+g,t+w+g,rgb,255); kz_nav_fill(l-g,b-w-g,r+g,b+g,rgb,255);
        kz_nav_fill(l-g,t-g,l+w+g,b+g,rgb,255); kz_nav_fill(r-w-g,t-g,r+g,b+g,rgb,255);
        const float y=(t+b)*.5f, s=2.4f+g, x0=l-1.f-pulse+g, x1=r+1.f+pulse-g;
        unsigned char c[4]={(unsigned char)(rgb>>16),(unsigned char)(rgb>>8),(unsigned char)rgb,255};
        display_texture_off();
        display_color_alpha(c);
        display_start_fan(); display_vertex_xy(x0-s*1.2f,y-s); display_vertex_xy(x0,y); display_vertex_xy(x0-s*1.2f,y+s); display_end();
        display_start_fan(); display_vertex_xy(x1+s*1.2f,y+s); display_vertex_xy(x1,y); display_vertex_xy(x1+s*1.2f,y-s); display_end();
        display_texture_on();
    }
}

// Name of an action on the device in use.
static const char *kz_nav_action_name(int source, int action) {
    static char plain[4][12];
    static int turn;
    if(source<=0) {
        switch(action) {
            case KZ_UI_CONFIRM: return "Enter";
            case KZ_UI_BACK: return play_game_active && !kz_nav.modal ? "Backspace" : "Esc";
            case KZ_UI_MENU: return "Esc";
            case KZ_UI_PREV: return "PgUp";
            case KZ_UI_NEXT: return "PgDn";
        }
        return "";
    }
    static const signed char use[KZ_UI_ACTIONS]={KZ_PAD_UP,KZ_PAD_DOWN,KZ_PAD_LEFT,KZ_PAD_RIGHT,KZ_PAD_A,KZ_PAD_B,
        KZ_PAD_START,KZ_PAD_LB,KZ_PAD_RB,KZ_PAD_X,KZ_PAD_Y};
    const int pad=source-1;
    if(pad>=num_joystick || action<0 || action>=KZ_UI_ACTIONS) return "";
    int button=kz_pad_map[pad][use[action]];
    const int player=kz_nav_player(source);
    if(action==KZ_UI_MENU && player>=0) button=kz_nav_menu_key(player);
    if(!button) return "";
    const char *name=kz_nav_pad_name(pad,button);
    if(name[0]) return name;
    turn=(turn+1)&3;
    snprintf(plain[turn],sizeof plain[turn],"Btn %d",button);
    return plain[turn];
}
// The four real gameplay commands, NOT the menu's fixed confirm/back
// actions. Read the player's currently configured bindings every time.
static const char *kz_nav_binding_name(int player, int button) {
    static char compact[16];
    if(player<0 || player>=MAX_LOCAL_PLAYER || button<0 || button>3) return "None";
    const int raw=player_device_button[player][button], source=kz_nav_source(player);
    if(source<0) return "None";
    if(!raw) return "Unbound";
    if(source>0) {
        const char *name=kz_nav_pad_name(source-1,raw);
        if(*name) return name;
        // Raw SDL pad index, as shown by Controls; analog and D-pad
        // pseudo-buttons have their own names rather than Btn26, etc.
        static const char *extra[]={"DPad U","DPad D","DPad L","DPad R",
            "RStick L","RStick U","LT","RStick R","RStick D","RT"};
        if(raw>=20 && raw<=29) return extra[raw-20];
        snprintf(compact,sizeof compact,"Btn%d",raw);
        return compact;
    }
    const char *name=raw<MAX_KEY ? SDL_GetScancodeName((SDL_Scancode)raw) : "";
    if(*name && strlen(name)<=8) return name;
    if(!strncmp(name,"Keypad ",7) && strlen(name+7)<=5) {
        snprintf(compact,sizeof compact,"KP %s",name+7);
        return compact;
    }
    if((!strncmp(name,"Left ",5) || !strncmp(name,"Right ",6))) {
        const int left=name[0]=='L';
        const char *part=name+(left?5:6);
        if(strlen(part)<=7) {
            snprintf(compact,sizeof compact,"%c%s",left?'L':'R',part);
            return compact;
        }
    }
    if(!strcmp(name,"PrintScreen")) return "PrtScr";
    if(!strcmp(name,"ScrollLock")) return "ScrLock";
    if(!strcmp(name,"CapsLock")) return "CapsLock";
    snprintf(compact,sizeof compact,"Key%d",raw);
    return compact;
}
// Native SoulFu window art and a small contrasting label shadow.
static void kz_nav_label(const char *text,float x,float y,float size) {
    kz_nav_print(text,x+.35f,y+.45f,size,0x1a0b05);
    kz_nav_print(text,x,y,size,0xffffff);
}
// Current WSTATUS equipment-border origin, in that player's own view.
// Four individually framed key badges replace the two generic titles.
// Each sits above its own icon with a visible gap to the next badge.
// They are decorative only: no cursor target or changes to focus/input.
static int kz_nav_equip_hash(const char *s) {
    unsigned v=0;
    while(*s) v=(v*31u+(unsigned char)*s++)&0x7fffffffu;
    return (int)v;
}
static void kz_nav_equip_label(int player,int row) {
    if(player<0 || player>=MAX_LOCAL_PLAYER || row<0 || row>1) return;
    static const char *prefix[]={"L:","R:","I:","II:"};
    for(int slot=0;slot<2;slot++) {
        const int button=row*2+slot;
        char text[20];
        snprintf(text,sizeof text,"%s%s",prefix[button],kz_nav_binding_name(player,button));
        const float n=(float)strlen(text), u=script_window_scale;
        const float cx=script_window_x+(2.f+3.f*slot)*u;
        const float cy=script_window_y+(4.f*row+.5f)*u;
        // SoulFu's outlined warm wood/gold trim, with a dark key face.
        // Stay within the existing title row and leave .36u between badges.
        const float l=cx-1.32f*u, r=cx+1.32f*u;
        const float t=cy-.48f*u, b=cy+.48f*u;
        kz_nav_fill(l,t,r,b,0x160b09,255);
        kz_nav_fill(l+.055f*u,t+.055f*u,r-.055f*u,b-.055f*u,0xb68142,255);
        kz_nav_fill(l+.115f*u,t+.115f*u,r-.115f*u,b-.115f*u,0x302019,255);
        const float size=fminf(u*.73f,2.36f*u/n);
        const float x=cx-size*n*.5f;
        const float y=cy-size*.5f;
        kz_nav_label(text,x,y,size);
        kz_nav_equip_drawn[player][button]=kz_nav_equip_hash(text);
    }
}
static void kz_nav_help_frame(float x,float y,float w,float h) {
    const float scale=2.8f;
    display_window(x-2.f,y-1.f,(w+4.f)/scale,(h+2.f)/scale,scale,65520);
}
static void kz_nav_prompt(const char *text, float y) {
    float size=7.f;
    const float w=(float)strlen(text);
    if(w*size>virtual_x-16.f) size=(virtual_x-16.f)/w;
    const float x=(virtual_x-w*size)*.5f;
    if(y+size>virtual_y-4.f) y=virtual_y-4.f-size;
    if(y<4.f) y=4.f;
    kz_nav_help_frame(x,y,w*size,size);
    kz_nav_label(text,x,y,size);
}
// Slot under the focus: bright corners. Origin of a moving item: a blue frame.
static void kz_nav_slot(int style, float l, float t, float r, float b) {
    for(int pass=0;pass<2;pass++) {
        const float g=pass ? 0.f : .5f, w=.7f, len=style==1 ? (r-l)*.3f : (r-l);
        const float tall=style!=1 ? b-t : len<(b-t)*.4f ? len : (b-t)*.4f;
        const unsigned rgb=pass ? (style==1 ? 0xffdd5a : 0x6fd0ff) : 0x120406;
        for(int c=0;c<4;c++) {
            const float x=c&1 ? r-len : l, y=c&2 ? b-w : t, x2=c&1 ? r-w : l, y2=c&2 ? b-tall : t;
            kz_nav_fill(x-g,y-g,x+len+g,y+w+g,rgb,255);
            kz_nav_fill(x2-g,y2-g,x2+w+g,y2+tall+g,rgb,255);
        }
    }
}
// One line above the window of each player that is using it.
static const char *kz_nav_items_name(int p) {
    static char number[16];
    const int s=kz_nav_source(p), b=player_device_button[p][PLAYER_DEVICE_BUTTON_ITEMS];
    const char *n=s ? kz_nav_pad_name(s-1,b) : SDL_GetScancodeName(b<MAX_KEY ? b : 0);
    if(*n) return n;
    snprintf(number,sizeof number,"Button %d",b);
    return number;
}
static void kz_nav_draw_help(int p) {
    const int mode=kz_nav.help[p].mode, s=kz_nav_source(p);
    if(!mode || s<0) return;
    char text[120];
    char page[40];
    #define KZ_N(a) kz_nav_action_name(s,KZ_UI_##a)
    const int less=kz_nav_page_free(p,KZ_UI_PREV), more=kz_nav_page_free(p,KZ_UI_NEXT);
    snprintf(page,sizeof page,"%s%s%s",less?KZ_N(PREV):"",less && more?"/":"",more?KZ_N(NEXT):"");
    const char *const yes=KZ_N(CONFIRM), *const no=KZ_N(BACK);
    if(!s && p!=kz_nav_first_keyboard()) {
        // Only one player can own Enter and Backspace. The other keyboard hero has the item shortcuts.
        snprintf(text,sizeof text,"P%d  Attack keys: use, equip, trade",p+1);
    } else switch(mode) {
        case 1: snprintf(text,sizeof text,"P%d  %s: Actions  %s: Close  %s: Page",p+1,yes,no,page); break;
        case 2: snprintf(text,sizeof text,"P%d  %s: Select  %s: Close  %s: Shop/Bag",p+1,yes,no,page); break;
        case 3: snprintf(text,sizeof text,"P%d  %s Choose  %s Back",p+1,yes,no); break;
        case 4: snprintf(text,sizeof text,"P%d  %s Place here  %s Cancel",p+1,yes,no); break;
        case 5: snprintf(text,sizeof text,"P%d  %s Close  %s Page",p+1,no,page); break;
        case 6: snprintf(text,sizeof text,"P%d  %s Raise  %s Close  %s Page",p+1,yes,no,page); break;
        case 7:
            if(s) snprintf(text,sizeof text,"P%d  %s This item  %s Yourself  %s Cancel",p+1,yes,KZ_N(ALT),no);
            else snprintf(text,sizeof text,"P%d  %s This item  %s Cancel",p+1,yes,no);
            break;
        case 9: snprintf(text,sizeof text,"P%d  Left/Right Turn page  %s Close",p+1,no); break;
        case 10:
            if(s) snprintf(text,sizeof text,"P%d  %s Start  Hold %s Use  %s Dig  %s Close",p+1,yes,KZ_N(ALT),KZ_N(DEL),no);
            else snprintf(text,sizeof text,"P%d  %s Turn page  %s Close",p+1,page,no);
            break;
        case 11: snprintf(text,sizeof text,"P%d  %s: Open shop",p+1,s>0?KZ_N(MENU):kz_nav_items_name(p)); break;
        case 12: snprintf(text,sizeof text,"P%d  %s Rename  %s Close  %s Page",p+1,yes,no,page); break;
        default: snprintf(text,sizeof text,"P%d  %s: Actions  %s: Close  %s: Page",p+1,yes,no,page); break;
    }
    #undef KZ_N
    // Three or four columns: two short lines instead of tiny letters.
    int players=0;
    for(int i=0;i<MAX_LOCAL_PLAYER;i++) if(local_player_character[i]<MAX_CHARACTER) players++;
    if(players<1 || kz_split.ui>=0) players=1;
    const float wide=virtual_x/players-16.f;
    char *second=NULL;
    if(strlen(text)*7.f>wide) for(char *c=text;(c=strstr(c,"  "));c+=2) {
        if(second && (size_t)(c-text)>strlen(text)/2) break;
        second=c;
    }
    if(second) { *second=0; second+=2; }
    float n=(float)strlen(text);
    if(second && strlen(second)>n) n=(float)strlen(second);
    const float size=n*7.f>wide ? wide/n : 7.f, w=n*size;
    float x=kz_nav.help[p].x-w*.5f, y=kz_nav.help[p].y-2.f;
    x=x<6.f ? 6.f : x+w>virtual_x-6.f ? virtual_x-6.f-w : x;
    if(second) y-=size+1.f;
    if(y<4.f) y=4.f;
    const float h=second ? size*2.f+1.f : size;
    kz_nav_help_frame(x,y,w,h);
    kz_nav_label(text,x+(w-strlen(text)*size)*.5f,y,size);
    if(second) kz_nav_label(second,x+(w-strlen(second)*size)*.5f,y+size+1.f,size);
}
static void kz_nav_draw_personal(void) {
    if(play_game_active && !kz_nav.modal) {
        for(int i=0;i<kz_nav.marks;i++) {
            // A book or another window over it has the actions now.
            const int p=kz_nav.mark[i].player;
            if(((kz_nav.hold>>p)&1) && kz_nav.holder[p]!=kz_nav.mark[i].win) continue;
            const int own=kz_split_ui_in(p);
            if(own) glLoadMatrixf(window_camera_matrix);
            kz_nav_slot(kz_nav.mark[i].style,kz_nav.mark[i].l,kz_nav.mark[i].t,kz_nav.mark[i].r,kz_nav.mark[i].b);
            if(own) kz_split_ui_out();
        }
        for(int p=0;p<MAX_LOCAL_PLAYER;p++) {
            const int own=kz_split_ui_in(p);
            kz_nav_draw_help(p);
            if(own) kz_split_ui_out();
        }
    }
    kz_nav.marks=0;
    for(int p=0;p<MAX_LOCAL_PLAYER;p++) kz_nav.help[p].mode=0;
}
static void kz_nav_draw_keyboard(void) {
    const float u=fminf(11.f,(virtual_x-16.f)/20.f), w=u*20.f, x=(virtual_x-w)*.5f, y=virtual_y<250.f ? 78.f : 112.f;
    kz_nav_frame(x-4.f,y-22.f,x+w+4.f,y+u*7.2f);
    kz_nav_print("Name",x,y-19.f,8.f,0xffeb8a);
    kz_nav_fill(x+40.f,y-20.5f,x+w,y-9.f,0x3a1408,255);
    char line[132];
    snprintf(line,sizeof line,"%s%s",kz_nav.key.text,((main_video_frame_skipped>>3)&1)?"_":"");
    kz_nav_print(line,x+43.f,y-19.f,8.f,0xffffff);
    for(int r=0;r<3;r++) for(int c=0;c<10;c++) {
        const float l=x+c*u*2.f, t=y+r*u*1.75f;
        const int on=r==kz_nav.key.y && c==kz_nav.key.x;
        char s[3]={kz_nav_rows[r][c],0,0};
        if(s[0]>='A' && s[0]<='Z' && !kz_nav.key.shift) s[0]+=32;
        if(s[0]=='^') { s[0]='A'; s[1]='a'; }
        kz_nav_fill(l+.8f,t+.8f,l+u*2.f-.8f,t+u*1.6f-.8f,on?0x99220d:0x620c09,255);
        if(s[0]==' ') kz_nav_fill(l+5.f,t+u,l+u*2.f-5.f,t+u+1.2f,0xfff6de,255);
        else kz_nav_print(s,l+(u*2.f-8.f*strlen(s))*.5f,t+4.5f,8.f,s[1] && kz_nav.key.shift?0xffdd5a:0xfff6de);
        if(on) kz_nav_mark(l+1.5f,t+1.5f,l+u*2.f-1.5f,t+u*1.6f-1.5f);
    }
    static const struct { const char *label; float at, to; int x; } wide[3]={{"Delete",0,6.4f,0},{"Cancel",6.8f,13.2f,4},{"Done",13.6f,20,7}};
    for(int i=0;i<3;i++) {
        const float l=x+wide[i].at*u, r=x+wide[i].to*u, t=y+u*5.35f;
        const int on=kz_nav.key.y==3 && (kz_nav.key.x<4?0:kz_nav.key.x<7?1:2)==i;
        kz_nav_fill(l,t,r,t+u*1.6f,on?0x99220d:0x620c09,255);
        kz_nav_print(wide[i].label,l+(r-l-8.f*strlen(wide[i].label))*.5f,t+4.5f,8.f,0xfff6de);
        if(on) kz_nav_mark(l+1.5f,t+1.5f,r-1.5f,t+u*1.6f-1.5f);
    }
    char help[120];
    const int s=kz_nav.key.player ? kz_nav_source(kz_nav.key.player-1) : kz_nav.driver;
    snprintf(help,sizeof help,"%s Type   %s Delete   %s Upper/lower   %s Done   %s Cancel",kz_nav_action_name(s,KZ_UI_CONFIRM),
        kz_nav_action_name(s,KZ_UI_DEL),kz_nav_action_name(s,KZ_UI_ALT),kz_nav_action_name(s,KZ_UI_MENU),kz_nav_action_name(s,KZ_UI_BACK));
    kz_nav_prompt(help,virtual_y-9.f);
}

static void kz_nav_end(void) {
    kz_nav.running=NULL;
    const unsigned char *before=kz_nav.modal;
    kz_nav.modal=kz_nav.claim; kz_nav.claim=NULL;
    kz_nav.hold=kz_nav.hold_next; kz_nav.hold_next=0;
    if(kz_nav.listen && !kz_nav.listen_next) kz_nav_block_all();
    kz_nav.listen=kz_nav.listen_next; kz_nav.listen_next=0;
    kz_nav.prompt=kz_nav.prompt_next; kz_nav.prompt_next=0;
    kz_nav.popup=kz_nav.popup_next; kz_nav.popup_next=0;
    kz_nav_draw_personal();
    if(kz_split.notice_left>0) {
        kz_split.notice_left-=main_frame_skip;
        kz_nav_prompt(kz_split.notice,24.f);
    }
    if(kz_nav.key.on && kz_nav.key.player && !kz_nav.modal) {
        const int own=kz_split_ui_in(kz_nav.key.player-1);
        kz_nav_draw_keyboard();
        if(own) kz_split_ui_out();
    }
    if(before!=kz_nav.modal) {
        // Boxes seen before the dialog claimed the screen belong to what is behind it.
        kz_nav_remember();
        kz_nav.has_focus=0; kz_nav.count=0;
        kz_nav_block_all();
        if(!kz_nav.modal) kz_nav.owner=KZ_NAV_ANYONE;
    }
    if(!kz_nav_shown()) return;
    if(kz_nav.key.on) { kz_nav_draw_keyboard(); return; }
    if(kz_nav.has_focus && kz_nav.drawn && kz_nav.focus.kind==KZ_BOX_BUTTON)
        kz_nav_fill(kz_nav.focus.l,kz_nav.focus.t,kz_nav.focus.r,kz_nav.focus.b,0xfff0a0,56);
    if(kz_nav.has_focus && kz_nav.drawn) kz_nav_mark(kz_nav.focus.l,kz_nav.focus.t,kz_nav.focus.r,kz_nav.focus.b);
    if(kz_nav.prompt==1) return;
    if(kz_nav.prompt==3) { kz_nav_prompt("This controller has no player yet. Choose Controls.",3.f); return; }
    if(!kz_nav.has_focus && kz_nav.prompt!=2) return;
    char help[120];
    const int s=kz_nav.driver<0 ? 0 : kz_nav.driver;
    int n=snprintf(help,sizeof help,"%s Select   %s Back",kz_nav_action_name(s,KZ_UI_CONFIRM),kz_nav_action_name(s,KZ_UI_BACK));
    if(kz_nav.prompt==2) n=snprintf(help,sizeof help,"%s Select",kz_nav_action_name(s,KZ_UI_CONFIRM));
    if(kz_nav.has_focus && (kz_nav.focus.kind==KZ_BOX_SLIDER || kz_nav.focus.kind==KZ_BOX_SCROLL))
        n=snprintf(help,sizeof help,"%s Adjust   %s Back",kz_nav.focus.kind==KZ_BOX_SLIDER?"Left/Right":"Up/Down",kz_nav_action_name(s,KZ_UI_BACK));
    if(kz_nav.listen) n=snprintf(help,sizeof help,"Press the new button");
    else if(n<90 && kz_nav_group(kz_nav.box,kz_nav.count,NULL,1)>=0)
        snprintf(help+n,sizeof help-n,"   %s/%s Panel",kz_nav_action_name(s,KZ_UI_PREV),kz_nav_action_name(s,KZ_UI_NEXT));
    kz_nav_prompt(help,play_game_active ? 4.f : 291.f);     // The heroes' bars are at the bottom
}
// Tooltips follow the focus instead of a resting cursor.
static void kz_nav_text_place(float *x, float *y) {
    if(!kz_nav_shown() || !kz_nav.has_focus) return;
    *x=kz_nav.focus.l-12.f; *y=kz_nav.focus.b-9.f;
}

// --------------------------------------------------------------- gameplay ----
static int kz_nav_captured(int player) {
    return play_game_active && (kz_nav.modal || ((kz_nav.hold>>player)&1));
}
static int kz_nav_is_down(int p, int b) {
    const int s=kz_nav_source(p), button=player_device_button[p][b];
    if(s==0) return button && key_down[button%MAX_KEY];
    return s>0 && button && button<MAX_JOYSTICK_BUTTON && joystick_button_down[s-1][button];
}
// Buttons that move or confirm inside a pad inventory are not item shortcuts.
static int kz_nav_reserved(int p, int b) {
    const int s=kz_nav_source(p), button=player_device_button[p][b];
    if(!button || s<0) return 0;
    if(s==0) {
        if(p!=kz_nav_first_keyboard()) return 0;
        unsigned char one[MAX_KEY]={0};
        one[button%MAX_KEY]=1;
        return kz_nav_key_bits(one)!=0 || button==SDL_SCANCODE_BACKSPACE || button==SDL_SCANCODE_ESCAPE;
    }
    for(int i=0;i<KZ_PAD_COUNT;i++) {
        if(i==KZ_PAD_X || i==KZ_PAD_Y || i==KZ_PAD_START || i==KZ_PAD_SELECT) continue;
        if(kz_pad_map[s-1][i]==button) return 1;
    }
    return button==kz_nav_menu_key(p);
}

// Last step of input_update().
static void kz_nav_gate(void) {
    for(int p=0;p<MAX_LOCAL_PLAYER;p++) {
        const int before=kz_nav.state[p];
        const int now=!play_game_active ? 0 : kz_nav_captured(p) ? 2 : !player_device_controls_active[p] ? 1 : 0;
        kz_nav.state[p]=now;
        if(now==1 && before!=1) {
            // Walking into the inventory must not walk the selection as well.
            const int s=kz_nav_source(p);
            if(s>0) { kz_nav_block(kz_nav.src+s); kz_nav.edge[s]&=KZ_UI_BIT(KZ_UI_MENU); }
            kz_nav_block(kz_nav.hand+p); kz_nav.hand_edge[p]=0;
        }
        const int id=local_player_character[p];
        const unsigned char *hero=id<MAX_CHARACTER && main_character_on[id] ? main_character_data[id] : NULL;
        if(now && !before) for(int b=0;b<4;b++) kz_nav.owed[p][b]=hero && ((hero[199]>>(4+b))&1);
        if(before && !now) {
            // The press that closed the menu, and anything still held, is spent.
            for(int b=0;b<5;b++) kz_nav.swallow[p][b]=1;
        }
        if(now==2) {
            player_device_xy[p][X]=player_device_xy[p][Y]=0;
            player_device_inventory_toggle[p]=player_device_inventory_down[p]=FALSE;
        }
        for(int b=0;b<4;b++) {
            if(now) {
                player_device_button_unpressed[p][b]=FALSE;
                if(now==2) player_device_button_pressed[p][b]=FALSE;
                player_device_button_pressed_copy[p][b]=now==1 && player_device_button_pressed[p][b] &&
                    (player_device_inventory_down[p] || !kz_nav_reserved(p,b));
                continue;
            }
            const int down=kz_nav_is_down(p,b);
            if(kz_nav.swallow[p][b]) {
                player_device_button_pressed[p][b]=player_device_button_pressed_copy[p][b]=FALSE;
                player_device_button_unpressed[p][b]=FALSE;
                if(!down) {
                    // A hold that began before the menu ends now, exactly once.
                    if(kz_nav.owed[p][b] && hero) player_device_button_unpressed[p][b]=TRUE;
                    kz_nav.swallow[p][b]=kz_nav.owed[p][b]=0;
                }
            }
        }
        if(!now && kz_nav.swallow[p][4]) {
            player_device_inventory_toggle[p]=FALSE;
            if(!player_device_inventory_down[p]) kz_nav.swallow[p][4]=0;
            player_device_inventory_down[p]=FALSE;
        }
    }
}

// ----------------------------------------------------------------- config ----
static struct { unsigned char bytes[128], type[MAX_LOCAL_PLAYER], valid; unsigned short button[MAX_LOCAL_PLAYER][MAX_PLAYER_DEVICE_BUTTON]; } kz_nav_saved;
static void kz_nav_config(int restore) {
    unsigned char *entry=sdf_find_filetype("CONFIG",SDF_FILE_IS_DAT);
    if(!entry) return;
    unsigned char *data=(unsigned char*)sdf_index_get_data(entry)+256;
    if(!restore) {
        memcpy(kz_nav_saved.bytes,data,128);
        memcpy(kz_nav_saved.type,player_device_type,sizeof kz_nav_saved.type);
        memcpy(kz_nav_saved.button,player_device_button,sizeof kz_nav_saved.button);
        kz_nav_saved.valid=1;
    } else if(kz_nav_saved.valid) {
        memcpy(data,kz_nav_saved.bytes,128);
        memcpy(player_device_button,kz_nav_saved.button,sizeof kz_nav_saved.button);
        for(int p=0;p<MAX_LOCAL_PLAYER;p++) {
            // A pad that left while the screen was open stays out.
            const int type=kz_nav_saved.type[p];
            player_device_type[p]=type-PLAYER_DEVICE_JOYSTICK_1<num_joystick ? type : PLAYER_DEVICE_NONE;
        }
    }
}

// Explicit restore. Pads get the layout of player 1, so no command is left
// unbound and Start stays free for Menu.
static void kz_nav_defaults(int p) {
    static const unsigned short keys[MAX_PLAYER_DEVICE_BUTTON]={0x18,0x0c,0x0d,0x0e,0x12,0x1a,0x16,0x04,0x07,0};
    static const unsigned short pad[MAX_PLAYER_DEVICE_BUTTON]={1,2,3,4,5,25,28,24,27,0};
    const int type=player_device_type[p];
    if(type==PLAYER_DEVICE_KEYBOARD) {
        // One keyboard cannot serve two players with the same keys.
        for(int o=0;o<MAX_LOCAL_PLAYER;o++) if(o!=p && player_device_type[o]==PLAYER_DEVICE_KEYBOARD && o<p) return;
        memcpy(player_device_button[p],keys,sizeof keys);
    } else if(type) memcpy(player_device_button[p],pad,sizeof pad);
}

// Held direction of whoever may use the open menu, -100 to 100.
static int kz_nav_axis_held(int vertical) {
    int best=0;
    for(int s=0;s<KZ_NAV_SOURCES;s++) {
        if(!kz_nav_allowed(s) || (s && s>num_joystick)) continue;
        const unsigned h=kz_nav.src[s].held & ~kz_nav.src[s].block;
        int v=vertical ? !!(h&KZ_UI_BIT(KZ_UI_DOWN))-!!(h&KZ_UI_BIT(KZ_UI_UP)) : !!(h&KZ_UI_BIT(KZ_UI_RIGHT))-!!(h&KZ_UI_BIT(KZ_UI_LEFT));
        v*=100;
        if(s && !v) v=(int)(joystick_position_xy[s-1][vertical]*100.f);
        if(abs(v)>abs(best)) best=v;
    }
    return best;
}

// ---------------------------------------------------------------- scripts ----
static int kz_nav_usable(int id);       // In kz_items.h, which is read later
static void kz_nav_set(int command, int key, int value) {
    switch(command) {
        case KZ_SET_EQUIP_LABEL: kz_nav_equip_label(key,value); break;
        case KZ_SET_MODAL:
            if(kz_nav.claim!=kz_nav.running) kz_nav.count=0;
            kz_nav.claim=kz_nav.running;
            break;
        case KZ_SET_HOLD: if(value>=0 && value<MAX_LOCAL_PLAYER) { kz_nav.hold_next|=1<<value; kz_nav.holder[value]=kz_nav.running; } break;
        case KZ_SET_SKIP: kz_nav.skip=value!=0; break;
        case KZ_SET_PREFER: kz_nav.prefer=value>1 ? 2 : 1; break;
        case KZ_SET_RESET: kz_nav.stale=1; kz_nav.has_focus=0; kz_nav.count=0; kz_nav.missing=0; kz_nav_block_all(); break;
        case KZ_SET_MEMORY: if(key>=0 && key<8) kz_nav.value[key]=value; break;
        case KZ_SET_LISTEN: kz_nav.listen_next=1+(value&(MAX_LOCAL_PLAYER-1)); break;
        case KZ_SET_CONFIG: kz_nav_config(value); break;
        case KZ_SET_WAITPAD: if(value>=0 && value<MAX_LOCAL_PLAYER) kz_pad_lost[value]=2; break;
        case KZ_SET_DEFAULTS: if(value>=0 && value<MAX_LOCAL_PLAYER) kz_nav_defaults(value); break;
        case KZ_SET_MANUAL: kz_nav.manual=1; break;
        case KZ_SET_PROMPT: kz_nav.prompt_next=value; break;
        case KZ_SET_NOTE: if(key>=0 && key<MAX_LOCAL_PLAYER*16) kz_nav.note[key>>4][key&15]=value; break;
        case KZ_SET_MARK: kz_nav.mark_next=value|(key&3)<<2; break;
        case KZ_SET_NAMING: kz_nav.naming=1+(value&3); break;
        case 19: kz_split_note_drag(value); break;
        case 20: kz_split_note_hover(kz_nav.running,key,value); break;
        case KZ_SET_POPUP: if(value>=0 && value<MAX_LOCAL_PLAYER) kz_nav.popup_next|=1<<value; break;
        case KZ_SET_UNCAST: enchant_cursor_active=FALSE; break;
        case KZ_SET_HELP:
            if(key>=0 && key<MAX_LOCAL_PLAYER && kz_nav.running) {
                float at[2];
                memcpy(at,kz_nav.running,sizeof at);
                kz_nav.help[key].mode=value;
                kz_nav.help[key].x=at[0];
                kz_nav.help[key].y=at[1]-(value==9 || value==10 ? 10.6f : 3.3f)*script_window_scale;
            }
            break;
    }
}
static intptr_t kz_nav_get(int command, int key) {
    const int player=(key>>4)&(MAX_LOCAL_PLAYER-1), action=key&15;
    switch(command) {
        case KZ_GET_TAKE: return kz_nav.trap ? 0 : kz_nav_take(key);
        case KZ_GET_PLAYER: return kz_nav_take_player(player,action);
        case KZ_GET_DEVICE: return kz_nav.driver==KZ_NAV_MOUSE ? 0 : kz_nav.driver>0 ? 2 : 1;
        case KZ_GET_NAME: return (intptr_t) kz_nav_action_name(key>=0 ? kz_nav_source(player) : kz_nav.driver,action);
        case KZ_GET_BINDING_NAME: return (intptr_t) kz_nav_binding_name(player,action);
        case KZ_GET_MEMORY: return key>=0 && key<8 ? kz_nav.value[key] : 0;
        case KZ_GET_ANYKEY:
            if(mouse_pressed[0]) return 1;
            for(int s=0;s<KZ_NAV_SOURCES;s++) if(kz_nav.edge[s] & ~KZ_UI_DIRS) { kz_nav_block_all(); return 1; }
            return 0;
        case KZ_GET_PADNAME: return (intptr_t) kz_nav_pad_name(kz_nav_source((key>>5)&(MAX_LOCAL_PLAYER-1))-1,key&31);
        case KZ_GET_OWNER: return kz_nav.owner<0 ? 0 : kz_nav_player(kz_nav.owner)+1;
        case KZ_GET_MENUKEY: return kz_nav_menu_key(key&(MAX_LOCAL_PLAYER-1));
        case KZ_GET_CANCEL: return kz_nav.listen_stop;
        case KZ_GET_AXIS: return kz_nav_axis_held(key&1);
        case KZ_GET_NOTE: return key>=0 && key<MAX_LOCAL_PLAYER*16 ? kz_nav.note[key>>4][key&15] : 0;
        case KZ_GET_USABLE: return kz_nav_usable(key);
        case KZ_GET_CASTER: return enchant_cursor_active ? enchant_cursor_character : 65535;
        case KZ_GET_HELD: {
            const int s=kz_nav_source(player);
            const KzNavSource *src=s>0 ? kz_nav.src+s : kz_nav.hand+player;
            return s>=0 && ((src->held & ~src->block)>>action)&1;
        }
        case KZ_GET_ARRIVED: return kz_nav.arrived;
        case KZ_GET_ARRANGE: return kz_split_arrange((key>>8)&(MAX_LOCAL_PLAYER-1),key&255);
        case KZ_GET_HEIGHT: return kz_split_height(key&(MAX_LOCAL_PLAYER-1));
        case KZ_GET_SPLIT: return kz_split_view(key&(MAX_LOCAL_PLAYER-1)) != NULL;
        case 35: return kz_split.active && play_game_active; // UI_MAP_COMPACT
        case 22: return kz_split.active;
        case 23: return kz_split.active && kz_split.drag_item>0 && mouse_down[0];
        case 24: return kz_split_queue_drop();
        case 25: return kz_split_drop_slot(kz_nav.running,key);
        case KZ_GET_ONLINE: { const int s=kz_nav_source(key&(MAX_LOCAL_PLAYER-1)); return s<0 ? 0 : s ? 2 : 1; }
        case KZ_GET_UNUSEDPAD: return kz_nav.driver>0 && kz_nav_player(kz_nav.driver)<0;
    }
    return 0;
}
