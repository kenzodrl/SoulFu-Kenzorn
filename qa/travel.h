// Test-only traversal. Trigger the native collision event on a real town
// door in the isolated reload process. Do not edit the graph or force locks.
static int qa_passage(FILE *trace,int player,int home) {
    unsigned char *script=kz_lookup((const KzByte*)"CDOOR\0\0",SDF_FILE_IS_RUN);
    unsigned char *hero=main_character_data[player];
    if(!script) exit(191);
    int src=map_current_room;
    for(int i=0;i<MAX_CHARACTER;i++) {
        if(!main_character_on[i] || main_character_script_start[i]!=script) continue;
        unsigned char *door=main_character_data[i];
        int d=door[240]&15;
        if(d>=5) continue;
        int dst=kz_word(map_room_data[src]+14+2*d);
        if(dst>=num_map_room || (home && dst!=0)) continue;
        fprintf(trace,"DOOR %d -> %d slot=%d type=%u action=%u\n",src,dst,d,door[240]>>6,door[66]); fflush(trace);
        if(door[66]!=ACTION_KNOCK_OUT) continue;
        float front[2]; memcpy(front,door+120,sizeof front);
        front[0]=-front[0]; front[1]=-front[1];
        if(front[0]*front[0]+front[1]*front[1]<.25f) continue;
        memcpy(hero+120,front,8);
        memcpy(hero,door,12);
        memcpy(hero+12,hero,8);
        unsigned short prior=global_bump_char;
        global_bump_char=player;
        qa_event(door,FAST_FUNCTION_EVENT,EVENT_HIT_CHARACTER);
        global_bump_char=prior;
        if(map_current_room!=dst || !main_character_on[player]) exit(192);
        return dst;
    }
    exit(193);
}

static void qa_classes(FILE *trace,int player) {
    unsigned char *script=kz_lookup((const KzByte*)"CPLAYER",SDF_FILE_IS_RUN);
    float pos[3]; memcpy(pos,main_character_data[player],12);
    if(!script) exit(194);
    const char *names[]={"Soldier","Wizard","Healer","Gnome","Elf","Mystic","Dwarf","Hubbin"};
    for(int i=0;i<8;i++) {
        global_spawn_class=i;
        global_spawn_team=TEAM_GOOD;
        global_spawn_owner=MAX_CHARACTER;
        unsigned char *p=obj_spawn(CHARACTER,pos[0]+8.0f,pos[1]+i,pos[2],script,MAX_CHARACTER);
        if(!p) exit(195);
        fprintf(trace,"CLASS %s id=%d hp=%u/%u mana=%u/%u str=%u dex=%u int=%u left=%u right=%u first=%u\n",
                names[i],p[204],p[82],p[80],p[85],p[83],p[86],p[87],p[88],p[242],p[243],p[225]);
        fflush(trace);
        if(p[204]!=i || !p[82] || p[82]!=p[80] || !model_slot_get_ptr(p+256)) exit(196);
        for(int j=224;j<249;j++){
            if(j==240 || j==241) continue;
            if(p[j] && !item_type_script[p[j]]) exit(197);
        }
        if(i==3 && (p[225]!=7 || p[226]!=20 || p[227]!=20 || p[228]!=20 ||
                    p[242]!=184 || p[243]!=8 || p[88]<15 || p[88]>19)) exit(198);
        qa_progression(trace,p,names[i]);
    }
    fprintf(trace,"PASS 8 class spawns, HP, models, item scripts and starting Gnome loadout\n");
    fflush(trace);
}

// Exercise the native writer outside town in an isolated slot. The regular
// pause menu still restricts where a player can save.
static void qa_travel_save(FILE *trace,int id) {
    if(!map_current_room || !kz_save_game(2) || !kz_prepare(2,0) ||
       kz_last_load!=KZ_VALID || kz_staged.room!=map_current_room ||
       kz_staged.count!=num_map_room || kz_word(kz_staged.players[0])!=id ||
       !kz_staged.actor[id].active || memcmp(kz_staged.actor[id].data,main_character_data[id],255) ||
       memcmp(kz_staged.camera,camera_rotation_xy,2)) exit(211);
    FILE *f=fopen("away.bin","wb");
    if(!f || fputc(map_current_room,f)==EOF || fclose(f)) exit(212);
    fprintf(trace,"PASS native slot 2 saved after traversal, room=%d actor=%d and camera verified\n",map_current_room,id);
    fflush(trace);
}
