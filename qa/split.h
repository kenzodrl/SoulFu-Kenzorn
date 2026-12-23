// Split Screen terms and commands of the interface driver (nav.h). Diagnostic executable only.
//
// Terms: split (views on the screen, 0 for the shared camera), view:P, px:P:0..3 (x y w h of the view, pixels),
//   layouts (how many times the layout was made), alive:P,
//   units:P:0|1 (interface size of the view), turn:P and turn:S (camera angle, S is shared), zoom:P (10ths),
//   off:P (hundredths between the camera focus and the hero), head:P (degrees between the way walked since
//   mark and "up" on that hero's own screen),
//   zof:P (height over the floor, 10ths), rideof:P,
//   ring:P (state of the hero's wheel), button (left mouse button), aimed:P (character under the hero's ring), window:0|1 (drawable size)
// Commands: config N VALUE   face P ANGLE (turns one camera)   zoom P VALUE   at P X Y (cursor in the view of P)
//   twins, same (all views with one camera, then compare the pictures)   differ (the opposite)   kill P   mousedown   mouseup   ride P SCRIPT (a vehicle under hero P)   window W H   fault (the graphics refuse the next layout)
//   foe SCRIPT X Y       a monster in the room
//   trace on|off         one line for each tick in trace.log: state of the game, not of the camera
//   fullscreen   focus 0|1 (Alt+Tab)
//   visit WHERE          the party goes to a room: water, lava, sand, or the start of its name
//   extra                one random number too many: the traces must then differ
//   bench NAME N         time of N frames, in bench.log
// A script with "lockstep" in its first line runs with a fixed seed and one tick for each frame (KZ_NAV_SEED).
static float qa_split_from(int p, int axis);
static FILE *qa_nav_log;
static void qa_nav_fail(const char *why, const char *what);
static FILE *qa_split_trace;
static struct { char name[24]; int left, count, views; unsigned tick; Uint64 last, start; float ms[4000]; } qa_bench;

static int qa_lockstep(void) {
    static int on=-1;
    if(on<0) on=getenv("KZ_NAV_SEED")!=NULL;
    return on;
}
// Start of a frame, before the ticks.
static int qa_split_twins;
static void qa_frame(void) {
    if(qa_lockstep()) main_timer_length=16;
    if(qa_split_twins) for(int n=1;n<kz_split.count;n++) {
        const KzView *a=kz_split.view+kz_split.order[0];
        KzView *b=kz_split.view+kz_split.order[n];
        memcpy(b->rotation,a->rotation,sizeof a->rotation);
        memcpy(b->target,a->target,sizeof a->target);
        b->rotation_add[0]=a->rotation_add[0]; b->rotation_add[1]=a->rotation_add[1];
        b->distance=a->distance; b->to_distance=a->to_distance;
    }
}

static unsigned qa_hash(unsigned h, const void *data, size_t size) {
    const unsigned char *b=data;
    while(size--) h=(h^*b++)*16777619u;
    return h;
}
// Every sound that a script starts, with its volume, side and pitch.
static unsigned qa_sounds, qa_sound_hash;
static void qa_heard(unsigned volume, unsigned pan, unsigned pitch) {
    const unsigned v[3]={volume,pan,pitch};
    qa_sounds++;
    qa_sound_hash=qa_hash(qa_sound_hash,v,sizeof v);
}
static int qa_compare_ms(const void *a, const void *b) { const float x=*(const float*)a, y=*(const float*)b; return x<y?-1:x>y; }
// End of a frame.
static void qa_split_tick(void) {
    if(qa_split_trace) {
        unsigned c=2166136261u, q=2166136261u, on=0, bits=0;
        for(int i=0;i<MAX_CHARACTER;i++) if(main_character_on[i]) { on++; c=qa_hash(c,main_character_data[i],CHARACTER_SIZE); }
        for(int i=0;i<MAX_PARTICLE;i++) if(main_particle_on[i]) { bits++; q=qa_hash(q,main_particle_data[i],PARTICLE_SIZE); }
        fprintf(qa_split_trace,"%u room %d random %u characters %u %08x particles %u %08x sounds %u %08x\n",
            main_game_frame,map_current_room,(unsigned)next_random,on,c,bits,q,qa_sounds,qa_sound_hash);
    }
    if(qa_bench.left) {
        const Uint64 now=SDL_GetPerformanceCounter();
        const double unit=1000./SDL_GetPerformanceFrequency();
        if(qa_bench.last) qa_bench.ms[qa_bench.count++]=(float)((now-qa_bench.last)*unit);
        else { qa_bench.start=now; qa_bench.tick=main_game_frame; }
        qa_bench.last=now;
        if(!--qa_bench.left) {
            const int n=qa_bench.count;
            const double total=(now-qa_bench.start)*unit;
            FILE *f=fopen("bench.log","a");
            qsort(qa_bench.ms,n,sizeof *qa_bench.ms,qa_compare_ms);
            if(f) {
                fprintf(f,"%s views %d size %dx%d frames %d fps %.1f median %.2f p95 %.2f ticks/s %.1f\n",qa_bench.name,
                    kz_split.active?kz_split.count:1,screen_x,screen_y,n,n*1000./total,qa_bench.ms[n/2],qa_bench.ms[n*95/100],
                    (main_game_frame-qa_bench.tick)*1000./total);
                fclose(f);
            }
        }
    }
}

