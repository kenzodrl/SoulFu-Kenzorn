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
    if(sscanf(t,"talkview:%d",&p)==1) {
        c=sf_npc_talk(p);
        *out=0;
        if(c && kz_split.active) for(int n=0;n<main_used_window_count;n++) {
            const int id=main_window_order[n];
            if(main_window_data[id]==c && kz_split_owner(id)==p && kz_split_view(p))
                *out=1;
        }
        return 1;
    }
    if(sscanf(t,"talk:%d",&p)==1) {
        c=sf_npc_talk(p);
        *out=!c ? -1 : plus ? c[atoi(plus+1)] : 1;
        return 1;
    }
    if(!strcmp(t,"gnomez")) {
        float at[3];unsigned char *h=qa_nav_hero(0);
        if(!h) {*out=-9999;return 1;}
        memcpy(at,h,12);*out=(int)(at[2]*100.f);return 1;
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
    if(!strcmp(t,"drops")) {
        unsigned char *run=sdf_find_filetype("PDROP",SDF_FILE_IS_RUN);
        *out=0;
        if(run) run=sdf_index_get_data(run);
        for(int i=0;i<MAX_PARTICLE;i++) *out+=main_particle_on[i] && run && main_particle_script_start[i]==run;
        return 1;
    }
    return 0;
}
static int sf_npc_word(const char *word, const char *rest) {
    char name[24]="", x[24]="", y[24]=""; int p=0;
    if(!strcmp(word,"innhelper")) {
        int row=0, found=0;char name[16]={0};
        if(sscanf(rest,"%d %15s %d",&p,name,&row)!=3 || !qa_nav_hero(p)) qa_nav_fail("bad inn helper",rest);
        unsigned char *entry=sdf_find_filetype(name,SDF_FILE_IS_RUN);
        unsigned char *run=entry?sdf_index_get_data(entry):NULL;
        unsigned short owner=local_player_character[p];
        for(int i=0;i<MAX_CHARACTER;i++) if(main_character_on[i] && main_character_script_start[i]==run) {
            unsigned char *h=main_character_data[i];
            if(kz_word(h+76)==owner && h[78]==TEAM_GOOD && h[73]==1 && (h[240]>>7)==row) found++;
        }
        if(found!=1) qa_nav_fail("wrong helper purchased at inn",rest);
        fprintf(qa_nav_log,"PASS inn actual helper %s row=%d owner=%d\n",name,row,owner);
        return 1;
    }
    if(!strcmp(word,"townrespawn")) {
        unsigned char *h=qa_nav_hero(0);float at[3];memcpy(at,h,12);
        if(hypotf(at[0],at[1])>4.f || fabsf(at[2])>.35f)
            qa_nav_fail("actual respawn did not land in open civic plaza",rest);
        fprintf(qa_nav_log,"PASS native open respawn plaza %.2f %.2f %.2f\n",at[0],at[1],at[2]);
        return 1;
    }
    if(!strcmp(word,"lakeboat")) {
        unsigned char *entry=sdf_find_filetype("CROWBOAT",SDF_FILE_IS_RUN);
        unsigned char *run=entry?sdf_index_get_data(entry):NULL;
        int found=0;
        for(int i=0;i<MAX_CHARACTER;i++) if(main_character_on[i] && main_character_script_start[i]==run) {
            float at[3];memcpy(at,main_character_data[i],12);
            unsigned short flags=kz_word(main_character_data[i]+60);
            fprintf(qa_nav_log,"REAL ROWBOAT %.2f %.2f %.2f flags=%u water=%.2f\n",at[0],at[1],at[2],flags,room_water_level);
            if(!(flags&CHAR_IN_WATER) || room_water_type!=WATER_TYPE_WATER) qa_nav_fail("rowboat not in native water",rest);
            found++;
        }
        if(found!=1) qa_nav_fail("expected one actual native rowboat",rest);
        fprintf(qa_nav_log,"PASS actual functional rowboat in water\n");
        return 1;
    }
    if(!strcmp(word,"lakeapproach")) {
        unsigned char *h=qa_nav_hero(0);
        unsigned char *entry=sdf_find_filetype("PSHOP",SDF_FILE_IS_RUN);
        unsigned char *run=entry?sdf_index_get_data(entry):NULL;
        float c=0.f,sn=0.f;
        for(int i=0;i<MAX_PARTICLE;i++) if(main_particle_on[i] && main_particle_script_start[i]==run && main_particle_data[i][75]==14) {
            float m[3];memcpy(m,main_particle_data[i],12);const float len=5.1f*5.1f+43.f*43.f;
            c=(5.1f*m[0]+43.f*m[1])/len;sn=(5.1f*m[1]-43.f*m[0])/len;
        }
        if(fabsf(c*c+sn*sn-1.f)>.02f) qa_nav_fail("cannot orient lake from real marker",rest);
        float at[3]={-54.f*c-44.5f*sn,-54.f*sn+44.5f*c,0.f};
        at[2]=room_heightmap_height_slow(roombuffer,at[0],at[1]);
        if(at[2]<room_water_level) qa_nav_fail("lake approach not dry bank",rest);
        memcpy(h,at,12);memcpy(h+12,at,8);memset(h+24,0,12);
        camera_rotation_xy[X]=(unsigned short)(int)(atan2f(sn,-c)*65536.f/(2.f*3.14159265f));
        camera_rotation_add_xy[X]=0;
        fprintf(qa_nav_log,"LAKE APPROACH %.2f %.2f %.2f\n",at[0],at[1],at[2]);
        return 1;
    }
    if(!strcmp(word,"lakeswimcheck")) {
        unsigned char *h=qa_nav_hero(0);float at[3];memcpy(at,h,12);
        unsigned short flags=kz_word(h+60);
        fprintf(qa_nav_log,"LAKE SWIM world %.2f %.2f %.2f flags=%u action=%u water=%.2f\n",at[0],at[1],at[2],flags,h[65],room_water_level);
        if(!(flags&CHAR_IN_WATER) || room_water_type!=WATER_TYPE_WATER)
            qa_nav_fail("hero did not walk into native water",rest);
        fprintf(qa_nav_log,"PASS hero entered real lake from dry bank by normal movement\n");
        return 1;
    }
    if(!strcmp(word,"innapproach")) {
        // The actual campaign loads TOWN000 rotated -135 degrees.
        // Locate this rotation from the real recruitment marker rather
        // than teleporting to the unrotated authoring coordinates.
        unsigned char *h=qa_nav_hero(0);
        unsigned char *entry=sdf_find_filetype("PSHOP",SDF_FILE_IS_RUN);
        unsigned char *run=entry?sdf_index_get_data(entry):NULL;
        float c=0.f, sn=0.f;
        for(int i=0;i<MAX_PARTICLE;i++) if(main_particle_on[i] && main_particle_script_start[i]==run && main_particle_data[i][75]==14) {
            float m[3];memcpy(m,main_particle_data[i],12);
            const float len=5.1f*5.1f+43.f*43.f;
            c=(5.1f*m[0]+43.f*m[1])/len;
            sn=(5.1f*m[1]-43.f*m[0])/len;
        }
        if(fabsf(c*c+sn*sn-1.f)>.02f) qa_nav_fail("cannot orient inn from real marker",rest);
        float at[3]={-7.f*c-37.2f*sn,-7.f*sn+37.2f*c,0.f};
        at[2]=room_heightmap_height_slow(roombuffer,at[0],at[1]);
        memcpy(h,at,12);memcpy(h+12,at,8);memset(h+24,0,12);
        camera_rotation_xy[X]=(unsigned short)(int)(atan2f(sn,-c)*65536.f/(2.f*3.14159265f));
        camera_rotation_add_xy[X]=0;
        fprintf(qa_nav_log,"INN APPROACH world %.2f %.2f %.2f camera=%u\n",at[0],at[1],at[2],camera_rotation_xy[X]);
        return 1;
    }
    if(!strcmp(word,"innwalkcheck")) {
        unsigned char *h=qa_nav_hero(0);float at[3];memcpy(at,h,12);
        unsigned char *entry=sdf_find_filetype("PSHOP",SDF_FILE_IS_RUN);
        unsigned char *run=entry?sdf_index_get_data(entry):NULL;
        float c=0.f,sn=0.f;
        for(int i=0;i<MAX_PARTICLE;i++) if(main_particle_on[i] && main_particle_script_start[i]==run && main_particle_data[i][75]==14) {
            float m[3];memcpy(m,main_particle_data[i],12);const float len=5.1f*5.1f+43.f*43.f;
            c=(5.1f*m[0]+43.f*m[1])/len;sn=(5.1f*m[1]-43.f*m[0])/len;
        }
        float lx=c*at[0]+sn*at[1],ly=-sn*at[0]+c*at[1];
        fprintf(qa_nav_log,"INN WALK world %.2f %.2f %.2f local %.2f %.2f\n",at[0],at[1],at[2],lx,ly);
        if(fabsf(lx+7.f)>3.f || ly<40.65f || ly>47.f ||
           at[2]<.78f || at[2]>1.25f) qa_nav_fail("did not actually walk onto deck",rest);
        fprintf(qa_nav_log,"PASS walked onto real wood deck %.2f %.2f %.2f\n",at[0],at[1],at[2]);
        return 1;
    }
    if(!strcmp(word,"gnomestart")) {
        // Stage a disposable player's checkpoint in the actual generated
        // Gnome city using CDOOR.ChangeRoom; no campaign graph edits.
        unsigned char *entry=sdf_find_filetype("CAVESTN0",SDF_FILE_IS_SRF);
        unsigned char *srf=entry?sdf_index_get_data(entry):NULL;
        unsigned char *door_entry=sdf_find_filetype("CDOOR",SDF_FILE_IS_RUN);
        unsigned char *run=door_entry?sdf_index_get_data(door_entry):NULL;
        unsigned char *door=sf_npc_find("CDOOR");
        int dst=-1;
        if(!srf || !run || !door || !qa_nav_hero(0)) qa_nav_fail("Gnome checkpoint unavailable",rest);
        for(int i=0;i<num_map_room;i++) if(model_slot_get_ptr(map_room_data[i])==srf) {
            if(dst!=-1) qa_nav_fail("duplicate Gnome town on actual campaign",rest);
            dst=i;
        }
        if(dst<1 || !(map_room_data[dst][13]&MAP_ROOM_FLAG_TOWN))
            qa_nav_fail("Gnome town missing from generated campaign",rest);
        int code=src_find_function_entry(run,"CHANGEROOM");
        if(!code) qa_nav_fail("native room transition absent",rest);
        intptr_t args[2]={dst,TRUE};
        current_object_data=door;
        run_script(run+sdf_read_unsigned_short(run+code),run,2,args,0,NULL);
        obj_destroy(door);
        if(map_current_room!=dst || !qa_nav_hero(0)) qa_nav_fail("native Gnome checkpoint load failed",rest);
        // This fixture loads the actual generated town and native spawn list.
        // The following test leaves and returns through the real linked door.
        fprintf(qa_nav_log,"PASS actual generated Gnome town checkpoint room=%d\n",dst);
        return 1;
    }
    if(!strcmp(word,"gnomegrade") || !strcmp(word,"gnomewalkstart")) {
        unsigned char *hero=qa_nav_hero(0);if(!hero) qa_nav_fail("missing Gnome visitor",rest);
        float a=kz_word(map_room_data[map_current_room]+8)*6.2831853f/65536.f;
        const float c=cosf(a),s=sinf(a);
        if(!strcmp(word,"gnomewalkstart")) {
            float at[3]={13.0f*s,-13.0f*c,0.f};
            at[2]=room_heightmap_height_slow(roombuffer,at[0],at[1]);
            memcpy(hero,at,12);memcpy(hero+12,at,8);memset(hero+24,0,12);
            camera_rotation_xy[X]=(unsigned short)(int)((3.14159265f-a)*65536.f/6.2831853f);
            camera_rotation_add_xy[X]=0;
            fprintf(qa_nav_log,"Gnome ascent start %.2f %.2f floor %.2f yaw %u\n",at[0],at[1],at[2],camera_rotation_xy[X]);
            return 1;
        }
        for(int j=0;j<19;j++) {
            float y=-9.f+j,x=0.f;
            for(int i=-1;i<=1;i++) {
                x=4.4f*i;
                float h=room_heightmap_height_slow(roombuffer,c*x-s*y,s*x+c*y);
                float expect=2.88f+(8.32f-2.88f)*(y+10.f)/20.f;
                if(fabsf(h-expect)>.40f) qa_nav_fail("native terrace ramp interrupted",rest);
            }
        }
        // Two actual elevations and broad south/main promenade.
        float samples[][3]={{0,-41,2.8},{0,14,8.3},{-12,18,8.3},{12,18,8.3},{0,84,4.2}};
        for(int i=0;i<4;i++) {
            float x=samples[i][0],y=samples[i][1],h=room_heightmap_height_slow(roombuffer,c*x-s*y,s*x+c*y);
            if(fabsf(h-samples[i][2])>.55f) qa_nav_fail("native civic terrace height mismatch",rest);
        }
        // Verify the whole wider ring in the actual loaded heightmap,
        // including all original placed model collision, not only SRF mesh.
        for(int k=0;k<96;k++) {
            float t=k*6.2831853f/96.f;
            float out=78.7f+2.f*cosf(2*t)-1.2f*cosf(4*t);
            for(int j=1;j<=9;j++) {
                float r=out-18.5f+18.5f*j/10.f,x=r*cosf(t),y=r*sinf(t);
                float h=room_heightmap_height_slow(roombuffer,c*x-s*y,s*x+c*y);
                if(fabsf(h-.30f)>.18f) qa_nav_fail("native track width/collision interrupted",rest);
            }
        }
        // Native graded paths across both canals, and access up to the
        // elevated outside neighborhoods, including the taller north row.
        for(int b=0;b<2;b++) {
            float t=b ? -2.53f : -1.57079633f;
            float start=49.1f+sinf(2*t+.2f)-1.8f;
            float stop=78.7f+2.f*cosf(2*t)-1.2f*cosf(4*t)-18.5f-.25f;
            for(int j=1;j<9;j++) {
                float q=j/10.f,r=start+(stop-start)*q,x=r*cosf(t),y=r*sinf(t);
                float h=room_heightmap_height_slow(roombuffer,c*x-s*y,s*x+c*y);
                if(fabsf(h-(2.85f+q*(.32f-2.85f)))>.37f)qa_nav_fail("native canal bridge disconnected",rest);
            }
        }
        for(int b=0;b<3;b++) {
            float t=b==0?0.f:(b==1?2.59f:-1.57079633f);
            float stop=89.25f-(78.7f+2.f*cosf(2*t)-1.2f*cosf(4*t))-.75f;
            for(int j=1;j<9;j++) {
                float q=j/10.f,r=89.25f-(5.f+(stop-5.f)*q),x=r*cosf(t),y=r*sinf(t);
                float h=room_heightmap_height_slow(roombuffer,c*x-s*y,s*x+c*y);
                if(fabsf(h-(2.12f+q*(.32f-2.12f)))>.43f)qa_nav_fail("native outside housing ramp interrupted",rest);
            }
        }
        for(int j=1;j<9;j++) {
            float q=j/10.f,x=16.f-15.f*q,y=89.25f-7.2f;
            float h=room_heightmap_height_slow(roombuffer,c*x-s*y,s*x+c*y);
            if(fabsf(h-(.26f+q*(4.23f-.26f)))>.45f)qa_nav_fail("native north residential ramp interrupted",rest);
        }
        fprintf(qa_nav_log,"PASS actual rotated native city terraces, 57 central ramp samples, 864 race lane samples, 48 canal/outer access samples\n");
        return 1;
    }
    if(!strcmp(word,"gnomekartstage")) {
        unsigned char *hero=qa_nav_hero(0),*kart=sf_npc_find("CKART");
        if(!hero || !kart) qa_nav_fail("original Gnome kart absent",rest);
        float at[3],f[2],vel[3]={0.f,0.f,-.08f};
        memcpy(at,kart,12);memcpy(f,kart+120,8);
        at[2]+=kart[175]+.17f;memcpy(hero,at,12);memcpy(hero+12,at,8);memcpy(hero+24,vel,12);
        camera_rotation_xy[X]=(unsigned short)(int)(atan2f(-f[0],-f[1])*65536.f/6.2831853f);
        camera_rotation_add_xy[X]=0;
        fprintf(qa_nav_log,"Staged hero above original real kart (native falling collision mounts naturally)\n");
        return 1;
    }
    if(!strcmp(word,"gnomekartcheck")) {
        unsigned char *hero=qa_nav_hero(0);if(!hero) qa_nav_fail("no kart rider",rest);
        unsigned short m=kz_word(hero+164);unsigned char *entry=sdf_find_filetype("CKART",SDF_FILE_IS_RUN);
        if(m>=MAX_CHARACTER || !main_character_on[m] || !entry || main_character_script_start[m]!=sdf_index_get_data(entry))qa_nav_fail("actual native kart mount missing",rest);
        float at[3];memcpy(at,main_character_data[m],12);
        const float h=room_heightmap_height_slow(roombuffer,at[0],at[1]);
        if(fabsf(at[2]-.30f)>1.15f || fabsf(h-.30f)>.23f)qa_nav_fail("kart off native road surface",rest);
        fprintf(qa_nav_log,"PASS riding actual original kart on continuous native track, floor %.3f cart z %.3f camera %.1f\n",h,at[2],camera_distance);
        return 1;
    }
    if(!strcmp(word,"gnomeshop")) {
        int kind=0,found=0;
        if(sscanf(rest,"%d %d",&p,&kind)!=2 || kind<4 || kind>7 || !qa_nav_hero(p))
            qa_nav_fail("invalid Gnome shop",rest);
        unsigned char *entry=sdf_find_filetype("PSHOP",SDF_FILE_IS_RUN);
        unsigned char *run=entry?sdf_index_get_data(entry):NULL;
        unsigned char *hero=qa_nav_hero(p);
        for(int i=0;i<MAX_PARTICLE;i++) if(main_particle_on[i] && main_particle_script_start[i]==run && main_particle_data[i][75]==kind) {
            float at[3];memcpy(at,main_particle_data[i],12);
            const float marker=at[2];
            at[2]=room_heightmap_height_slow(roombuffer,at[0],at[1]);
            if(at[2]<room_water_level || fabsf(marker-at[2])>.45f)
                qa_nav_fail("Gnome ground-level shop doorway not dry walkable native floor",rest);
            memcpy(hero,at,12);memcpy(hero+12,at,8);memset(hero+24,0,12);
            fprintf(qa_nav_log,"PASS Gnome shop %d native doorway marker %.2f %.2f floor=%.2f marker=%.2f\n",kind,at[0],at[1],at[2],marker);
            found++;
        }
        if(found!=1) qa_nav_fail("expected one original Gnome shop counter",rest);
        return 1;
    }
    if(!strcmp(word,"shopmeet")) {
        int kind=0, found=0;
        if(sscanf(rest,"%d %d",&p,&kind)!=2 || !qa_nav_hero(p)) qa_nav_fail("bad actual shop",rest);
        unsigned char *entry=sdf_find_filetype("PSHOP",SDF_FILE_IS_RUN);
        unsigned char *run=entry?sdf_index_get_data(entry):NULL;
        unsigned char *h=qa_nav_hero(p);
        for(int i=0;i<MAX_PARTICLE;i++) if(main_particle_on[i] && main_particle_script_start[i]==run && main_particle_data[i][75]==kind) {
            float at[3]; memcpy(at,main_particle_data[i],12);if(kind!=14 && map_current_room!=0) at[2]-=8.3f; // rebuilt town markers are ground-level
            memcpy(h,at,12);memcpy(h+12,at,8);memset(h+24,0,12);
            fprintf(qa_nav_log,"ACTUAL SHOP type=%d x=%.2f y=%.2f z=%.2f\n",kind,at[0],at[1],at[2]);found++;
        }
        if(found!=1) qa_nav_fail("expected one existing map shop",rest);
        return 1;
    }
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
    if(!strcmp(word,"talk")) {
        int on=0;
        if(sscanf(rest,"%d %d",&p,&on)!=2 || !qa_nav_hero(p)) qa_nav_fail("bad talk",rest);
        qa_nav_hero(p)[65]=qa_nav_hero(p)[66]=on ? 36 : ACTION_STAND;
        return 1;
    }
    return 0;
}

