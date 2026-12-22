// Items above ID 255 through the compiled scripts of the real game. Fixtures
// come from qa/item-ids and exist only in qa-items.sdf, next to this probe.
// Slots are set directly only to give the hero a starting bag. Everything
// after that goes through WSTATUS, the creature scripts, or the save files.
#define QA_IT(o,slot) kz_item_get(o,slot)
#define QA_NEED(cond,code) do{ if(!(cond)){ fprintf(trace,"ITEM_FAIL line=%d: %s\n",__LINE__,#cond);fflush(trace);exit(code);} }while(0)
enum { QA_FLASK=256, QA_BLADE=257, QA_SWORD=264, QA_ORB=511, QA_HELM=512, QA_BODY=516, QA_LEGS=520, QA_SHIELD=1024, QA_CHARM=4094, QA_LAST=4095 };

static struct {
    unsigned char *script[256],*icon[256],*overlay[256];
    short price[256]; unsigned short flags[256]; unsigned char need[5][256];
} qa_old[2];
static void qa_items_old(int n) {
    memcpy(qa_old[n].script,item_type_script,sizeof qa_old[n].script);
    memcpy(qa_old[n].icon,item_type_icon,sizeof qa_old[n].icon);
    memcpy(qa_old[n].overlay,item_type_overlay,sizeof qa_old[n].overlay);
    memcpy(qa_old[n].price,item_type_price,sizeof qa_old[n].price);
    memcpy(qa_old[n].flags,item_type_flags,sizeof qa_old[n].flags);
    memcpy(qa_old[n].need[0],item_type_str,256);memcpy(qa_old[n].need[1],item_type_dex,256);
    memcpy(qa_old[n].need[2],item_type_int,256);memcpy(qa_old[n].need[3],item_type_mana,256);
    memcpy(qa_old[n].need[4],item_type_ammo,256);
}
// Registering the fixtures alone must not touch any of the first 256 rows.
static int qa_items_isolated(void) {
    unsigned char *all=kz_lookup((const KzByte*)"ITEMREG",SDF_FILE_IS_RUN),*high=kz_lookup((const KzByte*)"KZQAITM",SDF_FILE_IS_RUN);
    static const unsigned char blank[sizeof qa_old[0]];
    if(!all || !high)exit(730);
    qa_items_old(0);
    item_type_setup();
    fast_run_script(high,FAST_FUNCTION_SETUP,main_window_data[0]);
    qa_items_old(1);
    if(memcmp(&qa_old[1],blank,sizeof blank) || !item_type_script[QA_LAST])return 0;
    fast_run_script(all,FAST_FUNCTION_SETUP,main_window_data[0]);
    qa_items_old(1);
    return !memcmp(&qa_old[0],&qa_old[1],sizeof qa_old[0]);
}
static void qa_items_registry(FILE *trace) {
    QA_NEED(qa_items_isolated(),731);
    fprintf(trace,"REFUSED mask=%d\n",item_type_price[QA_ORB]);
    QA_NEED(item_type_price[QA_ORB]==127,732); // Every refusal in KZQAITM.Setup.
    const int id[]={0,1,3,255,256,257,264,511,512,1024,4094,4095};
    char name[12][256];
    for(int i=0;i<12;i++) {
        global_item_index=id[i];
        QA_NEED(item_type_script[id[i]] && item_type_icon[id[i]],733);
        item_get_type_name(id[i]);
        snprintf(name[i],256,"%s",NAME_STRING);
        fprintf(trace,"ITEM id=%d name=%s price=%d flags=%u family=%u\n",id[i],name[i],item_type_price[id[i]],item_type_flags[id[i]],kz_item_family(id[i]));
    }
    QA_NEED(!strcmp(name[4],"QA ITEM #256") && !strcmp(name[5],"QA ITEM #257") && !strcmp(name[7],"QA ITEM #511") && !strcmp(name[11],"QA ITEM #4095"),734);
    QA_NEED(!strstr(name[1],"QA") && !strstr(name[3],"QA") && strstr(name[3],"ICE BRAND") && strstr(name[6],"SWORD"),735);
    QA_NEED(!item_type_script[4093] && !item_get_type_name(4096) && !item_get_type_name(65535),736);
    QA_NEED(kz_item_family(QA_SWORD+7)==159 && kz_item_family(QA_BLADE)==0 && kz_item_family(200)==200,737);
    fprintf(trace,"PASS item registry: IDs 0-255 unchanged, 256/257/511/4095 distinct from 0/1/255, limit and families enforced in the VM\n");fflush(trace);
}
static void qa_items_properties(FILE *trace,int id) {
    unsigned char *a=main_character_data[id],*script=kz_lookup((const KzByte*)"KZQAITM",SDF_FILE_IS_RUN);
    kz_item_clear(a,KZ_BAG,16);
    const unsigned char colors[2]={a[240],a[241]};
    fast_run_script(script,FAST_FUNCTION_AISCRIPT,a);
    const int want[]={256,256,257,511,511,511,257,4095};
    for(int i=0;i<8;i++) {
        fprintf(trace,"PROPERTY item%02d=%u low=%u high=%u\n",i+5,QA_IT(a,229+i),a[229+i],a[616+5+i]);
        QA_NEED(QA_IT(a,229+i)==want[i] && a[229+i]==(want[i]&255) && a[616+5+i]==want[i]>>8,740);
    }
    QA_NEED(!memcmp(colors,a+240,2) && !a[616+16] && !a[616+17],741);
    kz_item_clear(a,KZ_BAG,16);
    for(int i=0;i<KZ_BAG_END-KZ_BAG;i++)QA_NEED(!a[224+i] && !a[616+i],742);
    fprintf(trace,"PASS item properties: assign, copy, ++, -- and float cross 255/256; 4096, -1 and unknown 300 leave the slot as it was\n");fflush(trace);
}

