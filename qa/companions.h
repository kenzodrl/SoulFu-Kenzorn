// Test-only actors live for one frame after the normal reload assertions.
// Use real AIScript entry points and the compiled town waypoint data.
static void qa_companions(FILE *trace,int player) {
    unsigned char *leader=main_character_data[player];
    float pos[3];
    memcpy(pos,leader,sizeof pos);
    unsigned char *script=kz_lookup((const KzByte*)"CSQUIRE",SDF_FILE_IS_RUN);
    unsigned char *heart=kz_lookup((const KzByte*)"PHEART\0",SDF_FILE_IS_RUN);
    if (!script || !heart) exit(102);
    global_spawn_team=TEAM_GOOD;
    global_spawn_owner=player;
    global_spawn_subtype=0;
    unsigned char *helper=obj_spawn(CHARACTER,pos[0]+1.0f,pos[1],pos[2],script,MAX_CHARACTER);
    if (!helper) exit(103);
    float point[2]={pos[0]+2.5f,pos[1]};
    if (!obj_spawn(PARTICLE,point[0],point[1],pos[2],heart,MAX_PARTICLE)) exit(104);
    helper[82]=helper[80]-1;
    helper[192]=6; // STAND
    memcpy(helper+12,point,sizeof point);
    fast_run_script(script,FAST_FUNCTION_AISCRIPT,helper);
    if (helper[192]!=6 || memcmp(helper+12,helper,8)) exit(105);
    fprintf(trace,"PASS injured Squire holds position near a heart\n"); fflush(trace);

    helper[192]=5; // RALLY
    helper[193]=1;
    unsigned short target=player;
    memcpy(helper+62,&target,2);
    fast_run_script(script,FAST_FUNCTION_AISCRIPT,helper);
    if (helper[192]!=5 || kz_word(helper+62)!=player) exit(106);
    fprintf(trace,"PASS rally retains player target\n"); fflush(trace);

    helper[192]=8; // THROUGH with a vanished door
    memset(helper+62,255,2);
    fast_run_script(script,FAST_FUNCTION_AISCRIPT,helper);
    if (helper[192]!=1) exit(107);
    fprintf(trace,"PASS missing door returns companion to follow\n"); fflush(trace);
    helper[192]=1;
    fast_run_script(script,FAST_FUNCTION_AISCRIPT,helper);
    float actual[2];
    memcpy(actual,helper+12,8);
    fprintf(trace,"heart delta=(%.2f,%.2f)\n",actual[0]-point[0],actual[1]-point[1]); fflush(trace);
    if (fabsf(actual[0]-point[0])>0.05f || fabsf(actual[1]-point[1])>0.05f) exit(108);
    fprintf(trace,"PASS injured follower targets nearby heart\n"); fflush(trace);
}
