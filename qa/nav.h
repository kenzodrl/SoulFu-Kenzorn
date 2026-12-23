// Interface test driver. Diagnostic executable only.
// Runs a text script (KZ_NAV_SCRIPT) against the real game, one step per frame.
// Pads are SDL virtual joysticks and keys are SDL events, so every press goes
// through input_read() like a real one. No physical controller is involved.
//
//   attach N [KIND]      N virtual pads: xinput (default), sdl or raw (no SDL layout)
//   detach PAD           unplug
//   tap PAD BUTTON [N]   down, down, up, up. N times
//   down/up PAD BUTTON   axis PAD AXIS VALUE
//   key NAME             keydown NAME   keyup NAME
//   mouse X Y            click X Y      cursor in virtual units, from the engine state
//   hit WINDOW ITEM [N]  click on a reported widget, the Nth with that number
//   drag X Y X2 Y2 | door P (hero P crosses an open door)
//   wait N (frames, and at least 16 ms each)   until A OP B   expect A OP B   set TERM VALUE   let NAME TERM
//   shop P TYPE          player P walks into a shop counter of that type (PSHOP.SRC)
//   pet P SCRIPT         a companion owned by player P next to them
//   seek PAD BUTTON TERM VALUE  (PAD may be the word key) press until the term has the value
//   ends SCREEN FULL     the game closes by itself with these display values
//   size W H             resize the window (term wide: virtual width)
//   leave                close the game the normal way (quit stops at once)
//   shot NAME            dump           pass TEXT       quit
//
// Terms: number, play, pause, modal, pick (row of an open list), driver, owner, focus, focuswin:NAME, kbd, boxes,
//   win:NAME, win:NAME+OFFSET (byte), winw:NAME+OFFSET (word), NAME:I:... picks window I
//   item:P+SLOT, bag:P:ID (copies held), set bag:P ID (fills the bag),
//   aim (enchantment cursor), note:P:N (KZBAG notes), hero:P+OFFSET, down:P:B, act:P (action), bind:P:B, type:P, menu:P, config:N (byte), moved:P, hold, state:P, $name
#include <ctype.h>
#include "split.h"

static struct { char name[16]; int value; } qa_nav_var[32];
static int qa_nav_line, qa_nav_vars;
static float qa_nav_from[MAX_LOCAL_PLAYER][2];
static float qa_split_from(int p, int axis) { return qa_nav_from[p][axis]; }
static FILE *qa_nav_log;
static SDL_JoystickID qa_nav_id[8];

