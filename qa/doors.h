// Test the real CDOOR script in the temporary traversal process. Slot 15
// never writes to any of the five actual exits on this room's map.
static void qa_doors(FILE *trace,int player) {
    unsigned char *hero=main_character_data[player];
    unsigned char *door=qa_creature("CDOOR",player);
    unsigned char keys=hero[190];
    unsigned short bump=global_bump_char;
    float front[2]={1,0};
    memcpy(door+120,front,sizeof front);
    memcpy(door,hero,12);
    door[240]=(1<<6)|15;
    door[65]=door[66]=ACTION_STAND;
    memset(door+200,0,2);
    global_bump_char=player;
    hero[190]=0;
    memset(door+196,0,2);
    qa_event(door,FAST_FUNCTION_EVENT,EVENT_HIT_CHARACTER);
    if(door[65]!=ACTION_STAND || hero[190]) exit(272);
    if(!kz_word(door+196) || !strstr(message_get(0),"10 coins"))exit(532);
    unsigned char prior_message=message_write;
    qa_event(door,FAST_FUNCTION_EVENT,EVENT_HIT_CHARACTER);
    if(message_write!=prior_message)exit(533);
    hero[190]=2;
    qa_event(door,FAST_FUNCTION_EVENT,EVENT_HIT_CHARACTER);
    if(door[65]!=ACTION_KNOCK_OUT_BEGIN || hero[190]!=1 || kz_word(door+54)!=20) exit(273);
    qa_event(door,FAST_FUNCTION_EVENT,EVENT_HIT_CHARACTER);
    qa_event(door,FAST_FUNCTION_EVENT,EVENT_TIMER);
    if(door[66]!=ACTION_KNOCK_OUT || hero[190]!=1) exit(274);
    door[240]=(2<<6)|15;
    door[65]=door[66]=ACTION_STAND;
    qa_event(door,FAST_FUNCTION_EVENT,EVENT_HIT_CHARACTER);
    if(door[66]!=ACTION_STAND) exit(275);
    float x;
    memcpy(&x,hero,4);
    x+=2;
    memcpy(door,&x,4);
    qa_event(door,FAST_FUNCTION_EVENT,EVENT_HIT_CHARACTER);
    if(door[66]!=ACTION_STUN || kz_word(door+200)!=20) exit(276);
    qa_event(door,FAST_FUNCTION_EVENT,EVENT_SECONDARY_TIMER);
    if(door[66]!=ACTION_STAND || door[65]!=ACTION_STUN_END || hero[190]!=1) exit(277);
    door[240]=(1<<6)|15;
    door[65]=door[66]=ACTION_STAND;
    memset(door+200,0,2);
    qa_event(door,FAST_FUNCTION_EVENT,EVENT_HIT_CHARACTER);
    if(door[65]!=ACTION_KNOCK_OUT_BEGIN || hero[190]!=1) exit(278);
    hero[190]=keys;
    global_bump_char=bump;
    fprintf(trace,"PASS wooden door key check, single charge, reverse unlock and one-way shutter close\n");fflush(trace);
}
