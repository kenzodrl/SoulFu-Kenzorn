// More words for the test driver of qa/nav.h, for residents and objects made
// by "sfassets.py npc". build.py puts this into the private copy of the game.
//
//   hop P SCRIPT[:n] FRONT RIGHT   hero P is put next to a resident, in tenths
//                                  of a foot in front of its post and to the right
//   meet P SCRIPT[:n] FRONT RIGHT  the same, but where the resident is now
//   poke SCRIPT[:n]+OFF VALUE      write one byte of a resident
//   hurt SCRIPT[:n] P              hero P hits it: 40 points, fire
//   talk P 1 | 0                   hero P starts or ends the Talk action
//   bind P N KEY                   key N of player P, as a scan code
//   enter P ROOM                   hero P goes through the door to a map room
//   effect SCRIPT FUNCTION P       calls a function (in capitals) of an effect with hero P,
//                                  or AT and IMPACT with the place of hero P
// Terms:
//   npcs:SCRIPT                how many are alive
//   npc:SCRIPT[:n]+OFF         byte          npcw:...  word
//   away:SCRIPT[:n]            hundredths of a foot from its post
//   far:SCRIPT[:n]             the most of that since the last "mark"
//   near:P:SCRIPT[:n]          hundredths of a foot to hero P
//   faces:P:SCRIPT[:n]         1 when it looks at hero P
//   talk:P+OFF                 byte of the conversation of hero P, -1 without
//   chars                      characters in the room
//   helpers:P                  characters owned by hero P
//   drops                      item particles in the room (PDROP)
//   parts:SCRIPT               particles of a script