static void qa_nav_fail(const char *why, const char *what) {
    fprintf(qa_nav_log,"FAIL line %d: %s: %s\n",qa_nav_line,why,what);
    fflush(qa_nav_log);
    qa_image("nav-fail.bmp");
    exit(700);
}
static const char *qa_nav_script_name(const unsigned char *win) {
    static unsigned char name[9];
    memset(name,0,sizeof name);
    for(int n=0;n<main_used_window_count;n++) {
        const int id=main_window_order[n];
        if(main_window_data[id]==win) obj_get_script_name(main_window_script_start[id],name);
    }
    return (const char*)name;
}
static unsigned char *qa_nav_window(const char *name, int which) {
    unsigned char *entry=sdf_find_filetype((char*)name,SDF_FILE_IS_RUN);
    if(!entry) return NULL;
    // The hero windows go by player, wherever their slots are.
    if(!strcmp(name,"WSTATUS")) {
        for(int n=0;n<main_used_window_count;n++) {
            const int id=main_window_order[n];
            if(main_window_script_start[id]==sdf_index_get_data(entry) && main_window_data[id][16]==which) return main_window_data[id];
        }
        return NULL;
    }
    // Slot order does not change when a window comes to the front.
    for(int id=0;id<MAX_WINDOW;id++) for(int n=0;n<main_used_window_count;n++)
        if(main_window_order[n]==id && main_window_script_start[id]==sdf_index_get_data(entry) && !which--) return main_window_data[id];
    return NULL;
}
static unsigned char *qa_nav_hero(int p) {
    const int id=local_player_character[p&3];
    return id<MAX_CHARACTER && main_character_on[id] ? main_character_data[id] : NULL;
}
static int qa_nav_term(const char *t) {
    int a=0,b=0,at=0;
    char name[24];
    if(isdigit((unsigned char)*t) || *t=='-') return (int)strtol(t,NULL,0);
    if(*t=='$') { for(int i=0;i<qa_nav_vars;i++) if(!strcmp(qa_nav_var[i].name,t+1)) return qa_nav_var[i].value; qa_nav_fail("unknown name",t); }
    if(qa_split_term(t,&a)) return a;
    if(!strcmp(t,"play")) return play_game_active;
    if(!strcmp(t,"pause")) return pause_active;
    if(!strcmp(t,"modal")) return kz_nav.modal!=NULL;
    if(!strcmp(t,"driver")) return kz_nav.driver;
    if(!strcmp(t,"owner")) return kz_nav.owner;
    if(!strcmp(t,"focus")) return kz_nav.has_focus ? kz_nav.focus.item : -1;
    if(!strcmp(t,"kbd")) return kz_nav.key.on;
    if(!strcmp(t,"boxes")) return kz_nav.old_count;
    if(!strcmp(t,"hold")) return kz_nav.hold;
    if(!strcmp(t,"pick")) return kz_nav.list_pick;
    if(!strcmp(t,"room")) return map_current_room;
    if(!strcmp(t,"wide")) return (int)virtual_x;
    if(!strcmp(t,"druid-shadow-assets")) return qa_druid_shadow_assets();
    if(sscanf(t,"shadow-flight:%d",&a)==1) { unsigned char *h=qa_nav_hero(a); return h && kz_druid_in_flight(h); }
    if(!strcmp(t,"menu-centered")) {
        unsigned char *w=qa_nav_window("WMAIN",0);
        float xy[2]; if(!w) return 0; memcpy(xy,w,sizeof xy);
        return fabsf(xy[0]*2.0f-virtual_x)<1.f && fabsf(xy[1]*2.0f-virtual_y)<1.f;
    }
    if(!strcmp(t,"whole-viewport")) {
        GLint v[4]; glGetIntegerv(GL_VIEWPORT,v);
        return v[0]==0 && v[1]==0 && v[2]==screen_x && v[3]==screen_y &&
               !glIsEnabled(GL_SCISSOR_TEST) &&
               fabsf(virtual_y-300.f)<.01f &&
               fabsf(virtual_x-screen_x*300.f/screen_y)<.01f;
    }
    if(!strcmp(t,"aim")) return enchant_cursor_active;
    if(!strcmp(t,"dragicon")) return kz_split.drag_item;
    if(!strcmp(t,"dragdrawn")) return kz_split.drag_drawn;
    if(!strcmp(t,"mousequiet")) return kz_nav.quiet;
    if(sscanf(t,"note:%d:%d",&a,&b)==2) return kz_nav.note[a&3][b&15];
    if(sscanf(t,"config:%d",&a)==1) {
        unsigned char *e=sdf_find_filetype("CONFIG",SDF_FILE_IS_DAT);
        return e && a>=0 && a<512 ? ((unsigned char*)sdf_index_get_data(e))[a] : -1;
    }
    if(sscanf(t,"focuswin:%23s",name)==1) return kz_nav.has_focus && !strcmp(qa_nav_script_name(kz_nav.focus.win),name);
    if(sscanf(t,"down:%d:%d",&a,&b)==2) return player_device_button_pressed_copy[a][b];
    if(sscanf(t,"equip-label:%d:%d",&a,&b)==2 && a>=0 && a<MAX_LOCAL_PLAYER && b>=0 && b<4) return kz_nav_equip_drawn[a][b];
    if(sscanf(t,"equip-key:%d:%d",&a,&b)==2 && a>=0 && a<MAX_LOCAL_PLAYER && b>=0 && b<4) return kz_nav_equip_hash(kz_nav_binding_name(a,b));
    if(sscanf(t,"bind:%d:%d",&a,&b)==2) return player_device_button[a][b];
    if(sscanf(t,"type:%d",&a)==1) return player_device_type[a];
    if(sscanf(t,"menu:%d",&a)==1) return kz_nav_menu_key(a);
    if(sscanf(t,"state:%d",&a)==1) return kz_nav.state[a];
    if(sscanf(t,"act:%d",&a)==1) { unsigned char *h=qa_nav_hero(a); return h ? h[65] : -1; }
    if(sscanf(t,"moved:%d",&a)==1) {
        unsigned char *h=qa_nav_hero(a); float p[2];
        if(!h) return -1;
        memcpy(p,h,sizeof p);
        return (int)(100.f*sqrtf((p[0]-qa_nav_from[a][0])*(p[0]-qa_nav_from[a][0])+(p[1]-qa_nav_from[a][1])*(p[1]-qa_nav_from[a][1])));
    }
    if(sscanf(t,"hero:%d+%d",&a,&b)==2) { unsigned char *h=qa_nav_hero(a); return h ? h[b] : -1; }
    if(sscanf(t,"herow:%d+%d",&a,&b)==2) { unsigned char *h=qa_nav_hero(a); unsigned short v=0; if(h) memcpy(&v,h+b,2); return h ? v : -1; }
    if(sscanf(t,"item:%d+%d",&a,&b)==2) { unsigned char *h=qa_nav_hero(a); return h ? kz_item_get(h,b) : -1; }
    if(sscanf(t,"bag:%d:%d",&a,&b)==2) {
        // Copies of one item in the bag and the equipment.
        unsigned char *h=qa_nav_hero(a); int n=0;
        for(int i=224;h && i<249;i++) if(i<240 || i>241) n+=kz_item_get(h,i)==b;
        return n;
    }
    const int word=!strncmp(t,"winw:",5);
    if(word || !strncmp(t,"win:",4)) {
        const char *s=t+(word?5:4);
        int n=0;
        while(*s && *s!='+' && *s!=':' && n<23) name[n++]=*s++;
        name[n]=0;
        if(*s==58) a=strtol(s+1,(char**)&s,10);
        unsigned char *w=qa_nav_window(name,a);
        if(*s!='+') return w!=NULL;
        if(!w) return -1;
        at=atoi(s+1);
        if(!word) return w[at];
        unsigned short v; memcpy(&v,w+at,2); return v;
    }
    qa_nav_fail("unknown term",t);
    return 0;
}
static int qa_nav_end[3];
static void qa_nav_ended(void) {
    const int late=(int)SDL_GetTicks()-qa_nav_end[2];
    if(late>5000 || !quitgame || qa_nav_term("config:73")!=0 || qa_nav_term("config:68")!=qa_nav_end[0] || qa_nav_term("config:72")!=qa_nav_end[1])
        fprintf(qa_nav_log,"FAIL closed after %d ms, screen %d, full %d\n",late,qa_nav_term("config:68"),qa_nav_term("config:72"));
    else fprintf(qa_nav_log,"PASS the game closed with the safe display\nCOMPLETE\n");
    fclose(qa_nav_log);
}
static int qa_nav_test(const char *line) {
    char a[48],op[4],b[48];
    if(sscanf(line,"%47s %3s %47s",a,op,b)!=3) qa_nav_fail("bad test",line);
    const int x=qa_nav_term(a), y=qa_nav_term(b);
    switch(op[0]) {
        case '=': return x==y;
        case '!': return x!=y;
        case '<': return op[1]=='=' ? x<=y : x<y;
        case '>': return op[1]=='=' ? x>=y : x>y;
        case '&': return (x&y)!=0;
    }
    qa_nav_fail("bad operator",op);
    return 0;
}
static void qa_nav_attach(int count, const char *kind) {
    SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS,"1");
    const int raw=!strcmp(kind,"raw"), sdl=!strcmp(kind,"sdl");
    for(int i=0;i<count;i++) {
        const int d=SDL_JoystickAttachVirtual(raw?SDL_JOYSTICK_TYPE_UNKNOWN:SDL_JOYSTICK_TYPE_GAMECONTROLLER,6,raw?10:15,1);
        if(d<0) qa_nav_fail("virtual pad",SDL_GetError());
        if(!raw && !sdl) {
            // Same order as an Xbox pad on Windows: A B X Y LB RB Back Start, D-pad on the hat.
            char guid[40], map[400];
            SDL_JoystickGetGUIDString(SDL_JoystickGetDeviceGUID(d),guid,sizeof guid);
            snprintf(map,sizeof map,"%s,QA virtual pad,a:b0,b:b1,x:b2,y:b3,leftshoulder:b4,rightshoulder:b5,back:b6,start:b7,"
                "leftstick:b8,rightstick:b9,dpup:h0.1,dpright:h0.2,dpdown:h0.4,dpleft:h0.8,leftx:a0,lefty:a1,rightx:a2,righty:a3,"
                "lefttrigger:a4,righttrigger:a5,",guid);
            if(SDL_GameControllerAddMapping(map)<0) qa_nav_fail("mapping",SDL_GetError());
        }
        for(int s=0;s<8;s++) if(!qa_nav_id[s]) { qa_nav_id[s]=SDL_JoystickGetDeviceInstanceID(d)+1; break; }
    }
}
// Test names follow the order in which pads were attached, not the engine slot.
static SDL_Joystick *qa_nav_pad(int n) {
    SDL_Joystick *j=n>=0 && n<8 && qa_nav_id[n] ? SDL_JoystickFromInstanceID(qa_nav_id[n]-1) : NULL;
    if(!j) qa_nav_fail("no such pad","");
    return j;
}
static void qa_nav_button(int pad, const char *name, int on) {
    static const char *names[KZ_PAD_COUNT]={"A","B","X","Y","LB","RB","START","BACK","UP","DOWN","LEFT","RIGHT"};
    static const unsigned char raw[KZ_PAD_COUNT]={1,2,3,4,5,6,8,7,20,21,22,23};
    SDL_Joystick *j=qa_nav_pad(pad);
    int slot=0, use=-1;
    while(slot<num_joystick && joystick_structure[slot]!=j) slot++;
    for(int i=0;i<KZ_PAD_COUNT;i++) if(!strcmp(names[i],name)) use=i;
    int button=use>=0 ? (slot<num_joystick && kz_pad_kind[slot] ? kz_pad_map[slot][use] : raw[use]) : atoi(name);
    if(button<1) qa_nav_fail("bad button",name);
    if(button>=20) {
        static const unsigned char hat[4]={SDL_HAT_UP,SDL_HAT_DOWN,SDL_HAT_LEFT,SDL_HAT_RIGHT};
        SDL_JoystickSetVirtualHat(j,0,on?hat[(button-20)&3]:0);
    } else SDL_JoystickSetVirtualButton(j,button-1,on);
    SDL_JoystickUpdate();
}
static void qa_nav_key(const char *name, int on) {
    SDL_Event e;
    char text[24];
    snprintf(text,sizeof text,"%s",name);
    for(char *c=text;*c;c++) if(*c=='_') *c=' ';
    memset(&e,0,sizeof e);
    e.type=on?SDL_KEYDOWN:SDL_KEYUP;
    e.key.keysym.scancode=SDL_GetScancodeFromName(text);
    if(!e.key.keysym.scancode) qa_nav_fail("bad key",name);
    e.key.keysym.sym=SDL_GetKeyFromScancode(e.key.keysym.scancode);
    SDL_PushEvent(&e);
}
static void qa_nav_dump(void) {
    fprintf(qa_nav_log,"DUMP play=%d pause=%d modal=%s driver=%d owner=%d hold=%d state=%d%d%d%d kbd=%d mouse=%.0f,%.0f windows:",play_game_active,pause_active,
        kz_nav.modal?qa_nav_script_name(kz_nav.modal):"-",kz_nav.driver,kz_nav.owner,kz_nav.hold,kz_nav.state[0],kz_nav.state[1],kz_nav.state[2],kz_nav.state[3],
        kz_nav.key.on,mouse_x,mouse_y);
    for(int n=0;n<main_used_window_count;n++) fprintf(qa_nav_log," %s",qa_nav_script_name(main_window_data[main_window_order[n]]));
    fprintf(qa_nav_log,"\n");
    for(int i=0;i<kz_nav.old_count;i++) {
        const KzNavBox *b=kz_nav.old+i;
        fprintf(qa_nav_log,"  %c %s item=%d kind=%d %.0f,%.0f-%.0f,%.0f%s\n",kz_nav.has_focus && kz_nav_same(b,&kz_nav.focus,1.5f)?'>':' ',
            qa_nav_script_name(b->win),b->item,b->kind,b->l,b->t,b->r,b->b,b->prefer?" preferred":"");
    }
}

