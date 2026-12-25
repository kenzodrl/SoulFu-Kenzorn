/* Private native fixture, not compiled into shipped game. */
static void sf_fg_need(int ok,const char *msg) { if(!ok)sf_fail(msg,"native Forest gear / shop"); }
static void sf_fg_window(int p,int row,int col,int button) {
 unsigned char *w=sf_shrine_panel(p);
 w[43]=1;w[44]=row;w[45]=col;w[47]=50;
 memset(player_device_button_pressed_copy[p],0,4);
 if(button>=0)player_device_button_pressed_copy[p][button]=1;
 sf_shrine_apply_window(p,0);
 memset(player_device_button_pressed_copy[p],0,4);
}
static unsigned char *sf_fg_marker(int type) {
 unsigned char *script=sf_find("PSHOP",SDF_FILE_IS_RUN);
 for(int i=0;i<MAX_PARTICLE;i++)if(main_particle_on[i]&&main_particle_script_start[i]==script&&main_particle_data[i][75]==type)return main_particle_data[i];
 sf_fail("city marker missing","native forest shop");return NULL;
}
static unsigned char *sf_fg_findshot(const char *name,unsigned owner) {
 unsigned char *script=sf_find((char*)name,SDF_FILE_IS_RUN);
 for(int i=0;i<MAX_PARTICLE;i++)if(main_particle_on[i]&&main_particle_script_start[i]==script&&kz_tame_u16(main_particle_data[i]+76)==owner)return main_particle_data[i];
 sf_fail("native attack projectile missing",name);return NULL;
}
static void sf_fg_combat(FILE *f) {
 unsigned char *a=sf_core_hero(0);unsigned id=sf_hazard_index(a);
 unsigned char *target=sf_hazard_actor("CWUFF",TEAM_MONSTER,0,6,0);
 unsigned ti=sf_hazard_index(target);target[78]=TEAM_MONSTER;
 const int weapons[]={1552,1560,1568,1576,1584,1588,1592,1584};
 for(int n=0;n<8;n++){
   int item=weapons[n],left=item==1588;
   sf_core_pose(a,0,0);sf_core_pose(target,1,0);
   sf_guardian_facing(a,0);sf_guardian_facing(target,32768);
   a[204]=0;a[86]=a[87]=a[88]=20;a[65]=a[66]=ACTION_STAND;
   target[65]=target[66]=ACTION_STAND;target[80]=target[82]=100;
   memset(target+97,0,7);memset(target+176,0,2);memset(target+42,0,2);memset(a+42,0,2);memset(a+194,0,8);
   kz_tame_put16(a+60,CHAR_ON_GROUND);kz_item_clear(a,KZ_LEFT,7);kz_item_clear(a,KZ_BAG,16);
   kz_item_set(a,left?242:243,item);if(left)kz_item_set(a,224,10);
   unsigned char *cscript=main_character_script_start[id];
   fast_run_script(cscript,FAST_FUNCTION_MODELSETUP,a);character_bone_frame_all();
   // Only clear prior attack particles; the native city marker remains alive.
   if(item==1584||item==1592){
      player_device_controls_active[0]=1;player_device_inventory_toggle[0]=0;
      memset(kz_throw_p,0,sizeof kz_throw_p);main_game_frame+=100;kz_throw_sync(0,id);kz_throw_sync(0,id);
      a[198]=0;a[199]=0;
      kz_throw_button(id,BUTTON_PRESS,1,0);
      if(item==1584){
        if(n==7){main_game_frame+=30;kz_throw_sync(0,id);}
        else {main_game_frame+=4;kz_throw_button(id,BUTTON_UNPRESS,1,0);}
      }
      sf_fg_need(a[198]&2,"native throw/tap input failed");
   }
   a[67]=left?0:1;
   fast_run_script(cscript,FAST_FUNCTION_BUTTONEVENT,a);
   sf_fg_need(a[65]!=ACTION_STAND,"native weapon did not start animation");
   a[67]=8;fast_run_script(cscript,FAST_FUNCTION_FRAMEEVENT,a);
   unsigned char *shot=sf_fg_findshot(left?"PARROW":(item==1592||n==7)?"KZPTHROW":"PATTACK",id);
   if(left)sf_fg_need(kz_item_get(a,224)==11&&(shot[74]&32),"native Vinebow ammunition or attack flag");
   if(item==1592||n==7)sf_fg_need(kz_item_get(shot,KZ_SHOT_THROWN)==item,"throw particle lost 16-bit ID");
   // Real collision callback, via native engine damage; verify the target is in front.
   ((float*)target)[0]=((float*)a)[0]+((float*)a)[30]*1.2f;
   ((float*)target)[1]=((float*)a)[1]+((float*)a)[31]*1.2f;
   kz_tame_put16(shot+62,ti);shot[67]=EVENT_HIT_CHARACTER;
   unsigned si=(unsigned)(((uintptr_t)shot-(uintptr_t)main_particle_data[0])/PARTICLE_SIZE);
   fast_run_script(main_particle_script_start[si],FAST_FUNCTION_EVENT,shot);
   sf_fg_need(target[82]<100,"native hit callback failed");
   fprintf(f,"PASS weapon %d actual native animation/frame/contact damage=%d\n",item,100-target[82]);fflush(f);
   if(main_particle_on[si])obj_destroy(shot);
 }
 obj_destroy(target);
}
static void sf_fg_shop(int party,const char *path) {
 static const int stock[4][6]={{34,35,124,131,46,47},{56,10,1560,1588,1584,1592},{64,84,104,1536,1540,1544},{232,233,235,352,353,354}};
 static const int ids[]={1536,1540,1544,1548,1552,1560,1568,1576,1584,1588,1592,352,353,354};
 static const int prices[]={150,150,150,75,35,125,110,145,250,125,225,100,100,110};
 static const int slots[]={246,247,248,242,243,243,243,243,243,242,243,244,244,244};
 static const int models[]={400,304,280,520,544,544,544,544,544,520,544,-1,-1,-1};
 static const char *names[]={"FHHELM","FHBODY","FHLEGS","FHSHLD","FHDAGR","FHSWORD","FHAXE","FHMACE","FHSPEAR","FHBOW","FHHATCH",NULL,NULL,NULL};
 FILE *f=fopen(path,"w");sf_fg_need(f!=NULL,"result file");
 master_music_volume=0;
 for(int i=0;i<14;i++){
   sf_fg_need(item_type_script[ids[i]]&&item_type_icon[ids[i]]&&item_type_price[ids[i]]==prices[i],"registry ID/price");
   int icon=i<3?i:(i==3?10:(i<11?i-1:i));
   char tex[9];snprintf(tex,sizeof tex,"=FG%02d",icon);
   sf_fg_need(item_type_icon[ids[i]]==sf_find(tex,SDF_FILE_IS_RGB),"registered exact approved icon");
   sf_fg_need(kz_item_variant(ids[i],1)==ids[i]&&kz_item_variant(ids[i],0)==ids[i],"unsupported enchant variant changed genuine item");
 }
 fprintf(f,"PASS all 14 real registered IDs/icons/prices, safe variant behavior\n");fflush(f);
 sf_campaign_party(party);sf_campaign_setup(142,"MAPGEN");
 int stair=sf_campaign_id("SEWERST0"),city=sf_campaign_id("ELFTWN0");
 sf_core_clear();intptr_t args[1]={stair};sf_core_call("MAPGEN","SETCURRENTROOM",NULL,1,args);
 sf_turn=kz_tame_u16(map_room_data[stair]+8)*(2.f*PI/65536.f);
 sf_campaign_spawn_players(party);sf_campaign_route_to(city,f);
 sf_fg_need(map_current_room==city,"actual route into Forest city");
 for(int type=0;type<4;type++){
   sf_shrine_panels();
   unsigned char *marker=sf_fg_marker(type);
   for(int p=0;p<party;p++){
     unsigned char *a=sf_core_hero(p);
     kz_item_clear(a,KZ_BAG,16);kz_item_clear(a,KZ_LEFT,7);
     a[204]=0;a[86]=a[87]=a[88]=50;a[83]=a[85]=20;
     sf_core_pose(a,((float*)marker)[0]+p*.25f,((float*)marker)[1]);
     ((float*)a)[2]=((float*)marker)[2];kz_tame_put16(a+188,1000);
   }
   fast_run_script(sf_find("PSHOP",SDF_FILE_IS_RUN),FAST_FUNCTION_REFRESH,marker);
   for(int p=0;p<party;p++){
     unsigned char *w=sf_shrine_panel(p),*a=sf_core_hero(p);
     sf_fg_need(w[23]&&!w[14],"near marker context must stay closed");
     for(int s=0;s<6;s++)sf_fg_need(kz_item_get(w,140+s)==stock[type][s],"native six-slot stock mismatch");
     sf_shrine_apply_window(p,2);
     sf_fg_need(w[14]&&w[43],"START did not open inventory");
     for(int s=0;s<6;s++){
       int item=stock[type][s],price=item_type_price[item],free=kz_item_free_bag(a);
       unsigned balance=1000;
       kz_tame_put16(a+188,balance);
       sf_fg_need(free>0,"shop fixture bag full");
       intptr_t buy[2]={140+s,free};
       if(price&&s==0){
         kz_tame_put16(a+188,price-1);sf_core_call("WSTATUS","ICONSWAP",w,2,buy);
         sf_fg_need(kz_tame_u16(a+188)==price-1&&!kz_item_get(a,free),"unaffordable item purchased");
         kz_tame_put16(a+188,balance);
       }
       sf_core_call("WSTATUS","ICONSWAP",w,2,buy);
       fprintf(f,"BUY shop=%d player=%d shelf=%d expected=%d item=%d gold=%u expected_gold=%u\n",type,p,s,item,kz_item_get(a,free),kz_tame_u16(a+188),balance-price);fflush(f);
       sf_fg_need(kz_item_get(a,free)==item&&kz_tame_u16(a+188)==balance-price&&kz_item_get(w,140+s)==item,"buy / ownership / registry price / stock mismatch");
     }
   }
   fprintf(f,"PASS shop %d exact six slots, insufficient funds, actual START and native purchase for %d player(s)\n",type,party);fflush(f);
 }
 sf_shrine_panels();
 // QA starting bag only: boss-only and common chest-only pieces are never sold.
 // Every item uses its registered script and actual WSTATUS placement.
 unsigned char *a=sf_core_hero(0),*w=sf_shrine_panel(0);
 a[204]=0;a[86]=a[87]=a[88]=50;a[83]=a[85]=20;kz_item_clear(a,KZ_BAG,16);kz_item_clear(a,KZ_LEFT,7);
 for(int i=0;i<14;i++){
   int item=ids[i],target=slots[i];
   kz_item_set(a,224,item);
   w[14]=1;w[23]=0;w[12]=w[13]=w[15]=w[18]=w[19]=0;w[28]=w[29]=w[30]=0;w[34]=w[35]=255;
   intptr_t equip[2]={224,target};
   sf_core_call("WSTATUS","ICONSWAP",w,2,equip);
   sf_fg_need(kz_item_get(a,target)==item,"inventory placement failed");
   fast_run_script(main_character_script_start[sf_hazard_index(a)],FAST_FUNCTION_MODELSETUP,a);
   if(models[i]>=0)sf_fg_need(model_slot_get_ptr(a+models[i])==sf_find((char*)names[i],SDF_FILE_IS_RDY),"approved model wasn't equipped");
   fprintf(f,"PASS equip item=%d slot=%d\n",item,target);fflush(f);
   kz_item_set(a,target,0);
 }
 if(party==1)sf_fg_combat(f);
 // Persist high-byte bag + each equipment slot in real KZS3; return town leaf and back.
 for(int i=0;i<14;i++)kz_item_set(a,224+i,ids[i]);
 kz_item_set(a,246,1536);kz_item_set(a,247,1540);kz_item_set(a,248,1544);
 kz_item_set(a,242,1548);kz_item_set(a,243,1560);kz_item_set(a,244,352);kz_item_set(a,245,353);
 sf_core_save_restore(1);a=sf_core_hero(0);
 for(int i=0;i<14;i++)sf_fg_need(kz_item_get(a,224+i)==ids[i],"save lost high-byte bag item");
 sf_fg_need(kz_item_get(a,246)==1536&&kz_item_get(a,247)==1540&&kz_item_get(a,248)==1544&&kz_item_get(a,242)==1548&&kz_item_get(a,243)==1560&&kz_item_get(a,244)==352&&kz_item_get(a,245)==353,"save lost high-byte equipment");
 int peer=kz_tame_u16(map_room_data[city]+14);sf_campaign_step(peer,TRUE,f);sf_campaign_step(city,TRUE,f);
 a=sf_core_hero(0);
 for(int i=0;i<14;i++)sf_fg_need(kz_item_get(a,224+i)==ids[i],"door transition lost bag item");
 sf_fg_need(kz_item_get(a,243)==1560,"door transition lost equipped sword");
 fprintf(f,"PASS save/reload and actual door round-trip with all new IDs\n");fclose(f);
}
