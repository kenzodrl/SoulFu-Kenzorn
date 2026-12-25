static const char *kz_qa_sfx28_names[28]={"CNTWALK","CNTATK","CNTHURT","CNTDEAD","DRGFLY","DRGDASH","DRGHURT","DRGDEAD","MONKALRT","MONKATK","MONKHURT","MONKDEAD","TATUCURL","TATUROLL","TATUATK","TATUDEAD","JGALERT","JGBITE","JGHURT","JGDEAD","PLNTWARN","PLNTBITE","PLNTHURT","PLNTDEAD","GLMSTEP","GLMATK","GLMHURT","GLMDEAD"};
static unsigned kz_qa_sfx28_hits[28],kz_qa_sfx28_last[28],kz_qa_sfx28_bad;
static void kz_qa_sfx28_record(unsigned char *raw){
 for(int i=0;i<28;i++){
    unsigned char *e=sdf_find_filetype((char*)kz_qa_sfx28_names[i],SDF_FILE_IS_RAW);
    if(!e||sdf_index_get_data(e)!=raw)continue;
    if(kz_qa_sfx28_hits[i]&&kz_qa_sfx28_last[i]==main_game_frame)kz_qa_sfx28_bad++;
    kz_qa_sfx28_hits[i]++;kz_qa_sfx28_last[i]=main_game_frame;
    break;
 }
}
