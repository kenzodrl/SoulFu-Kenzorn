// Kenzorn adapter for the pinned SoulFu engine. The VM remains single threaded.
#include "store.h"
_Static_assert(MAX_LOCAL_PLAYER==4 && MAX_CHARACTER==128 && MAX_PARTICLE==4096 &&
               PARTICLE_SIZE==88 && CHARACTER_SIZE==648 && sizeof(KzGame)==511212 &&
               KZ_ITEM_FIRST==KZ_BAG && KZ_ITEM_FIRST+KZ_ITEM_SLOTS==KZ_LEGS+1,
               "Review the save format before changing engine limits");
static int kz_save_result, kz_prepared_slot, kz_last_load;
static KzGame kz_staged;

static const char *kz_path(int number) {
    static char name[20];
    if (number<1 || number>12) return NULL;
    snprintf(name,sizeof name,"KZ1-%d.DAT",number);
    char *path=get_path_from_home(name);
    return path ? path : name;
}

static KzByte *kz_lookup(const KzByte raw[8],int type) {
    char name[9]={0};
    memcpy(name,raw,8);
    KzByte *entry=sdf_find_filetype(name,type);
    return entry ? sdf_index_get_data(entry) : NULL;
}

// An ID above 255 must be registered by this build. Anything else is a save
// from another version or damage, and is refused as a whole, never trimmed.
static int kz_saved_items(const KzGame *g) {
    for (int i=0;i<128;i++) {
        const KzActor *a=&g->actor[i];
        if (!a->active && !a->reserved) continue;
        for (int n=0;n<KZ_ITEM_SLOTS;n++)
            if (a->item_high[n] && !kz_item_known(a->data[KZ_ITEM_FIRST+n]|(a->item_high[n]<<8))) return 0;
    }
    for (int i=0;i<4096;i++) {
        const KzParticle *p=&g->particle[i];
        if (!p->active || !p->data[KZ_SHOT_HIGH]) continue;
        int slot=!strncmp((const char *)p->script,"PDROP",8) ? KZ_SHOT_ITEM :
                 !strncmp((const char *)p->script,"PGONNE",8) || !strncmp((const char *)p->script,"PDELAY",8) ? KZ_SHOT_WEAPON :
                 !strncmp((const char *)p->script,"KZPTHROW",8) ? KZ_SHOT_THROWN : 0;
        if (!slot || !kz_item_known(p->data[slot]|(p->data[KZ_SHOT_HIGH]<<8))) return 0;
    }
    return 1;
}

// Resolve every active resource before touching the running game.
static int kz_resources(const KzGame *g) {
    if (!kz_saved_items(g)) return 0;
    for (int i=0;i<g->count;i++)
        if (!kz_lookup(g->map[i].name,SDF_FILE_IS_SRF)) return 0;
    for (int i=0;i<128;i++) {
        const KzActor *a=&g->actor[i];
        if ((a->active||a->reserved) && !kz_lookup(a->script,SDF_FILE_IS_RUN)) return 0;
    }
    for (int i=0;i<4096;i++) {
        const KzParticle *p=&g->particle[i];
        if (!p->active) continue;
        if (!kz_lookup(p->script,SDF_FILE_IS_RUN)) return 0;
        for (int j=0;j<2;j++)
            if (p->image[j][0] && !kz_lookup(p->image[j],SDF_FILE_IS_RGB)) return 0;
    }
    return 1;
}

static int kz_name(KzByte *slot_data,KzByte raw[8],int type) {
    unsigned int value;
    memcpy(&value,slot_data,4);
    if (!value || value>sdf_num_files) return 0;
    KzByte *entry=sdf_index+16*(value-1);
    if ((entry[4]&15)!=type) return 0;
    memcpy(raw,entry+8,8);
    return 1;
}

