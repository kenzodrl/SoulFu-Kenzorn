// A route proof, not a campaign playthrough. Follow the generated graph,
// supply facing/contact and open blocked exits for transit to the fixture.
// Do not alter the graph, boss scripts, trap, gate or map completion bits.
static int qa_room_script(const char *name,int id){
    unsigned char *e=sdf_find_filetype((char*)name,SDF_FILE_IS_RUN);
    return e && main_character_on[id] && main_character_script_start[id]==sdf_index_get_data(e);
}
static int qa_room_door(int dst){
    for(int i=0;i<MAX_CHARACTER;i++)if(qa_room_script("CDOOR",i)){
        int side=main_character_data[i][240]&15;
        if(side<5 && kz_word(map_room_data[map_current_room]+14+side*2)==dst)return i;
    }
    return -1;
}
// Use real door and switch callbacks wherever the room supplies them.
// Scripted contacts and supplied keys still bypass navigation and loot.
static int qa_try_open(FILE *log,int player,int door){
    unsigned char *d=main_character_data[door],*h=main_character_data[player];
    int type=d[240]>>6,plate=-1;
    unsigned short prior=global_bump_char;
    global_bump_char=player;
    if(type==1){
        memcpy(h,d,12);
        h[190]=1;
        qa_event(d,FAST_FUNCTION_EVENT,EVENT_HIT_CHARACTER);
        if(h[190] || (d[65]!=ACTION_KNOCK_OUT_BEGIN && d[66]!=ACTION_KNOCK_OUT))exit(451);
    }else if(type==2){
        for(int i=0;i<MAX_CHARACTER;i++)if(qa_room_script("CBUTTON",i)){
            plate=i;
            unsigned char *b=main_character_data[i];
            memcpy(h,b,12);
            qa_event(b,FAST_FUNCTION_EVENT,EVENT_JUMPED_ON);
            break;
        }
    }
    if(d[65]==ACTION_KNOCK_OUT_BEGIN)qa_event(d,FAST_FUNCTION_EVENT,EVENT_TIMER);
    global_bump_char=prior;
    int pass=d[66]==ACTION_KNOCK_OUT;
    fprintf(log,"LOCK room=%d type=%d switch=%d opened=%d\n",map_current_room,type,plate,pass);
    fflush(log);
    if(type==1 && !pass)exit(452);
    return pass?type:0;
}
static int qa_route(FILE *log,int player,int *before){
    int seen[255]={0},queue[255]={0},via[255]={0},path[255]={0},tail=1,to=-1,len=0,opened=0;
    if(map_current_room || !num_map_room || num_map_room>255)exit(401);
    seen[0]=1;
    for(int k=0;k<tail;k++){
        int n=queue[k]; unsigned char name[9]={0};
        if(!kz_name(map_room_data[n],name,SDF_FILE_IS_SRF))exit(402);
        if(!strcmp((char*)name,"BOSS000")){to=n;break;}
        for(int j=0;j<5;j++){
            int adj=kz_word(map_room_data[n]+14+2*j);
            if(adj<num_map_room && !seen[adj]){
                seen[adj]=1;queue[tail++]=adj;via[adj]=n;
            }
        }
    }
    if(to<1 || !(map_room_data[to][13]&MAP_ROOM_FLAG_BOSS))exit(403);
    for(int n=to;n;n=via[n])path[len++]=n;
    *before=via[to];
    int levels=1,keys=0,buttons=0;
    for(int k=len-1;k>=0;k--){
        int next=path[k],door=qa_room_door(next);
        fprintf(log,"ROUTE %d -> %d door=%d level=%d\n",map_current_room,next,door,map_room_data[next][12]);fflush(log);
        if(door<0)exit(404);
        unsigned char *d=main_character_data[door];
        if(d[66]!=ACTION_KNOCK_OUT){
            int source=qa_try_open(log,player,door);
            if(source==1)keys++;
            else if(source==2)buttons++;
            else {d[65]=d[66]=ACTION_KNOCK_OUT;opened++;}
        }
        qa_passage(log,player,next);
        levels|=1<<map_room_data[next][12];
        character_bone_frame_all();
    }
    fprintf(log,"PASS door contacts keys=%d switches=%d bypasses=%d\n",keys,buttons,opened);
    fprintf(log,"PASS route edges=%d supplied_opens=%d levels=%x final=%d\n",len,opened,levels,to);fflush(log);
    if(map_current_room!=to || map_room_data[to][12]<6 || (levels&127)!=127)exit(405);
    return to;
}
static int qa_twin_session(FILE *log,int player){
    static int stage,final,previous;
    static unsigned tick;
    unsigned char *hero=main_character_data[player];
    unsigned now=main_game_frame;
    if(!stage){
        hero[80]=hero[82]=90;hero[81]=0;hero[73]=10;
        final=qa_route(log,player,&previous);
        tick=now;stage=1;
        return 0;
    }
    if(!hero[82])exit(406);
    // Hold a wider, normal-range zoom while both dragons are in view.
    if(stage>=2 && stage<=4)camera_to_distance=52.0f;
    if(now-tick<20)return 0;
    int dragon[2]={-1,-1},plate=-1,count=0;
    for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]){
        unsigned char *p=main_character_data[i];
        if(qa_room_script("CBUTTON",i))plate=i;
        if(qa_room_script("CDRAGON",i) && p[82]){
            if(p[249]==7 || p[249]==8)dragon[p[249]-7]=i;
            count++;
        }
    }
    int ledger=(map_room_data[final][29]>>5)&3;
    if(stage==1 && now-tick>=75){
        fprintf(log,"ARENA waiting dragons=%d plate=%d progress=%d\n",count,plate,ledger);fflush(log);
        if(count || plate<0 || ledger)exit(407);
        qa_image("abyss-entry.bmp");
        // Position the actor atop the pressure plate. Let PTRAP wake the pair.
        memcpy(hero,main_character_data[plate],12);memcpy(hero+12,hero,8);
        memset(hero+24,0,12);
        unsigned short prior=global_bump_char;global_bump_char=player;
        qa_event(main_character_data[plate],FAST_FUNCTION_EVENT,EVENT_JUMPED_ON);
        global_bump_char=prior;
        tick=now;stage=2;
    }else if(stage==2 && now-tick>=265){
        fprintf(log,"TWIN awake=%d slots=%d/%d ledger=%d\n",count,dragon[0],dragon[1],ledger);
        for(int i=0;i<MAX_CHARACTER;i++)if(qa_room_script("CDRAGON",i)){
            unsigned char *p=main_character_data[i];
            float z;memcpy(&z,p+8,4);
            if(!isfinite(z) || z < -1.f)exit(417);
            fprintf(log,"DRAGON id=%d slot=%u action=%u team=%d hp=%d z=%.2f\n",i,p[249],p[65],p[78],p[82],z);
        }
        fflush(log);
        if(count!=2 || dragon[0]<0 || dragon[1]<0 || ledger)exit(408);
        qa_image("abyss-duel.bmp");
        damage_character(dragon[0],DAMAGE_BASH,150,0,TEAM_GOOD);
        tick=now;stage=3;
    }else if(stage==3 && now-tick>=36){
        fprintf(log,"TWIN after one active=%d ledger=%d\n",count,ledger);fflush(log);
        if(ledger!=1 || count!=1 || dragon[1]<0)exit(409);
        qa_image("abyss-one.bmp");
        damage_character(dragon[1],DAMAGE_BASH,150,0,TEAM_GOOD);
        tick=now;stage=4;
    }else if(stage==4 && now-tick>=70){
        int gate=qa_room_door(previous);
        fprintf(log,"TWIN after two active=%d ledger=%d gate=%d state=%d\n",count,ledger,gate,gate<0?-1:main_character_data[gate][66]);fflush(log);
        if(ledger!=3 || count || gate<0 || main_character_data[gate][66]!=ACTION_KNOCK_OUT)exit(410);
        qa_image("abyss-victory.bmp");
        qa_passage(log,player,previous);
        if(!kz_save_game(5) || !kz_prepare(5,0) || (kz_staged.map[final].properties[25]&96)!=96)exit(411);
        tick=now;stage=5;
    }else if(stage==5 && now-tick>=32){
        int gate=qa_room_door(final);
        if(gate<0)exit(412);
        if(main_character_data[gate][66]!=ACTION_KNOCK_OUT && !qa_try_open(log,player,gate)){
            fprintf(log,"REVISIT supplied gate opening\n");
            main_character_data[gate][65]=main_character_data[gate][66]=ACTION_KNOCK_OUT;
        }
        qa_passage(log,player,final);
        tick=now;stage=6;
    }else if(stage==6 && now-tick>=85){
        int gate=qa_room_door(previous);
        fprintf(log,"TWIN revisit active=%d ledger=%d gate=%d state=%d\n",count,ledger,gate,gate<0?-1:main_character_data[gate][66]);fflush(log);
        if(map_current_room!=final || count || ledger!=3 || gate<0 || main_character_data[gate][66]!=ACTION_KNOCK_OUT)exit(413);
        qa_image("abyss-return.bmp");
        fprintf(log,"PASS two native dragons, controlled damage, gate, slot 5 and revisit\n");fflush(log);
        return 1;
    }
    return 0;
}
