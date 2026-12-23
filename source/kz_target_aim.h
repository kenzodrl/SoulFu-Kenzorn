// Shared Enchant-style world-space targeting. Transient, one cursor per
// local player; no changes to item IDs or KZS2 layout.
enum { KZ_AIM_TAME=7 };
typedef struct {
    KzTameIdentity actor,target;
    unsigned room,damage;
    float dx,dy;
    int kind,button,confirm;
} KzAim;
static KzAim kz_aims[MAX_LOCAL_PLAYER];
typedef int (*KzAimFilter)(unsigned,KzTameIdentity,KzTameIdentity,int);

static void kz_aim_clear(unsigned p) { kz_aims[p]=(KzAim){0}; }
static void kz_aim_start(unsigned p,unsigned actor,int button,int kind) {
    KzAim *s=kz_aims+p;
    *s=(KzAim){.actor=kz_tame_id(actor),.target=kz_tame_id(MAX_CHARACTER),
       .room=map_current_room,.damage=kz_tame_damage_serial[actor],.kind=kind,.button=button};
}
static int kz_aim_live(unsigned p,unsigned actor) {
    KzAim *s=kz_aims+p;
    return s->kind && s->room==map_current_room && kz_tame_equal(s->actor,kz_tame_id(actor)) &&
        kz_tame_alive(s->actor) && s->damage==kz_tame_damage_serial[actor];
}
static void kz_aim_limit(KzAim *s,float radius) {
    float dist=sqrtf(s->dx*s->dx+s->dy*s->dy);
    if(dist>radius){s->dx*=radius/dist;s->dy*=radius/dist;}
}
static int kz_aim_visible(const unsigned char *a,float x,float y,float z) {
    float ax=kz_tame_float(a),ay=kz_tame_float(a+4),az=kz_tame_float(a+8);
    for(unsigned k=1;k<=8;k++){
        float f=k/8.f;
        if(room_heightmap_height_slow(roombuffer,ax+(x-ax)*f,ay+(y-ay)*f)>az+(z-az)*f+1.35f)return 0;
    }
    return 1;
}
// Same flat glowing LITESPRK ring and pulsing target highlight used by
// ENCHANT.Event; no collision/damage. Preserve pending spawn globals.
static void kz_aim_spark(unsigned actor,float x,float y,float z,float size,int flat,int valid) {
    unsigned char *entry=sdf_find_filetype("PSMOKE",SDF_FILE_IS_RUN);
    unsigned char *img=sdf_find_filetype("LITESPRK",SDF_FILE_IS_RGB);
    if(!entry || !img)return;
    unsigned short owner=global_spawn_owner,target=global_spawn_target;
    unsigned char team=global_spawn_team,sub=global_spawn_subtype,cls=global_spawn_class;
    global_spawn_owner=actor;global_spawn_target=MAX_CHARACTER;
    unsigned char *d=obj_spawn(PARTICLE,x,y,z,sdf_index_get_data(entry),MAX_PARTICLE);
    global_spawn_owner=owner;global_spawn_target=target;global_spawn_team=team;
    global_spawn_subtype=sub;global_spawn_class=cls;
    if(!d)return;
    kz_split_note_mark(d);
    float change=0.95f;
    memcpy(d+36,&size,4);memcpy(d+40,&size,4);memcpy(d+80,&change,4);
    model_slot_set_ptr(d+44,sdf_index_get_data(img));
    d[48]=valid?255:160;d[49]=valid?238:160;d[50]=valid?155:160;
    d[79]=140;d[74]=6;d[75]=140;d[72]=1;d[73]=0;
    kz_tame_put16(d+52,1);kz_tame_put16(d+54,6);
    kz_tame_put16(d+56,flat?0:(unsigned short)(main_game_frame<<6));
    kz_tame_put16(d+58,0);
    kz_tame_put16(d+60,PART_LIGHT_ON|PART_SPIN_ON|(flat?PART_FLAT_ON:0));
}
static int kz_aim_tick(unsigned p,unsigned actor,float radius,KzAimFilter eligible,int ground) {
    KzAim *s=kz_aims+p;
    if(!kz_aim_live(p,actor)){kz_aim_clear(p);return 0;}
    unsigned char *a=main_character_data[actor];
    const float ax=kz_tame_float(a),ay=kz_tame_float(a+4),az=kz_tame_float(a+8);
    float vx=player_device_xy[p][0],vy=player_device_xy[p][1];
    if(!isfinite(vx)||!isfinite(vy))vx=vy=0;
    int moving=vx*vx+vy*vy>.0225f;
    if(moving){
        s->dx+=(vx*map_side_xy[0]-vy*map_side_xy[1])*.70f;
        s->dy+=(vx*map_side_xy[1]+vy*map_side_xy[0])*.70f;
        kz_aim_limit(s,radius);
    }
    float x=ax+s->dx,y=ay+s->dy,z=room_heightmap_height_slow(roombuffer,x,y);
    float best=25.f;s->target=kz_tame_id(MAX_CHARACTER);
    for(unsigned j=0;j<MAX_CHARACTER;j++){
        KzTameIdentity t=kz_tame_id(j);
        if(!eligible(p,s->actor,t,s->kind))continue;
        const unsigned char *b=main_character_data[j];
        float dx=kz_tame_float(b)-x,dy=kz_tame_float(b+4)-y,d=dx*dx+dy*dy;
        if(d<best){best=d;s->target=t;}
    }
    if(!moving && kz_tame_alive(s->target)){
        const unsigned char *b=main_character_data[s->target.slot];
        s->dx=(kz_tame_float(b)-ax)*.25f+s->dx*.75f;
        s->dy=(kz_tame_float(b+4)-ay)*.25f+s->dy*.75f;
        kz_aim_limit(s,radius);
        x=ax+s->dx;y=ay+s->dy;z=room_heightmap_height_slow(roombuffer,x,y);
    }
    int valid=ground?kz_aim_visible(a,x,y,z) && fabsf(z-az)<3.f:kz_tame_alive(s->target);
    if(!(main_game_frame&1)){
        kz_aim_spark(actor,x,y,z+.10f,ground?(s->kind==2?8.f:11.f):10.f,1,valid);
        if(!ground && kz_tame_alive(s->target)){
            const unsigned char *b=main_character_data[s->target.slot];
            float h=b[175],scale=1.5f*h+sinf((main_game_frame&63)*(2.f*PI/64.f));
            kz_aim_spark(actor,kz_tame_float(b),kz_tame_float(b+4),kz_tame_float(b+8)+h*.5f,scale,0,1);
        }
    }
    return valid;
}
