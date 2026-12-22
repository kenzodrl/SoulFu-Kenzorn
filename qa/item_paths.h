// Random loot, fixed room items and enchant orbs with IDs above 255.
// Included by items.h. Table and room bytes are changed in memory only, the
// way the shipped editors do, and always put back.
enum { QA_POTION=258, QA_SINGLE=272 };

static int qa_roll(const char *name,int function,unsigned char *a,int level,int seed) {
    static unsigned char *script;
    if(!script)script=kz_lookup((const KzByte*)name,SDF_FILE_IS_RUN);
    a[190]=level;next_random=seed;return_int=-1;
    fast_run_script(script,function,a);
    return (int)return_int;
}
#define QA_NEW_LOOT(level,seed) qa_roll("KZQALOOT",FAST_FUNCTION_EVENT,a,level,seed)
#define QA_OLD_LOOT(level,seed) qa_roll("KZQALOOT",FAST_FUNCTION_FRAMEEVENT,a,level,seed)
#define QA_NEW_ORB(level,seed) qa_roll("KZQALOOT",FAST_FUNCTION_UNPRESSED,a,level,seed)
#define QA_OLD_ORB(level,seed) qa_roll("KZQALOOT",FAST_FUNCTION_AISCRIPT,a,level,seed)
static void qa_table_fill(unsigned char *table,int item) {
    memset(table,item&255,192);memset(table+192,item>>8,192);
}
static unsigned char *qa_metal_box(void) {
    unsigned char *script=kz_lookup((const KzByte*)"CCHEST\0",SDF_FILE_IS_RUN);
    for(int i=0;i<MAX_CHARACTER;i++)
        if(main_character_on[i] && main_character_script_start[i]==script && main_character_data[i][240]>>6==3 && main_character_data[i][82])return main_character_data[i];
    return NULL;
}
static void qa_open_box(unsigned char *box,int id) {
    const unsigned short prior=global_bump_char;
    unsigned char *a=main_character_data[id];
    memset(a+176,0,2);memset(box+194,0,2);box[65]=box[66]=ACTION_STAND;
    // Stand in front of it, as the lock asks.
    memcpy(a,box,12);
    float front[2];memcpy(front,box+120,8);
    ((float*)a)[0]+=2*front[0];((float*)a)[1]+=2*front[1];
    global_bump_char=id;
    qa_event(box,FAST_FUNCTION_EVENT,EVENT_HIT_CHARACTER);
    global_bump_char=prior;
}
static void qa_items_random(FILE *trace,int id) {
    unsigned char *a=main_character_data[id],*table=kz_lookup((const KzByte*)"RANDITEM",SDF_FILE_IS_DAT);
    const int seeds=and_random+1;
    static int result[7][65536];
    unsigned char keep[384];
    QA_NEED(table && seeds==4096,830);
    memcpy(keep,table,384);
    // The shipped table names registered items only.
    for(int i=0;i<192;i++)QA_NEED(kz_item_known(table[i]|table[i+192]<<8) && (!table[i] || item_type_script[table[i]|table[i+192]<<8]),831);
    // Every seed at every level: the same item as v0.36.0 and the same number
    // of dice, so every probability is the same too.
    static unsigned count[256];
    int variants=0;
    for(int level=0;level<8;level++)for(int seed=0;seed<seeds;seed++) {
        const int old=QA_OLD_LOOT(level,seed),end=next_random,now=QA_NEW_LOOT(level,seed);
        QA_NEED(old>=0 && old<256 && old==now && next_random==end,832);
        count[now]++;variants+=kz_item_variant(now,0)!=now;
    }
    int kinds=0;for(int i=0;i<256;i++)kinds+=count[i]>0;
    for(int level=0;level<6;level++)for(int seed=0;seed<seeds;seed++) {
        const int old=QA_OLD_ORB(level,seed),end=next_random,now=QA_NEW_ORB(level,seed);
        QA_NEED(old>=0 && old<256 && old==now && next_random==end,833);
    }
    fprintf(trace,"LOOT rolls=%d kinds=%d enchanted=%d sword=%u potion=%u\n",8*seeds,kinds,variants,count[152],count[34]);
    fprintf(trace,"PASS random loot: all 4096 seeds at every level give the v0.36.0 item and dice count, treasure and spell orbs\n");fflush(trace);
    // A new family gets exactly the enchantments its old twin gets.
    const int twin[][2]={{152,QA_SWORD},{68,QA_HELM},{88,QA_BODY},{108,QA_LEGS},{48,QA_SHIELD}};
    for(int n=0;n<5;n++) {
        int plain=0,magic=0,major=0;
        qa_table_fill(table,twin[n][0]);
        for(int level=0;level<7;level++)for(int seed=0;seed<seeds;seed++)result[level][seed]=QA_NEW_LOOT(level,seed)-twin[n][0];
        qa_table_fill(table,twin[n][1]);
        for(int level=0;level<7;level++)for(int seed=0;seed<seeds;seed++) {
            const int bits=QA_NEW_LOOT(level,seed)-twin[n][1];
            if(bits!=result[level][seed])fprintf(trace,"TWIN level=%d seed=%d old=%d new=%d\n",level,seed,result[level][seed],bits);
            QA_NEED(bits==result[level][seed] && bits>=0 && bits<=kz_item_bits(twin[n][0]),834);
            plain+=!bits;magic+=bits==1;major+=bits>1;
        }
        fprintf(trace,"LOOT twin %d->%d plain=%d magic=%d major=%d\n",twin[n][0],twin[n][1],plain,magic,major);
        QA_NEED(plain>magic && magic>0 && major>0,835);
    }
    // Everything else comes out as itself, never as its low byte.
    const int whole[]={QA_FLASK,QA_BLADE,QA_POTION,QA_SINGLE,QA_ORB,QA_CHARM,QA_LAST};
    for(int n=0;n<7;n++) {
        qa_table_fill(table,whole[n]);
        for(int seed=0;seed<seeds;seed++)QA_NEED(QA_NEW_LOOT(3,seed)==whole[n] && QA_NEW_ORB(2,seed)==whole[n],836);
    }
    // One entry replaced: only the rolls that land on it change.
    for(int i=0;i<32;i++)table[64+i]=i,table[256+i]=0;
    for(int seed=0;seed<seeds;seed++)result[0][seed]=QA_NEW_LOOT(3,seed);
    table[64+9]=QA_ORB&255;table[256+9]=QA_ORB>>8;
    int hit=0;
    for(int seed=0;seed<seeds;seed++) {
        const int now=QA_NEW_LOOT(3,seed);
        QA_NEED(now==(result[0][seed]==9?QA_ORB:result[0][seed]),837);
        hit+=now==QA_ORB;
    }
    fprintf(trace,"LOOT entry 9 of tier 3: %d of %d rolls\n",hit,seeds);
    QA_NEED(hit>seeds/64 && hit<seeds/16,838);
    fprintf(trace,"PASS random loot above 255: families keep the odds of their twins, other items come whole, one entry changes only its rolls\n");fflush(trace);

    // The real chest and the real character creation read the same table.
    qa_items_hero(a);
    for(int n=0;n<2;n++) {
        const int item=n?QA_SWORD:QA_BLADE;
        qa_table_fill(table,item);
        unsigned char *box=qa_creature("CCHEST",id);
        float basis[6]={0,1,0,-1,0,0};memcpy(box+108,basis,sizeof basis);
        box[240]=1;a[190]=2;next_random=77;
        qa_open_box(box,id);
        fprintf(trace,"RANDOM CHEST item=%u keys=%u\n",QA_IT(a,224),a[190]);
        QA_NEED((n?QA_IT(a,224)>=QA_SWORD && QA_IT(a,224)<QA_SWORD+8:QA_IT(a,224)==QA_BLADE) && !QA_IT(a,225) && a[190]==1 && !box[82],839);
        kz_item_clear(a,224,1);obj_destroy(box);
    }
    qa_table_fill(table,QA_ORB);
    const int other=(id+1)%MAX_CHARACTER;
    float xyz[3];memcpy(xyz,a,12);xyz[0]+=3;
    if(main_character_on[other])obj_destroy(main_character_data[other]);
    unsigned char *wizard=qa_field_spawn("CPLAYER",1,TEAM_GOOD,other,xyz);
    QA_NEED(wizard[204]==1 && QA_IT(wizard,225)==QA_ORB && QA_IT(wizard,226)==QA_ORB && QA_IT(wizard,227)==35,840);
    obj_destroy(wizard);
    memcpy(table,keep,384);
    // A creature carrying a new potion drops it like the old one.
    for(int n=0;n<2;n++) {
        const int item=n?QA_POTION:34;
        unsigned char *foe=qa_creature("CPORC",id);
        kz_item_clear(foe,KZ_BAG,16);kz_item_clear(foe,KZ_LEFT,4);
        kz_item_set(foe,226,item);kz_item_set(foe,227,QA_BLADE); // No family: stays in the bag.
        foe[78]=TEAM_MONSTER;memset(foe+188,0,3);foe[82]=0;
        foe[65]=foe[66]=ACTION_KNOCK_OUT;
        QA_NEED(qa_items_drop(item)<0,841);
        qa_event(foe,FAST_FUNCTION_EVENT,EVENT_DAMAGED);
        const int drop=qa_items_drop(item);
        fprintf(trace,"CREATURE DROP item=%d found=%d\n",item,drop>=0);
        QA_NEED(drop>=0 && qa_items_drop(QA_BLADE)<0,842);
        memset(a+176,0,2);
        qa_items_touch(drop,id);
        QA_NEED(QA_IT(a,224)==item && qa_items_drop(item)<0,843);
        kz_item_clear(a,224,1);
    }
    QA_NEED(!memcmp(table,keep,384),844);
    fprintf(trace,"PASS random items above 255 come out of a real chest, a new Wizard's bag and a dead creature\n");fflush(trace);
}

