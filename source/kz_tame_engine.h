#include "kz_tame_rules.h"

enum { KZ_TAME_ITEM=135, KZ_ELF_CLASS=4 };
typedef struct {
    KzTameIdentity actor, companion;
    KzTameHold hold;
    KzTameWindow offer;
    uint32_t damage, actor_damage;
    unsigned char owns, held, needs_release, button;
} KzTamePlayer;
typedef struct {
    KzTameWindow retry;
    unsigned char hp, str, dex, intel;
} KzTameAnimal;

static KzTamePlayer kz_tame_players[MAX_LOCAL_PLAYER];
static KzTameAnimal kz_tame_animals[MAX_CHARACTER];


static unsigned short kz_tame_u16(const unsigned char *p) {
    unsigned short out; memcpy(&out,p,2); return out;
}
static void kz_tame_put16(unsigned char *p,unsigned short v) {memcpy(p,&v,2);}
static float kz_tame_float(const unsigned char *p) {float v;memcpy(&v,p,4);return v;}
static KzTameIdentity kz_tame_id(unsigned i) {
    KzTameIdentity id={i<MAX_CHARACTER?kz_tame_generation[i]:0,(uint16_t)i};
    return id;
}
static int kz_tame_alive(KzTameIdentity id) {
    return id.slot<MAX_CHARACTER && main_character_on[id.slot] &&
           kz_tame_generation[id.slot]==id.generation && main_character_data[id.slot][82];
}
static enum KzTameRank kz_tame_rank(unsigned i) {
    const char *s=(const char *)main_character_script_name[i];
    return kz_tame_species(s,main_character_data[i][240],
                           map_current_room<MAX_MAP_ROOM && (map_room_data[map_current_room][13]&MAP_ROOM_FLAG_BOSS));
}
static float kz_tame_range_sq(const unsigned char *a,const unsigned char *b) {
    const float x=kz_tame_float(a)-kz_tame_float(b),y=kz_tame_float(a+4)-kz_tame_float(b+4);
    return x*x+y*y;
}
#include "kz_target_aim.h"
static int kz_tame_idle(const unsigned char *b) {
    return b[65]==ACTION_STAND || b[65]==ACTION_WALK;
}
static int kz_tame_reserved(unsigned player,KzTameIdentity id) {
    for(unsigned p=0;p<MAX_LOCAL_PLAYER;p++)
        if(p!=player && kz_tame_players[p].hold.active && kz_tame_equal(kz_tame_players[p].hold.target,id))return 1;
    return 0;
}
static int kz_tame_check(unsigned player,KzTameIdentity actor,KzTameIdentity target,int initial) {
    if(!kz_tame_alive(actor)||!kz_tame_alive(target)||target.slot==actor.slot)return 0;
    const unsigned char *a=main_character_data[actor.slot],*b=main_character_data[target.slot];
    if(a[204]!=KZ_ELF_CLASS || a[78]!=TEAM_GOOD || (b[78]!=TEAM_MONSTER && b[78]!=TEAM_EVIL) ||
       !kz_tame_eligible(kz_tame_rank(target.slot),a[73],a[87]) ||
       (b[96]&2) || b[80]>=255 || b[79]<64 || (kz_tame_u16(b+60)&CHAR_NO_COLLISION) ||
       kz_tame_u16(b+42) || kz_tame_u16(b+106)<MAX_CHARACTER ||
       kz_tame_u16(b+164)<MAX_CHARACTER || !kz_tame_idle(a) || !kz_tame_idle(b) ||
       kz_tame_reserved(player,target))return 0;
    const unsigned owner=kz_tame_u16(b+76), focused=kz_tame_u16(b+62);
    if(owner<MAX_CHARACTER && owner!=target.slot && main_character_on[owner])return 0;
    // Don't steal an animal already engaged with another hero.
    if(focused!=actor.slot && focused<MAX_CHARACTER && focused!=target.slot &&
       main_character_on[focused] && main_character_data[focused][82] &&
       main_character_data[focused][78]==TEAM_GOOD &&
       kz_tame_range_sq(b,main_character_data[focused])<100.f)return 0;
    const float dx=kz_tame_float(b)-kz_tame_float(a),dy=kz_tame_float(b+4)-kz_tame_float(a+4);
    const float z0=kz_tame_float(a+8),z1=kz_tame_float(b+8);
    const int hovering=!!(kz_tame_u16(b+60)&CHAR_HOVER_ON);
    if(dx*dx+dy*dy>36.f || fabsf(z0-z1)>(hovering?6.f:1.3f))return 0;
    if(hovering && fabsf(kz_tame_float(a+44)-kz_tame_float(b+44))>1.3f)return 0;
    if(initial==1 && dx*kz_tame_float(a+120)+dy*kz_tame_float(a+124)<0.f)return 0;
    for(unsigned q=1;q<4;q++){
        const float t=q*.25f;
        const float floor=room_heightmap_height_slow(roombuffer,kz_tame_float(a)+dx*t,kz_tame_float(a+4)+dy*t);
        if(floor>z0+(z1-z0)*t+1.25f)return 0;
    }
    if(initial && kz_tame_window_has(&kz_tame_animals[target.slot].retry,target,main_game_frame,KZ_TAME_RETRY))return 0;
    return 1;
}
static int kz_tame_owned(KzTamePlayer *s) {
    return s->owns && kz_tame_alive(s->companion) &&
           kz_tame_u16(main_character_data[s->companion.slot]+76)==s->actor.slot;
}
static void kz_tame_grow(KzTamePlayer *s) {
    if(!kz_tame_owned(s))return;
    unsigned char *animal=main_character_data[s->companion.slot];
    const unsigned char *elf=main_character_data[s->actor.slot];
    const KzTameAnimal *stats=kz_tame_animals+s->companion.slot;
    animal[80]=(unsigned char)kz_tame_max_hp(stats->hp,elf[73],elf[80]);
    animal[86]=(unsigned char)kz_tame_stat(stats->str,elf[86]);
    animal[87]=(unsigned char)kz_tame_stat(stats->dex,elf[87]);
    animal[88]=(unsigned char)kz_tame_stat(stats->intel,elf[88]);
    if(animal[82]>animal[80])animal[82]=animal[80];
}
static void kz_tame_release(KzTameIdentity id) {
    if(!kz_tame_alive(id))return;
    unsigned char *a=main_character_data[id.slot];
    const KzTameAnimal *old=kz_tame_animals+id.slot;
    kz_tame_put16(a+76,65535);
    kz_tame_put16(a+62,65535);
    a[78]=TEAM_NEUTRAL;
    a[192]=3; // Wander, no retaliation toward the former owner.
    a[80]=old->hp;
    if(a[81]>=a[80])a[81]=a[80]-1;
    if(a[82]>a[80]-a[81])a[82]=a[80]-a[81];
    a[86]=old->str;a[87]=old->dex;a[88]=old->intel;
    fast_run_script(main_character_script_start[id.slot],FAST_FUNCTION_MODELSETUP,a);
    fast_run_script(main_character_script_start[id.slot],FAST_FUNCTION_DEFENSERATING,a);
}
static void kz_tame_capture(KzTamePlayer *s,KzTameIdentity id) {
    unsigned char *a=main_character_data[id.slot];
    KzTameAnimal *stats=kz_tame_animals+id.slot;
    KzTameIdentity old=s->companion;
    const int had=kz_tame_owned(s);
    stats->hp=a[80];stats->str=a[86];stats->dex=a[87];stats->intel=a[88];
    a[78]=main_character_data[s->actor.slot][78];
    kz_tame_put16(a+76,s->actor.slot);
    kz_tame_put16(a+62,65535);
    kz_tame_put16(a+70,0);
    a[73]=1;
    a[192]=4;
    a[249]=255; // Stock MAPOBJECTDEFEATED marker: no respawn farming.
    kz_item_clear(a,KZ_BAG,6);
    s->companion=id; s->owns=1; s->offer.active=0;
    kz_tame_grow(s);
    if(had)kz_tame_release(old);
    fast_run_script(main_character_script_start[id.slot],FAST_FUNCTION_MODELSETUP,a);
    fast_run_script(main_character_script_start[id.slot],FAST_FUNCTION_DEFENSERATING,a);
}
static void kz_tame_stop(KzTamePlayer *s) {
    if(s->hold.active && kz_tame_alive(s->hold.target))
        kz_tame_window_set(&kz_tame_animals[s->hold.target.slot].retry,s->hold.target,main_game_frame);
    s->hold.active=0;
    s->held=0;
}
static int kz_tame_cursor_filter(unsigned p,KzTameIdentity actor,KzTameIdentity target,int kind) {
    return kz_tame_check(p,actor,target,2);
}
static int kz_tame_input(unsigned p,unsigned character) {
    KzTamePlayer *s=kz_tame_players+p;
    const KzTameIdentity actor=kz_tame_id(character);
    if(!kz_tame_equal(s->actor,actor)){
        kz_tame_stop(s);
        if(kz_tame_owned(s))kz_tame_release(s->companion);
        memset(s,0,sizeof *s);s->actor=actor;
    }
    if(!kz_tame_alive(actor)){
        kz_tame_stop(s);if(kz_aims[p].kind==KZ_AIM_TAME)kz_aim_clear(p);
        return 0;
    }
    unsigned char *a=main_character_data[character];
    if(a[204]!=KZ_ELF_CLASS){kz_tame_stop(s);if(kz_aims[p].kind==KZ_AIM_TAME)kz_aim_clear(p);return 0;}
    kz_tame_grow(s);
    if(!player_device_controls_active[p] || !player_device_type[p] ||
       player_device_inventory_toggle[p] || pause_active || kz_tame_u16(a+42) ||
       kz_tame_u16(a+164)<MAX_CHARACTER || !kz_tame_idle(a)){
        kz_tame_stop(s);kz_aim_clear(p);
        return 0;
    }
    if(kz_item_get(a,KZ_LEFT+s->button)!=KZ_TAME_ITEM){kz_tame_stop(s);kz_aim_clear(p);s->needs_release=0;}
    KzAim *aim=kz_aims+p;
    if(aim->kind==KZ_AIM_TAME || s->hold.active){
        for(unsigned b=0;b<4;b++)if(b!=s->button && player_device_button_pressed[p][b]){
            kz_tame_stop(s);kz_aim_clear(p);
            player_device_button_pressed[p][b]=player_device_button_unpressed[p][b]=0;
            return 1;
        }
    }
    for(unsigned b=0;b<4;b++)if(kz_item_get(a,KZ_LEFT+b)==KZ_TAME_ITEM){
        const int pressed=player_device_button_pressed[p][b];
        const int released=player_device_button_unpressed[p][b];
        player_device_button_pressed[p][b]=0;
        player_device_button_unpressed[p][b]=0;
        if(pressed && !released){
            if(s->hold.active){kz_tame_stop(s);kz_aim_clear(p);s->needs_release=1;}
            else if(!aim->kind && !s->needs_release){
                s->button=(unsigned char)b;kz_aim_start(p,character,b,KZ_AIM_TAME);
            }
        }
        if(released && b==s->button){
            if(aim->kind==KZ_AIM_TAME && kz_aim_tick(p,character,6.f,kz_tame_cursor_filter,0)){
                KzTameIdentity target=aim->target;
                if(kz_tame_check(p,actor,target,2)){
                    s->held=1;s->damage=kz_tame_damage_serial[target.slot];
                    s->actor_damage=kz_tame_damage_serial[character];
                    kz_tame_start(&s->hold,target,main_game_frame,main_character_data[target.slot][82]);
                    message_add("Taming...",NULL,0);
                }
            }
            if(aim->kind==KZ_AIM_TAME && !s->hold.active)message_add("No eligible animal selected.",NULL,0);
            kz_aim_clear(p);s->needs_release=0;
        }
    }
    if(aim->kind==KZ_AIM_TAME){
        kz_aim_tick(p,character,6.f,kz_tame_cursor_filter,0);
        return 1;
    }
    if(!s->hold.active)return 0;
    const KzTameIdentity target=s->hold.target;
    const int good=kz_tame_check(p,actor,target,0);
    if(good && !(main_game_frame&1)){
        const unsigned char *b=main_character_data[target.slot];
        kz_aim_spark(character,kz_tame_float(b),kz_tame_float(b+4),kz_tame_float(b+8)+b[175]*.5f,2.5f,0,1);
    }
    const int occupied=kz_tame_owned(s);
    const int confirmed=kz_tame_window_has(&s->offer,target,main_game_frame,KZ_TAME_CONFIRM);
    switch(kz_tame_update(&s->hold,target,main_game_frame,s->held,good,
           good?main_character_data[target.slot][82]:0,
           good&&(s->damage!=kz_tame_damage_serial[target.slot] ||
                  s->actor_damage!=kz_tame_damage_serial[character]),occupied,confirmed)){
        case KZ_TAME_CANCEL:
            kz_tame_window_set(&kz_tame_animals[target.slot].retry,target,main_game_frame);
            message_add("Taming interrupted.",NULL,0);
            break;
        case KZ_TAME_REPLACE:
            kz_tame_window_set(&s->offer,target,main_game_frame);
            message_add("Aim and release Tame on this animal again to switch.",NULL,0);
            break;
        case KZ_TAME_READY:
            kz_tame_capture(s,target);
            message_add("Animal tamed!",NULL,0);
            break;
        default:break;
    }
    return s->hold.active;
}
static int kz_tame_hesitate(unsigned animal) {
    for(unsigned p=0;p<MAX_LOCAL_PLAYER;p++){
        const KzTamePlayer *s=kz_tame_players+p;
        if(!s->hold.active || s->hold.target.slot!=animal ||
           !kz_tame_check(p,s->actor,s->hold.target,0) ||
           s->damage!=kz_tame_damage_serial[animal] ||
           s->actor_damage!=kz_tame_damage_serial[s->actor.slot])continue;
        unsigned char *b=main_character_data[animal];
        const unsigned char *a=main_character_data[s->actor.slot];
        const float dx=kz_tame_float(a)-kz_tame_float(b),dy=kz_tame_float(a+4)-kz_tame_float(b+4);
        kz_tame_put16(b+56,(unsigned short)(short)(atan2f(dy,dx)*(65536.f/(2.f*PI))));
        memcpy(b+12,b,8);
        kz_tame_put16(b+176,1);
        return 1;
    }
    return 0;
}
