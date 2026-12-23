// Diagnostic only. Execute compiled WHISCORE.RUN with a guarded CONFIG data copy.
enum { QA_HS_PREFIX=384, QA_HS_ROWS=100, QA_HS_ROW=20, QA_HS_SIZE=2384, QA_HS_PAD=32 };
static intptr_t qa_hs_call(unsigned char *run,const char *name,int count,intptr_t *args) {
    int header=src_find_function_entry(run,(char*)name);
    if(!header)exit(871);
    unsigned int off=sdf_read_unsigned_short(run+header);
    if(!off)exit(872);
    run_script(run+off,run,count,args,0,NULL);
    return return_int;
}
static void qa_hs_fill(unsigned char *buf) {
    memset(buf,0xa7,QA_HS_SIZE+2*QA_HS_PAD);
    unsigned char *rows=buf+QA_HS_PAD+QA_HS_PREFIX;
    memset(rows,0,QA_HS_ROWS*QA_HS_ROW);
    for(int i=0;i<QA_HS_ROWS;i++) {
        unsigned char *rec=rows+i*QA_HS_ROW;
        snprintf((char*)rec,16,"QA Row %02d",i);
        int score=1000-i;
        rec[16]=score>>8;rec[17]=score&255;rec[18]=0;rec[19]=i&31;
    }
}
static void qa_hs_record(unsigned char *rec,unsigned char *actor,int score) {
    memset(rec,0,QA_HS_ROW);
    for(int i=0;i<15 && actor[144+i];i++)rec[i]=actor[144+i];
    rec[16]=score>>8;rec[17]=score&255;rec[18]=actor[204];
    for(int i=0;i<5;i++)if(actor[89+i]==255)rec[19]|=1<<i;
    rec[19]|=actor[240]&128;
}
static void qa_highscore(FILE *log,int id) {
    unsigned char *config=sdf_find_filetype("CONFIG",SDF_FILE_IS_DAT);
    unsigned char *runidx=sdf_find_filetype("WHISCORE",SDF_FILE_IS_RUN);
    if(!config || !runidx || (sdf_read_unsigned_int(config+4)&0xffffff)!=QA_HS_SIZE)exit(873);
    unsigned char *actual=sdf_index_get_data(config),*run=sdf_index_get_data(runidx),*actor=main_character_data[id];
    unsigned char *saved_object=current_object_data;
    unsigned char guarded[QA_HS_SIZE+2*QA_HS_PAD],expected[sizeof guarded];
    unsigned char *rows=guarded+QA_HS_PAD+QA_HS_PREFIX,*want=expected+QA_HS_PAD+QA_HS_PREFIX;
    sdf_index_set_data(config,guarded+QA_HS_PAD);
    current_object_data=actor;
    // Every possible row is covered; comparison includes unchanged configuration bytes and guards.
    for(int i=0;i<QA_HS_ROWS;i++) {
        qa_hs_fill(guarded); memcpy(expected,guarded,sizeof guarded);
        memmove(want+i*QA_HS_ROW,want+(i+1)*QA_HS_ROW,(QA_HS_ROWS-i-1)*QA_HS_ROW);
        memset(want+(QA_HS_ROWS-1)*QA_HS_ROW,0,QA_HS_ROW);
        want[(QA_HS_ROWS-1)*QA_HS_ROW+18]=255;
        intptr_t del[]={i};
        qa_hs_call(run,"DELETEENTRY",1,del);
        if(memcmp(guarded,expected,sizeof guarded)) {fprintf(log,"HISCORE delete row %d diverged\n",i);fflush(log);exit(874);}
        qa_hs_fill(guarded);memcpy(expected,guarded,sizeof guarded);
        memmove(want+(i+1)*QA_HS_ROW,want+i*QA_HS_ROW,(QA_HS_ROWS-i-1)*QA_HS_ROW);
        qa_hs_record(want+i*QA_HS_ROW,actor,555);
        intptr_t ins[]={(intptr_t)actor,555,i};
        qa_hs_call(run,"INSERTENTRY",3,ins);
        if(memcmp(guarded,expected,sizeof guarded)){fprintf(log,"HISCORE insert row %d diverged\n",i);fflush(log);exit(875);}
    }
    // Invalid indices and undersized files cannot write.
    qa_hs_fill(guarded);memcpy(expected,guarded,sizeof guarded);
    for(int i=-1;i<=100;i+=101){
        intptr_t del[]={i},ins[]={(intptr_t)actor,1,i};
        qa_hs_call(run,"DELETEENTRY",1,del);qa_hs_call(run,"INSERTENTRY",3,ins);
    }
    if(memcmp(guarded,expected,sizeof guarded))exit(876);
    unsigned int sizefield=sdf_read_unsigned_int(config+4);
    sdf_write_unsigned_int(config+4,(sizefield&0xff000000)|(QA_HS_SIZE-1));
    intptr_t del[]={0},ins[]={(intptr_t)actor,1,0},add[]={id};
    qa_hs_call(run,"DELETEENTRY",1,del);qa_hs_call(run,"INSERTENTRY",3,ins);qa_hs_call(run,"ADDCHARACTER",1,add);
    sdf_write_unsigned_int(config+4,sizefield);
    if(memcmp(guarded,expected,sizeof guarded))exit(877);
    // Real ranking path: duplicate at middle and a new score that belongs at the front.
    unsigned char previous_name[16],previous_virtue[5];unsigned short prior_exp,prior_cash;
    memcpy(previous_name,actor+144,16);memcpy(previous_virtue,actor+89,5);
    memcpy(&prior_exp,actor+70,2);memcpy(&prior_cash,actor+188,2);
    memset(actor+144,0,16);memcpy(actor+144,"QA Duplicate",12);
    memset(actor+89,0,5);
    unsigned short xp=2000,coins=0;memcpy(actor+70,&xp,2);memcpy(actor+188,&coins,2);
    qa_hs_fill(guarded);memset(rows+50*QA_HS_ROW,0,16);memcpy(rows+50*QA_HS_ROW,"QA Duplicate",12);
    memcpy(expected,guarded,sizeof guarded);
    memmove(want+QA_HS_ROW,want,50*QA_HS_ROW);
    qa_hs_record(want,actor,2000);
    qa_hs_call(run,"ADDCHARACTER",1,add);
    if(memcmp(guarded,expected,sizeof guarded))exit(878);
    // A non-qualifying, different character leaves all 100 entries unchanged.
    memset(actor+144,0,16);memcpy(actor+144,"QA Too Low",10);
    xp=1;memcpy(actor+70,&xp,2);
    qa_hs_call(run,"ADDCHARACTER",1,add);
    if(memcmp(guarded,expected,sizeof guarded))exit(879);
    memcpy(actor+144,previous_name,16);memcpy(actor+89,previous_virtue,5);
    memcpy(actor+70,&prior_exp,2);memcpy(actor+188,&prior_cash,2);
    sdf_index_set_data(config,actual);current_object_data=saved_object;
    fprintf(log,"PASS highscore all 100 insert/delete positions, duplicate ranking, invalid indices, short config and untouched guards\n");fflush(log);
}
