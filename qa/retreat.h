// In the isolated probe, put four healthy actors on flat ground before
// delivering the real damage callback to the fifth. No simulation of ticks.
static void qa_retreat(FILE *trace,int player) {
    float x=0.0f,y=0.0f,z=0.0f;
    int found=0;
    for (int k=-32;k<=32 && !found;k+=2)
        for (int j=-32;j<=32 && !found;j+=2) {
            x=(float)j; y=(float)k;
            z=room_heightmap_height(roombuffer,x,y);
            if (z<room_water_level+0.1f) continue;
            found=1;
            for (int n=-6;n<=12;n++)
                if(fabsf(room_heightmap_height(roombuffer,x+n*.5f,y)-z)>.1f) found=0;
        }
    if(!found) exit(160);
    unsigned char *group[5];
    float delta[]={-3,0,1,2,25};
    for(int i=0;i<5;i++){
        unsigned char *a=group[i]=qa_creature("CLUMPKIN",player);
        float pos[]={x+delta[i],y,z};
        memcpy(a,pos,sizeof pos); memcpy(a+12,pos,8);
        a[78]=(i==2) ? TEAM_GOOD : TEAM_MONSTER;
        a[65]=a[66]=ACTION_STAND;
        unsigned short flags=CHAR_ON_GROUND | CHAR_GRAVITY_ON, timer=8;
        memcpy(a+60,&flags,2); memcpy(a+176,&timer,2);
        memset(a+164,255,2);
        if(i==3) a[42]=2;
    }
    qa_event(group[0],FAST_FUNCTION_EVENT,EVENT_DAMAGED);
    if(kz_word(group[1]+176)!=8) exit(161);
    group[0][82]=0;
    qa_event(group[0],FAST_FUNCTION_EVENT,EVENT_DAMAGED);
    float target[2]; memcpy(target,group[1]+12,8);
    fprintf(trace,"SCATTER timer=%d dx=%.3f dy=%.3f\n",kz_word(group[1]+176),target[0]-x,target[1]-y);
    fflush(trace);
    if(kz_word(group[1]+176)!=35 || fabsf(target[0]-x-6)>.001f || fabsf(target[1]-y)>.001f) exit(162);
    for(int i=2;i<5;i++)
        if(kz_word(group[i]+176)!=8 || memcmp(group[i],group[i]+12,8)) exit(163);
    fprintf(trace,"PASS lethal Lumpkin alarm excludes allies, distant and petrified actors\n");
    fflush(trace);
}