static int kz_save_game(int number) {
    const char *path=kz_path(number);
    kz_prepared_slot=0;
    if (!path || !num_map_room || num_map_room>255 || map_current_room>=num_map_room) return 0;
    KzGame *g=&kz_staged;
    memset(g,0,sizeof *g);
    g->count=num_map_room;
    g->room=map_current_room;
    g->forest=kz_forest_quest;
    for (int i=0;i<g->count;i++) {
        if (!kz_name(map_room_data[i],g->map[i].name,SDF_FILE_IS_SRF)) return 0;
        memcpy(g->map[i].properties,map_room_data[i]+4,36);
    }
    memcpy(g->players,local_player_character,sizeof g->players);
    for (int i=0;i<128;i++) {
        KzActor *a=&g->actor[i];
        a->active=main_character_on[i];
        a->reserved=main_character_reserve_on[i];
        if (!a->active && !a->reserved) continue;
        obj_get_script_name(main_character_script_start[i],a->script);
        memcpy(a->data,main_character_data[i],sizeof a->data);
        if(a->data[204]==8 && !strncmp((const char*)a->script,"CPLAYER",8) && a->data[218]){
            // A saved flying hero must never load as a hovering human.
            unsigned short flags;
            memcpy(&flags,a->data+60,2);
            if(flags&CHAR_HOVER_ON){
                flags=(flags&~(CHAR_HOVER_ON|CHAR_ON_GROUND|CHAR_ON_PLATFORM))|CHAR_GRAVITY_ON|CHAR_FALL_ON;
                memcpy(a->data+60,&flags,2);
                memset(a->data+20,0,4);
            }
            a->data[218]=0; a->data[219]=0;
            if(a->data[82])a->data[65]=a->data[66]=ACTION_STAND;
            memset(a->data+178,0,2);
            a->data[198]=a->data[199]=0;
        }
        memcpy(a->item_high,main_character_data[i]+KZ_ITEM_HIGH,sizeof a->item_high);
    }
    for (int i=0;i<4096;i++) {
        KzParticle *p=&g->particle[i];
        p->active=main_particle_on[i];
        if (!p->active) continue;
        obj_get_script_name(main_particle_script_start[i],p->script);
        memcpy(p->data,main_particle_data[i],88);
        // The second image overlaps misc0..3. Keep non-image values intact.
        for (int j=0;j<2;j++) {
            KzByte *field=p->data+44+j*24;
            if (kz_name(field,p->image[j],SDF_FILE_IS_RGB)) memset(field,0,4);
        }
    }
    memcpy(g->camera,camera_rotation_xy,2);
    kz_seal(g);
    return kz_store(path,g,kz_resources);
}

static int kz_prepare(int number,int query) {
    const char *path=kz_path(number);
    kz_prepared_slot=0;
    if (!path) return 0;
    int result=kz_load(path,&kz_staged,kz_resources);
    kz_last_load=result;
    if (result==KZ_VALID || result==KZ_BACKUP) kz_prepared_slot=number;
    // Even a broken file needs explicit confirmation before replacement.
    return query==1 ? result!=KZ_ABSENT : kz_prepared_slot!=0;
}

static int kz_load_game(int number) {
    if (number<1 || number>12 || (kz_prepared_slot!=number && !kz_prepare(number,0))) return 0;
    kz_prepared_slot=0;
    const KzGame *g=&kz_staged;
    num_map_room=g->count;
    map_current_room=g->room;
    kz_forest_quest=g->forest;
    for (int i=0;i<g->count;i++) {
        model_slot_set_ptr(map_room_data[i],kz_lookup(g->map[i].name,SDF_FILE_IS_SRF));
        memcpy(map_room_data[i]+4,g->map[i].properties,36);
    }
    memcpy(local_player_character,g->players,sizeof g->players);
    main_unused_character_count=0;
    for (int i=0;i<128;i++) {
        const KzActor *a=&g->actor[i];
        main_character_on[i]=a->active;
        main_character_reserve_on[i]=a->reserved;
        main_character_script_start[i]=NULL;
        memcpy(main_character_script_name[i],a->script,8);
        memset(main_character_data[i],0,CHARACTER_SIZE);
        if (!a->active && !a->reserved) { main_unused_character_count++; continue; }
        memcpy(main_character_data[i],a->data,sizeof a->data);
        memcpy(main_character_data[i]+KZ_ITEM_HIGH,a->item_high,sizeof a->item_high);
        main_character_script_start[i]=kz_lookup(a->script,SDF_FILE_IS_RUN);
    }
    main_unused_particle_count=0;
    for (int i=0;i<4096;i++) {
        const KzParticle *p=&g->particle[i];
        main_particle_on[i]=p->active;
        main_particle_script_start[i]=NULL;
        memcpy(main_particle_script_name[i],p->script,8);
        memcpy(main_particle_data[i],p->data,88);
        if (!p->active) { main_unused_particle_count++; continue; }
        main_particle_script_start[i]=kz_lookup(p->script,SDF_FILE_IS_RUN);
        for (int j=0;j<2;j++)
            if (p->image[j][0]) model_slot_set_ptr(main_particle_data[i]+44+24*j,kz_lookup(p->image[j],SDF_FILE_IS_RGB));
    }
    memcpy(camera_rotation_xy,g->camera,2);
    // Models can depend on other actors. Rebuild only after all slots are restored.
    for (int i=0;i<128;i++) {
        if (!main_character_script_start[i]) continue;
        KzByte *object=current_object_data;
        unsigned short item=current_object_item;
        looking_for_fast_function=TRUE;
        fast_run_script(main_character_script_start[i],FAST_FUNCTION_MODELSETUP,main_character_data[i]);
        current_object_data=object;
        current_object_item=item;
    }
    return 1;
}