static void qa_nav(void) {
    static FILE *script;
    static char line[200];
    static int wait, repeat, phase, have, done;
    static Uint32 since, rest_until;
    if(done) return;
    if(!qa_nav_log) {
        if(!getenv("KZ_TEST_PROFILE") || !getenv("HOME") || strcmp(getenv("HOME"),getenv("KZ_TEST_PROFILE"))) exit(90);
        qa_nav_log=fopen("probe.log","w");
        script=fopen(getenv("KZ_NAV_SCRIPT"),"r");
        if(!qa_nav_log || !script) exit(91);
    }
    if(wait>0) { wait--; return; }
    if(!qa_lockstep() && (int)(SDL_GetTicks()-rest_until)<0) return;
    for(int steps=0;steps<200;steps++) {
        if(!have) {
            if(!fgets(line,sizeof line,script)) {
                if(getenv("KZ_NAV_LIVE")) { clearerr(script); return; }
                qa_nav_fail("script ended","without quit");
            }
            qa_nav_line++;
            char *end=line+strcspn(line,"#\r\n"); *end=0;
            while(end>line && end[-1]==' ') *--end=0;
            have=1; phase=repeat=0; since=SDL_GetTicks();
        }
        char word[16]="", a[32]="", b[32]="";
        int n=0, x=0, y=0, used=0;
        const char *rest=line;
        if(sscanf(line,"%15s%n",word,&used)==1) { rest=line+used; while(*rest==' ') rest++; }
        n=sscanf(rest,"%31s %31s %d",a,b,&x);
        have=0;
        if(!word[0]) continue;
        if(!strcmp(word,"hungerclock")) {
            static unsigned start;
            static int initial[MAX_LOCAL_PLAYER];
            int count=atoi(a);
            if(count<1 || count>MAX_LOCAL_PLAYER || pause_active)
                qa_nav_fail("bad hunger clock test",line);
            if(!phase) {
                start=main_game_frame;
                for(int p=0;p<count;p++) {
                    unsigned char *h=qa_nav_hero(p);
                    if(!h) qa_nav_fail("missing hunger hero",line);
                    initial[p]=qa_nav_term(p==0?"herow:0+180":p==1?"herow:1+180":p==2?"herow:2+180":"herow:3+180");
                    if(initial[p]<1000) qa_nav_fail("hunger clock needs food",line);
                }
                phase=1;
            }
            if(main_game_frame-start<120u) { have=1; return; }
            const unsigned loss=(main_game_frame+1u)/2u-(start+1u)/2u;
            for(int p=0;p<count;p++) {
                unsigned short food=0;
                memcpy(&food,qa_nav_hero(p)+180,2);
                fprintf(qa_nav_log,"HUNGERCLOCK p=%d ticks=%u expected=%u initial=%d actual=%u\n",p,main_game_frame-start,loss,initial[p],food);
                if((int)food!=initial[p]-(int)loss) qa_nav_fail("hunger is not half-speed",line);
            }
            fprintf(qa_nav_log,"PASS half-speed hunger over actual simulation ticks, each viewport independent\n");
            continue;
        }
        if(!strcmp(word,"until")) {
            if(qa_nav_test(rest)) continue;
            if(SDL_GetTicks()-since>40000) qa_nav_fail("timed out",line);
            have=1; return;
        }
        if(!strcmp(word,"expect")) { if(!qa_nav_test(rest)) { fprintf(qa_nav_log,"got %d\n",qa_nav_term(a)); qa_nav_dump(); qa_nav_fail("expected",line); } continue; }
        if(!strcmp(word,"wait")) { wait=atoi(a); rest_until=SDL_GetTicks()+16*wait; return; }
        if(!strcmp(word,"tap") || !strcmp(word,"key")) {
            // Two frames down and three up, also at a low frame rate.
            const int pad=!strcmp(word,"tap");
            const int times=pad ? (n>2?x:1) : (n>1?atoi(b):1);
            if(pad) qa_nav_button(atoi(a),b,phase==0); else qa_nav_key(a,phase==0);
            wait=phase ? 2 : 1;
            rest_until=SDL_GetTicks()+20;
            phase^=1;
            if(phase || ++repeat<times) have=1;
            return;
        }
        if(!strcmp(word,"down")) { qa_nav_button(atoi(a),b,1); continue; }
        if(!strcmp(word,"up")) { qa_nav_button(atoi(a),b,0); continue; }
        if(!strcmp(word,"keydown")) { qa_nav_key(a,1); continue; }
        if(!strcmp(word,"keyup")) { qa_nav_key(a,0); continue; }
        if(!strcmp(word,"axis")) { SDL_JoystickSetVirtualAxis(qa_nav_pad(atoi(a)),atoi(b),x); SDL_JoystickUpdate(); continue; }
        if(!strcmp(word,"attach")) { qa_nav_attach(atoi(a),n>1?b:"xinput"); wait=4; return; }
        if(!strcmp(word,"detach")) {
            const int i=atoi(a);
            for(int d=0;d<SDL_NumJoysticks();d++) if(SDL_JoystickGetDeviceInstanceID(d)==qa_nav_id[i]-1) { SDL_JoystickDetachVirtual(d); break; }
            qa_nav_id[i]=0; wait=4; return;
        }
        if(!strcmp(word,"mouse") || !strcmp(word,"click") || !strcmp(word,"hit")) {
            if(word[0]=='h') {
                // Center of a widget that the window reported on the last frame.
                int at=0;
                while(at<kz_nav.old_count && (kz_nav.old[at].item!=atoi(b) || strcmp(qa_nav_script_name(kz_nav.old[at].win),a) || x-->0)) at++;
                if(at==kz_nav.old_count && !phase) { qa_nav_dump(); qa_nav_fail("no widget",line); }
                if(!phase) { mouse_x=(kz_nav.old[at].l+kz_nav.old[at].r)*.5f; mouse_y=(kz_nav.old[at].t+kz_nav.old[at].b)*.5f; }
                word[0]='c';
            } else { mouse_x=atof(a); mouse_y=atof(b); }
            if(word[0]=='c') {
                if(phase==1) { mouse_pressed[0]=mouse_down[0]=TRUE; }
                if(phase==2) { mouse_down[0]=FALSE; mouse_unpressed[0]=TRUE; }
                if(++phase<4) have=1;
            }
            return;
        }
        if(!strcmp(word,"set")) {
            char name[24]; int p;
            if(sscanf(a,"shadowfly:%d",&p)==1 && qa_nav_hero(p)) {
                unsigned id=local_player_character[p&3];
                unsigned char* h=qa_nav_hero(p);
                if(!!kz_druid_in_flight(h)!=!!qa_nav_term(b))
                    if(!kz_druid_button(id,BUTTON_PRESS,2)) qa_nav_fail("flight toggle",line);
            }
            else if(sscanf(a,"shadowform:%d",&p)==1 && qa_nav_hero(p)) {
                unsigned id=local_player_character[p&3];
                unsigned char* h=qa_nav_hero(p);
                h[204]=8; h[86]=50;
                kz_druid_form(id,qa_nav_term(b));
                if(h[218]!=qa_nav_term(b)) qa_nav_fail("shape transition",line);
            }
            else if(sscanf(a,"hero:%d+%d",&p,&y)==2 && qa_nav_hero(p)) qa_nav_hero(p)[y]=qa_nav_term(b);
            else if(sscanf(a,"herow:%d+%d",&p,&y)==2 && qa_nav_hero(p)) { unsigned short v=qa_nav_term(b); memcpy(qa_nav_hero(p)+y,&v,2); }
            else if(sscanf(a,"item:%d+%d",&p,&y)==2 && qa_nav_hero(p)) kz_item_set(qa_nav_hero(p),y,qa_nav_term(b));
            else if(sscanf(a,"bind:%d:%d",&p,&y)==2 && p>=0 && p<MAX_LOCAL_PLAYER && y>=0 && y<4) player_device_button[p][y]=(unsigned short)qa_nav_term(b);
            else if(sscanf(a,"bag:%d",&p)==1 && qa_nav_hero(p)) for(int i=224;i<240;i++) kz_item_set(qa_nav_hero(p),i,qa_nav_term(b));
            else if(sscanf(a,"win:%23[^+]+%d",name,&y)==2 && qa_nav_window(name,0)) qa_nav_window(name,0)[y]=qa_nav_term(b);
            else qa_nav_fail("cannot set",a);
            continue;
        }
        if(!strcmp(word,"size")) {
            // Like dragging the window border.
            SDL_Event e={0};
            SDL_SetWindowSize(SDL_GetWindowFromID(1),atoi(a),atoi(b));
            e.type=SDL_WINDOWEVENT; e.window.event=SDL_WINDOWEVENT_RESIZED; e.window.windowID=1;
            e.window.data1=atoi(a); e.window.data2=atoi(b);
            SDL_PushEvent(&e); wait=3; return;
        }
        if(!strcmp(word,"door")) {
            // Hero P walks into an open door of this room.
            const int p=atoi(a);
            if(!qa_nav_hero(p)) qa_nav_fail("no hero",a);
            qa_passage(qa_nav_log,local_player_character[p],-1);
            return;
        }
        if(!strcmp(word,"dragprobe")) {
            float to[2]; int item;
            if(sscanf(rest,"%*s %*s %f %f %d",to,to+1,&item)!=3) qa_nav_fail("bad dragprobe",line);
            if(phase==3 || phase==6 || phase==9) {
                unsigned char *src=qa_nav_window("WSTATUS",0);
                fprintf(qa_nav_log,"DRAGPROBE phase=%d item=%d drawn=%d mouse=%d quiet=%d source_slot=%d\n",phase,kz_split.drag_item,kz_split.drag_drawn,mouse_down[0],kz_nav.quiet,src?src[18]:-1);
                fflush(qa_nav_log);
                if(kz_split.drag_item!=item || !kz_split.drag_drawn || kz_nav.quiet) qa_nav_fail("dragged native icon not visible",line);
                if(phase==6) qa_image("split-drag-divider.bmp");
                if(phase==9) qa_image("split-drag-over-target.bmp");
            }
            mouse_x=phase<4 ? atof(a) : (phase<7 ? (atof(a)+to[0])*.5f : to[0]);
            mouse_y=phase<4 ? atof(b) : (phase<7 ? (atof(b)+to[1])*.5f : to[1]);
            if(phase==1) mouse_pressed[0]=mouse_down[0]=TRUE;
            if(phase==10) { mouse_down[0]=FALSE; mouse_unpressed[0]=TRUE; }
            if(++phase<15) have=1;
            return;
        }
        if(!strcmp(word,"drag")) {
            // Hold the mouse button on one point and let go on another: drag X Y X2 Y2
            float to[2];
            if(sscanf(rest,"%*s %*s %f %f",to,to+1)!=2) qa_nav_fail("bad drag",line);
            mouse_x=phase<4 ? atof(a) : to[0]; mouse_y=phase<4 ? atof(b) : to[1];
            if(phase==1) { mouse_pressed[0]=mouse_down[0]=TRUE; }
            if(phase==8) { mouse_down[0]=FALSE; mouse_unpressed[0]=TRUE; }
            if(++phase<12) have=1;
            return;
        }
        if(!strcmp(word,"shop") || !strcmp(word,"pet")) {
            const int p=atoi(a);
            unsigned char *h=qa_nav_hero(p), *made;
            const unsigned short id=local_player_character[p&3];
            float at[3];
            if(!h) qa_nav_fail("no hero",a);
            memcpy(at,h,sizeof at);
            unsigned char *run=sdf_find_filetype(word[0]=='s' ? "PSHOP" : b,SDF_FILE_IS_RUN);
            if(!run) qa_nav_fail("no script",b);
            run=sdf_index_get_data(run);
            made=obj_spawn(word[0]=='s' ? PARTICLE : CHARACTER,at[0]+(word[0]=='s' ? 0.f : 4.f),at[1],at[2]+5.f,run,word[0]=='s' ? MAX_PARTICLE : MAX_CHARACTER);
            if(!made) qa_nav_fail("not spawned",b);
            if(word[0]=='s') {
                made[75]=atoi(b);
                memcpy(made+62,&id,2);
                made[67]=EVENT_HIT_CHARACTER;
                fast_run_script(run,FAST_FUNCTION_EVENT,made);
                obj_destroy(made);
            } else { memcpy(made+76,&id,2); made[78]=h[78]; }
            continue;
        }
        if(!strcmp(word,"mark")) {
            for(int p=0;p<MAX_LOCAL_PLAYER;p++) if(qa_nav_hero(p)) memcpy(qa_nav_from[p],qa_nav_hero(p),sizeof qa_nav_from[p]);
            continue;
        }
        if(!strcmp(word,"let")) {
            int i=0;
            while(i<qa_nav_vars && strcmp(qa_nav_var[i].name,a)) i++;
            if(i==qa_nav_vars) { if(i==32) qa_nav_fail("too many names",a); snprintf(qa_nav_var[qa_nav_vars++].name,16,"%s",a); }
            qa_nav_var[i].value=qa_nav_term(b);
            continue;
        }
        if(!strcmp(word,"print")) { fprintf(qa_nav_log,"%s = %d\n",a,qa_nav_term(a)); fflush(qa_nav_log); continue; }
        if(!strcmp(word,"dump")) { qa_nav_dump(); fflush(qa_nav_log); continue; }
        if(!strcmp(word,"shot")) { char f[48]; snprintf(f,sizeof f,"%s.bmp",a); qa_image(f); continue; }
        if(!strcmp(word,"pass")) { fprintf(qa_nav_log,"PASS %s\n",rest); fflush(qa_nav_log); continue; }
        if(!strcmp(word,"seek")) {
            // Press until a value is reached: seek PAD BUTTON TERM VALUE
            char term[32]="", goal[32]="";
            if(sscanf(rest,"%*s %*s %31s %31s",term,goal)!=2) qa_nav_fail("bad seek",line);
            if(!phase && qa_nav_term(term)==qa_nav_term(goal)) continue;
            if(repeat>40) qa_nav_fail("never reached",line);
            if(!strcmp(a,"key")) qa_nav_key(b,phase==0); else qa_nav_button(atoi(a),b,phase==0);
            wait=phase ? 3 : 1;
            rest_until=SDL_GetTicks()+20;
            phase^=1; repeat++; have=1;
            return;
        }
        // Closes the game the normal way, which writes CONFIG.DAT.
        if(!strcmp(word,"leave")) { fprintf(qa_nav_log,"COMPLETE\n"); fclose(qa_nav_log); done=1; quitgame=TRUE; return; }
        // The game must close by itself now, with these two CONFIG.DAT bytes.
        if(!strcmp(word,"ends")) { atexit(qa_nav_ended); qa_nav_end[0]=atoi(a); qa_nav_end[1]=atoi(b); qa_nav_end[2]=SDL_GetTicks(); done=1; return; }
        if(!strcmp(word,"quit")) { fprintf(qa_nav_log,"COMPLETE\n"); fclose(qa_nav_log); quitgame=TRUE; exit(0); }
        if(qa_split_command(word,rest)) continue;
        qa_nav_fail("unknown command",line);
    }
}