static void qa_room_load(int id,int which) {
    unsigned char *a=main_character_data[id];
    for(int i=0;i<MAX_CHARACTER;i++)if(i!=id && main_character_on[i])obj_destroy(main_character_data[i]);
    a[190]=which;next_random=500;
    fast_run_script(kz_lookup((const KzByte*)"KZQALOOT",SDF_FILE_IS_RUN),FAST_FUNCTION_SETUP,a);
    if(!main_character_on[id])exit(888);
}
static void qa_items_rooms(FILE *trace,int id) {
    unsigned char *a=main_character_data[id];
    // Every shipped room keeps the box item it had: one byte, nothing above.
    int rooms=0,ring=0,set=0,blank=0;
    for(int i=0;i<sdf_num_files;i++) {
        char name[32]={0};unsigned char type=0;
        if(!sdf_get_filename(i,name,&type) || type!=SDF_FILE_IS_SRF || !strncmp(name,"KZQAROOM",8))continue;
        const unsigned char *srf=sdf_get_file_data(i);
        QA_NEED(srf && !srf[31],845);
        rooms++;ring+=srf[35]==45;set+=srf[35]==32;blank+=!srf[35];
    }
    fprintf(trace,"ROOMS total=%d ring=%d spear=%d random=%d now=%u\n",rooms,ring,set,blank,room_metal_box_item);
    QA_NEED(rooms==146 && ring==1 && set==1 && blank==135,846);
    // The same room twice, with its own item and with 4095 packed in the file.
    unsigned char *qa=kz_lookup((const KzByte*)"KZQAROOM",SDF_FILE_IS_SRF);
    QA_NEED(qa && qa[35]==255 && qa[31]==15,847);
    const int want[]={45,QA_LAST,QA_SWORD+2,0};
    for(int n=0;n<4;n++) {
        if(n==2)qa[35]=(QA_SWORD+2)&255,qa[31]=(QA_SWORD+2)>>8;
        if(n==3)qa[35]=44,qa[31]=1; // 300: nobody registered it, so the box is random.
        const unsigned refused=kz_item_refusals;
        qa_items_hero(a);qa_room_load(id,n?2:1);
        unsigned char *box=qa_metal_box();
        QA_NEED(box && room_metal_box_item==(n==3?300:want[n]) && !roombuffer[31],848);
        a[190]=1;qa_open_box(box,id);
        fprintf(trace,"ROOM BOX want=%d got=%u keys=%u\n",want[n],QA_IT(a,224),a[190]);
        QA_NEED(QA_IT(a,224) && (n==3 || QA_IT(a,224)==want[n]) && QA_IT(a,224)!=44 && !QA_IT(a,225) && !a[190] && !box[82],849);
        QA_NEED(kz_item_refusals-refused==(n==3),850);
    }
    qa[35]=255;qa[31]=15;
    qa_room_load(id,0);
    QA_NEED(!room_metal_box_item && map_current_room==0,851);
    // Through a real door, and with a save made inside.
    int next=-1;
    for(int d=0;d<5 && next<0;d++)if(kz_word(map_room_data[0]+14+2*d)<num_map_room)next=d;
    QA_NEED(next>=0,852);
    const int planned=qa_items_walk(trace,id,-1);
    unsigned char *srf=model_slot_get_ptr(map_room_data[planned]);
    const unsigned char low=srf[35],high=srf[31];
    QA_NEED(room_metal_box_item==(low|high<<8) && !high,853);
    QA_NEED(qa_items_walk(trace,id,0)==0,854);
    srf[35]=QA_ORB&255;srf[31]=QA_ORB>>8;
    QA_NEED(qa_items_walk(trace,id,planned)==planned && room_metal_box_item==QA_ORB,855);
    a=main_character_data[id];qa_items_hero(a);
    QA_NEED(kz_save_game(6),856);
    room_metal_box_item=0;
    QA_NEED(kz_load_game(6) && map_current_room==planned,857);
    qa_room_load(id,0); // WLOADER sets the current room in the same step.
    QA_NEED(map_current_room==planned && room_metal_box_item==QA_ORB,889);
    a=main_character_data[id];
    unsigned char *box=qa_creature("CCHEST",id);
    float basis[6]={0,1,0,-1,0,0};memcpy(box+108,basis,sizeof basis);
    box[240]=3<<6;a[190]=1;qa_open_box(box,id);
    QA_NEED(QA_IT(a,224)==QA_ORB && !a[190],858);
    srf[35]=low;srf[31]=high;
    QA_NEED(qa_items_walk(trace,id,0)==0 && !room_metal_box_item,859);
    fprintf(trace,"PASS room box items: 146 shipped rooms unchanged, 45 and 4095 come from packed rooms, 511 through a door and a save, unknown IDs stay random\n");fflush(trace);
}

