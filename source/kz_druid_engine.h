// Druid stays CPLAYER, with the original inventory, team and save identity.
#include "kz_druid_form.h"
enum { KZ_DRUID=8, KZ_FORM_BYTE=218, KZ_SHAPE_BUTTON=3, KZ_SHAPE_SLOT=245, KZ_JUMP=1 };
typedef struct {
    uint32_t generation, pressed, reverted, strike;
    uint32_t shift_at, shift_damage, wheel_damage, last_shift;
    unsigned char pending, next_form, shifted;
    unsigned char attack; // wolf, spider, bear, bat and draco actions
    unsigned short room, actor;
    unsigned char active, button, focus, cooling, hit_cooldown, dead, flight;
    float flight_floor;
} KzDruidInput;
static KzDruidInput kz_druid_p[MAX_LOCAL_PLAYER];

static int kz_druid_actor(unsigned i) {
    return i<MAX_CHARACTER && main_character_on[i] && main_character_data[i][204]==KZ_DRUID &&
        !strncmp((const char *)main_character_script_name[i],"CPLAYER",8);
}
static void kz_druid_u16put(unsigned char *p,unsigned short v) { memcpy(p,&v,2); }
static int kz_druid_air_form(unsigned form){return form==KZ_BAT || form==KZ_DRACO;}
static int kz_druid_in_flight(const unsigned char *c){
    return kz_druid_air_form(c[KZ_FORM_BYTE]) && !!(kz_tame_u16(c+60)&CHAR_HOVER_ON);
}
static void kz_druid_land(unsigned char *c){
    if(!(kz_tame_u16(c+60)&CHAR_HOVER_ON))return;
    // Restore ordinary player gravity, request the floor event, do not teleport.
    kz_druid_u16put(c+60,(kz_tame_u16(c+60)&~(CHAR_HOVER_ON|CHAR_ON_GROUND|CHAR_ON_PLATFORM))|CHAR_GRAVITY_ON|CHAR_FALL_ON);
    const float zero=0.f;
    memcpy(c+20,&zero,4);memcpy(c+32,&zero,4);
}
static int kz_druid_stable(const unsigned char *c) {
    return c[82] && !kz_tame_u16(c+42) && kz_tame_u16(c+164)>=MAX_CHARACTER &&
        kz_tame_u16(c+106)>=MAX_CHARACTER && ((kz_tame_u16(c+60)&(CHAR_ON_GROUND|CHAR_ON_PLATFORM)) || kz_druid_in_flight(c)) &&
        (c[65]==ACTION_STAND || c[65]==ACTION_WALK);
}
static void kz_druid_refresh(unsigned id,int function) {
    void *old=current_object_data;
    unsigned short item=current_object_item;
    fast_run_script(main_character_script_start[id],function,main_character_data[id]);
    current_object_data=old;
    current_object_item=item;
}
static void kz_druid_form(unsigned id,int form) {
    unsigned char *c=main_character_data[id];
    if(kz_druid_air_form(c[KZ_FORM_BYTE]))kz_druid_land(c);
    for(unsigned p=0;p<MAX_LOCAL_PLAYER;p++)if(local_player_character[p]==id)kz_druid_p[p].flight=0;
    c[KZ_FORM_BYTE]=(unsigned char)form;c[219]=0;
    c[65]=c[66]=ACTION_STAND;
    // Set the actual first frame of the new rig, not a stale old rig frame.
    kz_druid_refresh(id,FAST_FUNCTION_MODELSETUP);
    kz_druid_refresh(id,FAST_FUNCTION_DEFENSERATING);
    unsigned char *rdy=model_slot_get_ptr(c+256);
    if(rdy)kz_druid_u16put(c+178,kz_tame_u16(rdy+6+2*ACTION_STAND));
    c[198]=c[199]=0;
}
enum { KZ_SHIFT_FRAMES=10, KZ_SHIFT_RECOVER=35 };
static void kz_druid_shift_fx(unsigned id){
    unsigned char *c=main_character_data[id];
    unsigned char *file=sdf_find_filetype("KZDSHIFT",SDF_FILE_IS_RUN);
    if(file){
        global_spawn_team=c[78];global_spawn_owner=id;
        obj_spawn(PARTICLE,kz_tame_float(c),kz_tame_float(c+4),kz_tame_float(c+8)+.65f,sdf_index_get_data(file),MAX_PARTICLE);
    }
}
// Room travel changes position and clears particles, not a living player's form.
// Rebind the per-controller transient state immediately after room loading
// (and on input as a fallback for new actors and controller changes).
static void kz_druid_sync(unsigned p,unsigned id){
    KzDruidInput *s=kz_druid_p+p;
    unsigned char *c=main_character_data[id];
    const int same=s->actor==id && s->generation==kz_tame_generation[id];
    if(same && s->room==map_current_room)return;
    const int dead=same && s->dead;
    if(c[KZ_FORM_BYTE] && c[82]){
        const unsigned form=c[KZ_FORM_BYTE];
        if(dead || !kz_shape_allowed(form,c[86]))kz_druid_form(id,KZ_HUMAN);
        else if(same && s->room!=map_current_room)kz_druid_form(id,form);
    }else if(kz_druid_air_form(c[KZ_FORM_BYTE]))kz_druid_land(c);
    c[219]=0;
    memset(s,0,sizeof *s);
    s->actor=id;s->room=map_current_room;s->generation=kz_tame_generation[id];
    s->dead=!c[82];
}
static void kz_druid_room_sync(void){
    for(unsigned p=0;p<MAX_LOCAL_PLAYER;p++){
        const unsigned id=local_player_character[p];
        if(kz_druid_actor(id))kz_druid_sync(p,id);
    }
}
static int kz_druid_choose(unsigned p,unsigned id,int form) {
    if(!kz_druid_actor(id))return 0;
    KzDruidInput *s=kz_druid_p+p;
    unsigned char *c=main_character_data[id];
    if(!kz_druid_stable(c))return 0;
    if(!kz_shape_allowed(form,c[86])){
        message_add(form==KZ_BAT?"Bat Form requires 35 Strength.":form==KZ_DRACO?"Draco Form requires 45 Strength.":form==KZ_BEAR?"Bear Form requires 25 Strength.":form==KZ_WOLF?
                    "Wolf Form requires 13 Strength.":"Spider Form requires 20 Strength.",NULL,0);
        return 0;
    }
    if(c[KZ_FORM_BYTE]==form || s->pending)return 0;
    if(form!=KZ_HUMAN && s->shifted && main_game_frame-s->last_shift<KZ_SHIFT_RECOVER){
        message_add("Wildshape is recovering.",NULL,0);return 0;
    }
    if(form!=KZ_HUMAN && s->cooling && main_game_frame-s->reverted<KZ_SHAPE_RECOVER){
        message_add("Wildshape is recovering.",NULL,0);
        return 0;
    }
    s->pending=1;s->next_form=(unsigned char)form;s->shift_at=main_game_frame;s->shift_damage=kz_tame_damage_serial[id];
    s->attack=0;kz_druid_shift_fx(id);
    return 1;
}
static int kz_druid_shift_tick(unsigned p,unsigned id){
    KzDruidInput *s=kz_druid_p+p;
    if(!s->pending)return 0;
    unsigned char *c=main_character_data[id];
    unsigned age=main_game_frame-s->shift_at;
    if(!player_device_controls_active[p] || pause_active || player_device_inventory_toggle[p] ||
       !player_device_type[p] || !kz_druid_stable(c) || s->shift_damage!=kz_tame_damage_serial[id] ||
       age>KZ_SHIFT_FRAMES+3 || !kz_shape_allowed(s->next_form,c[86])){
        s->pending=0;return 0;
    }
    if(age<KZ_SHIFT_FRAMES)return 1;
    const unsigned form=s->next_form;
    s->pending=0;
    kz_druid_form(id,form);
    s->last_shift=main_game_frame;s->shifted=1;
    if(form==KZ_HUMAN){s->cooling=1;s->reverted=main_game_frame;}
    kz_druid_shift_fx(id);
    message_add(form==KZ_WOLF?"Wolf Form":form==KZ_SPIDER?"Spider Form":form==KZ_BEAR?"Bear Form":form==KZ_BAT?"Bat Form":form==KZ_DRACO?"Draco Form":"Human Form",NULL,0);
    return 1;
}
static void kz_druid_strike(KzDruidInput *s,unsigned id);
// Wildshape is a class action, not an item ID. Keep the existing save
// layout and move legacy Special II equipment without overwriting the bag.
static int kz_druid_wheel_slot(unsigned char *c) {
    const KzItemId held=kz_item_get(c,KZ_SHAPE_SLOT);
    if(!held)return 1;
    const int free=kz_item_free_bag(c);
    if(!free || !kz_item_set(c,free,held))return 0;
    return kz_item_set(c,KZ_SHAPE_SLOT,KZ_ITEM_NONE);
}
static int kz_druid_input(unsigned p,unsigned id) {
    KzDruidInput *s=kz_druid_p+p;
    if(!kz_druid_actor(id)){memset(s,0,sizeof *s);return 0;}
    unsigned char *c=main_character_data[id];
    kz_druid_sync(p,id);
    if(!c[82]){
        // Use the animal's death animation, then restore the human rig on revival.
        s->dead=1;s->active=0;s->pending=0;s->attack=0;s->flight=0; if(kz_druid_air_form(c[KZ_FORM_BYTE]))kz_druid_land(c);c[219]=0;return 0;
    }
    if(s->dead){
        if(c[KZ_FORM_BYTE])kz_druid_form(id,KZ_HUMAN);
        s->dead=0;s->cooling=0;s->hit_cooldown=0;s->shifted=0;
    }
    if(s->pending){
        // Consume the class input while the visible transition is underway.
        player_device_button_pressed[p][KZ_SHAPE_BUTTON]=player_device_button_unpressed[p][KZ_SHAPE_BUTTON]=0;
        return kz_druid_shift_tick(p,id);
    }
    if(c[219] && main_game_frame-s->strike>=27u)c[219]=0;
    if(!pause_active)kz_druid_strike(s,id);
    if(!player_device_controls_active[p] || pause_active || player_device_inventory_toggle[p] ||
       !player_device_type[p] || !kz_druid_stable(c)){
        s->active=0;return 0;
    }
    // Special II is reserved for this class only. A completely full legacy
    // bag leaves its old item usable until the player makes space.
    if(!kz_druid_wheel_slot(c)){s->active=0;return 0;}
    const unsigned b=KZ_SHAPE_BUTTON;
    if(s->active && s->button!=b)s->active=0;
    unsigned pressed=player_device_button_pressed[p][b],released=player_device_button_unpressed[p][b];
    player_device_button_pressed[p][b]=player_device_button_unpressed[p][b]=0;
    if(pressed && !s->active){
        s->active=1;s->button=(unsigned char)b;s->focus=0;s->pressed=main_game_frame;s->wheel_damage=kz_tame_damage_serial[id];
    }
    if(!s->active)return 0;
    if(s->wheel_damage!=kz_tame_damage_serial[id]){s->active=0;return 0;}
    const int open=main_game_frame-s->pressed>=KZ_SHAPE_HOLD;
    if(open){
        const float dx=player_device_xy[p][0],dy=player_device_xy[p][1];
        s->focus=dy>.32f && dx<-.32f?KZ_BAT:dy>.32f && dx>.32f?KZ_DRACO:dy<-.32f && -dy>=fabsf(dx)?KZ_BEAR:dx<-.32f?KZ_WOLF:dx>.32f?KZ_SPIDER:0;
    }
    if(released){
        s->active=0;
        if(open){if(s->focus)kz_druid_choose(p,id,s->focus);}
        else if(c[KZ_FORM_BYTE])kz_druid_choose(p,id,KZ_HUMAN);
        return s->pending;
    }
    return open;
}
enum { KZ_DRUID_TARGET_QUERY=256, KZ_DRUID_NO_TARGET=0, KZ_DRUID_SAFE_HIT=1, KZ_DRUID_DAMAGE_HIT=2 };
// Neutral breakables use the regular damage engine. It lowers neutral scenery
// to half HP; the crate/barrel/chest's own native event handles breaking,
// loot and map flags. All other friendly/neutral characters get a real
// zero-damage event, not a bypass of team protection.
static int kz_druid_target_kind(unsigned id,unsigned target){
    if(!kz_druid_actor(id) || target>=MAX_CHARACTER || target==id ||
       !main_character_on[target] || !main_character_data[id][82])return KZ_DRUID_NO_TARGET;
    const unsigned char *a=main_character_data[id],*c=main_character_data[target];
    if(!c[82] || (kz_tame_u16(c+60)&CHAR_NO_COLLISION) ||
       kz_tame_u16(c+164)<MAX_CHARACTER || kz_tame_u16(c+106)==id ||
       kz_tame_u16(c+166) || kz_tame_u16(c+170))return KZ_DRUID_NO_TARGET;
    if(c[78]!=a[78] && (c[78]==TEAM_MONSTER || c[78]==TEAM_EVIL))
        return KZ_DRUID_DAMAGE_HIT;
    if(c[78]==TEAM_NEUTRAL){
        const char *script=(const char *)main_character_script_name[target];
        if(!strncmp(script,"CCRATE",8) || !strncmp(script,"CBARREL",8) ||
           !strncmp(script,"CCHEST",8) || !strncmp(script,"CCHESTA",8) ||
           !strncmp(script,"CELCRATE",8) || !strncmp(script,"CELBARR",8) ||
           !strncmp(script,"CELCLAY",8) || !strncmp(script,"CELURN",8) ||
           !strncmp(script,"CELCHEST",8))
            return KZ_DRUID_DAMAGE_HIT;
    }
    return KZ_DRUID_SAFE_HIT;
}
static int kz_druid_read(unsigned id,int mode) {
    if(mode>=KZ_DRUID_TARGET_QUERY && mode<KZ_DRUID_TARGET_QUERY+MAX_CHARACTER)
        return kz_druid_target_kind(id,(unsigned)(mode-KZ_DRUID_TARGET_QUERY));
    if(!kz_druid_actor(id))return -1;
    if(mode==4)return !kz_item_get(main_character_data[id],KZ_SHAPE_SLOT);
    if(mode==5)return (int)kz_shape_pierce(main_character_data[id][86],127);
    for(int p=0;p<MAX_LOCAL_PLAYER;p++){
        const KzDruidInput *s=kz_druid_p+p;
        if(local_player_character[p]!=id || !s->active || s->actor!=id ||
           main_game_frame-s->pressed<KZ_SHAPE_HOLD)continue;
        float x,y,u;kz_priest_layout(p,&x,&y,&u);
        if(mode==0)return s->focus;
        if(mode==1)return (int)(x*1000.f);
        if(mode==2)return (int)(y*1000.f);
        if(mode==3)return (int)(u*600.f)-3600;
    }
    return -1;
}
// Native flight always uses ordinary room collision, never touches world transforms
// directly and cannot climb indefinitely or skip a major pit via hovering.
static void kz_druid_flight_tick(unsigned id){
    if(!kz_druid_actor(id))return;
    unsigned char *c=main_character_data[id];
    if(!kz_druid_in_flight(c))return;
    unsigned p=0;
    for(;p<MAX_LOCAL_PLAYER && local_player_character[p]!=id;p++){}
    if(p==MAX_LOCAL_PLAYER || !player_device_controls_active[p] || !c[82] ||
       kz_tame_u16(c+42) || kz_tame_u16(c+164)<MAX_CHARACTER ||
       !kz_druid_p[p].flight || kz_druid_p[p].room!=map_current_room){
        kz_druid_land(c);return;
    }
    KzDruidInput *s=kz_druid_p+p;
    const float x=kz_tame_float(c),y=kz_tame_float(c+4);
    const float floor=room_heightmap_height_slow(roombuffer,x,y);
    const float height=c[KZ_FORM_BYTE]==KZ_BAT?5.0f:7.0f;
    // Flight ceiling remains relative to takeoff, so a series of ledges
    // cannot be climbed for free. Native door, terrain and floor collisions still run.
    if(floor<s->flight_floor-3.0f || floor>s->flight_floor+2.0f || floor<ROOM_PIT_HURT_LEVEL+2.f){
        s->flight=0;kz_druid_land(c);return;
    }
    float hover=fminf(ROOM_CEILING_BUMP_Z-1.25f,fminf(floor+height,s->flight_floor+height));
    memcpy(c+20,&hover,4);
    const float nx=x+kz_tame_float(c+24)*2.f,ny=y+kz_tame_float(c+28)*2.f;
    const float next=room_heightmap_height_slow(roombuffer,nx,ny);
    if(next<s->flight_floor-3.f || next>s->flight_floor+2.f || next<ROOM_PIT_HURT_LEVEL+2.f){
        const float zero=0.f;memcpy(c+24,&zero,4);memcpy(c+28,&zero,4);
    }
}
static void kz_druid_flight_steer(unsigned id){
    if(!kz_druid_actor(id))return;
    unsigned char *c=main_character_data[id];
    if(!kz_druid_in_flight(c))return;
    const float x=kz_tame_float(c+12)-kz_tame_float(c),y=kz_tame_float(c+16)-kz_tame_float(c+4);
    const float dist=sqrtf(x*x+y*y);
    const float pace=(c[KZ_FORM_BYTE]==KZ_BAT?.42f:.34f)*(1.f+.006f*fmaxf(0.f,fminf(50.f,c[87])-10.f));
    float vx=kz_tame_float(c+24),vy=kz_tame_float(c+28);
    if((c[65]==ACTION_STAND || c[65]==ACTION_WALK) && dist>.20f){
        const float target=pace*fminf(1.f,dist/3.f);
        vx=.70f*vx+.30f*x*target/dist;vy=.70f*vy+.30f*y*target/dist;
    }else{vx*=.72f;vy*=.72f;}
    memcpy(c+24,&vx,4);memcpy(c+28,&vy,4);
}
static int kz_druid_can_hit(const unsigned char *a,const unsigned char *b,
                            unsigned form,unsigned attack,float *d) {
    const float x=kz_tame_float(a),y=kz_tame_float(a+4),z=kz_tame_float(a+8);
    const float dx=kz_tame_float(b)-x,dy=kz_tame_float(b+4)-y,dz=kz_tame_float(b+8)-z;
    const float radius=fminf(1.35f,fmaxf(.30f,kz_tame_float(b+160)));
    const float reach=(form==KZ_BAT?3.6f:form==KZ_DRACO?4.6f:form==KZ_BEAR?(attack==5?5.6f:4.6f):form==KZ_WOLF?(attack==2?4.8f:4.3f):4.4f)+radius;
    const float front=dx*kz_tame_float(a+120)+dy*kz_tame_float(a+124);
    *d=dx*dx+dy*dy;
    // Clip the actual target collider against the strike's front cone, not just its center.
    const float vertical=kz_druid_air_form(form)?(kz_druid_in_flight(a)?5.2f:4.5f)+fminf(1.7f,b[175]*.25f):form==KZ_WOLF || form==KZ_SPIDER?3.8f:3.0f;
    if(*d>reach*reach || fabsf(dz)>vertical ||
       front<(form==KZ_BEAR && attack==5?-.35f*radius:-.10f) || front+radius<(attack==2?(form==KZ_WOLF?.82f:.65f):.08f)*sqrtf(*d))return 0;
    for(int n=1;n<5;n++){
        const float t=n*.20f;
        if(room_heightmap_height_slow(roombuffer,x+t*dx,y+t*dy)>z+t*dz+.8f)return 0;
    }
    return 1;
}
static int kz_druid_damage(unsigned id,unsigned target,unsigned char type,unsigned amount){
    const int kind=kz_druid_target_kind(id,target);
    if(!kind || type>=MAX_DAMAGE_TYPE)return 0;
    const unsigned char *a=main_character_data[id], *c=main_character_data[target];
    if(kind==KZ_DRUID_DAMAGE_HIT){
        const int resistance=(signed char)c[97+type];
        amount+=kz_shape_pierce(a[86],resistance);
    }else amount=0;
    const unsigned short attacker=global_attacker,spin=global_attack_spin;
    global_attacker=id;
    global_attack_spin=(unsigned short)(short)(atan2f(kz_tame_float(c+4)-kz_tame_float(a+4),
        kz_tame_float(c)-kz_tame_float(a))*(65535.0f/(2.0f*PI)));
    damage_character(target,type,amount,0,a[78]);
    global_attacker=attacker;global_attack_spin=spin;
    return 1;
}
static void kz_druid_strike(KzDruidInput *s,unsigned id) {
    if(!s->attack)return;
    unsigned char *a=main_character_data[id];
    const unsigned form=a[KZ_FORM_BYTE],attack=s->attack;
    const unsigned age=main_game_frame-s->strike;
    const int expected=(attack==2 || attack==5 || attack==6 || attack==8)?ACTION_BASH_LEFT:ACTION_BASH_RIGHT;
    // A pounce can enter the native airborne animation before the contact
    // tick. Retain just that committed attack, never an unrelated jump.
    const int airborne_pounce=attack==2 && age<=17u &&
        (a[65]==ACTION_JUMP_BEGIN || a[65]==ACTION_JUMP || a[65]==ACTION_JUMP_END) &&
        (kz_tame_u16(a+60)&CHAR_FALL_ON);
    if(!form || !a[82] || kz_tame_u16(a+42) || (a[65]!=expected && !airborne_pounce)){
        s->attack=0;return;
    }
    const unsigned contact=attack==6?4u:attack==7?5u:attack==8?13u:attack==9?6u:attack==4?KZ_BEAR_SLAM_CONTACT:attack==5?KZ_BEAR_SWIPE_CONTACT:attack==2?5u:attack==3?8u:6u;
    if(age<contact)return;
    if(attack==3){
        s->attack=0;
        unsigned char *file=sdf_find_filetype("KZDWEB",SDF_FILE_IS_RUN);
        if(file){
            const float fx=kz_tame_float(a+120),fy=kz_tame_float(a+124);
            global_spawn_team=a[78];global_spawn_owner=id;
            unsigned char *web=obj_spawn(PARTICLE,kz_tame_float(a)+fx*.72f,kz_tame_float(a+4)+fy*.72f,
                      kz_tame_float(a+8)+1.25f,sdf_index_get_data(file),MAX_PARTICLE);
            // Keep the specified forward shot. Modestly aim its altitude
            // toward an enemy in the cone, so flying creatures are reachable.
            if(web){
                float best=100.f,vz=0.f;
                const float x=kz_tame_float(a),y=kz_tame_float(a+4),z=kz_tame_float(a+8);
                for(unsigned t=0;t<MAX_CHARACTER;t++){
                    if(!main_character_on[t])continue;
                    const unsigned char *c=main_character_data[t];
                    if((c[78]!=TEAM_MONSTER && c[78]!=TEAM_EVIL) || c[78]==a[78] || !c[82])continue;
                    const float dx=kz_tame_float(c)-x,dy=kz_tame_float(c+4)-y;
                    const float dist=dx*dx+dy*dy,front=dx*fx+dy*fy;
                    if(dist<.64f || dist>=best || front<.70f*sqrtf(dist))continue;
                    best=dist;
                    const float dz=kz_tame_float(c+8)-z;
                    vz=dz>1.2f?fminf(.58f,(dz-1.2f)*.62f/sqrtf(dist)):0.f;
                }
                memcpy(web+32,&vz,4);
            }
        }
        return;
    }
    if(attack==7 || attack==9){
        s->attack=0;
        if(age>contact+4u)return;
        unsigned char *file=sdf_find_filetype("KZDAIR",SDF_FILE_IS_RUN);
        if(!file)return;
        const float fx=kz_tame_float(a+120),fy=kz_tame_float(a+124);
        const float x=kz_tame_float(a),y=kz_tame_float(a+4),z=kz_tame_float(a+8);
        // Modest 3D aim assistance only in the aimed forward cone.
        const float muzzle=form==KZ_DRACO?1.8f:1.05f;
        const float speed=form==KZ_DRACO?.86f:.94f;
        float best=form==KZ_DRACO?784.f:225.f,vz=0.f;
        for(unsigned t=0;t<MAX_CHARACTER;t++){
            if(!main_character_on[t])continue;
            const unsigned char *c=main_character_data[t];
            if((c[78]!=TEAM_MONSTER && c[78]!=TEAM_EVIL) || c[78]==a[78] || !c[82])continue;
            const float dx=kz_tame_float(c)-x,dy=kz_tame_float(c+4)-y;
            const float dis=dx*dx+dy*dy,front=dx*fx+dy*fy;
            if(dis<.64f || dis>=best || front<.90f*sqrtf(dis))continue;
            best=dis;
            const float dz=kz_tame_float(c+8)+fminf(1.5f,c[175]*.20f)-z-muzzle;
            vz=fmaxf(-.95f,fminf(.95f,dz*speed/sqrtf(dis)));
        }
        global_spawn_team=a[78];global_spawn_owner=id;
        unsigned char *shot=obj_spawn(PARTICLE,x+fx*.75f,y+fy*.75f,z+muzzle,sdf_index_get_data(file),MAX_PARTICLE);
        if(shot)memcpy(shot+32,&vz,4);
        return;
    }
    if(attack==4 || attack==5){
        const int swipe=attack==5;
        s->attack=0;
        if(age>contact+4u || !(kz_tame_u16(a+60)&(CHAR_ON_GROUND|CHAR_ON_PLATFORM)))return;
        const float x=kz_tame_float(a),y=kz_tame_float(a+4),z=kz_tame_float(a+8);
        for(unsigned t=0;t<MAX_CHARACTER;t++){
            if(!kz_druid_target_kind(id,t))continue;
            const unsigned char *c=main_character_data[t];
            const float dx=kz_tame_float(c)-x,dy=kz_tame_float(c+4)-y;
            const float dz=kz_tame_float(c+8)-z;
            if(fabsf(dz)>3.2f)continue;
            if(swipe){
                float d;
                if(!kz_druid_can_hit(a,c,form,attack,&d))continue;
            }else if(dx*dx+dy*dy>17.64f)continue;
            int blocked=0;
            for(int n=1;n<5;n++){
                const float k=n*.20f;
                if(room_heightmap_height_slow(roombuffer,x+k*dx,y+k*dy)>z+k*dz+.8f){blocked=1;break;}
            }
            if(blocked)continue;
            kz_druid_damage(id,t,swipe?DAMAGE_EDGE:DAMAGE_BASH,kz_shape_damage(form,a[86])+(swipe?KZ_BEAR_SWIPE_BONUS:0u));
        }
        // An impact effect at the contact frame, with no damage script of its own.
        unsigned char *file=swipe?NULL:sdf_find_filetype("KZDBEARF",SDF_FILE_IS_RUN);
        if(file){
            global_spawn_team=a[78];global_spawn_owner=id;
            obj_spawn(PARTICLE,x,y,z+.25f,sdf_index_get_data(file),MAX_PARTICLE);
        }
        return;
    }
    if(age>contact+(attack==2?12u:4u)){
        s->attack=0;return;
    }
    unsigned best=MAX_CHARACTER;
    float nearest_sq=100.f;
    for(unsigned t=0;t<MAX_CHARACTER;t++){
        if(!main_character_on[t])continue;
        const unsigned char *c=main_character_data[t];
        float d;
        if(!kz_druid_target_kind(id,t) || !kz_druid_can_hit(a,c,form,attack,&d) || d>=nearest_sq)continue;
        nearest_sq=d;best=t;
    }
    if(best<MAX_CHARACTER){
        s->attack=0; // Each action lands at most once.
        kz_druid_damage(id,best,DAMAGE_EDGE,kz_shape_damage(form,a[86])+(attack==2?(form==KZ_WOLF?2u:1u):kz_druid_air_form(form)?2u:0u));
    }
}
static int kz_druid_button(unsigned id,int code,unsigned b) {
    if(!kz_druid_actor(id))return 0;
    unsigned char *a=main_character_data[id];
    const int form=a[KZ_FORM_BYTE];
    if(code==BUTTON_HANDLED)return 0;
    for(unsigned p=0;p<MAX_LOCAL_PLAYER;p++)
        if(local_player_character[p]==id && kz_druid_p[p].pending)return 1;
    if(!form)return 0;
    // Never hand an animal's attack to the equipped human weapon script.
    if(code==BUTTON_UNPRESS || !kz_druid_stable(a))return 1;
    unsigned p;
    for(p=0;p<MAX_LOCAL_PLAYER && local_player_character[p]!=id;p++){}
    if(p==MAX_LOCAL_PLAYER)return 1;
    KzDruidInput *s=kz_druid_p+p;
    float vx,vy,vz;
    if(b>=2 && kz_item_get(a,KZ_LEFT+b)==KZ_JUMP){
        if(kz_druid_air_form(form)){
            if(code!=BUTTON_PRESS)return 1;
            if(kz_druid_in_flight(a)){
                s->flight=0;s->attack=0;kz_druid_land(a);return 1;
            }
            const float floor=room_heightmap_height_slow(roombuffer,kz_tame_float(a),kz_tame_float(a+4));
            if(floor<ROOM_PIT_HURT_LEVEL+2.f || floor>ROOM_CEILING_BUMP_Z-2.0f)return 1;
            s->flight=1;s->flight_floor=floor;s->attack=0;s->room=map_current_room;s->actor=id;s->generation=kz_tame_generation[id];
            float hover=fminf(floor+(form==KZ_BAT?5.f:7.f),ROOM_CEILING_BUMP_Z-1.25f),up=.24f;
            memcpy(a+20,&hover,4);memcpy(a+32,&up,4);
            kz_druid_u16put(a+60,(kz_tame_u16(a+60)&~(CHAR_GRAVITY_ON|CHAR_FALL_ON|CHAR_ON_GROUND|CHAR_ON_PLATFORM))|CHAR_HOVER_ON);
            return 1;
        }
        const float ahead=form==KZ_BAT?.70f:form==KZ_DRACO?.35f:form==KZ_BEAR?.18f:form==KZ_WOLF?.50f:.28f;
        vz=form==KZ_BEAR?.55f:form==KZ_SPIDER?.89f:form==KZ_BAT?.77f:.74f;
        const float dx=player_device_xy[p][0],dy=player_device_xy[p][1];
        const float travel=dx*dx+dy*dy>.11f ? ahead : 0.f;
        vx=kz_tame_float(a+120)*travel;vy=kz_tame_float(a+124)*travel;
        a[65]=ACTION_JUMP_BEGIN;a[66]=ACTION_JUMP;
        // The stock jump sets FALL_ON to request the floor event that exits
        // the continuous airborne action. Clear platform contact at takeoff.
        kz_druid_u16put(a+60,(kz_tame_u16(a+60)|CHAR_FALL_ON)&~CHAR_ON_PLATFORM);
        s->attack=0;
        memcpy(a+24,&vx,4);memcpy(a+28,&vy,4);memcpy(a+32,&vz,4);
        return 1;
    }
    if(b>=2 || (s->hit_cooldown && main_game_frame-s->strike<(form==KZ_DRACO?40u:form==KZ_BEAR?s->hit_cooldown:form==KZ_BAT?21u:a[219]?27u:form==KZ_WOLF?19u:25u)))return 1;
    s->hit_cooldown=(unsigned char)(form==KZ_BEAR?(b==0?KZ_BEAR_SWIPE_COOLDOWN:KZ_BEAR_SLAM_COOLDOWN):1u);s->strike=main_game_frame;
    s->attack=form==KZ_BAT?(b==0?6:7):form==KZ_DRACO?(b==0?8:9):form==KZ_BEAR?(b==0?5:4):b==0?2:form==KZ_SPIDER?3:1;
    if(s->attack==2 && form==KZ_WOLF)a[219]=1;
    a[65]=(s->attack==2 || s->attack==5 || s->attack==6 || s->attack==8)?ACTION_BASH_LEFT:ACTION_BASH_RIGHT;
    a[66]=ACTION_STAND;
    if(s->attack==6){
        // A forward swoop, without changing native hover height or collision.
        vx=kz_tame_float(a+120)*.53f;vy=kz_tame_float(a+124)*.53f;
        memcpy(a+24,&vx,4);memcpy(a+28,&vy,4);
    }
    if(s->attack==2){
        const float thrust=form==KZ_BAT?.71f:form==KZ_WOLF?.79f:.63f;
        vx=kz_tame_float(a+120)*thrust;vy=kz_tame_float(a+124)*thrust;vz=form==KZ_BAT?0.f:form==KZ_WOLF?.41f:.51f;
        memcpy(a+24,&vx,4);memcpy(a+28,&vy,4);memcpy(a+32,&vz,4);
    }
    return 1;
}


