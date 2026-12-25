static void sf_catalog_file(unsigned char *p,char *name){
    unsigned char kind=0;strcpy(name,"-");if(!p)return;
    unsigned char *entry=sdf_find_index_by_data(p);if(entry)sdf_get_filename(entry,name,&kind);
}
static void sf_catalog_registry(const char *path){
    FILE *f=fopen(path,"w");if(!f)sf_fail("registry output",path);
    unsigned char *old=current_object_data;
    memset(main_character_data[0],0,CHARACTER_SIZE);
    main_character_on[0]=TRUE;main_character_script_start[0]=sf_find("CPLAYER",SDF_FILE_IS_RUN);
    current_object_data=main_character_data[0];
    for(unsigned i=0;i<MAX_ITEM_TYPE;i++)if(item_type_script[i]){
        char script[16],icon[16],overlay[16],name[256];
        sf_catalog_file(item_type_script[i],script);sf_catalog_file(item_type_icon[i],icon);sf_catalog_file(item_type_overlay[i],overlay);
        global_item_index=i;current_object_data=main_character_data[0];
        item_get_type_name(i);snprintf(name,sizeof name,"%s",NAME_STRING);
        for(int k=0;name[k];k++)if(name[k]=='\t'||name[k]=='\r'||name[k]=='\n')name[k]=' ';
        memset(global_defense_rating,0,sizeof global_defense_rating);
        if(item_type_flags[i]&(2|8|16|32)){
            global_item_index=i;fast_run_script(item_type_script[i],FAST_FUNCTION_DEFENSERATING,main_character_data[0]);
        }
        fprintf(f,"%u\t%u\t%s\t%s\t%s\t%d\t%u\t%u\t%u\t%u\t%u\t%u\t%s",i,item_type_family[i],script,icon,overlay,item_type_price[i],item_type_flags[i],item_type_str[i],item_type_dex[i],item_type_int[i],item_type_mana[i],item_type_ammo[i],name);
        for(int k=0;k<7;k++)fprintf(f,"\t%d",(int)global_defense_rating[k]);fputc('\n',f);
    }
    main_character_on[0]=FALSE;current_object_data=old;fclose(f);
}
