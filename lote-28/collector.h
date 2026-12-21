// Only move settled pickups. PCOIN, PDROP and PHEART still own collision,
// item grants, healing, expiration, sound and destruction.
enum { KZ_COLLECTOR_RANGE = 7, KZ_COLLECTOR_PATH_SAMPLES = KZ_COLLECTOR_RANGE*4 };

typedef struct {
    unsigned char *coins, *drops, *hearts;
} KzLoot;

static int kz_has_collector(const unsigned char *a) {
    return a[204]==3 && a[88]>=20 && (a[94]&4) && (a[95]&28)==4;
}

static unsigned char *kz_loot_script(char *name) {
    unsigned char *entry=sdf_find_filetype(name,SDF_FILE_IS_RUN);
    return entry?sdf_index_get_data(entry):NULL;
}

static KzLoot kz_loot_sources(void) {
    KzLoot scripts={0};
    for(int seat=0;seat<MAX_LOCAL_PLAYER;seat++){
        int id=local_player_character[seat];
        if(id>=MAX_CHARACTER || !main_character_on[id]) continue;
        if(!kz_has_collector(main_character_data[id])) continue;
        // Resolve each file once for this update. A newly spawned particle
        // has its RUN pointer immediately, but its saved name may be stale.
        scripts.coins=kz_loot_script("PCOIN");
        scripts.drops=kz_loot_script("PDROP");
        scripts.hearts=kz_loot_script("PHEART");
        break;
    }
    return scripts;
}

static int kz_clear_pull(const float *p,float dx,float dy) {
    float floor0=room_heightmap_height(roombuffer,p[0],p[1]);
    if(!isfinite(floor0) || fabsf(p[2]-floor0)>1.0f)return 0;
    for(int sample=1;sample<=KZ_COLLECTOR_PATH_SAMPLES;sample++){
        float f=sample/(float)KZ_COLLECTOR_PATH_SAMPLES;
        float z=room_heightmap_height(roombuffer,p[0]+dx*f,p[1]+dy*f);
        if(!isfinite(z) || z>p[2]+.15f || fabsf(z-floor0)>.55f)return 0;
    }
    // Project the door center onto the short pull segment. Closed gates
    // are separate actors and need not have a height-map wall.
    float len2=dx*dx+dy*dy;
    if(len2<.0001f)return 0;
    for(int i=0;i<MAX_CHARACTER;i++){
        unsigned char *d=main_character_data[i];
        if(!main_character_on[i] || !(d[104]&MORE_FLAG_DOOR) || d[66]==ACTION_KNOCK_OUT)continue;
        float door[3];memcpy(door,d,12);
        float x=door[0]-p[0],y=door[1]-p[1];
        float u=fminf(1.f,fmaxf(0.f,(x*dx+y*dy)/len2));
        x-=u*dx;y-=u*dy;
        if(x*x+y*y<4.f)return 0;
    }
    return 1;
}

static void kz_collect(const KzLoot *files,const unsigned char *script,unsigned char *p,unsigned flags){
    unsigned resting=PART_SLOW_ON|PART_CHAR_COLLISION_ON;
    if(!script || (flags&resting)!=resting ||
       (flags&(PART_GRAVITY_ON|PART_WALL_COLLISION_ON|PART_STUCK_ON)))return;
    if(script!=files->coins && script!=files->drops && script!=files->hearts)return;
    // PDROP refuses active fuses and zero-value bouncing debris.
    if(script==files->drops && (!p[74] || p[54] || p[55]))return;
    float pos[3];memcpy(pos,p,12);
    float best=(float)(KZ_COLLECTOR_RANGE*KZ_COLLECTOR_RANGE),dx=0,dy=0;
    int pull=0;
    for(int seat=0;seat<MAX_LOCAL_PLAYER;seat++){
        int id=local_player_character[seat];
        if(id>=MAX_CHARACTER || !main_character_on[id] || memcmp(main_character_script_name[id],"CPLAYER",8))continue;
        unsigned char *a=main_character_data[id];
        if(a[78]!=TEAM_GOOD || !a[82] || a[176] || a[177])continue;
        float hero[3];memcpy(hero,a,12);
        float x=hero[0]-pos[0],y=hero[1]-pos[1],dist=x*x+y*y;
        if(!(dist<best) || fabsf(hero[2]-pos[2])>1.f)continue;
        if(script==files->hearts && (a[82]>=a[80] || (a[96]&4)))continue;
        if(script==files->drops && (a[42] || a[43] || !memchr(a+224,0,16)))continue;
        if(script==files->coins){
            unsigned short cash;memcpy(&cash,a+188,2);
            if(!p[51] || cash+p[51]>1000)continue;
        }
        // Leave the pickup alone if another eligible player is closer.
        best=dist;dx=x;dy=y;pull=kz_has_collector(a);
    }
    if(!pull || best<=.01f || !kz_clear_pull(pos,dx,dy))return;
    float step=.08f/sqrtf(best);
    pos[0]+=dx*step;pos[1]+=dy*step;
    // No stored velocity. Unequipping or leaving range cancels immediately.
    memcpy(p,pos,8);
}
