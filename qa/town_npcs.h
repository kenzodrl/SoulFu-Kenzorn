// Diagnostic only: inspect the authored eight residents in the actual loaded city.
static void qa_town_npcs(FILE *log) {
    const char *names[]={"CNKGRDN","CNKSMTH","CNKMARK","CNKELF","CNKELDR","CNKFARM","CNKTRAV","CNKGRDS"};
    const int moving[]={1,0,0,0,1,1,1,1};
    // Maximum authored excursion per resident, with a one-foot movement allowance.
    const float extent[]={9.f,1.5f,1.5f,1.5f,9.f,6.f,8.f,4.7f};
    unsigned char *runs[8];
    unsigned char *old=sdf_find_filetype("CVILLAGE",SDF_FILE_IS_RUN);
    if(!old || map_current_room!=0)exit(891);
    old=sdf_index_get_data(old);
    for(int r=0;r<8;r++) {
        unsigned char *idx=sdf_find_filetype((char*)names[r],SDF_FILE_IS_RUN);
        if(!idx)exit(891);
        runs[r]=sdf_index_get_data(idx);
    }
    int count=0,roles=0,walked=0;
    for(int i=0;i<MAX_CHARACTER;i++) {
        if(!main_character_on[i])continue;
        if(main_character_script_start[i]==old)exit(892);
        int role=-1;
        for(int r=0;r<8;r++)if(main_character_script_start[i]==runs[r])role=r;
        if(role<0)continue;
        unsigned char *n=main_character_data[i];
        if(roles&(1<<role))exit(892);
        roles|=1<<role;count++;
        if(n[78]!=0 || n[82]==0 || !(kz_word(n+60)&CHAR_NO_COLLISION) ||
           !kz_word(n+170) || kz_word(n+210) || kz_word(n+188) || n[190] ||
           kz_word(n+76)!=65535 || !n[193])exit(893);
        float x,y,z;memcpy(&x,n,4);memcpy(&y,n+4,4);memcpy(&z,n+8,4);
        float hx=(((n[218]<<8)|n[219])-32768)/128.f;
        float hy=(((n[220]<<8)|n[221])-32768)/128.f;
        float dx=x-hx,dy=y-hy,d2=dx*dx+dy*dy;
        fprintf(log,"RESIDENT %s x=%.2f y=%.2f fromhome=%.2f action=%d\n",names[role],x,y,sqrtf(d2),n[65]);fflush(log);
        if(!isfinite(d2) || d2>extent[role]*extent[role] || z < -2.f)exit(894);
        if(moving[role] && d2>.12f)walked++;
        if(!moving[role] && d2>2.f)exit(895);
    }
    if(count!=8 || roles!=255 || walked<2) { fprintf(log,"RESIDENTS count=%d rolemask=%d walking=%d\n",count,roles,walked);fflush(log);exit(896);}
    fprintf(log,"PASS eight authored town residents, neutral and protected, bounded routines %d\n",walked);fflush(log);
}
