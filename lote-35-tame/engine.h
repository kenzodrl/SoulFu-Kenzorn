#include "kz_tame_rules.h"

enum { KZ_TAME_ITEM=135, KZ_ELF_CLASS=4 };
typedef struct {
    KzTameIdentity actor, companion, preview;
    KzTameHold hold;
    KzTameWindow offer, bloom;
    uint32_t damage, actor_damage;
    unsigned char owns, held, needs_release, button, aiming, pose;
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
    if(a[204]!=KZ_ELF_CLASS || a[78]!=TEAM_GOOD || b[78]!=TEAM_MONSTER ||
       !kz_tame_eligible(kz_tame_rank(target.slot),a[73],a[87]) ||
       (b[96]&2) || b[80]>=255 || b[79]<64 || (kz_tame_u16(b+60)&CHAR_NO_COLLISION) ||
       kz_tame_u16(b+42) || kz_tame_u16(b+106)<MAX_CHARACTER ||
       kz_tame_u16(b+164)<MAX_CHARACTER || (!kz_tame_idle(a) && !(kz_tame_players[player].pose && a[65]==ACTION_MAGIC)) || !kz_tame_idle(b) ||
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
    if(initial && dx*kz_tame_float(a+120)+dy*kz_tame_float(a+124)<.40f*sqrtf(dx*dx+dy*dy))return 0;
    for(unsigned q=1;q<4;q++){
        const float t=q*.25f;
        const float floor=room_heightmap_height_slow(roombuffer,kz_tame_float(a)+dx*t,kz_tame_float(a+4)+dy*t);
        if(floor>z0+(z1-z0)*t+1.25f)return 0;
    }
    if(initial && kz_tame_window_has(&kz_tame_animals[target.slot].retry,target,main_game_frame,KZ_TAME_RETRY))return 0;
    return 1;
}
/* Prefer the center of the facing cone; distance breaks close ties. The
 * same selector feeds the preview and the capture so they cannot disagree. */
static KzTameIdentity kz_tame_aim(unsigned player,KzTameIdentity actor) {
    KzTameIdentity best=kz_tame_id(MAX_CHARACTER);
    float score=-2.f;
    const unsigned char *a=main_character_data[actor.slot];
    for(unsigned j=0;j<MAX_CHARACTER;j++){
        const KzTameIdentity cand=kz_tame_id(j);
        if(!kz_tame_check(player,actor,cand,1))continue;
        const unsigned char *b=main_character_data[j];
        float dx=kz_tame_float(b)-kz_tame_float(a),dy=kz_tame_float(b+4)-kz_tame_float(a+4);
        float d=sqrtf(dx*dx+dy*dy);
        const float aim=d>.01f?(dx*kz_tame_float(a+120)+dy*kz_tame_float(a+124))/d:1.f;
        const float rank=aim-.025f*d;
        if(rank>score){score=rank;best=cand;}
    }
    return best;
}
static void kz_tame_pose_end(KzTamePlayer *s) {
    if(s->pose && kz_tame_alive(s->actor)){
        unsigned char *a=main_character_data[s->actor.slot];
        if(a[65]==ACTION_MAGIC)a[65]=ACTION_STAND;
        if(a[66]==ACTION_MAGIC)a[66]=ACTION_STAND;
    }
    s->pose=0;
}
static int kz_tame_actor_busy(unsigned i) {
    for(unsigned p=0;p<MAX_LOCAL_PLAYER;p++)
        if(kz_tame_players[p].pose && kz_tame_players[p].hold.active &&
           kz_tame_equal(kz_tame_players[p].actor,kz_tame_id(i)))return 1;
    return 0;
}
static int kz_tame_owned(const KzTamePlayer *s) {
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
    memset(a+224,0,6);
    s->companion=id; s->owns=1; s->offer.active=0;
    kz_tame_window_set(&s->bloom,id,main_game_frame);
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
    s->aiming=0;
    kz_tame_pose_end(s);
}
static void kz_tame_input(unsigned p,unsigned character) {
    KzTamePlayer *s=kz_tame_players+p;
    const KzTameIdentity actor=kz_tame_id(character);
    if(!kz_tame_equal(s->actor,actor)){
        kz_tame_stop(s);
        if(kz_tame_owned(s))kz_tame_release(s->companion);
        memset(s,0,sizeof *s);s->actor=actor;
    }
    if(!kz_tame_alive(actor)){
        kz_tame_stop(s);
        return;
    }
    unsigned char *a=main_character_data[character];
    if(a[204]!=KZ_ELF_CLASS){kz_tame_stop(s);return;}
    kz_tame_grow(s);
    if(!player_device_controls_active[p] || !player_device_type[p] ||
       player_device_inventory_toggle[p] || pause_active || kz_tame_u16(a+42) ||
       kz_tame_u16(a+164)<MAX_CHARACTER ||
       (!kz_tame_idle(a) && !(s->pose && a[65]==ACTION_MAGIC))){
        kz_tame_stop(s);
        return;
    }
    if(a[242+s->button]!=KZ_TAME_ITEM){kz_tame_stop(s);s->needs_release=0;}
    if(s->needs_release && player_device_button_unpressed[p][s->button])s->needs_release=0;
    s->aiming=0;
    for(unsigned b=0;b<4;b++)if(a[242+b]==KZ_TAME_ITEM){
        if(!s->hold.active)s->preview=kz_tame_aim(p,actor);
        s->aiming=1;
        break;
    }
    for(unsigned b=0;b<4;b++)if(a[242+b]==KZ_TAME_ITEM){
        const int pressed=player_device_button_pressed[p][b];
        const int released=player_device_button_unpressed[p][b];
        player_device_button_pressed[p][b]=0;
        player_device_button_unpressed[p][b]=0;
        if(released && b==s->button){s->held=0;s->needs_release=0;}
        if(pressed && !released && !s->hold.active && !s->needs_release){
            // Recheck the displayed identity; do not substitute another
            // target mid-press. An active hold never re-runs the selector.
            const unsigned best=s->preview.slot;
            if(s->aiming && best<MAX_CHARACTER && kz_tame_check(p,actor,s->preview,1)){
                s->button=(unsigned char)b;s->held=1;s->needs_release=1;
                s->damage=kz_tame_damage_serial[best];
                s->actor_damage=kz_tame_damage_serial[character];
                kz_tame_start(&s->hold,s->preview,main_game_frame,main_character_data[best][82]);
                s->pose=1;
                const unsigned char *beast=main_character_data[best];
                const float dx=kz_tame_float(beast)-kz_tame_float(a),dy=kz_tame_float(beast+4)-kz_tame_float(a+4);
                if(dx*dx+dy*dy>.025f)
                    kz_tame_put16(a+56,(unsigned short)(int)(atan2f(dy,dx)*(65536.f/(2.f*PI))));
                a[65]=a[66]=ACTION_MAGIC; // Animation only; no spell, item or mana effect.
                memcpy(a+12,a,8);
                message_add("Taming... Keep holding.",NULL,0);
            }else message_add("No eligible animal in reach.",NULL,0);
        }
    }
    if(!s->hold.active)return;
    if(s->pose)memcpy(a+12,a,8);
    const KzTameIdentity target=s->hold.target;
    const int good=kz_tame_check(p,actor,target,0);
    const int occupied=kz_tame_owned(s);
    const int confirmed=kz_tame_window_has(&s->offer,target,main_game_frame,KZ_TAME_CONFIRM);
    switch(kz_tame_update(&s->hold,target,main_game_frame,s->held,good,
           good?main_character_data[target.slot][82]:0,
           good&&(s->damage!=kz_tame_damage_serial[target.slot] ||
                  s->actor_damage!=kz_tame_damage_serial[character]),occupied,confirmed)){
        case KZ_TAME_CANCEL:
            kz_tame_pose_end(s);
            kz_tame_window_set(&kz_tame_animals[target.slot].retry,target,main_game_frame);
            message_add("Taming interrupted.",NULL,0);
            break;
        case KZ_TAME_REPLACE:
            kz_tame_pose_end(s);
            kz_tame_window_set(&s->offer,target,main_game_frame);
            message_add("Release, then hold Tame again to switch.",NULL,0);
            break;
        case KZ_TAME_READY:
            kz_tame_pose_end(s);
            kz_tame_capture(s,target);
            message_add("Animal tamed!",NULL,0);
            break;
        default:break;
    }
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

/* Aim brackets are independent from the bond badge and its owner pips. */
static int kz_tame_marker_owner(unsigned animal) {
    for(unsigned p=0;p<MAX_LOCAL_PLAYER;p++)
        if(kz_tame_players[p].companion.slot==animal && kz_tame_owned(kz_tame_players+p))
            return (int)p;
    return -1;
}
static void kz_tame_vertex(float x,float y,float z,float u,float v) {
    glVertex3f(x+camera_side_xyz[0]*u,y+camera_side_xyz[1]*u,z+camera_side_xyz[2]*u+v);
}
static void kz_tame_bracket(float x,float y,float z,float r) {
    for(int ix=-1;ix<=1;ix+=2)for(int iy=-1;iy<=1;iy+=2){
        kz_tame_vertex(x,y,z,ix*r,iy*(r*.64f-.38f));
        kz_tame_vertex(x,y,z,ix*r,iy*r*.64f);
        kz_tame_vertex(x,y,z,ix*r,iy*r*.64f);
        kz_tame_vertex(x,y,z,ix*(r-.38f),iy*r*.64f);
    }
}
static void kz_tame_leaf(float x,float y,float z,float k,float angle) {
    static const float shape[][2]={{.10f,-.05f},{.78f,.83f},{.10f,.78f},{-.36f,.57f},
        {-.61f,.12f},{-.48f,-.30f},{-.14f,-.46f},{.29f,-.32f},{.61f,.12f},{.78f,.83f}};
    const float c=cosf(angle)*k,s=sinf(angle)*k;
    glBegin(GL_TRIANGLE_FAN);
    for(unsigned f=0;f<sizeof(shape)/sizeof(shape[0]);f++)
        kz_tame_vertex(x,y,z,c*shape[f][0]-s*shape[f][1],s*shape[f][0]+c*shape[f][1]);
    glEnd();
}
enum { KZ_TAME_BLOOM = 40 };
static int kz_tame_has_bloom(const KzTamePlayer *s) {
    return kz_tame_owned(s) &&
        kz_tame_window_has(&s->bloom,s->companion,main_game_frame,KZ_TAME_BLOOM);
}
static void kz_tame_draw_cast(const KzTamePlayer *s,const unsigned char *b) {
    const unsigned char *a=main_character_data[s->actor.slot];
    const float progress=fminf(1.f,(main_game_frame-s->hold.started)/(float)KZ_TAME_HOLD);
    const float bx=kz_tame_float(b),by=kz_tame_float(b+4),bz=kz_tame_float(b+8)+b[175]*.58f;
    const float ax=kz_tame_float(a),ay=kz_tame_float(a+4);
    const float x=ax+.62f*kz_tame_float(a+120),y=ay+.62f*kz_tame_float(a+124);
    const float z=kz_tame_float(a+8)+a[175]*.62f;
    glEnable(GL_BLEND);glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
    // Staggered leaves unfurl from the caster's hands and arc to the locked target.
    for(unsigned n=0;n<8;n++){
        const float t=progress*1.32f-n*.073f;
        if(t<=0.f || t>=1.f)continue;
        const float arc=sinf(t*PI),r=.32f+.16f*arc,spin=t*5.f+n*1.3f;
        const float j=.30f*sinf(spin)*arc;
        const float px=x+(bx-x)*t+camera_side_xyz[0]*j;
        const float py=y+(by-y)*t+camera_side_xyz[1]*j;
        const float pz=z+(bz-z)*t+.82f*arc;
        glColor4ub(27,57,22,170);kz_tame_leaf(px,py,pz,r*1.14f,spin*.4f);
        if(n&1)glColor4ub(246,208,92,238);else glColor4ub(150,236,93,244);
        kz_tame_leaf(px,py,pz,r,spin*.4f);
    }
    glDisable(GL_BLEND);
}
static void kz_tame_draw_bloom(float x,float y,float z,unsigned age) {
    const float t=age/(float)KZ_TAME_BLOOM;
    glEnable(GL_BLEND);glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
    for(unsigned n=0;n<8;n++){
        const float a=(n/8.f)*2.f*PI+t*1.1f;
        const float r=.35f+t*1.60f;
        if(n&1)glColor4ub(255,220,118,(GLubyte)(240.f*(1.f-t)));
        else glColor4ub(167,245,99,(GLubyte)(240.f*(1.f-t)));
        kz_tame_leaf(x+r*cosf(a),y+r*sinf(a),z+.23f+sinf(t*PI)*1.15f,
                     .32f-.10f*t,a);
    }
    glDisable(GL_BLEND);
}
static void kz_tame_draw_ui(void) {
    static const GLubyte palette[4][3]={{255,210,71},{118,225,255},{181,249,103},{251,148,255}};
    int any=0;
    for(unsigned p=0;p<MAX_LOCAL_PLAYER;p++)
        if(kz_tame_players[p].aiming || kz_tame_players[p].owns){any=1;break;}
    if(!any || !play_game_active || pause_active)return;
    glPushAttrib(GL_ENABLE_BIT|GL_COLOR_BUFFER_BIT|GL_CURRENT_BIT|GL_LINE_BIT|GL_DEPTH_BUFFER_BIT);
    glDisable(GL_TEXTURE_2D);glDisable(GL_LIGHTING);glDisable(GL_BLEND);glDisable(GL_CULL_FACE);
    glEnable(GL_DEPTH_TEST);glDepthMask(GL_FALSE);
    for(unsigned p=0;p<MAX_LOCAL_PLAYER;p++){
        const KzTamePlayer *s=kz_tame_players+p;
        if(!kz_tame_alive(s->actor) || local_player_character[p]!=s->actor.slot)continue;
        const KzTameIdentity id=s->hold.active?s->hold.target:s->preview;
        if(s->aiming && kz_tame_alive(id)){
            const unsigned char *b=main_character_data[id.slot];
            const float x=kz_tame_float(b),y=kz_tame_float(b+4);
            const float z=kz_tame_float(b+8)+b[175]*.55f;
            const float r=fmaxf(.9f,kz_tame_float(b+160)+.32f)+.12f*p;
            glLineWidth(5.f);glColor3ub(25,18,13);
            glBegin(GL_LINES);kz_tame_bracket(x,y,z,r);glEnd();
            glLineWidth(s->hold.active?3.f:2.f);glColor3ubv(palette[p]);
            glBegin(GL_LINES);kz_tame_bracket(x,y,z,r);glEnd();
            if(s->hold.active)kz_tame_draw_cast(s,b);
        }
        if(kz_tame_marker_owner(s->companion.slot)==(int)p){
            const unsigned char *a=main_character_data[s->companion.slot];
            const float x=kz_tame_float(a),y=kz_tame_float(a+4);
            const float bob=.09f*sinf((main_game_frame+p*8)*.09f);
            const float z=kz_tame_float(a+8)+a[175]+1.05f+bob;
            if(kz_tame_has_bloom(s))kz_tame_draw_bloom(x,y,z-.90f,main_game_frame-s->bloom.started);
            // Broad green enamel leaf with a player-colored rim and stem.
            glColor3ub(27,26,17);kz_tame_leaf(x,y,z,1.01f,.08f);
            glColor3ubv(palette[p]);kz_tame_leaf(x,y,z,.90f,.08f);
            glColor3ub(72,151,63);kz_tame_leaf(x,y,z,.72f,.08f);
            glColor3ub(231,245,170);glLineWidth(2.f);
            glBegin(GL_LINES);
            kz_tame_vertex(x,y,z,-.54f,-.73f);kz_tame_vertex(x,y,z,.46f,.51f);
            kz_tame_vertex(x,y,z,-.22f,-.33f);kz_tame_vertex(x,y,z,-.33f,.14f);
            kz_tame_vertex(x,y,z,.02f,-.02f);kz_tame_vertex(x,y,z,.34f,.06f);
            glEnd();
            glColor3ub(255,247,220);
            for(unsigned pip=0;pip<=p;pip++){
                const float u=((float)pip-.5f*p)*.33f;
                glBegin(GL_TRIANGLE_STRIP);
                kz_tame_vertex(x,y,z,u-.09f,-.69f);kz_tame_vertex(x,y,z,u+.09f,-.69f);
                kz_tame_vertex(x,y,z,u-.09f,-.90f);kz_tame_vertex(x,y,z,u+.09f,-.90f);
                glEnd();
            }
        }
    }
    glPopAttrib();
}
