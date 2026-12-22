// Inspect the actual generated links without visiting or modifying live rooms.
static void qa_map(FILE *trace) {
    if(!num_map_room || num_map_room>255 || map_current_room>=num_map_room) exit(150);
    int queue[255]={0}, seen[255]={0}, count=1, edges=0;
    seen[0]=1;
    for(int i=0;i<count;i++){
        int src=queue[i];
        for(int d=0;d<5;d++){
            int next=kz_word(map_room_data[src]+14+2*d);
            if(next==65535) continue;
            if(next>=num_map_room) exit(151);
            edges++;
            int back=0;
            for(int b=0;b<5;b++)
                back|=(kz_word(map_room_data[next]+14+2*b)==src);
            if(!back) exit(152);
            if(!seen[next]) { seen[next]=1; queue[count++]=next; }
        }
    }
    fprintf(trace,"MAP reachable=%d rooms=%d reciprocal links=%d\n",count,num_map_room,edges/2);
    fflush(trace);
    if(count!=num_map_room) exit(180);
}

// Create all reviewed variants in the isolated diagnostic process only.
static void qa_roster(FILE *trace,int player) {
    const char *names[]={"CSNAKE","CWATCHER","COGRE","COGRE","CCOPTER","CLUMPKIN","CDRAGON",
                         "CWHELP","CKITTEN","CRAT","CLIZZER","CWRAITHE","CZOMBI","CSKULTON"};
    float xyz[3]; memcpy(xyz,main_character_data[player],sizeof xyz);
    for(int i=0;i<14;i++) {
        global_spawn_team=TEAM_MONSTER;
        global_spawn_owner=MAX_CHARACTER;
        int variant=i==3 ? 1 : i==11 ? 3 : 0;
        global_spawn_subtype=variant<<6;
        unsigned char *entry=sdf_find_filetype((char*)names[i],SDF_FILE_IS_RUN);
        if(!entry) exit(153);
        unsigned char *actor=obj_spawn(CHARACTER,xyz[0]+8.0f,xyz[1]+i,xyz[2],
                                        sdf_index_get_data(entry),MAX_CHARACTER);
        if(!actor) exit(154);
        unsigned char *model=model_slot_get_ptr(actor+256);
        float radius; memcpy(&radius,actor+160,4);
        if(!actor[82] || !actor[80] || !model || !actor[175] || !isfinite(radius) || radius<=0) exit(155);
        if((i==3 || i==11) && (actor[240]>>6)!=variant) exit(156);
        int frames=kz_word(model+4);
        if (!frames) exit(157);
        int actions[]={ACTION_STAND,ACTION_WALK,ACTION_SWIM,ACTION_MAGIC,ACTION_FIRE,ACTION_KNOCK_OUT_BEGIN};
        char available[7]={0};
        for(int n=0;n<6;n++) {
            int f=kz_word(model+6+2*actions[n]);
            if(f!=65535 && f>=frames) exit(158);
            available[n]=f<frames?'Y':'-';
        }
        fprintf(trace,"SPAWN %s variant=%d hp=%u/%u size=%.2fx%u xp=%u coins=%u frames=%d stand/walk/swim/magic/fire/KO=%s\n",
                names[i],variant,actor[82],actor[80],radius,actor[175],kz_word(actor+210),kz_word(actor+188),frames,available);
        fflush(trace);
    }
    fprintf(trace,"PASS 14 creature spawn and base model checks\n"); fflush(trace);
}
