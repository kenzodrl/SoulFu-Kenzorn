// A route proof, not a campaign playthrough. Follow the generated graph,
// supply facing, contact, shopping funds and lethal blows.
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
#include "shutters.h"

// Use real door and switch callbacks wherever the room supplies them.
// Scripted contacts and supplied funds still bypass navigation and loot.
static int qa_try_open(FILE *log,int player,int door){
    unsigned char *d=main_character_data[door],*h=main_character_data[player];
    int type=d[240]>>6,plate=-1;
    unsigned short prior=global_bump_char;
    global_bump_char=player;
    if(type==1){
        memcpy(h,d,12);
        int stock=h[190];
        if(!stock)exit(530);
        qa_event(d,FAST_FUNCTION_EVENT,EVENT_HIT_CHARACTER);
        if(h[190]!=stock-1 || (d[65]!=ACTION_KNOCK_OUT_BEGIN && d[66]!=ACTION_KNOCK_OUT))exit(451);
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
    if(type==2 && !pass && plate<0 && qa_room_clear(log,player,door))return 3;
    return pass?type:0;
}
static int qa_route(FILE *log,int player,int *before){
    int start=map_current_room,home=before==NULL;
    int purse=main_character_data[player][190];
    int seen[255]={0},queue[255]={0},via[255]={0},path[255]={0},tail=1,to=-1,len=0,shutters=0;
    if(!num_map_room || num_map_room>255 || start>=num_map_room || (home ? !start : start))exit(401);
    queue[0]=start;seen[start]=1;
    for(int k=0;k<tail;k++){
        int n=queue[k]; unsigned char name[9]={0};
        if(!kz_name(map_room_data[n],name,SDF_FILE_IS_SRF))exit(402);
        if(home ? n==0 : !strcmp((char*)name,"BOSS000")){to=n;break;}
        for(int j=0;j<5;j++){
            int adj=kz_word(map_room_data[n]+14+2*j);
            if(adj<num_map_room && !seen[adj]){
                seen[adj]=1;queue[tail++]=adj;via[adj]=n;
            }
        }
    }
    if(to<0 || (!home && !(map_room_data[to][13]&MAP_ROOM_FLAG_BOSS)))exit(403);
    for(int n=to;n!=start;n=via[n])path[len++]=n;
    if(before)*before=via[to];
    int levels=1<<map_room_data[start][12],keys=0,buttons=0;
    // Record only initial hostile inventories before each exit. No pickups,
    // future wave spawns, optional chests, sales or rewards are assumed.
    int foes=0,coins=0,carried=0;
    for(int k=len-1;k>=0;k--){
        if(!home && purse){
            for(int n=0;n<MAX_CHARACTER;n++){
                if(!qa_lock_visible(n) || qa_room_script("CCHESTA",n))continue;
                unsigned char *m=main_character_data[n];
                foes++;coins+=kz_word(m+188);carried+=m[190];
            }
        }
        int next=path[k],door=qa_room_door(next);
        fprintf(log,"ROUTE %d -> %d door=%d level=%d\n",map_current_room,next,door,map_room_data[next][12]);fflush(log);
        if(door<0)exit(404);
        unsigned char *d=main_character_data[door];
        if(d[66]!=ACTION_KNOCK_OUT){
            int source=qa_try_open(log,player,door);
            if(source==1){
                keys++;
                if(!home && purse)
                    fprintf(log,"SUPPLY gate=%d room=%u foes=%d coins=%d carried=%d\n",keys,map_current_room,foes,coins,carried);
            }
            else if(source==2)buttons++;
            else if(source==3)shutters++;
            else exit(461);
            if(d[66]!=ACTION_KNOCK_OUT)exit(462);
        }
        qa_passage(log,player,next);
        levels|=1<<map_room_data[next][12];
        character_bone_frame_all();
    }
    int left=main_character_data[player][190];
    fprintf(log,"LEDGER from=%d to=%d opening=%d paid=%d remaining=%d\n",start,to,purse,keys,left);
    if(left!=purse-keys)exit(531);
    fprintf(log,"PASS door contacts keys=%d switches=%d shutters=%d bypasses=0\n",keys,buttons,shutters);
    fprintf(log,"PASS route edges=%d supplied_opens=0 levels=%x final=%d\n",len,levels,to);fflush(log);
    if(map_current_room!=to || (!home && map_room_data[to][12]!=7) || levels!=255)exit(405);
    return to;
}
static int qa_twin_session(FILE *log,int player){
    static int stage,final,previous;
    const char *phase=getenv("KZ_RELOAD");
    int retreat=!strcmp(phase,"retreat"),rematch=!strcmp(phase,"rematch"),cleared=!strcmp(phase,"cleared");
    static unsigned tick;
    unsigned char *hero=main_character_data[player];
    unsigned now=main_game_frame;
    if(!stage){
        hero[80]=hero[82]=90;hero[81]=0;hero[73]=10;
        final=qa_route(log,player,&previous);
        int mask=(map_room_data[final][29]>>5)&3;
        fprintf(log,"ARRIVAL phase=%s mask=%d hp=%d\n",phase,mask,hero[82]);fflush(log);
        if(mask!=(cleared?3:rematch?1:0))exit(464);
        tick=now;stage=cleared?6:1;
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
    if(stage==7 && now-tick>=90){
        int mask=retreat?1:3;
        if(map_current_room!=0 || ledger!=mask || !kz_save_game(2) || !kz_prepare(2,0) ||
           kz_staged.room!=0 || ((kz_staged.map[final].properties[25]>>5)&3)!=mask)exit(465);
        fprintf(log,"PASS town save phase=%s mask=%d hp=%d slot=2\n",phase,ledger,hero[82]);
        fflush(log);
        qa_image(retreat?"partial-town.bmp":"victory-town.bmp");
        return 1;
    }else if(stage==1 && now-tick>=75){
        fprintf(log,"ARENA waiting dragons=%d plate=%d progress=%d\n",count,plate,ledger);fflush(log);
        if(count || plate<0 || ledger!=rematch)exit(407);
        if(!retreat && !rematch)qa_image("abyss-entry.bmp");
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
        if(rematch){
            if(count!=1 || dragon[0]>=0 || dragon[1]<0 || ledger!=1)exit(466);
            fprintf(log,"PASS surviving dragon in slot 8 after restart\n");fflush(log);
            qa_image("rematch.bmp");
            damage_character(dragon[1],DAMAGE_BASH,150,0,TEAM_GOOD);
            tick=now;stage=4;
            return 0;
        }
        if(count!=2 || dragon[0]<0 || dragon[1]<0 || ledger)exit(408);
        if(!retreat){
            qa_image("abyss-duel.bmp");
            qa_stone_pair=1;
        }
        damage_character(dragon[0],DAMAGE_BASH,150,0,TEAM_GOOD);
        tick=now;stage=3;
    }else if(stage==3 && now-tick>=36){
        fprintf(log,"TWIN after one active=%d ledger=%d\n",count,ledger);fflush(log);
        if(ledger!=1 || count!=1 || dragon[1]<0)exit(409);
        if(retreat){
            if(qa_route(log,player,NULL)!=0)exit(467);
            tick=now;stage=7;return 0;
        }
        qa_image("abyss-one.bmp");
        damage_character(dragon[1],DAMAGE_BASH,150,0,TEAM_GOOD);
        tick=now;stage=4;
    }else if(stage==4 && now-tick>=70){
        int gate=qa_room_door(previous);
        fprintf(log,"TWIN after two active=%d ledger=%d gate=%d state=%d\n",count,ledger,gate,gate<0?-1:main_character_data[gate][66]);fflush(log);
        if(ledger!=3 || count || gate<0 || main_character_data[gate][66]!=ACTION_KNOCK_OUT)exit(410);
        if(rematch){
            if(qa_route(log,player,NULL)!=0)exit(468);
            tick=now;stage=7;return 0;
        }
        qa_image("abyss-victory.bmp");
        qa_passage(log,player,previous);
        if(!kz_save_game(5) || !kz_prepare(5,0) || (kz_staged.map[final].properties[25]&96)!=96)exit(411);
        tick=now;stage=5;
    }else if(stage==5 && now-tick>=32){
        int gate=qa_room_door(final);
        if(gate<0)exit(412);
        if(main_character_data[gate][66]!=ACTION_KNOCK_OUT && !qa_try_open(log,player,gate)){
            exit(463);
        }
        qa_passage(log,player,final);
        tick=now;stage=6;
    }else if(stage==6 && now-tick>=85){
        int gate=qa_room_door(previous);
        fprintf(log,"TWIN revisit active=%d ledger=%d gate=%d state=%d\n",count,ledger,gate,gate<0?-1:main_character_data[gate][66]);fflush(log);
        if(map_current_room!=final || count || ledger!=3 || gate<0 || main_character_data[gate][66]!=ACTION_KNOCK_OUT)exit(413);
        if(cleared){
            qa_image("cleared.bmp");
            fprintf(log,"PASS both defeats survived a second town reload, gate open\n");fflush(log);
            return 1;
        }
        qa_image("abyss-return.bmp");
        fprintf(log,"PASS two native dragons, controlled damage, gate, slot 5 and revisit\n");fflush(log);
        return 1;
    }
    return 0;
}
