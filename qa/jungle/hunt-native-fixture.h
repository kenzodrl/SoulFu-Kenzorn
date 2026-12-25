/* Disposable native integration fixture: actual SRF actor spawning and engine ticks.
 * No production AI or game data changes. */
static int hunt_index(unsigned char *c) {
    if(!c) return -1;
    for(int i=0;i<MAX_CHARACTER;i++) if(main_character_data[i]==c) return i;
    return -1;
}
static void hunt_halt(unsigned char *c) {
    float *v=(float*)c;
    v[3]=v[0]; v[4]=v[1]; v[6]=v[7]=v[8]=0;
    *(unsigned short*)(c+176)=0;
}
static unsigned char *hunt_player(float x,float y,int team) {
    unsigned char *run=sf_find("CPLAYER",SDF_FILE_IS_RUN);
    float z=room_heightmap_height(roombuffer,x,y);
    global_spawn_team=(unsigned char)team; global_spawn_subtype=0;
    unsigned char *c=obj_spawn(CHARACTER,x,y,z,run,MAX_CHARACTER);
    if(!c) sf_fail("cannot spawn soldier", "");
    c[78]=(unsigned char)team; c[82]=50; c[83]=50;
    for(int i=0;i<7;i++) c[97+i]=0;
    *(unsigned short*)(c+170)=0; *(unsigned short*)(c+166)=0;
    hunt_halt(c);
    return c;
}
static int hunt_safe(float x,float y,float z,float dx,float dy,float dist) {
    float prev=z;
    for(float t=.5f;t<=dist+0.1f;t+=.5f) {
        float h=room_heightmap_height(roombuffer,x+dx*t,y+dy*t);
        if(fabsf(h-prev)>1.05f || h<room_water_level-.3f || fabsf(h-z)>1.8f) return 0;
        prev=h;
    }
    return 1;
}
static void hunt_test(const char *name,int players,const char *mode,const char *stem) {
    fprintf(stderr,"HUNT START %s %d %s\n",name,players,mode);fflush(stderr);
    unsigned char *run=sf_find((char*)name,SDF_FILE_IS_RUN),*mob=NULL;
    int mid=-1;
    for(int i=0;i<MAX_CHARACTER;i++) if(main_character_on[i] && main_character_script_start[i]==run) { mob=main_character_data[i]; mid=i; break; }
    if(!mob) sf_fail("authored forest actor missing", name);
    if(mob[78]!=TEAM_MONSTER || mob[82]<2) sf_fail("actor remains inert", name);
    for(int i=0;i<MAX_CHARACTER;i++) if(i!=mid) main_character_on[i]=FALSE;
    for(int i=0;i<MAX_PARTICLE;i++) main_particle_on[i]=FALSE;
    for(int i=0;i<MAX_LOCAL_PLAYER;i++) local_player_character[i]=MAX_CHARACTER;
    fprintf(stderr,"HUNT FOUND %s id=%d hp=%d\n",name,mid,mob[82]);fflush(stderr);
    float mx=((float*)mob)[0],my=((float*)mob)[1],mz=((float*)mob)[2],dx=0,dy=0;
    int neutral=!strcmp(mode,"neutral"),dodge=!strcmp(mode,"dodge"),interrupt=!strcmp(mode,"interrupt");
    float startdist=!strcmp(name,"CJPTATU")?10.0f:7.0f;
    if(neutral||dodge||interrupt) startdist=2.7f;
    for(int a=0;a<24;a++) {
        float px=cosf(a*PI/12),py=sinf(a*PI/12);
        if(hunt_safe(mx,my,mz,px,py,startdist+3.0f)) { dx=px;dy=py;break; }
    }
    if(dx==0&&dy==0) sf_fail("no safe encounter ray at real marker",name);
    unsigned char *hs[4]={0};
    for(int p=0;p<players;p++) {
        float side=p?((p&1)?-1.0f:1.0f)*(1.75f+((p-1)>>1)*1.1f):0;
        float x=mx+dx*(startdist+(p?1.9f:0))-dy*side;
        float y=my+dy*(startdist+(p?1.9f:0))+dx*side;
        hs[p]=hunt_player(x,y,neutral?TEAM_NEUTRAL:TEAM_GOOD);
        fprintf(stderr,"HUNT HERO %d id=%d\n",p,hunt_index(hs[p]));fflush(stderr);
        if(!neutral) local_player_character[p]=(unsigned short)hunt_index(hs[p]);
    }
    *(unsigned short*)(mob+56)=(unsigned short)(atan2f(dy,dx)*(65536.0f/(2*PI)));
    *(unsigned short*)(mob+176)=1;
    FILE *out; char path[1200]; snprintf(path,sizeof path,"%s.csv",stem); out=fopen(path,"w"); if(!out)sf_fail("trace write",stem);
    fprintf(out,"tick,mob_x,mob_y,mob_z,action,daction,frame,hp0,hp1,hp2,hp3,mob_hp,target\n");
    int prev[4]={50,50,50,50},first=-1,last=-1000,number=0,attack=-1,triggered=0,bad=0,rolled=0,opened=0;
    float moved=0.0f;
    int attack_action=!strcmp(name,"CJPMONK")?ACTION_SLASH_RIGHT:!strcmp(name,"CJPJAG")?ACTION_BASH_RIGHT:ACTION_BASH_LEFT;
    for(int t=0;t<320;t++) {
        if(main_character_on[mid]) {
            if(mob[65]==attack_action && attack<0) { attack=t; }
            if(mob[65]==ACTION_WALK) rolled=1;
            if(mob[65]==ACTION_SPECIAL_1) opened=1;
            if(attack>=0 && !triggered && (dodge||interrupt)) {
                if(dodge) {
                    float *p=(float*)hs[0]; p[0]=mx+dx*(startdist+7);p[1]=my+dy*(startdist+7);
                    p[2]=room_heightmap_height(roombuffer,p[0],p[1]);hunt_halt(hs[0]);
                } else {
                    global_attacker=(unsigned short)hunt_index(hs[0]);global_attack_spin=*(unsigned short*)(mob+56)+32768;
                    damage_character(mid,DAMAGE_BASH,100,0,TEAM_GOOD);
                }
                triggered=1;
            }
        }
        for(int p=0;p<players;p++) if(hs[p] && main_character_on[hunt_index(hs[p])]) {
            // Real player remains stationary; no artificially forced
            // invulnerability or action. Only manual AI is disabled.
            *(unsigned short*)(hs[p]+176)=0;
            ((float*)hs[p])[3]=((float*)hs[p])[0]; ((float*)hs[p])[4]=((float*)hs[p])[1];
        }
        if(t%20==0){fprintf(stderr,"HUNT TICK %s %d %d\n",name,t,mob[65]);fflush(stderr);}
        sf_tick(1);
        if(main_character_on[mid]) {
            float *p=(float*)mob; moved=fmaxf(moved,hypotf(p[0]-mx,p[1]-my));
            fprintf(out,"%d,%.3f,%.3f,%.3f,%d,%d,%d,%d,%d,%d,%d,%d,%d\n",t,p[0],p[1],p[2],mob[65],mob[66],*(unsigned short*)(mob+178),hs[0]?hs[0][82]:-1,hs[1]?hs[1][82]:-1,hs[2]?hs[2][82]:-1,hs[3]?hs[3][82]:-1,mob[82],*(unsigned short*)(mob+62));
        }
        fflush(out);
        int hit=0;
        for(int p=0;p<players;p++) if(hs[p] && hs[p][82]<prev[p]) { hit++;prev[p]=hs[p][82];}
        if(hit) { if(first<0)first=t;if(t-last<40 || hit>1)bad=1;last=t;number+=hit; }
        if(!strcmp(mode,"capture") && players==1 && t%5==0 && t<180) {
            sf_eye[0]=mx+dx*4.0f-dy*12.0f;sf_eye[1]=my+dy*4.0f+dx*12.0f;sf_eye[2]=mz+16.0f;
            sf_eye_target[0]=mx+dx*4.0f;sf_eye_target[1]=my+dy*4.0f;sf_eye_target[2]=mz;
            snprintf(path,sizeof path,"%s-%03d",stem,t);sf_view(path);
        }
        if((dodge||interrupt)&&triggered&&t>attack+48)break;
    }
    fprintf(out,"RESULT actor=%s players=%d mode=%s attacks=%d hit_events=%d first=%d moved=%.3f rolled=%d opened=%d duplicate=%d\n",name,players,mode,attack>=0,number,first,moved,rolled,opened,bad);
    fclose(out);
    if(!strcmp(mode,"hit")||!strcmp(mode,"capture")) {
        if(number==0||bad||moved<.5f) sf_fail("expected real hit/movement, no repeated hits",name);
        if(!strcmp(name,"CJPTATU")&&(!rolled||!opened))sf_fail("roller missing locomotion/open sequence",name);
    }
    if((dodge||interrupt)&&(!triggered||number!=0))sf_fail("expected true attack interruption/miss",name);
    if(neutral&&number!=0)sf_fail("friendly neutral corrupted",name);
}

