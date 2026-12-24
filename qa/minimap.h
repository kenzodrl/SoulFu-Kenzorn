// Diagnostic-only helpers: inspect the actual WAUTOMAP window and move the
// SDL mouse to the original WMESSAGE map toggle or inside the rendered map.
// The game still handles the normal mouse click; no test forcibly spawns it.
static unsigned char *qa_minimap_find(const char *name,int *count) {
    const unsigned char *script=kz_split_script(name);
    unsigned char *found=NULL; *count=0;
    for(int i=0;i<main_used_window_count;i++) {
        const int id=main_window_order[i];
        if(main_window_script_start[id]==script) {
            found=main_window_data[id]; (*count)++;
        }
    }
    return found;
}
static int qa_minimap_term(const char *t,int *value) {
    if(strncmp(t,"map:",4)) return 0;
    int count=0;
    unsigned char *win=qa_minimap_find("WAUTOMAP",&count);
    if(!strcmp(t,"map:count")) { *value=count; return 1; }
    if(!win) { *value=-1; return 1; }
    float at[2]; memcpy(at,win,sizeof at);
    if(!strcmp(t,"map:dirs")) { *value=kz_minimap_direction_count;return 1; }
    if(!strcmp(t,"map:doors")) { *value=kz_minimap_door_count;return 1; }
    int p;
    if(sscanf(t,"map:position:%d",&p)==1 && p>=0 && p<MAX_LOCAL_PLAYER) {
        unsigned short id=local_player_character[p];
        if(id>=MAX_CHARACTER || !main_character_on[id]) { *value=0;return 1; }
        float xy[2];memcpy(xy,main_character_data[id],sizeof xy);
        const float bx=(kz_word(map_room_data[map_current_room]+4)-32768.f)*10.f;
        const float by=(kz_word(map_room_data[map_current_room]+6)-32768.f)*10.f;
        *value=fabsf(kz_minimap_marker_xy[p][0]-bx-xy[0])<1.f && fabsf(kz_minimap_marker_xy[p][1]-by-xy[1])<1.f;
        return 1;
    }
    if(sscanf(t,"map:dir:%d",&p)==1 && p>=0 && p<MAX_LOCAL_PLAYER) { *value=kz_minimap_direction[p];return 1; }
    if(!strcmp(t,"map:x")) { *value=(int)(at[0]*100); return 1; }
    if(!strcmp(t,"map:y")) { *value=(int)(at[1]*100); return 1; }
    if(!strcmp(t,"map:camx")||!strcmp(t,"map:camy")) {
        unsigned short p; memcpy(&p,win+(!strcmp(t,"map:camx")?14:16),2);
        *value=p; return 1;
    }
    if(!strcmp(t,"map:centered")) {
        const KzMiniMapLayout r=kz_split_map_layout();
        *value=kz_split.active && count==1 &&
            fabsf(at[0]-r.x)<.1f && fabsf(at[1]-r.y)<.1f &&
            15.f*r.scale<=virtual_y*.24f+.01f && at[1]<virtual_y*.03f &&
            23.f*r.scale<=virtual_x*.24f+.01f && r.scale<=script_window_scale;
        return 1;
    }
    return 0;
}
static int qa_minimap_command(const char *word,const char *rest) {
    int count=0;
    float at[2];
    if(!strcmp(word,"actorface")) {
        int p; unsigned int angle;
        if(sscanf(rest,"%d %u",&p,&angle)!=2 || p<0 || p>=MAX_LOCAL_PLAYER || angle>65535) return 0;
        unsigned short id=local_player_character[p], turn=(unsigned short)angle;
        if(id>=MAX_CHARACTER || !main_character_on[id]) return 0;
        memcpy(main_character_data[id]+56,&turn,sizeof turn);
        return 1;
    }
    if(!strcmp(word,"mapbutton")) {
        unsigned char *win=qa_minimap_find("WMESSAGE",&count);
        if(!win || count!=1) return 0;
        memcpy(at,win,sizeof at);
        const int sizex=(int)(virtual_x/script_window_scale)-1;
        mouse_x=at[0]+(sizex-.5f)*script_window_scale;
        mouse_y=at[1]+7.25f*script_window_scale;
        return 1;
    }
    if(!strcmp(word,"mapinside")) {
        unsigned char *win=qa_minimap_find("WAUTOMAP",&count);
        float x,y;
        if(!win || count!=1 || sscanf(rest,"%f %f",&x,&y)!=2) return 0;
        memcpy(at,win,sizeof at);
        const float s=kz_split.active?kz_split_map_layout().scale:script_window_scale;
        mouse_x=at[0]+(x*15.f-7.5f)*s;
        mouse_y=at[1]+(1.5f+y*15.f)*s;
        return 1;
    }
    return 0;
}
