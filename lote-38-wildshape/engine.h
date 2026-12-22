// Druid stays CPLAYER, with the original inventory, team and save identity.
#include "kz_druid_form.h"
enum { KZ_DRUID=8, KZ_FORM_BYTE=218, KZ_TALK=2, KZ_JUMP=1 };
typedef struct {
    uint32_t generation, pressed, reverted, strike;
    unsigned short room, actor;
    unsigned char active, button, focus, cooling, hit_cooldown, dead;
} KzDruidInput;
static KzDruidInput kz_druid_p[MAX_LOCAL_PLAYER];

static int kz_druid_actor(unsigned i) {
    return i<MAX_CHARACTER && main_character_on[i] && main_character_data[i][204]==KZ_DRUID &&
        !strncmp((const char *)main_character_script_name[i],"CPLAYER",8);
}
static void kz_druid_u16put(unsigned char *p,unsigned short v) { memcpy(p,&v,2); }
static int kz_druid_stable(const unsigned char *c) {
    return c[82] && !kz_tame_u16(c+42) && kz_tame_u16(c+164)>=MAX_CHARACTER &&
        kz_tame_u16(c+106)>=MAX_CHARACTER && (kz_tame_u16(c+60)&CHAR_ON_GROUND) &&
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
    c[KZ_FORM_BYTE]=(unsigned char)form;
    c[65]=c[66]=ACTION_STAND;
    // Set the actual first frame of the new rig, not a stale old rig frame.
    kz_druid_refresh(id,FAST_FUNCTION_MODELSETUP);
    kz_druid_refresh(id,FAST_FUNCTION_DEFENSERATING);
    unsigned char *rdy=model_slot_get_ptr(c+256);
    if(rdy)kz_druid_u16put(c+178,kz_tame_u16(rdy+6+2*ACTION_STAND));
    c[198]=c[199]=0;
}
static int kz_druid_choose(unsigned p,unsigned id,int form) {
    if(!kz_druid_actor(id))return 0;
    KzDruidInput *s=kz_druid_p+p;
    unsigned char *c=main_character_data[id];
    if(!kz_druid_stable(c))return 0;
    if(!kz_shape_allowed(form,c[86])){
        message_add("Spider Form requires 20 Strength.",NULL,0);
        return 0;
    }
    if(c[KZ_FORM_BYTE]==form)return 0;
    if(form!=KZ_HUMAN && s->cooling && main_game_frame-s->reverted<KZ_SHAPE_RECOVER){
        message_add("Wildshape is recovering.",NULL,0);
        return 0;
    }
    if(form!=KZ_HUMAN && c[KZ_FORM_BYTE]){
        message_add("Revert before taking another form.",NULL,0);
        return 0;
    }
    kz_druid_form(id,form);
    if(form==KZ_HUMAN){s->cooling=1;s->reverted=main_game_frame;}
    message_add(form==KZ_WOLF?"Wolf Form":form==KZ_SPIDER?"Spider Form":"Human Form",NULL,0);
    return 1;
}
static int kz_druid_input(unsigned p,unsigned id) {
    KzDruidInput *s=kz_druid_p+p;
    if(!kz_druid_actor(id)){memset(s,0,sizeof *s);return 0;}
    unsigned char *c=main_character_data[id];
    if(s->actor!=id || s->generation!=kz_tame_generation[id] || s->room!=map_current_room){
        if(c[KZ_FORM_BYTE] && s->room!=map_current_room && c[82])kz_druid_form(id,KZ_HUMAN);
        memset(s,0,sizeof *s);s->actor=id;s->room=map_current_room;s->generation=kz_tame_generation[id];
    }
    if(!c[82]){
        // Use the animal's death animation, then restore the human rig on revival.
        s->dead=1;s->active=0;return 0;
    }
    if(s->dead){
        if(c[KZ_FORM_BYTE])kz_druid_form(id,KZ_HUMAN);
        s->dead=0;s->cooling=0;s->hit_cooldown=0;
    }
    if(!player_device_controls_active[p] || pause_active || player_device_inventory_toggle[p] ||
       !player_device_type[p] || !kz_druid_stable(c)){
        s->active=0;return 0;
    }
    // Talk remains available as a short tap in human form. No global item
    // registry slot is reused and other classes keep the original behavior.
    unsigned b=4;
    for(unsigned n=2;n<4;n++)if(c[242+n]==KZ_TALK){b=n;break;}
    if(b==4){s->active=0;return 0;}
    if(s->active && s->button!=b)s->active=0;
    unsigned pressed=player_device_button_pressed[p][b],released=player_device_button_unpressed[p][b];
    player_device_button_pressed[p][b]=player_device_button_unpressed[p][b]=0;
    if(pressed && !s->active){
        s->active=1;s->button=(unsigned char)b;s->focus=0;s->pressed=main_game_frame;
    }
    if(!s->active)return 0;
    const int open=!c[KZ_FORM_BYTE] && main_game_frame-s->pressed>=KZ_SHAPE_HOLD;
    if(open){
        const float dx=player_device_xy[p][0];
        if(dx<-.32f)s->focus=KZ_WOLF;
        if(dx>.32f)s->focus=KZ_SPIDER;
    }
    if(released){
        s->active=0;
        if(c[KZ_FORM_BYTE])kz_druid_choose(p,id,KZ_HUMAN);
        else if(open){if(s->focus)kz_druid_choose(p,id,s->focus);}
        else {player_device_button_pressed[p][b]=1;player_device_button_unpressed[p][b]=1;}
        return 0;
    }
    return open;
}
static int kz_druid_read(unsigned id,int mode) {
    if(!kz_druid_actor(id))return -1;
    for(int p=0;p<MAX_LOCAL_PLAYER;p++){
        const KzDruidInput *s=kz_druid_p+p;
        if(local_player_character[p]!=id || !s->active || s->actor!=id ||
           main_game_frame-s->pressed<KZ_SHAPE_HOLD || main_character_data[id][KZ_FORM_BYTE])continue;
        float x,y,u;kz_priest_layout(p,&x,&y,&u);
        if(mode==0)return s->focus;
        if(mode==1)return (int)(x*1000.f);
        if(mode==2)return (int)(y*1000.f);
        if(mode==3)return (int)(u*600.f)-3600;
    }
    return -1;
}
static int kz_druid_can_hit(const unsigned char *a,const unsigned char *b,float *d) {
    const float x=kz_tame_float(a),y=kz_tame_float(a+4),z=kz_tame_float(a+8);
    const float dx=kz_tame_float(b)-x,dy=kz_tame_float(b+4)-y,dz=kz_tame_float(b+8)-z;
    *d=dx*dx+dy*dy;
    if(*d>12.25f || fabsf(dz)>1.9f ||
       dx*kz_tame_float(a+120)+dy*kz_tame_float(a+124)<.48f*sqrtf(*d))return 0;
    for(int n=1;n<4;n++){
        const float t=n*.25f;
        if(room_heightmap_height_slow(roombuffer,x+t*dx,y+t*dy)>z+t*dz+.8f)return 0;
    }
    return 1;
}
static int kz_druid_button(unsigned id,int code,unsigned b) {
    if(!kz_druid_actor(id))return 0;
    unsigned char *a=main_character_data[id];
    const int form=a[KZ_FORM_BYTE];
    if(!form || code==BUTTON_HANDLED)return 0;
    // Never hand an animal's attack to the equipped human weapon script.
    if(code==BUTTON_UNPRESS || !kz_druid_stable(a))return 1;
    unsigned p;
    for(p=0;p<MAX_LOCAL_PLAYER && local_player_character[p]!=id;p++){}
    if(p==MAX_LOCAL_PLAYER)return 1;
    KzDruidInput *s=kz_druid_p+p;
    float vx,vy,vz;
    if(b>=2 && a[242+b]==KZ_JUMP){
        vz=form==KZ_SPIDER?.76f:.46f;
        a[65]=ACTION_JUMP;a[66]=ACTION_STAND;
        memcpy(a+32,&vz,4);
        return 1;
    }
    if(b>=2 || (s->hit_cooldown && main_game_frame-s->strike<(form==KZ_WOLF?20u:32u)))return 1;
    s->hit_cooldown=1;s->strike=main_game_frame;
    a[65]=ACTION_BASH_LEFT;a[66]=ACTION_STAND;
    if(form==KZ_WOLF && b==0){
        vx=kz_tame_float(a+120)*.64f;vy=kz_tame_float(a+124)*.64f;vz=.28f;
        memcpy(a+24,&vx,4);memcpy(a+28,&vy,4);memcpy(a+32,&vz,4);
    }
    unsigned best=MAX_CHARACTER;
    float nearest_sq=13.f;
    for(unsigned t=0;t<MAX_CHARACTER;t++){
        if(!main_character_on[t])continue;
        const unsigned char *c=main_character_data[t];
        float d;
        if(c[78]!=TEAM_MONSTER || !c[82] || !kz_druid_can_hit(a,c,&d) || d>=nearest_sq)continue;
        nearest_sq=d;best=t;
    }
    if(best<MAX_CHARACTER){
        const int previous=global_attacker;
        global_attacker=id;
        damage_character(best,DAMAGE_EDGE,kz_shape_damage(form,a[86]),0,a[78]);
        global_attacker=previous;
    }
    return 1;
}