static void hunt_speed(const char *stem) {
    for(int i=0;i<MAX_CHARACTER;i++)main_character_on[i]=FALSE;
    for(int i=0;i<MAX_PARTICLE;i++)main_particle_on[i]=FALSE;
    for(int i=0;i<MAX_LOCAL_PLAYER;i++)local_player_character[i]=MAX_CHARACTER;
    unsigned char *c[2];const char *names[2]={"CJPJAG","CWUFF"};
    for(int i=0;i<2;i++) {
        global_spawn_team=TEAM_MONSTER;global_spawn_subtype=0;
        c[i]=obj_spawn(CHARACTER,-15.0f,i?4.0f:-4.0f,0.0f,sf_find((char*)names[i],SDF_FILE_IS_RUN),MAX_CHARACTER);
        if(!c[i])sf_fail("speed actor missing",names[i]);
        c[i][87]=10; *(unsigned short*)(c[i]+176)=0;*(unsigned short*)(c[i]+56)=0;*(unsigned short*)(c[i]+58)=1024;
        ((float*)c[i])[3]=30.0f;((float*)c[i])[4]=i?4.0f:-4.0f;
    }
    sf_tick(5);
    float a=((float*)c[0])[0],b=((float*)c[1])[0];sf_tick(28);
    float jag=((float*)c[0])[0]-a,wuff=((float*)c[1])[0]-b,ratio=jag/wuff;
    FILE *f=fopen(stem,"w");if(!f)sf_fail("speed report",stem);
    fprintf(f,"jaguar=%.5f wuff=%.5f ratio=%.5f\n",jag,wuff,ratio);fclose(f);
    if(wuff<1.0f||ratio<1.18f||ratio>1.22f)sf_fail("jaguar speed is not 1.2x real Wuff",stem);
}
