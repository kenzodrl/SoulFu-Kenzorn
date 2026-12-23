// Diagnostic only: inspect the eight residents in the actual loaded city.
static void qa_town_npcs(FILE *log) {
    unsigned char *idx=sdf_find_filetype("CVILLAGE",SDF_FILE_IS_RUN);
    if(!idx || map_current_room!=0)exit(891);
    unsigned char *run=sdf_index_get_data(idx);
    int count=0,roles=0,walked=0;
    for(int i=0;i<MAX_CHARACTER;i++) {
        if(!main_character_on[i] || main_character_script_start[i]!=run)continue;
        unsigned char *n=main_character_data[i];
        int role=n[240]>>5;
        if(roles&(1<<role))exit(892);
        roles|=1<<role;count++;
        if(n[78]!=0 || n[82]==0 || !(kz_word(n+60)&CHAR_NO_COLLISION) ||
           !kz_word(n+170) || kz_word(n+210) || kz_word(n+188) || n[190])exit(893);
        float x,y,z;memcpy(&x,n,4);memcpy(&y,n+4,4);memcpy(&z,n+8,4);
        float hx=(((n[218]<<8)|n[219])-2048)/16.f;
        float hy=(((n[220]<<8)|n[221])-2048)/16.f;
        float dx=x-hx,dy=y-hy,d2=dx*dx+dy*dy;
        if(!isfinite(d2) || d2>64.f || z < -2.f)exit(894);
        if(role!=1 && d2>.12f)walked++;
        if(role==1 && d2>2.f)exit(895);
        fprintf(log,"RESIDENT role=%d x=%.2f y=%.2f fromhome=%.2f action=%d\n",role,x,y,sqrtf(d2),n[65]);
    }
    if(count!=8 || roles!=255 || walked<2) { fprintf(log,"RESIDENTS count=%d rolemask=%d walking=%d\n",count,roles,walked);fflush(log);exit(896);}
    fprintf(log,"PASS eight town residents, neutral and protected, bounded motion %d\n",walked);fflush(log);
}