static unsigned char *sf_npc_find(const char *text) {
    char name[16]; int n=0, i=0;
    while(*text && *text!=':' && *text!='+' && i<15) name[i++]=*text++;
    name[i]=0;
    if(*text==':') n=atoi(text+1);
    unsigned char *run=sdf_find_filetype(name,SDF_FILE_IS_RUN);
    if(!run) return NULL;
    run=sdf_index_get_data(run);
    for(i=0;i<MAX_CHARACTER;i++)
        if(main_character_on[i] && main_character_script_start[i]==run && !n--) return main_character_data[i];
    return NULL;
}
static int sf_npc_count(const char *name) {
    int n=0; char text[24];
    for(;;) { snprintf(text,sizeof text,"%s:%d",name,n); if(!sf_npc_find(text)) return n; n++; }
}
static float sf_npc_away(const unsigned char *c) {
    float at[2], home[2];
    memcpy(at,c,sizeof at);
    home[0]=((c[218]<<8|c[219])-32768)/128.f; home[1]=((c[220]<<8|c[221])-32768)/128.f;
    return hypotf(at[0]-home[0],at[1]-home[1]);
}
// Called in every frame.
static void sf_npc_watch(void) {
    for(int i=0;i<MAX_CHARACTER;i++) if(main_character_on[i] && main_character_data[i][193]) {
        const float d=sf_npc_away(main_character_data[i]);
        if(d>sf_npc_far[i]) sf_npc_far[i]=d;
    }
}
static unsigned char *sf_npc_talk(int p) {
    for(int i=0;;i++) {
        unsigned char *w=qa_nav_window("KZTALK",i);
        if(!w || w[16]==p) return w;
    }
}
static int sf_npc_term(const char *t, int *out) {
    int p; const char *plus=strchr(t,'+'), *name;
    unsigned char *c, *h;
    unsigned short v;
    if(!strncmp(t,"npcs:",5)) { *out=sf_npc_count(t+5); return 1; }
    if(!strncmp(t,"npc:",4) || !strncmp(t,"npcw:",5)) {
        c=sf_npc_find(t+(t[3]=='w' ? 5 : 4));
        if(!c || !plus) { *out=-1; return 1; }
        memcpy(&v,c+atoi(plus+1),2);
        *out=t[3]=='w' ? v : c[atoi(plus+1)];
        return 1;
    }
    if(!strncmp(t,"away:",5) || !strncmp(t,"far:",4)) {
        c=sf_npc_find(strchr(t,':')+1);
        *out=!c ? -1 : (int)(100.f*(t[0]=='a' ? sf_npc_away(c) : sf_npc_far[(c-main_character_data[0])/CHARACTER_SIZE]));
        return 1;
    }
    if(sscanf(t,"near:%d:",&p)==1 || sscanf(t,"faces:%d:",&p)==1) {
        float a[2], b[2], f[2];
        name=strchr(strchr(t,':')+1,':')+1;
        c=sf_npc_find(name); h=qa_nav_hero(p);
        if(!c || !h) { *out=-1; return 1; }
        memcpy(a,c,8); memcpy(b,h,8); memcpy(f,c+120,8);
        b[0]-=a[0]; b[1]-=a[1];
        const float d=hypotf(b[0],b[1]);
        *out=t[0]=='n' ? (int)(100.f*d) : f[0]*b[0]+f[1]*b[1]>.9f*d*hypotf(f[0],f[1]);
        return 1;
    }
    if(sscanf(t,"talk:%d",&p)==1) {
        c=sf_npc_talk(p);
        *out=!c ? -1 : plus ? c[atoi(plus+1)] : 1;
        return 1;
    }
    if(!strcmp(t,"chars")) {
        *out=0;
        for(int i=0;i<MAX_CHARACTER;i++) *out+=main_character_on[i]!=0;
        return 1;
    }
    if(sscanf(t,"helpers:%d",&p)==1) {
        *out=0;
        for(int i=0;i<MAX_CHARACTER;i++) if(main_character_on[i] && i!=local_player_character[p&3]) {
            memcpy(&v,main_character_data[i]+76,2);
            *out+=v==local_player_character[p&3];
        }
        return 1;
    }
    if(!strcmp(t,"drops") || !strncmp(t,"parts:",6)) {
        char script[16];
        snprintf(script,sizeof script,"%s",t[0]=='d' ? "PDROP" : t+6);
        unsigned char *run=sdf_find_filetype(script,SDF_FILE_IS_RUN);
        *out=0;
        if(run) run=sdf_index_get_data(run);
        for(int i=0;i<MAX_PARTICLE;i++) *out+=main_particle_on[i] && run && main_particle_script_start[i]==run;
        return 1;
    }
    return 0;
}
static int sf_npc_word(const char *word, const char *rest) {
    char name[24]="", x[24]="", y[24]=""; int p=0;
    if(!strcmp(word,"hop") || !strcmp(word,"meet")) {
        if(sscanf(rest,"%d %23s %23s %23s",&p,name,x,y)!=4) qa_nav_fail("bad place",rest);
        unsigned char *c=sf_npc_find(name), *h=qa_nav_hero(p);
        if(!c || !h) qa_nav_fail("nobody to hop to",rest);
        float a=c[222]*(6.2831853f/256.f), front[2];
        const float f=.1f*qa_nav_term(x), r=.1f*qa_nav_term(y);
        float at[3]={((c[218]<<8|c[219])-32768)/128.f, ((c[220]<<8|c[221])-32768)/128.f, 0.f};
        if(word[0]=='m') { memcpy(at,c,8); memcpy(front,c+120,8); a=atan2f(front[1],front[0]); }
        at[0]+=cosf(a)*f+sinf(a)*r; at[1]+=sinf(a)*f-cosf(a)*r;
        memcpy(at+2,c+8,4); at[2]+=.5f;
        memcpy(h,at,12); memcpy(h+12,at,8);
        memset(h+24,0,12);
        return 1;
    }
    if(!strcmp(word,"poke")) {
        const char *plus=strchr(rest,'+');
        unsigned char *c=sf_npc_find(rest);
        if(!c || !plus || sscanf(plus,"+%d %23s",&p,x)!=2) qa_nav_fail("bad poke",rest);
        c[p]=qa_nav_term(x);
        return 1;
    }
    if(!strcmp(word,"hurt")) {
        if(sscanf(rest,"%23s %d",name,&p)!=2) qa_nav_fail("bad hurt",rest);
        unsigned char *c=sf_npc_find(name);
        if(!c) qa_nav_fail("nobody to hurt",rest);
        damage_character((unsigned short)((c-main_character_data[0])/CHARACTER_SIZE),DAMAGE_FIRE,40,10,TEAM_GOOD);
        return 1;
    }
    if(!strcmp(word,"bind")) {
        int n=0, key=0;
        if(sscanf(rest,"%d %d %d",&p,&n,&key)!=3 || p<0 || p>=MAX_LOCAL_PLAYER || n<0 || n>=MAX_PLAYER_DEVICE_BUTTON) qa_nav_fail("bad bind",rest);
        player_device_button[p][n]=key;
        return 1;
    }
    if(!strcmp(word,"enter")) {
        if(sscanf(rest,"%d %23s",&p,x)!=2 || !qa_nav_hero(p)) qa_nav_fail("bad enter",rest);
        qa_passage(qa_nav_log,local_player_character[p&3],qa_nav_term(x));
        return 1;
    }
    if(!strcmp(word,"effect")) {
        if(sscanf(rest,"%15s %23s %d",name,x,&p)!=3) qa_nav_fail("bad effect",rest);
        unsigned char *run=sdf_find_filetype(name,SDF_FILE_IS_RUN), *h=qa_nav_hero(p);
        if(!run || !h) qa_nav_fail("no such effect or hero",rest);
        run=sdf_index_get_data(run);
        const int entry=src_find_function_entry(run,x);
        if(!entry) qa_nav_fail("no such function",rest);
        float at[3]; memcpy(at,h,sizeof at);
        intptr_t who=(intptr_t)h;
        const int spot=!strcmp(x,"AT") || !strcmp(x,"IMPACT");
        current_object_data=h;
        run_script(run+sdf_read_unsigned_short(run+entry),run,!spot,&who,spot ? 3 : 0,at);
        return 1;
    }
    if(!strcmp(word,"talk")) {
        int on=0;
        if(sscanf(rest,"%d %d",&p,&on)!=2 || !qa_nav_hero(p)) qa_nav_fail("bad talk",rest);
        qa_nav_hero(p)[65]=qa_nav_hero(p)[66]=on ? 36 : ACTION_STAND;
        return 1;
    }
    return 0;
}
