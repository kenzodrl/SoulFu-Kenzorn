// Diagnostic graph costs. An edge is charged on the side of the departure
// room, just as the native door loader does. Count only unopened wood.
// No chest, picks, spells, drops, sales or optional branches are assumed.
static int qa_key_cost(int room,int slot){
    unsigned char *map=map_room_data[room],*srf=model_slot_get_ptr(map);
    if(!srf)exit(520);
    unsigned char *walls=srf+sdf_read_unsigned_int(srf+SRF_EXTERIOR_WALL_OFFSET);
    int v=map[24+slot];
    if(v>=sdf_read_unsigned_short(walls))exit(521);
    return !(map[29]&(1<<slot)) && (walls[4+3*v]&15)==ROOM_WALL_FLAG_LOW_DOOR;
}
static int qa_key_route(FILE *out,int seed){
    int queue[255]={0},discovered[255]={0},steps[255]={0},charge[255]={0},last=1,end=-1;
    if(!num_map_room || num_map_room>255)exit(522);
    discovered[0]=1;
    for(int head=0;head<last;head++){
        int room=queue[head];unsigned char name[9]={0};
        if(!kz_name(map_room_data[room],name,SDF_FILE_IS_SRF))exit(523);
        if(!strcmp((char*)name,"BOSS000")){end=room;break;}
        for(int j=0;j<5;j++){
            int dst=kz_word(map_room_data[room]+14+2*j);
            if(dst>=num_map_room || discovered[dst])continue;
            discovered[dst]=1;queue[last++]=dst;steps[dst]=steps[room]+1;
            charge[dst]=charge[room]+qa_key_cost(room,j);
        }
    }
    if(end<=0)exit(524);
    // Secondary order is path length. 256 exceeds the length of a simple path.
    int score[255],done[255]={0};
    for(int i=0;i<num_map_room;i++)score[i]=1000000;
    score[0]=0;
    for(int round=0;round<num_map_room;round++){
        int room=-1;
        for(int i=0;i<num_map_room;i++)if(!done[i] && (room<0 || score[i]<score[room]))room=i;
        if(room<0 || score[room]>=1000000)exit(525);
        done[room]=1;
        if(room==end)break;
        for(int j=0;j<5;j++){
            int dst=kz_word(map_room_data[room]+14+2*j);
            if(dst>=num_map_room || done[dst])continue;
            int next=score[room]+256*qa_key_cost(room,j)+1;
            if(next<score[dst])score[dst]=next;
        }
    }
    int minimal=score[end]/256,legs=score[end]%256;
    if(!done[end] || minimal>charge[end] || legs<steps[end] || charge[end]>steps[end])exit(526);
    fprintf(out,"KEYPATH seed=%d fast_steps=%d fast_keys=%d cheap_steps=%d cheap_keys=%d\n",
        seed,steps[end],charge[end],legs,minimal);
    fflush(out);return charge[end];
}
