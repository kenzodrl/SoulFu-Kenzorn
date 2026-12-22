// Local-player gesture adapter for STR weapons. Keep the original 8-bit
// inventory and stock ButtonEvent/FrameEvent/weapon animation execution.
enum { KZ_AXE1=30, KZ_AXE2=31, KZ_SPEAR1=32, KZ_SPEAR2=4, KZ_THROW_HOLD=12 };
typedef struct {
    unsigned actor,room,generation,last_throw,cooldown;
    unsigned pressed[2];
    unsigned char item[2],active[2],mode[2],hidden[2],cooling;
} KzThrowInput;
static KzThrowInput kz_throw_p[MAX_LOCAL_PLAYER];
static int kz_throw_item(unsigned item){
    return item==KZ_AXE1 || item==KZ_AXE2 || item==KZ_SPEAR1 || item==KZ_SPEAR2;
}
static int kz_throw_axe(unsigned item){return item==KZ_AXE1 || item==KZ_AXE2;}
static int kz_throw_late(unsigned item){return item==KZ_AXE2 || item==KZ_SPEAR2;}
static unsigned kz_throw_player(unsigned id){
    for(unsigned p=0;p<MAX_LOCAL_PLAYER;p++)if(local_player_character[p]==id)return p;
    return MAX_LOCAL_PLAYER;
}
static void kz_throw_refresh(unsigned id){
    void *old=current_object_data;
    unsigned short item=current_object_item;
    fast_run_script(main_character_script_start[id],FAST_FUNCTION_MODELSETUP,main_character_data[id]);
    current_object_data=old;current_object_item=item;
}
static void kz_throw_sync(unsigned p,unsigned id){
    KzThrowInput *s=kz_throw_p+p;
    if(id>=MAX_CHARACTER || !main_character_on[id]){
        memset(s,0,sizeof *s);return;
    }
    unsigned char *a=main_character_data[id];
    if(s->actor!=id || s->room!=map_current_room || s->generation!=kz_tame_generation[id]){
        memset(s,0,sizeof *s);
        s->actor=id;s->room=map_current_room;s->generation=kz_tame_generation[id];
        return;
    }
    int redraw=0;
    if(!a[82]){
        for(unsigned h=0;h<2;h++){
            if(s->hidden[h])redraw=1;
            s->active[h]=s->hidden[h]=s->mode[h]=0;
        }
        s->cooling=0;
    }
    if(s->cooling && main_game_frame-s->last_throw>=s->cooldown){
        for(unsigned h=0;h<2;h++)if(s->hidden[h]){
            s->hidden[h]=0;redraw=1;
        }
        s->cooling=0;
    }
    for(unsigned h=0;h<2;h++)if(s->item[h]!=a[242+h]){
        s->item[h]=a[242+h];s->active[h]=s->mode[h]=s->hidden[h]=0;
    }
    if(!player_device_controls_active[p] || pause_active || player_device_inventory_toggle[p]){
        s->active[0]=s->active[1]=0;
    }
    if(redraw && a[82])kz_throw_refresh(id);
}
static int kz_throw_stable(const unsigned char *a){
    return a[82] && !kz_tame_u16(a+42) &&
       (a[65]==ACTION_STAND || a[65]==ACTION_WALK) &&
       (kz_tame_u16(a+60)&(CHAR_ON_GROUND|CHAR_ON_PLATFORM));
}
static void kz_throw_latch(unsigned char *a,unsigned button,unsigned axis){
    a[198]|=(1<<button);
    a[199]=(axis&15)|(16<<button)|(a[199]&240);
    a[36+button]=1;
}
static int kz_throw_queue(KzThrowInput *s,unsigned char *a,unsigned b,unsigned axis,int ranged){
    const unsigned item=a[242+b],req=kz_throw_late(item)?40:20;
    if(a[86]<req || !kz_throw_stable(a) || kz_tame_u16(a+194+2*b))return 1;
    if(ranged){
        if(s->cooling && main_game_frame-s->last_throw<s->cooldown)return 1;
        s->cooling=1;s->last_throw=main_game_frame;
        s->cooldown=kz_throw_axe(item)?(kz_throw_late(item)?58:68):(kz_throw_late(item)?68:78);
    }
    s->item[b]=item;s->mode[b]=ranged?1:0;
    kz_throw_latch(a,b,axis);
    return 1;
}
static int kz_throw_button(unsigned id,unsigned code,unsigned b,unsigned axis){
    if(id>=MAX_CHARACTER || b>=2 || code==BUTTON_HANDLED)return 0;
    unsigned p=kz_throw_player(id);
    if(p>=MAX_LOCAL_PLAYER || !main_character_on[id])return 0;
    unsigned char *a=main_character_data[id];
    const unsigned item=a[242+b];
    if(!kz_throw_item(item))return 0;
    if(a[204]==8 && a[218])return 0; // animal attacks keep priority
    kz_throw_sync(p,id);
    KzThrowInput *s=kz_throw_p+p;
    if(pause_active || !player_device_controls_active[p] || player_device_inventory_toggle[p]){
        s->active[b]=0;return 1;
    }
    if(kz_throw_axe(item)){
        if(code==BUTTON_PRESS)return kz_throw_queue(s,a,b,axis,1);
        if(code==BUTTON_UNPRESS){
            a[198]|=(16<<b);a[199]&=(unsigned char)~(16<<b);
        }
        return 1;
    }
    if(code==BUTTON_PRESS){
        if(!s->active[b]){
            s->active[b]=1;s->pressed[b]=main_game_frame;s->item[b]=item;
        }
        return 1;
    }
    if(code==BUTTON_UNPRESS){
        if(s->active[b] && s->item[b]==item){
            s->active[b]=0;
            return kz_throw_queue(s,a,b,axis,main_game_frame-s->pressed[b]>=KZ_THROW_HOLD);
        }
        return 1;
    }
    return 1;
}
// Script modes 0..1 read event mode; 2..3 consume one frame event;
// 4..5 query hidden model; 8..9 hide after projectile spawn.
static int kz_throw_read(unsigned id,unsigned mode){
    if(id>=MAX_CHARACTER || !main_character_on[id])return 2;
    unsigned b=mode&1,item=main_character_data[id][242+b];
    if(!kz_throw_item(item))return 2;
    unsigned p=kz_throw_player(id);
    if(p>=MAX_LOCAL_PLAYER){
        if(mode>=4)return 0;
        return kz_throw_axe(item)?1:0;
    }
    KzThrowInput *s=kz_throw_p+p;
    if(mode>=8 && mode<=9){
        if(s->item[b]!=item || !s->cooling || s->mode[b]!=2)return 0;
        s->hidden[b]=1;return 1;
    }
    if(mode>=4 && mode<=5)return s->item[b]==item && s->hidden[b];
    if(s->item[b]!=item)return 2;
    if(mode==2 || mode==3){
        int result=s->mode[b];
        if(result>=2)return 2;
        s->mode[b]=result==1?2:3;
        return result;
    }
    return s->mode[b];
}

