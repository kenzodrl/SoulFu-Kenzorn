// Native script gateway. The VM is single-threaded, so guarded stage
// transitions are atomic even when four local heroes touch a core together.
#ifndef KZ_FOREST_QUEST_ENGINE_H
#define KZ_FOREST_QUEST_ENGINE_H
static int kz_forest_current_kind(void) {
    if(map_current_room>=num_map_room)return -1;
    return kz_forest_kind(model_slot_get_ptr(map_room_data[map_current_room]));
}
static int kz_forest_caller(void) {
    for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&main_character_data[i]==current_object_data)return i;
    return -1;
}
static int kz_forest_is_actor(int i,const char *name) {
    return i>=0&&i<MAX_CHARACTER&&main_character_on[i]&&!strncmp((const char*)main_character_script_name[i],name,8);
}
static int kz_forest_local_hero(int i) {
    if(!kz_forest_is_actor(i,"CPLAYER")||main_character_data[i][78]!=TEAM_GOOD||!main_character_data[i][82])return 0;
    for(int k=0;k<MAX_LOCAL_PLAYER;k++)if(local_player_character[k]==i)return 1;
    return 0;
}
static int kz_forest_close_hero(int actor,int hero,float radius,int altar) {
    if(!kz_forest_local_hero(hero))return 0;
    unsigned char *p=main_character_data[hero];
    unsigned short flags;memcpy(&flags,p+60,2);
    if(!(flags&CHAR_ON_GROUND))return 0;
    float *h=(float*)p,*a=(float*)main_character_data[actor];
    float dx=h[0]-a[0],dy=h[1]-a[1];
    if(dx*dx+dy*dy>radius*radius)return 0;
    float floor=room_heightmap_height(roombuffer,h[0],h[1]);
    if(fabsf(h[2]-floor)>1.4f)return 0;
    return altar || fabsf(h[2]-a[2])<2.2f;
}
// Shared campaign achievement, independent of legacy personal virtue bytes.
// Mask low2=01 is the only claim signature; 00/unvisited and 11 from the
// old empty shrine are not claimed. No save-file layout changes.
static int kz_forest_shrine_map(void) {
    int found=-1;
    for(int i=0;i<num_map_room;i++)if(kz_forest_shrine_named(model_slot_get_ptr(map_room_data[i]))){
        if(found>=0)return -1;
        found=i;
    }
    return found;
}
static int kz_forest_shrine_claimed(void) {
    int room=kz_forest_shrine_map();
    return room>=0 && kz_forest_shrine_mask_claimed(map_room_data[room][32]);
}
static int kz_forest_shrine_actor(void) {
    int room=kz_forest_shrine_map(),found=-1;
    if(room<0 || map_current_room!=room)return -1;
    for(int i=0;i<MAX_CHARACTER;i++)if(kz_forest_is_actor(i,"CJSHRINE")){
        if(found>=0)return -1;
        unsigned char record=main_character_data[i][249];
        if(record!=0 && !(record==255 && kz_forest_shrine_claimed()))return -1;
        found=i;
    }
    return found;
}
static int kz_forest_shrine_near(int hero) {
    int actor=kz_forest_shrine_actor();
    if(actor<0 || !kz_forest_close_hero(actor,hero,4.65f,1))return 0;
    // The authored pedestal sits on an elevated platform. Do not claim
    // through the stairs/underside or from the room below the platform.
    float *h=(float*)main_character_data[hero],*a=(float*)main_character_data[actor];
    return fabsf(h[2]-a[2])<2.0f;
}
static int kz_forest_shrine_window_player(int hero) {
    unsigned char *entry=sdf_find_filetype("WSTATUS",SDF_FILE_IS_RUN);
    if(!entry || !kz_forest_local_hero(hero))return -1;
    for(int n=0;n<main_used_window_count;n++){
        int id=main_window_order[n];unsigned char *win=main_window_data[id];
        if(win!=current_object_data || main_window_script_start[id]!=sdf_index_get_data(entry))continue;
        int p=win[16];unsigned short binding;memcpy(&binding,win+220,2);
        if(p>=MAX_LOCAL_PLAYER||local_player_character[p]!=hero||binding!=hero||
           win[23]||win[43]||win[51]||!player_device_controls_active[p])return -1;
        return p;
    }
    return -1;
}
// Consume the same native inventory/START interaction edge used by shops.
// Only a real bound WSTATUS window can ask; no auto proximity reward.
static int kz_forest_shrine_interact(int hero) {
    int p=kz_forest_shrine_window_player(hero),actor=kz_forest_shrine_actor();
    if(p<0||actor<0||!kz_forest_shrine_near(hero))return 0;
    int pressed=player_device_inventory_toggle[p];
    if(player_device_type[p]>=PLAYER_DEVICE_JOYSTICK_1)
        if(kz_nav_take_player(p,KZ_UI_MENU))pressed=1;
    if(!pressed)return 0;
    player_device_inventory_toggle[p]=FALSE;
    if(kz_forest_quest.awakened!=2||!kz_forest_complete(&kz_forest_quest))return 2;
    if(kz_forest_shrine_claimed())return 3;
    if(main_character_data[actor][249]!=0)return 0;
    map_room_data[map_current_room][32]=(map_room_data[map_current_room][32]&~3u)|1u;
    main_character_data[actor][249]=255;
    return 1;
}
static int kz_forest_read(int id,int sub) {
    if(id==8)return kz_forest_shrine_near(sub);
    if(sub)return 0;
    if(id==7)return kz_forest_shrine_claimed();
    if(id==9)return kz_forest_quest.awakened==2;
    if(id>=0&&id<3)return kz_forest_quest.stage[id];
    if(id==3)return kz_forest_quest.awakened!=0;
    if(id==4){int k=kz_forest_current_kind();return k<0?255:k;}
    if(id==5)return kz_forest_current_kind()==3;
    // Terminal native boss defeat only; awakening does not grant rewards.
    if(id==6)return kz_forest_quest.awakened==2 && kz_forest_current_kind()==3;
    return 0;
}
static int kz_forest_write(int id,int op,int who) {
    if(id==7 && op==6)return kz_forest_shrine_interact(who);
    int actor=kz_forest_caller(),room=kz_forest_current_kind();
    if(actor<0)return 0;
    if(op==4) {
        if(id!=3||room!=3||!kz_forest_is_actor(actor,"CJALTAR")||
           !kz_forest_is_actor(who,"CJROOTBS")||kz_forest_actor_count("CJROOTBS",-1)!=1||
           kz_forest_quest.awakened||!kz_forest_complete(&kz_forest_quest))return 0;
        kz_forest_quest.awakened=1;
        // Same native callback, before the next rendered frame: remove
        // dormant visual only after the real actor exists and state commits.
        for(int i=0;i<MAX_CHARACTER;i++)if(kz_forest_is_actor(i,"CJROOTSL"))obj_destroy(main_character_data[i]);
        return 1;
    }
    if(op==5) {
        // The boss calls this only when its terminal collapse completes.
        // Reject premature or foreign writes and replays, even in co-op.
        if(id!=3||room!=3||actor!=who||!kz_forest_is_actor(actor,"CJROOTBS")||
           kz_forest_actor_count("CJROOTBS",-1)!=1||main_character_data[actor][82]||
           kz_forest_quest.awakened!=1||!kz_forest_complete(&kz_forest_quest))return 0;
        unsigned char *boss=main_character_data[actor];
        unsigned short frame;memcpy(&frame,boss+178,2);
        if(boss[207]!=9 || !((boss[65]==ACTION_KNOCK_OUT_BEGIN && frame==304)||
           (boss[65]==ACTION_KNOCK_OUT && frame==305)))return 0;
        kz_forest_quest.awakened=2;
        // One atomic transition releases existing exact sanctuary actors.
        // Restore only the native fields modified by Hold; do not reroll
        // subtype/loot or reenter the VM inside the death callback.
        for(int i=0;i<MAX_CHARACTER;i++)if(kz_forest_is_actor(i,"CELCHEST")){
            unsigned char *c=main_character_data[i];
            unsigned short next=1,zero=0;
            c[241]=0;
            c[104]|=MORE_FLAG_PUSHABLE|MORE_FLAG_FAST_TURN;
            memcpy(c+52,&next,2);
            memcpy(c+176,&next,2);
            memcpy(c+170,&zero,2);
        }
        return 1;
    }
    if(id<0||id>2||(main_character_data[actor][240]>>6)!=id)return 0;
    if(op==KZ_CORE_DROPPED) {
        if(room!=id||actor!=who||!kz_forest_is_actor(actor,"CJPGOLEM")||main_character_data[actor][82])return 0;
        return kz_forest_advance(&kz_forest_quest,id,op);
    }
    if(op==KZ_CORE_COLLECTED) {
        if(room!=id||!kz_forest_is_actor(actor,"CJCORE")||!kz_forest_close_hero(actor,who,2.2f,0))return 0;
        return kz_forest_advance(&kz_forest_quest,id,op);
    }
    if(op==KZ_CORE_DEPOSITED) {
        if(room!=3||!kz_forest_is_actor(actor,"CJALTAR")||!kz_forest_close_hero(actor,who,4.65f,1))return 0;
        return kz_forest_advance(&kz_forest_quest,id,op);
    }
    return 0;
}
#endif