// The shipped inventory window with pad input. Rows 5-7 are the bag, 8 the shop.
static void qa_items_press(FILE *trace,unsigned char *s,int bag,int button) {
    const int p=s[16],cell=bag-KZ_BAG;
    unsigned char *status=kz_lookup((const KzByte*)"WSTATUS",SDF_FILE_IS_RUN);
    player_device_inventory_down[p]=player_device_inventory_toggle[p]=0;
    player_device_xy[p][0]=player_device_xy[p][1]=0;
    s[28]=s[29]=0;s[30]=0;
    s[12]=s[13]=0;s[14]=1;s[15]=0;s[18]=s[19]=s[23]=0;
    s[43]=1;s[44]=5+(cell<12?cell/6:2);s[45]=cell<12?cell%6:cell-11;
    s[47]=50;s[48]=s[49]=s[51]=0;s[34]=s[35]=255;
    player_device_controls_active[p]=0;
    memset(player_device_button_pressed_copy[p],0,4);
    if(button>=0)player_device_button_pressed_copy[p][button]=1;
    fast_run_script(status,FAST_FUNCTION_REFRESH,s);
    memset(player_device_button_pressed_copy[p],0,4);
}
static void qa_items_hero(unsigned char *a) {
    a[86]=a[87]=a[88]=50;a[83]=a[85]=20;a[84]=0;
    a[65]=a[66]=ACTION_STAND;memset(a+194,0,4);
    kz_item_clear(a,KZ_BAG,16);kz_item_clear(a,KZ_LEFT,7);
}
static void qa_items_inventory(FILE *trace,int id) {
    unsigned char *a=main_character_data[id],*s=qa_window("WSTATUS");
    QA_NEED(s && kz_word(s+220)==id,743);
    qa_items_hero(a);
    // Hand, hand, special, special. The displaced item returns to the bag.
    kz_item_set(a,224,QA_BLADE);kz_item_set(a,225,QA_SWORD);kz_item_set(a,226,QA_ORB);kz_item_set(a,239,QA_LAST);
    kz_item_set(a,242,1);kz_item_set(a,243,136);kz_item_set(a,244,1);
    qa_items_press(trace,s,225,PLAYER_DEVICE_BUTTON_RIGHT);
    QA_NEED(QA_IT(a,243)==QA_SWORD && QA_IT(a,225)==136,744);
    qa_items_press(trace,s,226,PLAYER_DEVICE_BUTTON_SPECIAL1);
    QA_NEED(QA_IT(a,244)==QA_ORB && QA_IT(a,226)==1,745);
    qa_items_press(trace,s,239,PLAYER_DEVICE_BUTTON_SPECIAL2);
    QA_NEED(QA_IT(a,245)==QA_LAST && QA_IT(a,239)==0,746);
    kz_item_set(a,242,0);
    qa_items_press(trace,s,224,PLAYER_DEVICE_BUTTON_LEFT);
    QA_NEED(QA_IT(a,242)==QA_BLADE && QA_IT(a,224)==0,747);
    // High for high, then high back to an empty cell.
    kz_item_set(a,230,QA_SWORD+2);
    qa_items_press(trace,s,230,PLAYER_DEVICE_BUTTON_LEFT);
    QA_NEED(QA_IT(a,242)==QA_SWORD+2 && QA_IT(a,230)==QA_BLADE,748);
    // 257 is not Jump and 256 is not an empty hand.
    qa_items_press(trace,s,230,PLAYER_DEVICE_BUTTON_SPECIAL1);
    QA_NEED(QA_IT(a,244)==QA_ORB && QA_IT(a,230)==QA_BLADE,749);
    kz_item_set(a,231,QA_SHIELD);
    qa_items_press(trace,s,231,PLAYER_DEVICE_BUTTON_LEFT);
    QA_NEED(QA_IT(a,242)==QA_SHIELD && QA_IT(a,231)==QA_SWORD+2,750);
    fprintf(trace,"PASS high items equip, swap and return through WSTATUS in both hands and both special slots\n");fflush(trace);
    // Armor by its registry flags, with real defense and mesh.
    kz_item_set(a,233,QA_HELM);kz_item_set(a,234,QA_BODY+1);kz_item_set(a,235,QA_LEGS);
    kz_item_set(a,247,84);
    fast_run_script(main_character_script_start[id],FAST_FUNCTION_DEFENSERATING,a);
    unsigned before=a[97],high,low;
    qa_items_press(trace,s,234,-1);
    fprintf(trace,"COMPARE item=%u low=%u high=%u\n",QA_IT(s,KZ_COMPARE),s[31],s[641]);
    QA_NEED(QA_IT(s,KZ_COMPARE)==QA_BODY+1 && QA_IT(a,247)==84,751);
    for(int n=0;n<3;n++)qa_items_press(trace,s,233+n,PLAYER_DEVICE_BUTTON_LEFT);
    fprintf(trace,"ARMOR helm=%u body=%u legs=%u bag=%u/%u/%u edge=%u->%u\n",QA_IT(a,246),QA_IT(a,247),QA_IT(a,248),QA_IT(a,233),QA_IT(a,234),QA_IT(a,235),before,a[97]);
    QA_NEED(QA_IT(a,246)==QA_HELM && QA_IT(a,247)==QA_BODY+1 && QA_IT(a,248)==QA_LEGS && QA_IT(a,234)==84,752);
    fast_run_script(main_character_script_start[id],FAST_FUNCTION_DEFENSERATING,a);high=a[97];
    unsigned char mesh[72],twin[72];
    fast_run_script(main_character_script_start[id],FAST_FUNCTION_MODELSETUP,a);
    memcpy(mesh,a+304,24);memcpy(mesh+24,a+400,24);memcpy(mesh+48,a+520,24);
    kz_item_set(a,246,68);kz_item_set(a,247,89);kz_item_set(a,248,108);kz_item_set(a,242,48);
    fast_run_script(main_character_script_start[id],FAST_FUNCTION_DEFENSERATING,a);low=a[97];
    fast_run_script(main_character_script_start[id],FAST_FUNCTION_MODELSETUP,a);
    memcpy(twin,a+304,24);memcpy(twin+24,a+400,24);memcpy(twin+48,a+520,24);
    QA_NEED(high==low && high>before && !memcmp(mesh,twin,72),753);
    kz_item_set(a,246,QA_HELM);kz_item_set(a,247,QA_BODY+1);kz_item_set(a,248,QA_LEGS);kz_item_set(a,242,QA_SHIELD);
    fprintf(trace,"PASS high armor and shield: comparator, slots, same defense and mesh as their family\n");fflush(trace);
    // The weapon comparator uses the family too.
    kz_item_set(a,232,QA_SWORD);kz_item_set(a,243,136);
    qa_items_press(trace,s,232,-1);
    fprintf(trace,"WEAPON new=%u-%u now-high=%u\n",s[72],s[73],s[74]);
    QA_NEED(QA_IT(s,KZ_COMPARE)==QA_SWORD && s[72]==1+a[86]/10 && s[73]>s[72],754);
    // Full bag of high items: nothing is lost, nothing is overwritten.
    for(int i=0;i<16;i++)kz_item_set(a,224+i,i&1?QA_FLASK:QA_CHARM);
    kz_item_set(a,243,QA_SWORD);
    QA_NEED(!kz_item_free_bag(a),755);
    qa_items_press(trace,s,239,PLAYER_DEVICE_BUTTON_RIGHT); // 256 has a direct use.
    for(int i=0;i<15;i++)QA_NEED(QA_IT(a,224+i)==(i&1?QA_FLASK:QA_CHARM),756);
    QA_NEED(QA_IT(a,239)==0 && kz_item_free_bag(a)==239 && QA_IT(a,243)==QA_SWORD,757);
    QA_NEED(strstr(message_get(0),"drank 256"),758);
    fprintf(trace,"PASS bag full of 256 and 4094 counts as full; using one 256 frees exactly its cell\n");fflush(trace);
}
static void qa_items_use(FILE *trace,int id) {
    unsigned char *a=main_character_data[id],*s=qa_window("WSTATUS");
    qa_items_hero(a);
    a[80]=20;a[81]=0;a[82]=5;
    kz_item_set(a,224,QA_FLASK);kz_item_set(a,225,34);
    qa_items_press(trace,s,224,0);
    fprintf(trace,"USE hp=%u bag=%u/%u\n",a[82],QA_IT(a,224),QA_IT(a,225));
    QA_NEED(a[82]==10 && QA_IT(a,224)==0 && QA_IT(a,225)==34,760);
    // Buttons run the item script with the whole ID, never Jump or Pray.
    const int slot[]={KZ_LEFT,KZ_RIGHT,244,245},item[]={QA_BLADE,QA_BLADE,QA_ORB,QA_LAST};
    for(int b=0;b<4;b++) {
        char want[32];
        kz_item_clear(a,KZ_LEFT,4);kz_item_set(a,slot[b],item[b]);
        a[65]=a[66]=ACTION_STAND;memset(a+194,0,8);
        unsigned short ground=CHAR_ON_GROUND;memcpy(a+60,&ground,2);
        qa_event(a,FAST_FUNCTION_BUTTONEVENT,b);
        snprintf(want,sizeof want,"event %d",item[b]);
        fprintf(trace,"BUTTON %d item=%d says=%s action=%u\n",b,item[b],message_get(0),a[65]);
        QA_NEED(strstr(message_get(0),want),761);
        if(b<2) {
            QA_NEED(a[65]!=ACTION_STAND,762);
            qa_event(a,FAST_FUNCTION_FRAMEEVENT,8);
            QA_NEED(strstr(message_get(0),"frame 257"),763);
        }
    }
    // A shipped weapon script on a new ID swings and hits like its family.
    int spawned[2];
    for(int n=0;n<2;n++) {
        kz_item_clear(a,KZ_LEFT,4);kz_item_set(a,KZ_RIGHT,n?QA_SWORD:152);
        a[65]=a[66]=ACTION_STAND;memset(a+194,0,8);
        qa_event(a,FAST_FUNCTION_BUTTONEVENT,1);
        const int free=main_unused_particle_count;
        QA_NEED(a[65]==ACTION_SLASH_RIGHT,764);
        qa_event(a,FAST_FUNCTION_FRAMEEVENT,8);
        spawned[n]=free-main_unused_particle_count;
    }
    QA_NEED(spawned[0]>0 && spawned[0]==spawned[1],765);
    // An empty hand looks for a family weapon in the bag.
    kz_item_clear(a,KZ_BAG,16);kz_item_clear(a,KZ_LEFT,4);
    kz_item_set(a,230,QA_BLADE);kz_item_set(a,231,QA_SWORD+3);
    a[65]=a[66]=ACTION_STAND;memset(a+194,0,8);
    qa_event(a,FAST_FUNCTION_BUTTONEVENT,1);
    QA_NEED(QA_IT(a,KZ_RIGHT)==QA_SWORD+3 && QA_IT(a,231)==0 && QA_IT(a,230)==QA_BLADE,766);
    a[65]=a[66]=ACTION_STAND;memset(a+194,0,8);
    fprintf(trace,"PASS high items run their own use, button and frame callbacks; 257 never acts as Jump, 256 is consumed once\n");fflush(trace);
}
static void qa_items_trade(FILE *trace,int id) {
    unsigned char *a=main_character_data[id],*s=qa_window("WSTATUS");
    qa_items_hero(a);
    qa_town_contact(id,0);
    for(int i=0;i<6;i++)QA_NEED(QA_IT(s,140+i)<256,770);
    const unsigned keep=QA_IT(s,141);
    // First and fifth shelves: the fifth has its own path in PSHOP.
    for(int shelf=0;shelf<=4;shelf+=4) {
        const int item=shelf?QA_LAST:QA_BLADE,price=shelf?80:40;
        kz_item_set(s,140+shelf,item);
        qa_cash(a,price-1);qa_town_press(8,shelf);
        QA_NEED(kz_word(a+188)==price-1 && !QA_IT(a,224),771);
        qa_cash(a,100);qa_town_press(8,shelf);
        fprintf(trace,"BUY shelf=%d item=%u coins=%u stock=%u\n",shelf,QA_IT(a,224),kz_word(a+188),QA_IT(s,140+shelf));
        QA_NEED(QA_IT(a,224)==item && kz_word(a+188)==100-price && QA_IT(s,140+shelf)==item,772);
        qa_town_press(5,0);
        QA_NEED(!QA_IT(a,224) && kz_word(a+188)==100-price/2,773);
    }
    // Pictures of the comparator with the shop open, one per drawn frame.
    unsigned char *status=kz_lookup((const KzByte*)"WSTATUS",SDF_FILE_IS_RUN);
    kz_item_set(a,247,84);kz_item_set(a,243,136);
    for(int n=0;n<2;n++) {
        kz_item_set(a,225,n?QA_SWORD:QA_BODY+1);
        s[43]=1;s[44]=5;s[45]=1;
        fast_run_script(status,FAST_FUNCTION_REFRESH,s);
        QA_NEED(QA_IT(s,KZ_COMPARE)==(n?QA_SWORD:QA_BODY+1),778);
        qa_image(n?"item-weapon.bmp":"item-armor.bmp");
    }
    kz_item_clear(a,225,1);kz_item_clear(a,KZ_LEFT,7);
    // A bag of 256s is full, not empty.
    for(int i=0;i<16;i++)kz_item_set(a,224+i,QA_FLASK);
    qa_cash(a,100);qa_town_press(8,0);
    QA_NEED(kz_word(a+188)==100 && strstr(message_get(0),"Bag full"),774);
    for(int i=0;i<16;i++)QA_NEED(QA_IT(a,224+i)==QA_FLASK,775);
    QA_NEED(QA_IT(s,141)==keep,776);
    qa_image("item-shop.bmp");
    // Restocking must leave no high byte behind.
    qa_town_contact(id,0);
    for(int i=0;i<6;i++)QA_NEED(QA_IT(s,140+i)<256 && !s[642+i],777);
    s[23]=0;
    fprintf(trace,"PASS high items buy and sell at registry price from shelves 1 and 5; full bag, short coins and restock safe\n");fflush(trace);
}
static int qa_items_drop(int item) {
    unsigned char *script=kz_lookup((const KzByte*)"PDROP\0\0",SDF_FILE_IS_RUN);
    for(int i=0;i<MAX_PARTICLE;i++)
        if(main_particle_on[i] && main_particle_script_start[i]==script && kz_item_get(main_particle_data[i],KZ_SHOT_ITEM)==item)return i;
    return -1;
}
static void qa_items_touch(int particle,int id) {
    unsigned char *p=main_particle_data[particle];
    memcpy(p+62,&id,2);p[67]=EVENT_HIT_CHARACTER;
    fast_run_script(main_particle_script_start[particle],FAST_FUNCTION_EVENT,p);
}
static void qa_items_loot(FILE *trace,int id) {
    unsigned char *a=main_character_data[id],*script=kz_lookup((const KzByte*)"KZQAITM",SDF_FILE_IS_RUN);
    qa_items_hero(a);memset(a+176,0,2);
    const int item[]={QA_FLASK,QA_BLADE,QA_ORB,QA_LAST};
    for(int i=0;i<4;i++) {
        kz_item_set(a,224,item[i]);
        fast_run_script(script,FAST_FUNCTION_UNPRESSED,a);
        const int drop=qa_items_drop(item[i]);
        QA_NEED(drop>=0 && !QA_IT(a,224),780);
        for(int n=0;n<16;n++)kz_item_set(a,224+n,35);
        qa_items_touch(drop,id);
        QA_NEED(main_particle_on[drop] && qa_items_drop(item[i])==drop,781); // Full bag: stays on the floor.
        kz_item_clear(a,KZ_BAG,16);
        qa_items_touch(drop,id);
        QA_NEED(QA_IT(a,224)==item[i] && qa_items_drop(item[i])<0,782);
        for(int n=1;n<16;n++)QA_NEED(!QA_IT(a,224+n),783);
        kz_item_clear(a,KZ_BAG,1);
    }
    // A chest that holds a set item gives it once and charges one key.
    unsigned char *box=qa_creature("CCHEST",id);
    const unsigned short prior=global_bump_char,room=room_metal_box_item;
    float basis[6]={0,1,0,-1,0,0};
    memcpy(box+108,basis,sizeof basis);
    box[240]=3<<6;box[65]=box[66]=ACTION_STAND;memset(box+194,0,2);
    room_metal_box_item=QA_LAST;a[190]=2;global_bump_char=id;
    qa_event(box,FAST_FUNCTION_EVENT,EVENT_HIT_CHARACTER);
    fprintf(trace,"CHEST item=%u keys=%u hp=%u\n",QA_IT(a,224),a[190],box[82]);
    QA_NEED(QA_IT(a,224)==QA_LAST && !QA_IT(a,225) && a[190]==1 && !box[82],784);
    global_bump_char=prior;room_metal_box_item=room;
    fprintf(trace,"PASS high items drop, wait on the floor when the bag is full, get picked up once and come out of a chest\n");fflush(trace);
}
static const int qa_items_kit[23]={256,257,264,271,511,512,519,523,1024,1027,4094,4095,0,1,255,34, QA_SHIELD,QA_SWORD+3,QA_ORB,QA_LAST,QA_HELM+1,QA_BODY+2,QA_LEGS+3};
static void qa_items_outfit(unsigned char *a) {
    for(int i=0;i<23;i++)kz_item_set(a,i<16?KZ_BAG+i:KZ_LEFT+i-16,qa_items_kit[i]);
}
static int qa_items_outfit_ok(const unsigned char *a) {
    for(int i=0;i<23;i++)if(QA_IT(a,i<16?KZ_BAG+i:KZ_LEFT+i-16)!=qa_items_kit[i])return 0;
    return 1;
}
static void qa_items_second(FILE *trace,int id) {
    // A second hero and a creature hold different high items at the same time.
    const int other=(id+1)%MAX_CHARACTER;
    unsigned char *a=main_character_data[id];
    float xyz[3];memcpy(xyz,a,12);xyz[0]+=3;
    if(main_character_on[other])obj_destroy(main_character_data[other]);
    unsigned char *b=qa_field_spawn("CPLAYER",0,TEAM_GOOD,other,xyz);
    for(int i=0;i<25;i++)QA_NEED(!b[616+i],785); // Reused actor slot, clean high bytes.
    qa_items_outfit(a);
    kz_item_set(b,224,QA_CHARM);kz_item_set(b,243,QA_SWORD+1);
    QA_NEED(qa_items_outfit_ok(a) && QA_IT(b,224)==QA_CHARM && QA_IT(b,243)==QA_SWORD+1,786);
    kz_item_set(a,224,QA_FLASK);
    fast_run_script(kz_lookup((const KzByte*)"KZQAITM",SDF_FILE_IS_RUN),FAST_FUNCTION_UNPRESSED,b);
    QA_NEED(qa_items_drop(QA_CHARM)>=0 && !QA_IT(b,224) && qa_items_outfit_ok(a),787);
}
static void qa_items_save(FILE *trace,int id) {
    unsigned char *a=main_character_data[id];
    qa_items_second(trace,id);
    QA_NEED(kz_save_game(6) && kz_save_game(1) && kz_save_game(1),790); // Slot 1 twice: its backup is high too.
    // The death test changed the hero's hits. The next process compares with these.
    unsigned char expected[18];
    expected[0]=a[204];expected[1]=a[82];memcpy(expected+2,a+144,16);
    FILE *e=fopen("expected.bin","wb");
    QA_NEED(e && fwrite(expected,1,18,e)==18 && !fclose(e),799);
    kz_item_clear(a,KZ_BAG,16);kz_item_clear(a,KZ_LEFT,7);
    QA_NEED(kz_load_game(6) && qa_items_outfit_ok(main_character_data[id]),791);
    QA_NEED(QA_IT(main_character_data[(id+1)%MAX_CHARACTER],243)==QA_SWORD+1 && qa_items_drop(QA_CHARM)>=0,792);
    FILE *f=fopen(kz_path(6),"rb");
    QA_NEED(f && !fseek(f,0,SEEK_END) && ftell(f)==511208 && !fclose(f),793);
    // Damaged or impossible contents, each with a valid checksum.
    static KzGame good,bad;
    QA_NEED(kz_read(kz_path(6),&good,kz_resources)==KZ_VALID,794);
    for(int n=0;n<5;n++) {
        bad=good;
        if(n==0)bad.actor[id].item_high[0]=16;                              // 4096: over the limit.
        if(n==1){bad.actor[id].data[224]=44;bad.actor[id].item_high[0]=1;}  // 300: in range, unknown.
        if(n==2)bad.actor[id].item_high[16]=1;                              // Not an item slot.
        if(n==3)memcpy(bad.magic,"KZS3",4);
        if(n==4)for(int i=0;i<4096;i++)if(bad.particle[i].active && bad.particle[i].data[85])bad.particle[i].data[85]=15,bad.particle[i].data[74]=0;
        uint32_t crc=kz_checksum(&bad);memcpy(bad.checksum,&crc,4);
        QA_NEED(!kz_store(kz_path(7),&bad,kz_resources),795);
        f=fopen(kz_path(7),"wb");
        QA_NEED(f && fwrite(&bad,1,sizeof bad,f)==sizeof bad && !fclose(f),796);
        QA_NEED(!kz_load_game(7) && kz_last_load==KZ_DAMAGED && qa_items_outfit_ok(main_character_data[id]),797);
        QA_NEED(kz_read(kz_path(7),&bad,NULL)!=KZ_ABSENT,798); // Refused, never deleted.
    }
    remove(kz_path(7));
    fprintf(trace,"PASS high items save and load in slot 6 for two heroes and a floor drop; over-limit, unknown and future files refused intact\n");fflush(trace);
}
// Write the current game exactly as v0.36.0 did, then let the new build open it.
static void qa_items_v1(FILE *trace,int id) {
    static KzGame now;static KzGame1 old,check;
    unsigned char *a=main_character_data[id];
    qa_field_clear();
    float xyz[3];memcpy(xyz,a,12);
    a=qa_field_spawn("CPLAYER",0,TEAM_GOOD,id,xyz);
    for(int i=0;i<16;i++)kz_item_set(a,224+i,i*17); // 0..255
    kz_item_set(a,242,48);kz_item_set(a,243,152);kz_item_set(a,244,1);kz_item_set(a,245,255);
    a[95]=77;
    QA_NEED(kz_save_game(8) && kz_read(kz_path(8),&now,NULL)==KZ_VALID,800);
    memset(&old,0,sizeof old);
    memcpy(old.magic,"KZS1",4);old.count=now.count;old.room=now.room;
    memcpy(old.map,now.map,sizeof old.map);memcpy(old.players,now.players,8);
    for(int i=0;i<128;i++)memcpy(old.actor+i,now.actor+i,sizeof old.actor[i]);
    memcpy(old.particle,now.particle,sizeof old.particle);memcpy(old.camera,now.camera,2);
    uint32_t crc=kz_crc(&old,offsetof(KzGame1,checksum));memcpy(old.checksum,&crc,4);
    char bak[1100],keep[1100];
    snprintf(bak,sizeof bak,"%s.bak",kz_path(8));snprintf(keep,sizeof keep,"%s.v1",kz_path(8));
    remove(bak);remove(keep);
    FILE *f=fopen(kz_path(8),"wb");
    QA_NEED(f && fwrite(&old,1,sizeof old,f)==508008 && !fclose(f),801);
    memset(a+616,1,25); // Stale high bytes must not survive a v1 load.
    QA_NEED(kz_load_game(8) && kz_last_load==KZ_VALID,802);
    a=main_character_data[id];
    for(int i=0;i<16;i++)QA_NEED(QA_IT(a,224+i)==i*17,803);
    QA_NEED(QA_IT(a,242)==48 && QA_IT(a,243)==152 && QA_IT(a,244)==1 && QA_IT(a,245)==255 && a[95]==77,804);
    QA_NEED(kz_version(kz_path(8))==1,805); // Loading converts in memory only.
    kz_item_set(a,224,QA_FLASK);
    QA_NEED(kz_save_game(8) && kz_version(kz_path(8))==2 && kz_version(keep)==1,806);
    // The backup holds the same game, already in the new layout.
    QA_NEED(kz_read(bak,&now,kz_resources)==KZ_VALID && now.actor[id].data[225]==17 && now.actor[id].data[224]==0 && !now.actor[id].item_high[0],809);
    f=fopen(keep,"rb");
    QA_NEED(f && fread(&check,1,sizeof check,f)==sizeof check && !fclose(f) && !memcmp(&check,&old,sizeof old),807);
    QA_NEED(kz_save_game(8) && kz_version(keep)==1 && kz_load_game(8) && QA_IT(main_character_data[id],224)==QA_FLASK,808);
    fprintf(trace,"PASS v0.36.0 save opens with items 0-255 intact, converts on save and keeps its original bytes as .v1\n");fflush(trace);
}
// Maps differ per run and some first rooms lock a shutter behind the hero.
// Doors have their own tests, so here every door is simply open.
static int qa_items_walk(FILE *trace,int id,int wanted) {
    unsigned char *door=kz_lookup((const KzByte*)"CDOOR\0\0",SDF_FILE_IS_RUN);
    for(int i=0;i<MAX_CHARACTER;i++)
        if(main_character_on[i] && main_character_script_start[i]==door)main_character_data[i][65]=main_character_data[i][66]=ACTION_KNOCK_OUT;
    return qa_passage(trace,id,wanted);
}
static void qa_items_travel(FILE *trace,int id) {
    unsigned char *a=main_character_data[id];
    qa_items_outfit(a);
    const int room=qa_items_walk(trace,id,-1);
    a=main_character_data[id];
    QA_NEED(room>0 && qa_items_outfit_ok(a),810);
    QA_NEED(qa_items_walk(trace,id,0)==0 && qa_items_outfit_ok(main_character_data[id]),811);
    // Death and town respawn at level 1, where nothing may be lost.
    a=main_character_data[id];
    unsigned char *s=qa_window("WSTATUS"),*w=kz_lookup((const KzByte*)"WSTATUS",SDF_FILE_IS_RUN);
    a[73]=1;a[82]=0;
    obj_destroy(a);
    QA_NEED(!main_character_on[id] && main_character_reserve_on[id],812);
    player_device_button_pressed_copy[0][PLAYER_DEVICE_BUTTON_LEFT]=TRUE;
    fast_run_script(w,FAST_FUNCTION_REFRESH,s);
    player_device_button_pressed_copy[0][PLAYER_DEVICE_BUTTON_LEFT]=FALSE;
    QA_NEED(main_character_on[id] && main_character_data[id][82] && qa_items_outfit_ok(main_character_data[id]),813);
    fprintf(trace,"PASS high items survive leaving town, coming back, death and respawn\n");fflush(trace);
}
static void qa_items_load(FILE *trace,int id) {
    // The hero came through the load menu in a new process.
    QA_NEED(qa_items_outfit_ok(main_character_data[id]),820);
    QA_NEED(QA_IT(main_character_data[(id+1)%MAX_CHARACTER],243)==QA_SWORD+1,821);
    const int drop=qa_items_drop(QA_CHARM);
    QA_NEED(drop>=0,822);
    unsigned char *a=main_character_data[id];
    kz_item_clear(a,224,1);memset(a+176,0,2);
    qa_items_touch(drop,id);
    QA_NEED(QA_IT(a,224)==QA_CHARM && qa_items_drop(QA_CHARM)<0,823);
    fprintf(trace,"PASS after a restart both heroes keep every high item and the saved floor drop can be picked up\n");fflush(trace);
}
#include "item_paths.h"
static void qa_items(FILE *trace,int id) {
    qa_items_registry(trace);
    const unsigned refused=kz_item_refusals;
    qa_items_properties(trace,id);
    fprintf(trace,"REFUSALS scripted=%u\n",kz_item_refusals-refused);
    QA_NEED(kz_item_refusals-refused==4,824); // 4096, 300, -1 and 4095++.
    const unsigned clean=kz_item_refusals;
    qa_items_inventory(trace,id);
    qa_items_use(trace,id);
    qa_items_trade(trace,id);
    qa_items_loot(trace,id);
    qa_items_random(trace,id);
    qa_items_orbs(trace,id);
    qa_items_travel(trace,id);
    QA_NEED(kz_item_refusals==clean,825); // Shipped scripts never hit a bad slot or ID.
    qa_items_editor(trace); // Its window runs ITEMREG.Setup, with the fixture refusals.
    qa_items_rooms(trace,id);
    qa_items_v1(trace,id);
    qa_items_outfit(main_character_data[id]);
    qa_items_save(trace,id);
}
