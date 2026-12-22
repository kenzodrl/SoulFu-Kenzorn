// Druid stays CPLAYER, with the original inventory, team and save identity.
#include "kz_druid_form.h"
enum { KZ_DRUID=8, KZ_FORM_BYTE=218, KZ_SHAPE_BUTTON=3, KZ_SHAPE_SLOT=245, KZ_JUMP=1 };
typedef struct {
    uint32_t generation, pressed, reverted, strike;
    unsigned char attack; // wolf, spider, bear, bat and draco actions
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
        kz_tame_u16(c+106)>=MAX_CHARACTER && (kz_tame_u16(c+60)&(CHAR_ON_GROUND|CHAR_ON_PLATFORM)) &&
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
    c[KZ_FORM_BYTE]=(unsigned char)form;c[219]=0;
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
        message_add(form==KZ_BAT?"Bat Form requires 35 Strength.":form==KZ_DRACO?"Draco Form requires 45 Strength.":form==KZ_BEAR?"Bear Form requires 25 Strength.":form==KZ_WOLF?
                    "Wolf Form requires 13 Strength.":"Spider Form requires 20 Strength.",NULL,0);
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
    message_add(form==KZ_WOLF?"Wolf Form":form==KZ_SPIDER?"Spider Form":form==KZ_BEAR?"Bear Form":form==KZ_BAT?"Bat Form":form==KZ_DRACO?"Draco Form":"Human Form",NULL,0);
    return 1;
}
static void kz_druid_strike(KzDruidInput *s,unsigned id);
// Wildshape is a class action, not an item ID. Keep the existing save
// layout and move legacy Special II equipment without overwriting the bag.
static int kz_druid_wheel_slot(unsigned char *c) {
    if(!c[KZ_SHAPE_SLOT])return 1;
    for(unsigned i=224;i<240;i++)if(!c[i]){
        c[i]=c[KZ_SHAPE_SLOT];c[KZ_SHAPE_SLOT]=0;
        return 1;
    }
    return 0;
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
        s->dead=1;s->active=0;s->attack=0;c[219]=0;return 0;
    }
    if(s->dead){
        if(c[KZ_FORM_BYTE])kz_druid_form(id,KZ_HUMAN);
        s->dead=0;s->cooling=0;s->hit_cooldown=0;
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
        s->active=1;s->button=(unsigned char)b;s->focus=0;s->pressed=main_game_frame;
    }
    if(!s->active)return 0;
    const int open=!c[KZ_FORM_BYTE] && main_game_frame-s->pressed>=KZ_SHAPE_HOLD;
    if(open){
        const float dx=player_device_xy[p][0],dy=player_device_xy[p][1];
        s->focus=dy>.32f && dx<-.32f?KZ_BAT:dy>.32f && dx>.32f?KZ_DRACO:dy<-.32f && -dy>=fabsf(dx)?KZ_BEAR:dx<-.32f?KZ_WOLF:dx>.32f?KZ_SPIDER:0;
    }
    if(released){
        s->active=0;
        if(c[KZ_FORM_BYTE])kz_druid_choose(p,id,KZ_HUMAN);
        else if(open){if(s->focus)kz_druid_choose(p,id,s->focus);}
        return 0;
    }
    return open;
}
static int kz_druid_read(unsigned id,int mode) {
    if(!kz_druid_actor(id))return -1;
    if(mode==4)return !main_character_data[id][KZ_SHAPE_SLOT];
    if(mode==5)return (int)kz_shape_pierce(main_character_data[id][86],127);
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
static int kz_druid_can_hit(const unsigned char *a,const unsigned char *b,
                            unsigned form,unsigned attack,float *d) {
    const float x=kz_tame_float(a),y=kz_tame_float(a+4),z=kz_tame_float(a+8);
    const float dx=kz_tame_float(b)-x,dy=kz_tame_float(b+4)-y,dz=kz_tame_float(b+8)-z;
    const float radius=fminf(1.35f,fmaxf(.30f,kz_tame_float(b+160)));
    const float reach=(form==KZ_BAT?3.6f:form==KZ_DRACO?4.6f:form==KZ_BEAR?4.6f:form==KZ_WOLF?(attack==2?4.8f:4.3f):4.4f)+radius;
    const float front=dx*kz_tame_float(a+120)+dy*kz_tame_float(a+124);
    *d=dx*dx+dy*dy;
    // Clip the actual target collider against the strike's front cone, not just its center.
    const float vertical=(form==KZ_BAT || form==KZ_DRACO)?4.5f:form==KZ_WOLF || form==KZ_SPIDER?3.8f:3.0f;
    if(*d>reach*reach || fabsf(dz)>vertical ||
       front<-.10f || front+radius<(attack==2?(form==KZ_WOLF?.82f:.65f):.08f)*sqrtf(*d))return 0;
    for(int n=1;n<5;n++){
        const float t=n*.20f;
        if(room_heightmap_height_slow(roombuffer,x+t*dx,y+t*dy)>z+t*dz+.8f)return 0;
    }
    return 1;
}
static void kz_druid_damage(unsigned id,unsigned target,unsigned char type,unsigned amount){
    const unsigned char *a=main_character_data[id], *c=main_character_data[target];
    const int resistance=(signed char)c[97+type];
    amount+=kz_shape_pierce(a[86],resistance);
    damage_character(target,type,amount,0,a[78]);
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
    const unsigned contact=attack==6?4u:attack==7?5u:attack==8?6u:attack==9?6u:attack==4?13u:attack==5?7u:attack==2?5u:attack==3?8u:3u;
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
    if(attack==4 || attack==9){
        const int draco=attack==9;
        s->attack=0;
        if(age>contact+4u || !(kz_tame_u16(a+60)&CHAR_ON_GROUND))return;
        const float x=kz_tame_float(a),y=kz_tame_float(a+4),z=kz_tame_float(a+8);
        const int previous=global_attacker;
        for(unsigned t=0;t<MAX_CHARACTER;t++){
            if(!main_character_on[t])continue;
            const unsigned char *c=main_character_data[t];
            if((c[78]!=TEAM_MONSTER && c[78]!=TEAM_EVIL) || c[78]==a[78] || !c[82])continue;
            const float dx=kz_tame_float(c)-x,dy=kz_tame_float(c+4)-y;
            const float dz=kz_tame_float(c+8)-z;
            if(fabsf(dz)>(draco?7.5f:2.8f))continue;
            if(draco){
                const float fx=kz_tame_float(a+120),fy=kz_tame_float(a+124);
                const float ex=dx-4.0f*fx,ey=dy-4.0f*fy;
                if(dx*fx+dy*fy<=0.f || ex*ex+ey*ey>12.25f)continue;
            }else if(dx*dx+dy*dy>12.25f)continue;
            int blocked=0;
            for(int n=1;n<5;n++){
                const float k=n*.20f;
                if(room_heightmap_height_slow(roombuffer,x+k*dx,y+k*dy)>z+k*dz+.8f){blocked=1;break;}
            }
            if(blocked)continue;
            global_attacker=id;
            kz_druid_damage(id,t,draco?DAMAGE_FIRE:DAMAGE_BASH,kz_shape_damage(form,a[86])-(draco?2u:1u));
        }
        global_attacker=previous;
        if(draco){
            unsigned char *file=sdf_find_filetype("KZDFIRE",SDF_FILE_IS_RUN);
            if(file){
                const float fx=kz_tame_float(a+120),fy=kz_tame_float(a+124);
                global_spawn_team=a[78];global_spawn_owner=id;
                obj_spawn(PARTICLE,x+fx*1.15f,y+fy*1.15f,z+1.1f,sdf_index_get_data(file),MAX_PARTICLE);
            }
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
        if((c[78]!=TEAM_MONSTER && c[78]!=TEAM_EVIL) || c[78]==a[78] || !c[82] || !kz_druid_can_hit(a,c,form,attack,&d) || d>=nearest_sq)continue;
        nearest_sq=d;best=t;
    }
    if(best<MAX_CHARACTER){
        const int previous=global_attacker;
        s->attack=0; // Each action lands at most once.
        global_attacker=id;
        kz_druid_damage(id,best,DAMAGE_EDGE,kz_shape_damage(form,a[86])+(attack==2?(form==KZ_WOLF?2u:1u):0u));
        global_attacker=previous;
    }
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
        const float ahead=form==KZ_BAT?.70f:form==KZ_DRACO?.35f:form==KZ_BEAR?.13f:form==KZ_WOLF?.45f:.28f;
        vz=form==KZ_BEAR?.45f:form==KZ_SPIDER?.89f:form==KZ_BAT?.77f:.67f;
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
    if(b>=2 || (s->hit_cooldown && main_game_frame-s->strike<(form==KZ_DRACO?40u:form==KZ_BEAR?34u:form==KZ_BAT?21u:a[219]?27u:form==KZ_WOLF?14u:25u)))return 1;
    s->hit_cooldown=1;s->strike=main_game_frame;
    s->attack=form==KZ_BAT?(b==0?6:7):form==KZ_DRACO?(b==0?8:9):form==KZ_BEAR?(b==0?5:4):b==0?2:form==KZ_SPIDER?3:1;
    if(s->attack==2 && form==KZ_WOLF)a[219]=1;
    a[65]=(s->attack==2 || s->attack==5 || s->attack==6 || s->attack==8)?ACTION_BASH_LEFT:ACTION_BASH_RIGHT;
    a[66]=ACTION_STAND;
    if(s->attack==2 || s->attack==7){
        const float thrust=form==KZ_BAT?.71f:form==KZ_WOLF?.79f:.63f;
        vx=kz_tame_float(a+120)*thrust;vy=kz_tame_float(a+124)*thrust;vz=form==KZ_BAT?0.f:form==KZ_WOLF?.41f:.51f;
        memcpy(a+24,&vx,4);memcpy(a+28,&vy,4);memcpy(a+32,&vz,4);
    }
    return 1;
}
