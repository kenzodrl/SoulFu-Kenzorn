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
static int kz_forest_read(int id,int sub) {
    if(sub)return 0;
    if(id>=0&&id<3)return kz_forest_quest.stage[id];
    if(id==3)return kz_forest_quest.awakened!=0;
    if(id==4){int k=kz_forest_current_kind();return k<0?255:k;}
    if(id==5)return kz_forest_current_kind()==3;
    // Terminal native boss defeat only; awakening does not grant rewards.
    if(id==6)return kz_forest_quest.awakened==2 && kz_forest_current_kind()==3;
    return 0;
}
static int kz_forest_write(int id,int op,int who) {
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