// A click with the real cursor on a window. The first pass finds the hotspot.
static void qa_mouse(unsigned char *w,const char *name,float x,float y,int button) {
    unsigned char *script=kz_lookup((const KzByte*)name,SDF_FILE_IS_RUN);
    mouse_x=x;mouse_y=y;
    memset(mouse_pressed,0,MAX_MOUSE_BUTTON);memset(mouse_down,0,MAX_MOUSE_BUTTON);
    for(int n=0;n<2;n++) {
        mouse_current_object=NULL;mouse_current_item=0;
        fast_run_script(script,FAST_FUNCTION_REFRESH,w);
        mouse_last_object=mouse_current_object;mouse_last_item=mouse_current_item;
    }
    mouse_pressed[button]=1;
    fast_run_script(script,FAST_FUNCTION_REFRESH,w);
    mouse_pressed[button]=0;mouse_x=mouse_y=0;mouse_last_object=NULL;
}
// One panel open: WSTATUS draws it 2.75 cells under the window's own corner.
static void qa_item_click(unsigned char *s,int slot,int button) {
    const int bag=slot<KZ_BAG_END,cell=slot-KZ_BAG;
    memset(player_device_button_pressed_copy[s[16]],0,4);
    s[12]=s[13]=0;s[14]=bag;s[15]=!bag;s[18]=s[19]=s[23]=0;s[43]=0;s[42]=4;s[34]=s[35]=255;
    float x,y,corner[2];
    if(bag)x=-9.0f+3*(cell<12?cell%6:cell-11),y=4.95f+3*(cell<12?cell/6:2);
    else if(slot<=KZ_RIGHT)x=-7.5f+3*(slot-KZ_LEFT),y=5.95f;
    else x=5,y=2.95f+3*(slot-246);
    memcpy(corner,s,8);
    qa_mouse(s,"WSTATUS",corner[0]+(x+1.5f)*script_window_scale,corner[1]+(y+1.5f)*script_window_scale,button);
}
static void qa_orb_ready(unsigned char *a) {
    a[65]=a[66]=ACTION_STAND;a[82]=a[80];a[83]=20;a[84]=0;a[85]=10;memset(a+194,0,4);
}
// Right click on the orb, left click on the target. Returns the mana change.
static int qa_orb_click(FILE *trace,int id,int orb,int slot) {
    unsigned char *a=main_character_data[id],*s=qa_window("WSTATUS");
    const int before=QA_IT(a,slot);
    qa_orb_ready(a);kz_item_set(a,239,orb);
    enchant_cursor_active=0;
    qa_item_click(s,239,1);
    if(!enchant_cursor_active || enchant_cursor_character!=id || enchant_cursor_itemindex!=orb) {
        fprintf(trace,"ITEM_FAIL cursor active=%u item=%u\n",enchant_cursor_active,enchant_cursor_itemindex);fflush(trace);exit(860);
    }
    qa_item_click(s,slot,0);
    fprintf(trace,"ORB %d slot %d: %d -> %u mana=%d tap=%u\n",orb,slot,before,QA_IT(a,slot),a[85]-10,a[84]);
    QA_NEED(!enchant_cursor_active && QA_IT(a,239)==orb,861);
    return a[85]-10;
}
// The engine's own call for a click on a character (soulfu.c) or an item.
static int qa_orb_call(int id,int orb,int target,int slot) {
    unsigned char *a=main_character_data[id];
    qa_orb_ready(a);
    enchant_cursor_character=id;enchant_cursor_itemindex=orb;enchant_cursor_target=target;enchant_cursor_target_item=slot;
    call_enchantment_function();
    for(int i=0;i<MAX_PARTICLE;i++)if(main_particle_on[i])obj_destroy(main_particle_data[i]);
    return a[85]-10;
}
static int qa_plain_in(int item,int low,int high,int mask) { return item>=low && item<=high && !(item&mask); }
static void qa_items_orbs(FILE *trace,int id) {
    unsigned char *a=main_character_data[id];
    enum { ENCHANT=241,FLAME=254,ICE=255,DISENCHANT=236,LEVITATE=246 };
    const int orb[]={ENCHANT,FLAME,ICE};
    const int twin[][2]={{152,QA_SWORD},{68,QA_HELM},{88,QA_BODY},{108,QA_LEGS},{48,QA_SHIELD}};
    const int class=a[204];
    if(class==2 || class==8)exit(862);
    qa_items_hero(a);
    for(int o=0;o<3;o++)for(int n=0;n<5;n++) {
        int spent[2],tap[2];
        for(int k=0;k<2;k++) {
            const int slot=n%2?228:235;
            kz_item_clear(a,KZ_BAG,16);kz_item_set(a,slot,twin[n][k]);
            spent[k]=qa_orb_click(trace,id,orb[o],slot);tap[k]=a[84];
            QA_NEED(QA_IT(a,slot)==twin[n][k]+o+1,863);
        }
        QA_NEED(spent[0]==spent[1] && spent[0]==(o?-6:-4) && tap[0]==tap[1] && tap[0]==(o?4:2),864);
    }
    // Worn equipment, by its own cell.
    kz_item_clear(a,KZ_BAG,16);kz_item_set(a,KZ_RIGHT,QA_SWORD);kz_item_set(a,247,QA_BODY);
    qa_orb_click(trace,id,FLAME,KZ_RIGHT);qa_orb_click(trace,id,ICE,247);
    QA_NEED(QA_IT(a,KZ_RIGHT)==QA_SWORD+2 && QA_IT(a,247)==QA_BODY+3,865);
    // Saved and loaded with the new enchantment.
    QA_NEED(kz_save_game(6),866);
    kz_item_clear(a,KZ_LEFT,7);
    QA_NEED(kz_load_game(6),867);
    a=main_character_data[id];
    QA_NEED(QA_IT(a,KZ_RIGHT)==QA_SWORD+2 && QA_IT(a,247)==QA_BODY+3,868);
    QA_NEED(qa_orb_click(trace,id,DISENCHANT,KZ_RIGHT)==4 && QA_IT(a,KZ_RIGHT)==QA_SWORD,869);
    QA_NEED(qa_orb_click(trace,id,DISENCHANT,247)==4 && QA_IT(a,247)==QA_BODY,870);
    fprintf(trace,"PASS orbs on new equipment: Enchant, Flame and Ice Brand by mouse in bag and worn, twin mana cost, kept by a save, Disenchant undoes them\n");fflush(trace);
    // Every variant comes off, for the same mana as its twin.
    kz_item_clear(a,KZ_LEFT,7);
    for(int n=0;n<5;n++)for(int bits=1;bits<=kz_item_bits(twin[n][0]);bits++) {
        int gain[2];
        for(int k=0;k<2;k++) {
            kz_item_set(a,230,twin[n][k]+bits);
            gain[k]=qa_orb_call(id,DISENCHANT,id,230);
            QA_NEED(QA_IT(a,230)==twin[n][k],871);
        }
        QA_NEED(gain[0]==gain[1] && gain[0]==(bits==1?2:4),872);
    }
    // Not eligible: enchanted already, no such variant, no family, plain.
    const int no[]={QA_SWORD+1,QA_HELM+3,QA_SINGLE,QA_FLASK,QA_BLADE,QA_ORB,QA_CHARM,QA_LAST,QA_POTION,30,31,32,4,0};
    for(unsigned n=0;n<sizeof no/sizeof *no;n++)for(int o=0;o<3;o++) {
        kz_item_set(a,230,no[n]);
        QA_NEED(qa_orb_call(id,orb[o],id,230)==0 && QA_IT(a,230)==no[n],873);
    }
    const int bare[]={QA_SWORD,QA_HELM,QA_SINGLE,QA_FLASK,QA_BLADE,QA_ORB,QA_CHARM,QA_LAST,QA_POTION};
    for(unsigned n=0;n<sizeof bare/sizeof *bare;n++) {
        kz_item_set(a,230,bare[n]);
        QA_NEED(qa_orb_call(id,DISENCHANT,id,230)==0 && QA_IT(a,230)==bare[n],874);
    }
    fprintf(trace,"PASS disenchant returns twin mana for every variant; items without family or variant are refused and cost nothing\n");fflush(trace);
    // The first 256 IDs, item by item, against the rules of v0.36.0.
    for(int item=1;item<256;item++) {
        if(!item_type_script[item])continue;
        for(int o=0;o<3;o++) {
            const int bits=orb[o]&3,potion=item>=34 && item<=37;
            int want=item,cost=o?-6:-4;
            if(qa_plain_in(item,48,120,3) || qa_plain_in(item,136,224,7))want=item|bits;
            if(potion)want=o?0:item==34?36:item==35?37:item;
            if(item==34 || item==35)cost=-2;
            if(want==item)cost=0;
            kz_item_set(a,230,item);
            const int got=qa_orb_call(id,orb[o],id,230);
            if(QA_IT(a,230)!=want || got!=cost)fprintf(trace,"OLD ORB %d on %d: %u want %d, mana %d want %d\n",orb[o],item,QA_IT(a,230),want,got,cost);
            QA_NEED(QA_IT(a,230)==want && got==cost,875);
        }
        const int mask=item>=136 && item<=231?7:item>=48 && item<=123?3:0;
        int want=item&~mask,gain=!(item&mask)?0:(item&mask)==1?2:4;
        if(item==47)want=0,gain=4;
        if(item==45)want=0,gain=2;
        if(item==36 || item==37)want=item-2,gain=1;
        kz_item_set(a,230,item);
        const int got=qa_orb_call(id,DISENCHANT,id,230);
        QA_NEED(QA_IT(a,230)==want && got==gain,876);
    }
    // Aimed at the hero: right hand, left hand, body, legs, then helm.
    kz_item_clear(a,KZ_BAG,16);
    const int hand[]={0,152,153,QA_SWORD,QA_SWORD+1,QA_SINGLE},left[]={0,48,136,QA_SHIELD,QA_SHIELD+1},body[]={0,88,89,QA_BODY},legs[]={0,109,QA_LEGS},helm[]={0,68,QA_HELM};
    int chains=0;
    for(int r=0;r<6;r++)for(int l=0;l<5;l++)for(int b=0;b<4;b++)for(int g=0;g<3;g++)for(int h=0;h<3;h++) {
        const int worn[]={hand[r],left[l],body[b],legs[g],helm[h]},slot[]={243,242,247,248,246};
        int pick=-1;
        for(int n=0;n<5;n++)kz_item_set(a,slot[n],worn[n]);
        for(int n=0;n<5 && pick<0;n++)if(worn[n] && worn[n]!=QA_SINGLE && kz_item_variant(worn[n],0)==worn[n])pick=n;
        const int got=qa_orb_call(id,FLAME,id,0);
        for(int n=0;n<5;n++)QA_NEED(QA_IT(a,slot[n])==(n==pick?worn[n]+2:worn[n]),877);
        QA_NEED(got==(pick<0?0:-6),878);
        chains++;
    }
    fprintf(trace,"PASS orbs on items 0-255 match v0.36.0 item by item; %d outfits keep the targeting order with old and new pieces\n",chains);fflush(trace);
    // Levitate turns a weapon into a helper that holds the same item.
    kz_item_clear(a,KZ_LEFT,7);
    for(int n=0;n<2;n++) {
        const int item=n?QA_SWORD+3:155;
        kz_item_set(a,230,item);
        QA_NEED(qa_orb_call(id,LEVITATE,id,230)==-6 && !QA_IT(a,230),879);
        unsigned char *script=kz_lookup((const KzByte*)"CFLYWEP",SDF_FILE_IS_RUN),*fly=NULL;
        for(int i=0;i<MAX_CHARACTER;i++)if(main_character_on[i] && main_character_script_start[i]==script)fly=main_character_data[i];
        QA_NEED(fly && QA_IT(fly,KZ_RIGHT)==item,880);
        obj_destroy(fly);
    }
    kz_item_set(a,230,QA_BLADE);
    QA_NEED(qa_orb_call(id,LEVITATE,id,230)==0 && QA_IT(a,230)==QA_BLADE,881);
    // Class gates stay shut for new items too.
    for(int n=0;n<2;n++) {
        a[204]=n?8:2;
        kz_item_set(a,230,QA_SWORD);kz_item_set(a,231,QA_SWORD+1);
        QA_NEED(qa_orb_call(id,ENCHANT,id,230)==0 && QA_IT(a,230)==QA_SWORD,882);
        QA_NEED(qa_orb_call(id,DISENCHANT,id,231)==0 && QA_IT(a,231)==QA_SWORD+1,883);
    }
    a[204]=class;
    fprintf(trace,"PASS Levitate flies new family weapons; Priest and Druid still cannot use wizard orbs on new items\n");fflush(trace);
    qa_items_hero(a);
}
// The shipped random item tool, clicked with the mouse.
static void qa_items_editor(FILE *trace) {
    unsigned char *table=kz_lookup((const KzByte*)"RANDITEM",SDF_FILE_IS_DAT),*script=kz_lookup((const KzByte*)"WRAND",SDF_FILE_IS_RUN);
    unsigned char keep[384];memcpy(keep,table,384);
    unsigned char *w=obj_spawn(WINDOW,200,150,1,script,MAX_WINDOW);
    QA_NEED(w && !memcmp(table,keep,384),884);
#define QA_CELL(i) (table[i]|table[192+(i)]<<8)
    const int step[][3]={{255,1,256},{258,1,QA_SWORD},{QA_SWORD,1,QA_SINGLE},{QA_LAST,1,0},{1,0,QA_LAST},{QA_LAST,0,QA_CHARM},{256,0,255},{QA_SINGLE,0,QA_SWORD},{QA_SWORD,0,258},{152,1,160},{160,0,152}};
    for(unsigned n=0;n<sizeof step/sizeof *step;n++) {
        table[10]=step[n][0];table[202]=step[n][0]>>8;
        mouse_x=mouse_y=0;fast_run_script(script,FAST_FUNCTION_REFRESH,w);
        // Cell 10 is the third of the second row.
        qa_mouse(w,"WRAND",script_window_x+(2*4+(step[n][1]?2.75f:1.25f))*script_window_scale,script_window_y+(2+4+3.5f)*script_window_scale,0);
        fprintf(trace,"EDITOR %d %c -> %d\n",step[n][0],step[n][1]?'>':'<',QA_CELL(10));
        QA_NEED(QA_CELL(10)==step[n][2],885);
    }
    // The left half copies the cell before it, both bytes.
    table[9]=QA_LAST&255;table[201]=QA_LAST>>8;
    fast_run_script(script,FAST_FUNCTION_REFRESH,w);
    qa_mouse(w,"WRAND",script_window_x+(2*4+1.25f)*script_window_scale,script_window_y+(2+4+1.5f)*script_window_scale,0);
    QA_NEED(QA_CELL(10)==QA_LAST,886);
    for(int i=0;i<384;i++)QA_NEED(i==9 || i==10 || i==201 || i==202 || table[i]==keep[i],887);
    memcpy(table,keep,384);
    // The room editor draws its metal box with the same function.
    unsigned char *room=kz_lookup((const KzByte*)"KZQAROOM",SDF_FILE_IS_SRF);
    const int box[][3]={{255,1,256},{256,0,255},{0,0,QA_LAST},{QA_CHARM,1,QA_LAST},{QA_SWORD,1,QA_SWORD+1}};
    for(unsigned n=0;n<sizeof box/sizeof *box;n++) {
        room[35]=box[n][0];room[31]=box[n][0]>>8;
        float corner[2];memcpy(corner,w,8);
        qa_mouse(w,"KZQALOOT",corner[0]+(box[n][1]?2.75f:1.25f)*script_window_scale,corner[1]+3.5f*script_window_scale,0);
        fprintf(trace,"ROOM EDITOR %d %c -> %d\n",box[n][0],box[n][1]?'>':'<',room[35]|room[31]<<8);
        QA_NEED((room[35]|room[31]<<8)==box[n][2],890);
    }
    room[35]=255;room[31]=15;
    obj_destroy(w);
    fprintf(trace,"PASS random item editor steps, skips unknown IDs and copies both bytes of new items; so does the room box row\n");fflush(trace);
}
