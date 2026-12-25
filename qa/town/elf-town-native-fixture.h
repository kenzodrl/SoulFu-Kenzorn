/* Disposable QA for authored Elf city: actual MAPGEN, CDOOR, PSHOP, native
 * status window refresh and IconSwap; no synthetic shop data or code. */
static int sf_city_property(const char *name){
    for(int i=0;i<obj_num_property;i++){
        int match=1;
        for(int j=0;j<8;j++){
            unsigned char a=property_token[i][j],b=name[j];
            if(a>='a'&&a<='z')a-=32;if(b>='a'&&b<='z')b-=32;
            if(a!=b){match=0;break;}if(!a)break;
        }
        if(match)return property_offset[i];
    }
    sf_fail("native property missing",name);return 0;
}
static unsigned char *sf_city_panel[4];
static unsigned char *sf_city_shop[4];
static const int sf_city_stock[4][6]={{34,35,124,131,46,47},{56,10,48,136,144,152},{64,84,104,68,88,108},{232,233,235,236,237,239}};
static const float sf_city_camera[4][3]={{-33.75f,-1.8f,1.85f},{-29.7f,19.5f,4.f},{28.05f,1.f,2.352f},{25.05f,26.6f,6.75f}};
static void sf_city_ui(void){
    drawing_world=FALSE;glLoadMatrixf(window_camera_matrix);
    display_zbuffer_off();display_texture_on();display_blend_trans();display_cull_on();
    promotion_count=0;kz_nav_begin();kz_split_windows_begin();
    for(int i=0;i<main_used_window_count;i++){
        int j=main_window_order[i];main_window_poof_count=0;window3d_order=MAX_WINDOW-(unsigned char)i;
        kz_nav_enter_window(main_window_data[j]);kz_split_window_in(j);
        kz_nav_scale_in(main_window_script_start[j]);
        fast_run_script(main_window_script_start[j],FAST_FUNCTION_REFRESH,main_window_data[j]);
        kz_nav_scale_out();kz_split_window_out();i-=main_window_poof_count;
    }
    for(int i=0;i<promotion_count;i++)promote_window(promotion_buffer[i]);
    kz_nav_end();kz_split_finish_drag(kz_item_get);
}
static void sf_city_windows(int party){
    while(main_used_window_count)obj_destroy(main_window_data[main_window_order[0]]);
    for(int n=0;n<party;n++){
        sf_city_panel[n]=obj_spawn(WINDOW,65.f+n*76.f,15.f,(float)n,sf_find("WSTATUS",SDF_FILE_IS_RUN),MAX_WINDOW);
        if(!sf_city_panel[n])sf_fail("native WSTATUS spawn failed","elf city");
        player_device_inventory_toggle[n]=FALSE;
    }
}
static void sf_city_collect(FILE *f,int party){
    memset(sf_city_shop,0,sizeof sf_city_shop);
    int npc=0,elf=0,druid=0,guards=0;
    unsigned char *shoprun=sf_find("PSHOP",SDF_FILE_IS_RUN);
    int particle_count=0;
    for(int i=0;i<MAX_PARTICLE;i++)if(main_particle_on[i]){
        particle_count++;
        if(main_particle_script_start[i]!=shoprun)continue;
        unsigned char *p=main_particle_data[i];int kind=p[75];
        if(kind<0||kind>3||sf_city_shop[kind])sf_fail("duplicate/foreign forest shop id","elf city");
        sf_city_shop[kind]=p;float *v=(float*)p;
        float floor=room_heightmap_height(roombuffer,v[0],v[1]);
        fprintf(f,"shop %d world %.3f %.3f z %.3f floor %.3f flags %u\n",kind,v[0],v[1],v[2],floor,kz_tame_u16(p+60));fflush(f);
        if(fabsf(v[2]-floor)>1.0f||floor<room_water_level-.1f||floor>17.f)sf_fail("shop marker not on supported doorway floor","elf city");
    }
    fprintf(f,"active native particles %d, PSHOP script pointer %p\n",particle_count,(void*)shoprun);fflush(f);
    for(int n=0;n<4;n++)if(!sf_city_shop[n])sf_fail("mandatory shop marker missing","elf city");
    unsigned char *player=sf_find("PLAYER",SDF_FILE_IS_RDY);
    for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&!strncmp((const char*)main_character_script_name[i],"CELFRES",8)){
        unsigned char *p=main_character_data[i];float *v=(float*)p;
        int role=p[223];float floor=room_heightmap_height(roombuffer,v[0],v[1]);
        if(p[78]!=TEAM_NEUTRAL||p[82]!=255||!(kz_tame_u16(p+60)&CHAR_NO_COLLISION)||
           model_slot_get_ptr(p+MODEL_BASE_FILE)!=player||fabsf(v[2]-floor)>1.0f||floor>17.f||floor<room_water_level-.1f)
           sf_fail("native elf/druid resident ground, role or model failed","elf city");
        if(p[204]==4)elf++;else if(p[204]==8)druid++;else sf_fail("wrong native citizen class","elf city");
        if(role==7)guards++;
        float closest=1000;for(int k=0;k<4;k++){float *q=(float*)sf_city_shop[k];closest=fminf(closest,hypotf(v[0]-q[0],v[1]-q[1]));}
        if(closest<2.7f)sf_fail("resident blocking shop door","elf city");
        fprintf(f,"citizen %d role %d class %u position %.3f %.3f floor %.3f z %.3f nearest shop %.3f\n",npc,role,p[204],v[0],v[1],floor,v[2],closest);
        npc++;
    }
    if(npc!=11||elf!=8||druid!=3||guards!=2)sf_fail("wrong authored citizen diversity","elf city");
    fprintf(f,"PASS %d local heroes, 4 unique native ground-level stores, 11 neutral humans (%d Elf/%d Druid), 2 guards\n",party,elf,druid);fflush(f);
}
static void sf_city_photo(const char *prefix,int kind,int ui){
    char path[1200];snprintf(path,sizeof path,"%s-shop%d-%s",prefix,kind,ui?"menu":"door");
    float x=sf_city_camera[kind][0],y=sf_city_camera[kind][1],z=sf_city_camera[kind][2];
    sf_eye[0]=x+2;sf_eye[1]=y-8;sf_eye[2]=z+8;
    sf_eye_target[0]=x;sf_eye_target[1]=y+.7f;sf_eye_target[2]=z+4.3f;
    sf_city_show_ui=ui;sf_view(path);sf_city_show_ui=0;
}
static void sf_city_routines(FILE *f,const char *prefix,int capture){
    float x[MAX_CHARACTER],y[MAX_CHARACTER],m[MAX_CHARACTER]={0};int ro[MAX_CHARACTER],is[MAX_CHARACTER]={0};
    for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i]&&!strncmp((const char*)main_character_script_name[i],"CELFRES",8)){
        is[i]=1;x[i]=((float*)main_character_data[i])[0];y[i]=((float*)main_character_data[i])[1];ro[i]=main_character_data[i][223];
    }
    int archer=0,work=0,arrows=0;
    for(int t=0;t<360;t++){
        sf_tick(1);
        for(int i=0;i<MAX_CHARACTER;i++)if(is[i]){
            unsigned char *p=main_character_data[i];if(!main_character_on[i]||p[78]!=TEAM_NEUTRAL||p[82]!=255||p[218]!=0)sf_fail("resident lost after routine","elf city");
            float *v=(float*)p;float floor=room_heightmap_height(roombuffer,v[0],v[1]);
            if(fabsf(v[2]-floor)>1.5f||floor<room_water_level-.1f||floor>18.f){fprintf(f,"unsupported role%d at t%d action%d z%.2f floor%.2f water%.2f world%.2f,%.2f home%.2f,%.2f\n",ro[i],t,p[65],v[2],floor,room_water_level,v[0],v[1],x[i],y[i]);fflush(f);sf_fail("resident routine left supported floor","elf city");}
            m[i]=fmaxf(m[i],hypotf(v[0]-x[i],v[1]-y[i]));
            if(t%60==0&&ro[i]!=7&&ro[i]!=5)fprintf(f,"ambient frame%d role%d ai timer=%u act=%u dact=%u xyz=%.2f,%.2f\n",t,ro[i],*(unsigned short*)(p+176),p[65],p[66],v[0],v[1]);
            if(ro[i]==1&&p[65]==27 /* SSC ACTION_BOW_LEFT, C uses native action index */)archer++;
            if((ro[i]==0&&p[65]==36)||(ro[i]==3&&p[65]==ACTION_THRUST_RIGHT)||(ro[i]==4&&p[65]==33))work++;
        }
        arrows+=sf_hazard_particles("PARROW");
        if(capture&&(t==24||t==40||t==80||t==150||t==240)){
            char p[1200];snprintf(p,sizeof p,"%s-npc-archer-%03d",prefix,t);
            sf_eye[0]=-31;sf_eye[1]=15.0f;sf_eye[2]=10.5f;sf_eye_target[0]=-36.2f;sf_eye_target[1]=18.7f;sf_eye_target[2]=6.2f;
            sf_view(p);
        }
    }
    int moving=0,still=0;
    for(int i=0;i<MAX_CHARACTER;i++)if(is[i]){
        if(ro[i]==7||ro[i]==5){if(m[i]>.2f)sf_fail("guard or reader moved from fixed post","elf city");still++;}
        else if(m[i]>.32f)moving++;
        fprintf(f,"role %d routine travel %.3f\n",ro[i],m[i]);
    }
    fprintf(f,"ambient counters archer=%d work=%d arrows=%d moving=%d still=%d\n",archer,work,arrows,moving,still);fflush(f);
    if(archer<10||work<10||arrows||moving<4||still!=3)sf_fail("native ambient activity missing or emitted gameplay projectiles","elf city");
    fprintf(f,"PASS grounded routines 360 ticks; %d walkers, %d fixed guard/reader, %d bow frames and %d work frames, 0 projectile attack\n",moving,still,archer,work);fflush(f);
    if(capture){
        char p[1200];snprintf(p,sizeof p,"%s-city-overview",prefix);sf_eye[0]=0;sf_eye[1]=-100;sf_eye[2]=87;sf_eye_target[0]=0;sf_eye_target[1]=4;sf_eye_target[2]=5;sf_view(p);
        snprintf(p,sizeof p,"%s-npc-market",prefix);sf_eye[0]=-34;sf_eye[1]=-14;sf_eye[2]=10;sf_eye_target[0]=-35;sf_eye_target[1]=-1;sf_eye_target[2]=3;sf_view(p);
        snprintf(p,sizeof p,"%s-npc-sanctuary",prefix);sf_eye[0]=24;sf_eye[1]=12;sf_eye[2]=16;sf_eye_target[0]=25;sf_eye_target[1]=26;sf_eye_target[2]=8;sf_view(p);
    }
}
static void sf_city_away(int party){
    for(int n=0;n<party;n++)sf_core_pose(sf_core_hero(n),(float)n*1.25f,0.f);
    sf_tick(4);sf_city_ui();
}
static void sf_city_trial(int party,int capture,const char *prefix){
    char path[1200];snprintf(path,sizeof path,"%s-report.txt",prefix);FILE *f=fopen(path,"w");if(!f)sf_fail("town report",path);
    master_music_volume=0;
    sf_campaign_party(party);sf_campaign_setup(142,"MAPGEN");
    int city=sf_campaign_id("ELFTWN0"),sewer=sf_campaign_id("SEWERST0");
    sf_core_clear();intptr_t args[1]={sewer};sf_core_call("MAPGEN","SETCURRENTROOM",NULL,1,args);
    sf_turn=kz_tame_u16(map_room_data[sewer]+8)*(2.f*PI/65536.f);
    sf_campaign_spawn_players(party);sf_campaign_step(city,TRUE,f);
    if(map_last_town_room!=city)sf_fail("native last town","elf city");
    {int total=0,shops=0;unsigned char *p=sf_find("PSHOP",SDF_FILE_IS_RUN);for(int i=0;i<MAX_PARTICLE;i++)if(main_particle_on[i]){total++;if(main_particle_script_start[i]==p)shops++;}fprintf(f,"arrival before native tick: particles=%d shops=%d\n",total,shops);fflush(f);}
    sf_tick(3);sf_city_collect(f,party);
    sf_city_windows(party);sf_city_away(party);
    int shopon=sf_city_property("STAT05L"),gem3=sf_city_property("STAT01H");
    int code=sf_city_property("STAT08L"),money=sf_city_property("MONEY");
    for(int batch=0;batch<4;batch+=party){
        sf_city_away(party);
        for(int n=0;n<party;n++){
            if(sf_city_panel[n][shopon]||sf_city_panel[n][gem3])sf_fail("shop failed close on departure","elf city");
            int k=(batch+n)%4;float *p=(float*)sf_city_shop[k];
            sf_core_pose(sf_core_hero(n),p[0],p[1]);
        }
        sf_tick(5);sf_city_ui();
        for(int n=0;n<party;n++){
            int k=(batch+n)%4;unsigned char *w=sf_city_panel[n];
            if(!w[shopon]||w[gem3]||w[code]!=(unsigned)(k+1))sf_fail("shop auto-opened or wrong native merchant ID","elf city");
            for(int j=0;j<6;j++)if(kz_item_get(w,140+j)!=sf_city_stock[k][j])sf_fail("wrong local stock","elf city");
            fprintf(f,"player %d shop %d approach: stock ready / menu CLOSED\n",n,k);fflush(f);
            if(capture)sf_city_photo(prefix,k,0);
        }
        player_device_inventory_toggle[0]=TRUE;sf_city_ui();player_device_inventory_toggle[0]=FALSE;
        if(!sf_city_panel[0][gem3])sf_fail("native START did not open intended shop","elf city");
        for(int n=1;n<party;n++)if(sf_city_panel[n][gem3])sf_fail("START leaked to another player","elf city");
        for(int n=1;n<party;n++)player_device_inventory_toggle[n]=TRUE;
        sf_city_ui();for(int n=1;n<party;n++)player_device_inventory_toggle[n]=FALSE;
        for(int n=0;n<party;n++){
            int k=(batch+n)%4;unsigned char *w=sf_city_panel[n],*h=sf_core_hero(n);
            if(!w[gem3])sf_fail("independent native START missing","elf city");
            if(capture)sf_city_photo(prefix,k,1);
            if(k<2){
                unsigned char a=h[94],b=h[95],keys=h[90];
                intptr_t req[3]={(intptr_t)h,k+1,TRUE};sf_core_call("WSTATUS","KZREQUEST",w,3,req);
                if(h[94]!=a||h[95]!=b||h[90]!=keys)sf_fail("Castle merchant quest leaked into forest","elf city");
            }
            kz_item_set(h,224,0);kz_tame_put16(h+money,600);
            int item=sf_city_stock[k][0],price=item_type_price[item];
            intptr_t buy[2]={140,224};
            sf_core_call("WSTATUS","ICONSWAP",w,2,buy);
            if(kz_item_get(h,224)!=item||kz_tame_u16(h+money)!=600-price)sf_fail("native buy transaction failed","elf city");
            intptr_t sell[2]={224,140};sf_core_call("WSTATUS","ICONSWAP",w,2,sell);
            if(kz_item_get(h,224)!=0||kz_tame_u16(h+money)!=600-price+(price>>1))
                sf_fail("native sell transaction failed","elf city");
            fprintf(f,"PASS player %d shop %d START opens / native buy item %d at %d / sell at half / no Castle quest\n",n,k,item,price);fflush(f);
        }
        for(int n=0;n<party;n++)player_device_inventory_toggle[n]=TRUE;
        sf_city_ui();for(int n=0;n<party;n++)player_device_inventory_toggle[n]=FALSE;
        for(int n=0;n<party;n++)if(sf_city_panel[n][gem3])sf_fail("native START did not close shop","elf city");
    }
    sf_city_away(party);
    for(int n=0;n<party;n++)if(sf_city_panel[n][shopon])sf_fail("native shop stayed active outside entrance","elf city");
    sf_campaign_step(sewer,TRUE,f);sf_campaign_step(city,TRUE,f);
    sf_tick(3);sf_city_collect(f,party);
    if(map_last_town_room!=city)sf_fail("city last-town changed","elf city");
    fprintf(f,"PASS unmodified incoming CDOOR and return; 4 stores and 11 citizens restore on reentry; no auto panel\n");if(capture)sf_city_routines(f,prefix,1);
    fclose(f);
}
static void sf_city_old(const char *prefix){
    char path[1200];snprintf(path,sizeof path,"%s-report.txt",prefix);FILE *f=fopen(path,"w");if(!f)sf_fail("old shop report",path);
    sf_campaign_party(1);sf_campaign_setup(142,"MAPGEN");sf_core_clear();
    int castle=sf_campaign_id("TOWN000");intptr_t castlearg[1]={castle};sf_core_call("MAPGEN","SETCURRENTROOM",NULL,1,castlearg);
    sf_campaign_spawn_players(1);
    fprintf(f,"old stock campaign current=%d castle=%d\n",map_current_room,castle);fflush(f);
    sf_city_windows(1);unsigned char *w=sf_city_panel[0];int on=sf_city_property("STAT05L");
    const int base[5][6]={{34,35,124,131,46,47},{56,10,48,136,144,152},{64,84,104,68,88,108},{232,236,237,239,241,240},{60,10,48,192,200,216}};
    for(int k=0;k<5;k++){
        w[on]=0;intptr_t args[2]={(intptr_t)w,k==4?5:k};sf_core_call("PSHOP","SETUPSHOPINVENTORY",NULL,2,args);
        fprintf(f,"old shop %d actual",k);for(int j=0;j<6;j++)fprintf(f," %d",kz_item_get(w,140+j));fprintf(f,"\n");fflush(f);
        for(int j=0;j<6;j++)if(kz_item_get(w,140+j)!=base[k][j])sf_fail("existing shop stock altered outside forest","elf city");
        fprintf(f,"PASS original %s stock exact\n",k==4?"Gnome Long Bow":"Castle");
    }
    fprintf(f,"PASS no Wildwood or Long Bow advance in forest; Gnome retains native Long Bow stock\n");fclose(f);
}