#include "minimap.h"

static int qa_split_term(const char *t, int *value) {
    if(qa_minimap_term(t,value)) return 1;
    int a=0,b=0;
    if(!strcmp(t,"bench")) { *value=qa_bench.left; return 1; }
    if(!strcmp(t,"tick")) { *value=main_game_frame; return 1; }
    if(!strcmp(t,"split")) { *value=kz_split.active ? kz_split.count : 0; return 1; }
    if(sscanf(t,"window:%d",&a)==1) { int w=0,h=0; SDL_GL_GetDrawableSize(SDL_GetWindowFromID(1),&w,&h); *value=a?h:w; return 1; }
    if(sscanf(t,"alive:%d",&a)==1) { unsigned char *h=kz_split_hero(a&3); *value=h && h[82]; return 1; }
    if(!strcmp(t,"turn:S")) { *value=camera_rotation_xy[X]; return 1; }
    if(!strcmp(t,"zoom:S")) { *value=(int)(camera_distance*10); return 1; }
    if(!strcmp(t,"layouts")) { *value=kz_split.stamp; return 1; }
    if(!strcmp(t,"button")) { *value=mouse_down[0]; return 1; }
    if(!strcmp(t,"mouseview")) { *value=kz_split.mouse; return 1; }
    if(sscanf(t,"view:%d",&a)==1) { *value=kz_split_view(a)!=NULL; return 1; }
    if(sscanf(t,"px:%d:%d",&a,&b)==2) { const KzRect r=kz_split.view[a&3].px; const int v[4]={r.x,r.y,r.w,r.h}; *value=v[b&3]; return 1; }
    if(sscanf(t,"units:%d:%d",&a,&b)==2) { *value=(int)(b?kz_split.view[a&3].virtual_y:kz_split.view[a&3].virtual_x); return 1; }
    if(sscanf(t,"turn:%d",&a)==1) { *value=kz_split.view[a&3].rotation[X]; return 1; }
    if(sscanf(t,"zoom:%d",&a)==1) { *value=(int)(kz_split.view[a&3].distance*10); return 1; }
    if(sscanf(t,"off:%d",&a)==1) {
        unsigned char *h=kz_split_hero(a&3); float at[2];
        if(!h) { *value=-1; return 1; }
        memcpy(at,h,sizeof at);
        *value=(int)(100*hypotf(at[0]-kz_split.view[a&3].target[0],at[1]-kz_split.view[a&3].target[1]));
        return 1;
    }
    if(sscanf(t,"head:%d",&a)==1) {
        unsigned char *h=kz_split_hero(a&3); float at[2];
        const float *side=kz_split_view(a&3) ? kz_split.view[a&3].side : map_side_xy;
        if(!h) { *value=-1; return 1; }
        memcpy(at,h,sizeof at);
        const float dx=at[0]-qa_split_from(a&3,0), dy=at[1]-qa_split_from(a&3,1), gap=hypotf(dx,dy);
        *value=gap<.5f ? 999 : (int)(acosf(fmaxf(-1.f,fminf(1.f,(dx*side[1]-dy*side[0])/(gap*hypotf(side[0],side[1])))))*180/PI);
        return 1;
    }
    if(sscanf(t,"ring:%d",&a)==1) {
        a&=3;
        const int id=local_player_character[a];
        *value=kz_wheels[a].open ? 1 : kz_priest_init[a] && kz_priest_state[a].phase==KZ_PRIEST_OPEN ? 2 : kz_druid_read(id,1)>=0 ? 3 : 0;
        return 1;
    }
    if(sscanf(t,"aimed:%d",&a)==1) { *value=kz_aims[a&3].kind ? kz_aims[a&3].target.slot : -1; return 1; }
    if(sscanf(t,"aimhead:%d",&a)==1) {
        // Degrees between the aim and "up" on that hero's own screen.
        a&=3;
        const float *side=kz_split_view(a) ? kz_split.view[a].side : map_side_xy;
        const float dx=kz_aims[a].dx, dy=kz_aims[a].dy, gap=hypotf(dx,dy);
        *value=!kz_aims[a].kind || gap<.5f ? 999 : (int)(acosf(fmaxf(-1.f,fminf(1.f,(dx*side[1]-dy*side[0])/(gap*hypotf(side[0],side[1])))))*180/PI);
        return 1;
    }
    if(sscanf(t,"slot:%d",&a)==1) { *value=local_player_character[a&3]; return 1; }
    if(sscanf(t,"zof:%d",&a)==1) { unsigned char *h=kz_split_hero(a&3); float z=0,floor=0; if(h) { memcpy(&z,h+8,4); memcpy(&floor,h+44,4); } *value=(int)((z-floor)*10); return 1; }
    if(sscanf(t,"rideof:%d",&a)==1) { unsigned char *h=kz_split_hero(a&3); unsigned short m=65535; if(h) memcpy(&m,h+164,2); *value=m<MAX_CHARACTER; return 1; }
    return 0;
}
static int qa_split_command(const char *word, const char *rest) {
    if(qa_minimap_command(word,rest)) return 1;
    int p=0; float a=0,b=0;
    int w=0, h=0;
    if(!strcmp(word,"window") && sscanf(rest,"%d %d",&w,&h)==2) {
        // A window of exactly this size, also when the game began in full screen.
        SDL_Window *window=SDL_GetWindowFromID(1);
        SDL_Event e={0};
        SDL_SetWindowFullscreen(window,0);
        display_full_screen=FALSE;
        SDL_SetWindowSize(window,w,h);
        e.type=SDL_WINDOWEVENT; e.window.event=SDL_WINDOWEVENT_RESIZED; e.window.windowID=1;
        e.window.data1=w; e.window.data2=h;
        SDL_PushEvent(&e);
        return 1;
    }
    const int n=sscanf(rest,"%d %f %f",&p,&a,&b);
    if(!strcmp(word,"config") && n==2) {
        unsigned char *e=sdf_find_filetype("CONFIG",SDF_FILE_IS_DAT);
        ((unsigned char*)sdf_index_get_data(e))[p]=(unsigned char)a;
        return 1;
    }
    if(!strcmp(word,"face") && n==2) { kz_split.view[p&3].rotation[X]=(unsigned short)a; return 1; }
    if(!strcmp(word,"zoom") && n==2) { kz_split.view[p&3].to_distance=kz_split.view[p&3].distance=a; return 1; }
    if(!strcmp(word,"at") && n==3) {
        // The cursor goes to a place inside a view, in the units of that view.
        const KzView *v=kz_split.view+(p&3);
        mouse_x=(v->px.x+a*v->px.w/v->virtual_x)*virtual_x/screen_x;
        mouse_y=(v->px.y+b*v->px.h/v->virtual_y)*virtual_y/screen_y;
        return 1;
    }
    if(!strcmp(word,"mousedown")) { mouse_pressed[0]=mouse_down[0]=TRUE; return 1; }
    if(!strcmp(word,"mouseup")) { mouse_down[0]=FALSE; mouse_unpressed[0]=TRUE; return 1; }
    if(!strcmp(word,"ride")) {
        // A vehicle under hero P, who falls into the saddle: ride P SCRIPT
        char name[16];
        unsigned char *h, *run, *made;
        float at[3];
        if(sscanf(rest,"%d %15s",&p,name)!=2 || !(h=kz_split_hero(p&3)) || !(run=sdf_find_filetype(name,SDF_FILE_IS_RUN))) return 0;
        memcpy(at,h,sizeof at);
        made=obj_spawn(CHARACTER,at[0],at[1],at[2]+.5f,sdf_index_get_data(run),MAX_CHARACTER);
        if(!made) return 0;
        made[78]=h[78];
        at[2]+=14.f; memcpy(h,at,sizeof at);
        return 1;
    }
    if(!strcmp(word,"fullscreen")) {
        SDL_Window *window=SDL_GetWindowFromID(1);
        SDL_Event e={0};
        SDL_SetWindowFullscreen(window,SDL_WINDOW_FULLSCREEN_DESKTOP);
        display_full_screen=TRUE;
        SDL_GL_GetDrawableSize(window,&w,&h);
        e.type=SDL_WINDOWEVENT; e.window.event=SDL_WINDOWEVENT_RESIZED; e.window.windowID=1;
        e.window.data1=w; e.window.data2=h;
        SDL_PushEvent(&e);
        return 1;
    }
    if(!strcmp(word,"focus") && sscanf(rest,"%d",&p)==1) {
        // Alt+Tab as the system tells it: focus 0 leaves, focus 1 comes back.
        SDL_Event e={0};
        e.type=SDL_WINDOWEVENT; e.window.windowID=1;
        e.window.event=p?SDL_WINDOWEVENT_FOCUS_GAINED:SDL_WINDOWEVENT_FOCUS_LOST;
        SDL_PushEvent(&e);
        return 1;
    }
    if(!strcmp(word,"visit")) {
        // The whole party goes to a real room of this map: by name (ABYSS0, BOSS000), or with water, lava or sand
        // on the floor. The first open door here leads there for once, as if from a neighbour of that room.
        const char *liquid[3]={"water","lava","sand"};
        for(int r=1;r<num_map_room;r++) {
            unsigned char name[9]={0}, *entry, *srf;
            if(!kz_name(map_room_data[r],name,SDF_FILE_IS_SRF)) continue;
            int fits=!strncmp((char*)name,rest,strlen(rest));
            if((entry=sdf_find_filetype((char*)name,SDF_FILE_IS_SRF)) && (srf=sdf_index_get_data(entry)))
                for(int k=0;k<3;k++) if(!strcmp(rest,liquid[k])) fits=srf[33]==k && srf[34]>100 && strncmp((char*)name,"TOWN",4) && strncmp((char*)name,"ARENA",5);
            if(!fits) continue;
            int from=-1;
            for(int d=0;d<5 && from<0;d++) if(kz_word(map_room_data[r]+14+2*d)<num_map_room) from=kz_word(map_room_data[r]+14+2*d);
            for(int i=0;i<MAX_CHARACTER && from>=0;i++) if(qa_room_script("CDOOR",i) && main_character_data[i][66]==ACTION_KNOCK_OUT && (main_character_data[i][240]&15)<5) {
                unsigned char *way=map_room_data[from]+14+2*(main_character_data[i][240]&15), was[2];
                const unsigned short to=r;
                memcpy(was,way,2); memcpy(way,&to,2);
                map_current_room=from;
                qa_passage(qa_nav_log,local_player_character[kz_split.order[0]],r);
                memcpy(way,was,2);
                fprintf(qa_nav_log,"visit %s: room %d %s\n",rest,r,name);
                return 1;
            }
        }
        // Nothing found: say what the map has.
        for(int r=0;r<num_map_room;r++) {
            unsigned char name[9]={0}, *entry, *srf=NULL;
            if(kz_name(map_room_data[r],name,SDF_FILE_IS_SRF) && (entry=sdf_find_filetype((char*)name,SDF_FILE_IS_SRF))) srf=sdf_index_get_data(entry);
            fprintf(qa_nav_log,"room %d %s liquid %d level %d\n",r,name,srf?srf[33]:-1,srf?srf[34]:-1);
        }
        for(int i=0;i<MAX_CHARACTER;i++) if(qa_room_script("CDOOR",i)) fprintf(qa_nav_log,"door %d state %d\n",main_character_data[i][240],main_character_data[i][66]);
        return 0;
    }
    if(!strcmp(word,"extra")) {
        // Negative control: one random number more than the other game, as a second simulation would take.
        next_random++;
        return 1;
    }
    if(!strcmp(word,"twins")) {
        // From now on every view uses the camera of the first one, until "same".
        qa_split_twins=1;
        return 1;
    }
    if(!strcmp(word,"same") || !strcmp(word,"differ")) {
        // Compares the inner part of the views, without divider, cursor and windows. An edge may round to the
        // next pixel in another place of the window: up to 2 bytes in 1000. "differ" wants 1 byte in 10 or more.
        qa_split_twins=0;
        const KzRect r=kz_split.view[kz_split.order[0]].px;
        const int w=r.w-120, h=r.h/2-60;
        unsigned char *one=malloc(w*h*3), *two=malloc(w*h*3);
        int bad=0;
        if(!one || !two) return 0;
        glPixelStorei(GL_PACK_ALIGNMENT,1);
        for(int n=0;n<kz_split.count;n++) {
            const KzRect v=kz_split.view[kz_split.order[n]].px;
            glReadPixels(v.x+60,screen_y-v.y-60-h,w,h,GL_RGB,GL_UNSIGNED_BYTE,n?two:one);
            int here=0;
            if(n) for(int i=0;i<w*h*3;i++) here+=abs(one[i]-two[i])>2;
            if(n) fprintf(qa_nav_log,"view %d: %d different bytes of %d\n",n+1,here,w*h*3);
            if(n) bad+=word[0]=='s' ? here*500>w*h*3 : here*10<w*h*3;
        }
        free(one); free(two);
        fprintf(qa_nav_log,"window %dx%d, %s\n",screen_x,screen_y,(const char*)glGetString(GL_RENDERER));
        if(bad) qa_nav_fail("pictures of the views",word);
        return 1;
    }
    if(!strcmp(word,"kill")) {
        // Hero P takes a blow of the monsters.
        if(!kz_split_hero(p&3)) return 0;
        damage_character(local_player_character[p&3],0,60000,0,TEAM_MONSTER);
        return 1;
    }
    if(!strcmp(word,"trace")) {
        if(qa_split_trace) { fclose(qa_split_trace); qa_split_trace=NULL; }
        if(!strncmp(rest,"on",2)) qa_split_trace=fopen("trace.log","a");
        return 1;
    }
    if(!strcmp(word,"bench")) {
        memset(&qa_bench,0,sizeof qa_bench);
        if(sscanf(rest,"%23s %d",qa_bench.name,&qa_bench.left)!=2 || qa_bench.left>=4000) return 0;
        qa_bench.left++;
        return 1;
    }
    if(!strcmp(word,"foe")) {
        char name[16];
        if(sscanf(rest,"%15s %f %f",name,&a,&b)!=3) return 0;
        unsigned char *run=sdf_find_filetype(name,SDF_FILE_IS_RUN);
        return run && obj_spawn(CHARACTER,a,b,room_heightmap_height_slow(roombuffer,a,b)+1.f,sdf_index_get_data(run),MAX_CHARACTER);
    }
    if(!strcmp(word,"fault")) { kz_split.active=0; kz_split.fault=1; return 1; }
    if(!strcmp(word,"spot") && n==3) {
        // Hero P stands at a place of the room.
        unsigned char *h=kz_split_hero(p&3);
        if(h) { float at[3]={a,b,0}; at[2]=room_heightmap_height_slow(roombuffer,a,b); memcpy(h,at,sizeof at); memcpy(h+12,at,8); }
        return 1;
    }
    return 0;
}
