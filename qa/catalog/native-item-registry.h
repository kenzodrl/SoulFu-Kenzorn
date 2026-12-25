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

static void sf_catalog_model(int id,const char *path){
    if(id<0||id>=MAX_ITEM_TYPE||!item_type_script[id])sf_fail("item model ID",path);
    // Actual game character spawn and pose. No detached skeleton pieces.
    for(unsigned j=0;j<MAX_CHARACTER;j++)if(main_character_on[j])obj_destroy(main_character_data[j]);
    for(unsigned j=0;j<MAX_PARTICLE;j++)main_particle_on[j]=FALSE;
    sf_hazard_origin_x=sf_hazard_origin_y=0;
    unsigned char *a=sf_hazard_actor("CPLAYER",TEAM_GOOD,0,0,0);
    a[204]=(id==8||id==33||id==132||id==133)?3:0;a[73]=12;a[86]=a[87]=a[88]=50;a[83]=30;
    for(int i=242;i<=248;i++)kz_item_set(a,i,0);
    int flags=item_type_flags[id],slot=(flags&8)?246:(flags&16)?247:(flags&32)?248:(flags&2)?242:(flags&(1|128))?243:0;
    if(id==10){slot=242;kz_item_set(a,slot,56);kz_item_set(a,224,10);}else{if(!slot)sf_fail("not native equipment",path);kz_item_set(a,slot,id);}
    fast_run_script(main_character_script_start[sf_hazard_index(a)],FAST_FUNCTION_MODELSETUP,a);
    sf_hazard_pose(a,0,0);sf_guardian_facing(a,32768);character_bone_frame_all();
    sf_tick(2);sf_hazard_pose(a,0,0);sf_guardian_facing(a,32768);character_bone_frame_all();
    float z=room_heightmap_height(roombuffer,0,0),height=*(float*)(a+0);(void)height;
    sf_eye[0]=-3.6f;sf_eye[1]=-8.8f;sf_eye[2]=z+5.0f;
    sf_eye_target[0]=0;sf_eye_target[1]=0;sf_eye_target[2]=z+2.25f;
    if(id==10){sf_eye[0]=6.5f;sf_eye[1]=8.0f;}
    sf_view(path);
}
