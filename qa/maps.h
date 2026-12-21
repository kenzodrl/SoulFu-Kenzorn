// After the final damaged-save test, build independent worlds in the real VM.
// This code is not linked into the portable executable.
static void qa_worlds(FILE *trace) {
    unsigned char *gen=kz_lookup((const KzByte*)"MAPGEN\0",SDF_FILE_IS_RUN);
    if(!gen || !sdf_read_unsigned_short(gen+FAST_FUNCTION_SETUP)) exit(171);
    static unsigned char first[255][40];
    int first_count=0, lo=255, hi=0, variants=0;
    unsigned int frame=main_video_frame;
    for (int n=0;n<=32;n++) {
        main_video_frame=(n%32)*2017u;
        fprintf(trace,"SEED %u ",main_video_frame); fflush(trace);
        map_current_room=0;
        map_clear();
        fast_run_script(gen,FAST_FUNCTION_SETUP,mainbuffer);
        qa_map(trace);
        qa_key_route(trace,n%32);
        if(n==0) {
            first_count=num_map_room;
            memcpy(first,map_room_data,num_map_room*40);
        }
        int changed=first_count!=num_map_room || memcmp(first,map_room_data,num_map_room*40);
        if(n==32 && changed) exit(172);
        variants+=changed;
        if(num_map_room<lo) lo=num_map_room;
        if(num_map_room>hi) hi=num_map_room;
        int regions=0, ending=0, stair=0, boss=0, town=0, abyss=0, mine=0;
        for(int i=0;i<num_map_room;i++) {
            unsigned char *r=map_room_data[i], name[9]={0};
            if(!kz_name(r,name,SDF_FILE_IS_SRF)) exit(173);
            if(i==0 && strcmp((char*)name,"TOWN000")) exit(174);
            int region=kz_room_region(r,MAP_ROOM_FLAG_OUTSIDE);
            regions|=1<<region;
            if(!i && region!=0)exit(550);
            if(!memcmp(name,"ABYSSST0",8)) stair++;
            if(!memcmp(name,"MINESTN0",8)) mine++;
            if(!memcmp(name,"ABYSS0",6)) abyss++;
            if(!strcmp((char*)name,"BOSS000")){
                if(region!=7)exit(551);
                int degree=0;
                for(int d=0;d<5;d++){
                    int peer=kz_word(r+14+2*d);
                    if(peer>=num_map_room)continue;
                    if(map_room_data[peer][12]!=r[12] || (map_room_data[peer][13]&MAP_ROOM_FLAG_DUAL_LEVEL))exit(414);
                    degree++;
                }
                if(degree!=1 || !(r[13]&MAP_ROOM_FLAG_BOSS) || r[12]<6 || (r[29]&96))exit(415);
                ending++;
            }
            if(r[13]&MAP_ROOM_FLAG_BOSS) boss++;
            if(r[13]&MAP_ROOM_FLAG_TOWN) town++;
            unsigned char *srf=model_slot_get_ptr(r);
            unsigned char *walls=srf+sdf_read_unsigned_int(srf+SRF_EXTERIOR_WALL_OFFSET);
            int count=sdf_read_unsigned_short(walls);
            for(int d=0;d<5;d++) {
                int next=kz_word(r+14+2*d), wall=r[24+d];
                if(next==65535) { if(wall!=255) exit(175); continue; }
                if(next==i || wall>=count || (walls[4+3*wall]&15)<ROOM_WALL_FLAG_LOW_DOOR) exit(176);
                for(int j=0;j<d;j++)
                    if(wall==r[24+j] || next==kz_word(r+14+2*j)) exit(177);
            }
        }
        fprintf(trace,"ROUTE towns=%d bosses=%d mine=%d stair=%d abyss=%d\n",town,boss,mine,stair,abyss);
        fflush(trace);
        fprintf(trace,"PALETTE mask=%02x\n",regions);fflush(trace);
        if(regions!=255)exit(552);
        if(ending!=1)exit(416);
        if(!boss || town<2 || !mine || !stair || !abyss) exit(178);
    }
    fprintf(trace,"PASS single twin arena in 32 worlds plus replay\n");
    if(!variants) exit(179);
    main_video_frame=frame;
    fprintf(trace,"PASS 32 generated maps, range %d..%d rooms, full reachability and seed replay\n",lo,hi);
    fflush(trace);
}
