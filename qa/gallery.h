// A separate, disposable G'nome session for checking actual renderer bindings.
// Only the probe sees these poses, camera distances and actor placements.
// During vehicle portraits the invisible hero is only a camera target.
// Suppress its cartoon outline in the probe, leaving the vehicle untouched.
static int qa_portrait_anchor=-1;
static void qa_model_slot(FILE *trace,unsigned char *a,int offset,const char *key) {
    unsigned char tag[9]={0};
    memcpy(tag,key,strlen(key));
    unsigned char *want=kz_lookup(tag,SDF_FILE_IS_RDY);
    unsigned char *actual=model_slot_get_ptr(a+offset);
    fprintf(trace,"FIT %s slot=%d match=%d\n",key,offset,want && actual==want);
    fflush(trace);
    if(!want || actual!=want) exit(361);
}
static int qa_gallery(FILE *trace,int id) {
    static int index=0,count=0;
    static unsigned char *machine;
    static const char *hats[]={"KZMAGNET","KZDOWSER","KZMONO","KZSMITH","KZGUARD","KZCROWN"};
    static const char *weapons[]={"KZPISTOL","KZFIRE","KZSNIPER","KZBAZOOK","KZSNIPER","KZPISTOL"};
    static const int hands[]={8,33,132,133,132,8};
    static const char *vehicles[]={"CTANKE","CTANKE","CCOPTER","CKART"};
    static const char *poses[]={"collector","dowser","sights","smith","guardian","crown","siege","recon","skiff","boar"};
    unsigned char *hero=main_character_data[id];
    if(hero[204]!=3) exit(360);
    if(!count){
        hero[73]=10;hero[88]=50;hero[94]=252;
        hero[95]=index<6?(index+1)*4:0;
        hero[242]=0;hero[243]=index<6?hands[index]:0;
        hero[65]=hero[66]=ACTION_STAND;
        fast_run_script(main_character_script_start[id],FAST_FUNCTION_MODELSETUP,hero);
        if(index>=6){
            float pos[3];memcpy(pos,hero,12);
            unsigned char *entry=sdf_find_filetype((char*)vehicles[index-6],SDF_FILE_IS_RUN);
            if(!entry) exit(362);
            global_spawn_team=TEAM_GOOD;global_spawn_owner=id;
            global_spawn_subtype=(index==7 || index==9)?128:0;
            machine=obj_spawn(CHARACTER,pos[0],pos[1],pos[2],sdf_index_get_data(entry),MAX_CHARACTER);
            if(!machine) exit(363);
            machine[166]=100;machine[167]=0;hero[166]=100;hero[167]=0;
            machine[207]=14;machine[169]=0;
        }
    }
    static const unsigned short headings[]={22400,21300,25300,23400,23900,22200,4100,5600,3750,4700};
    mouse_x=14; mouse_y=16;
    qa_portrait_anchor=machine?id:-1;
    int alternate=count>=9;
    unsigned short heading=alternate?(index<6?13800:19200):headings[index];
    memcpy(hero+56,&heading,2);
    if(machine){memcpy(machine+56,&heading,2);hero[79]=0;}
    camera_rotation_xy[0]=index<6?0:4800;
    camera_rotation_xy[1]=index<6?(alternate?2900:3950):(alternate?3400:5050);
    camera_distance=camera_to_distance=index<6?9.1f:16.0f;
    if(++count!=9 && count!=18) return 0;
    char path[48];
    snprintf(path,sizeof path,"forge-%s%s.bmp",poses[index],alternate?"-alt":"");
    qa_image(path);
    if(!alternate) {
        fprintf(trace,"PASS capture %s\n",poses[index]);fflush(trace);
        return 0;
    }
    if(index<6) {
        qa_model_slot(trace,hero,424,hats[index]);
        qa_model_slot(trace,hero,MODEL_RIGHT_FILE,weapons[index]);
        if(index==1) qa_model_slot(trace,hero,568,"KZFLASK");
    } else if(index<8) {
        qa_model_slot(trace,machine,256,"KZBOILER");
        qa_model_slot(trace,machine,472,index==6?"KZSIEGE":"KZRECON");
    } else if(index==8) {
        qa_model_slot(trace,machine,256,"KZSKIFF");
    } else {
        qa_model_slot(trace,machine,304,"KZBOAR");
        qa_model_slot(trace,machine,352,"KZSTEAM");
        unsigned char *turret=kz_lookup((const KzByte*)"CMINIGON",SDF_FILE_IS_RUN);
        int found=0;
        for(int i=0;i<MAX_CHARACTER;i++) {
            if(main_character_on[i] && main_character_script_start[i]==turret){
                qa_model_slot(trace,main_character_data[i],256,"KZBOLT");
                found++;
            }
        }
        if(!found) exit(364);
    }
    fprintf(trace,"PASS reverse %s\n",poses[index]);fflush(trace);
    qa_portrait_anchor=-1;
    if(machine){obj_destroy(machine);machine=NULL;}
    count=0;
    return ++index==10;
}
