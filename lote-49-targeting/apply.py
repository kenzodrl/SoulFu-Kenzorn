"""Integrate native Enchant-style world cursor with Priest Rites and Elf Tame."""
from pathlib import Path
from shutil import copyfile
import sys
root=Path(sys.argv[1]);src=root/"source";data=root/"datadir";here=Path(__file__).parent
def edit(p,*changes):
    raw=p.read_bytes()
    for old,new in changes:
        a,b=old.encode(),new.encode()
        assert raw.count(a)==1,(p,old,raw.count(a))
        raw=raw.replace(a,b)
    p.write_bytes(raw)
copyfile(here/"aim.h",src/"kz_target_aim.h")
edit(src/"kz_tame_engine.h",
 ("static int kz_tame_idle(const unsigned char *b) {",'#include "kz_target_aim.h"\nstatic int kz_tame_idle(const unsigned char *b) {'),
 ("if(initial && dx*kz_tame_float(a+120)+dy*kz_tame_float(a+124)<0.f)return 0;","if(initial==1 && dx*kz_tame_float(a+120)+dy*kz_tame_float(a+124)<0.f)return 0;"),
 ("static void kz_tame_input(unsigned p,unsigned character) {",'''static int kz_tame_cursor_filter(unsigned p,KzTameIdentity actor,KzTameIdentity target,int kind) {
    return kz_tame_check(p,actor,target,2);
}
static int kz_tame_input(unsigned p,unsigned character) {'''),
 ("        kz_tame_stop(s);\n        return;\n    }\n    unsigned char *a=main_character_data[character];","        kz_tame_stop(s);if(kz_aims[p].kind==KZ_AIM_TAME)kz_aim_clear(p);\n        return 0;\n    }\n    unsigned char *a=main_character_data[character];"),
 ("    if(a[204]!=KZ_ELF_CLASS){kz_tame_stop(s);return;}","    if(a[204]!=KZ_ELF_CLASS){kz_tame_stop(s);if(kz_aims[p].kind==KZ_AIM_TAME)kz_aim_clear(p);return 0;}"),
 ("        kz_tame_stop(s);\n        return;\n    }\n    if(kz_item_get(a,KZ_LEFT+s->button)!=KZ_TAME_ITEM){kz_tame_stop(s);s->needs_release=0;}","        kz_tame_stop(s);kz_aim_clear(p);\n        return 0;\n    }\n    if(kz_item_get(a,KZ_LEFT+s->button)!=KZ_TAME_ITEM){kz_tame_stop(s);kz_aim_clear(p);s->needs_release=0;}"),
)
p=src/"kz_tame_engine.h";s=p.read_text()
start=s.index("    if(s->needs_release && player_device_button_unpressed")
end=s.index("    const KzTameIdentity target=s->hold.target;",start)
s=s[:start]+'''    KzAim *aim=kz_aims+p;
    if(aim->kind==KZ_AIM_TAME || s->hold.active){
        for(unsigned b=0;b<4;b++)if(b!=s->button && player_device_button_pressed[p][b]){
            kz_tame_stop(s);kz_aim_clear(p);
            player_device_button_pressed[p][b]=player_device_button_unpressed[p][b]=0;
            return 1;
        }
    }
    for(unsigned b=0;b<4;b++)if(kz_item_get(a,KZ_LEFT+b)==KZ_TAME_ITEM){
        const int pressed=player_device_button_pressed[p][b];
        const int released=player_device_button_unpressed[p][b];
        player_device_button_pressed[p][b]=0;
        player_device_button_unpressed[p][b]=0;
        if(pressed && !released){
            if(s->hold.active){kz_tame_stop(s);kz_aim_clear(p);s->needs_release=1;}
            else if(!aim->kind && !s->needs_release){
                s->button=(unsigned char)b;kz_aim_start(p,character,b,KZ_AIM_TAME);
            }
        }
        if(released && b==s->button){
            if(aim->kind==KZ_AIM_TAME && kz_aim_tick(p,character,6.f,kz_tame_cursor_filter,0)){
                KzTameIdentity target=aim->target;
                if(kz_tame_check(p,actor,target,2)){
                    s->held=1;s->damage=kz_tame_damage_serial[target.slot];
                    s->actor_damage=kz_tame_damage_serial[character];
                    kz_tame_start(&s->hold,target,main_game_frame,main_character_data[target.slot][82]);
                    message_add("Taming...",NULL,0);
                }
            }
            if(aim->kind==KZ_AIM_TAME && !s->hold.active)message_add("No eligible animal selected.",NULL,0);
            kz_aim_clear(p);s->needs_release=0;
        }
    }
    if(aim->kind==KZ_AIM_TAME){
        kz_aim_tick(p,character,6.f,kz_tame_cursor_filter,0);
        return 1;
    }
    if(!s->hold.active)return 0;
''' + s[end:]
s=s.replace('const int good=kz_tame_check(p,actor,target,0);','const int good=kz_tame_check(p,actor,target,0);\n    if(good && !(main_game_frame&1)){\n        const unsigned char *b=main_character_data[target.slot];\n        kz_aim_spark(character,kz_tame_float(b),kz_tame_float(b+4),kz_tame_float(b+8)+b[175]*.5f,2.5f,0,1);\n    }')
s=s.replace('Release, then hold Tame again to switch.','Aim and release Tame on this animal again to switch.')
s=s.replace('        default:break;\n    }\n}\nstatic int kz_tame_hesitate','        default:break;\n    }\n    return s->hold.active;\n}\nstatic int kz_tame_hesitate')
p.write_text(s)
edit(src/"charact.c",
 ("        kz_tame_input(i,character);","        int tame_aim=kz_tame_input(i,character);"),
 ("int on_dial=kz_wheel_input(i,character_data);","int on_dial=kz_wheel_input(i,character_data) | tame_aim;"))
edit(data/"KZTAME.SRC",('"HOLD NEAR AN ANIMAL"','"HOLD, AIM, RELEASE"'))
edit(src/"kz_priest_native.h",
 ("        if(what==8)return !kz_priest_area_cast[p] || main_game_frame-kz_priest_last_area[p]>=360u;",
  '''        if(what==8)return !kz_priest_area_cast[p] || main_game_frame-kz_priest_last_area[p]>=360u;
        KzAim *aim=kz_aims+p;
        if(what>=9 && what<=13){
            if(!aim->kind || aim->kind!=kz_priest_casting[p] || !kz_aim_live(p,id))return -1;
            const unsigned char *a=main_character_data[id];
            float x=kz_tame_float(a)+aim->dx,y=kz_tame_float(a+4)+aim->dy;
            if(what==9)return kz_tame_alive(aim->target)?aim->target.slot:MAX_CHARACTER;
            if(what==10)return (int)(x*1000.f);
            if(what==11)return (int)(y*1000.f);
            if(what==12)return (int)(room_heightmap_height_slow(roombuffer,x,y)*1000.f);
            return 1; // explicit targeting cast, never fallback on invalid target
        }'''),
 ("    kz_priest_cancel(s);\n}","    kz_priest_cancel(s);\n    if(kz_aims[p].kind && kz_aims[p].kind!=KZ_AIM_TAME)kz_aim_clear(p);\n}"),
 ("static int kz_priest_input(int p,unsigned char *c) {",'''static float kz_priest_aim_range(int n) {
    return n==1?18.f:n==5?8.f:n==6?5.5f:6.f;
}
static int kz_priest_aim_ground(int n){return n==2 || n==6;}
static int kz_priest_cursor_filter(unsigned p,KzTameIdentity actor,KzTameIdentity target,int n) {
    if(kz_priest_aim_ground(n) || !kz_tame_alive(actor) || !kz_tame_alive(target))return 0;
    const unsigned char *a=main_character_data[actor.slot],*b=main_character_data[target.slot];
    float r=kz_priest_aim_range(n);
    if((b[104]&MORE_FLAG_DOOR) || b[79]<64 || kz_tame_range_sq(a,b)>r*r ||
       fabsf(kz_tame_float(b+8)-kz_tame_float(a+8))>(n==1?6.f:3.f))return 0;
    if(!kz_aim_visible(a,kz_tame_float(b),kz_tame_float(b+4),kz_tame_float(b+8)))return 0;
    if(n==1)return a[78]!=b[78] && b[78]!=TEAM_NEUTRAL;
    if(b[78]!=a[78] || b[78]==TEAM_NEUTRAL)return 0;
    return n!=4 || kz_tame_u16(b+40)>0;
}
static void kz_priest_cast(int p,unsigned char *c,int n) {
    if(!item_type_script[KZ_PRIEST_RITE] ||
       (kz_priest_cooling[p] && main_game_frame-kz_priest_last_cast[p]<16u))return;
    const int mana=c[85];
    kz_priest_casting[p]=n;
    fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,c);
    kz_priest_casting[p]=0;
    if(c[85]<mana){
        kz_priest_last_cast[p]=main_game_frame;kz_priest_cooling[p]=1;
        if(n==6){kz_priest_last_area[p]=main_game_frame;kz_priest_area_cast[p]=1;}
    }
}
static int kz_priest_input(int p,unsigned char *c) {'''),
 ("    for(int b=0;b<4;b++)if(kz_item_get(c,KZ_LEFT+b)==KZ_PRIEST_RITE){",'''    KzAim *aim=kz_aims+p;
    if(aim->kind && aim->kind!=KZ_AIM_TAME){
        if(!eligible || !kz_aim_live(p,s->actor) || aim->button<0 || aim->button>=4 ||
           kz_item_get(c,KZ_LEFT+aim->button)!=KZ_PRIEST_RITE){
            kz_aim_clear(p);return 0;
        }
        const int button=aim->button, n=aim->kind;
        int pressed=player_device_button_pressed[p][button];
        int released=player_device_button_unpressed[p][button];
        int cancel=0;
        for(int b=0;b<4;b++){
            if(b!=button && player_device_button_pressed[p][b])cancel=1;
            player_device_button_pressed[p][b]=player_device_button_unpressed[p][b]=0;
        }
        if(cancel){kz_aim_clear(p);return 1;}
        if(pressed)aim->confirm=1;
        int valid=kz_aim_tick(p,s->actor,kz_priest_aim_range(n),kz_priest_cursor_filter,kz_priest_aim_ground(n));
        if(released && aim->confirm){
            if(valid)kz_priest_cast(p,c,n);
            else message_add("No valid target.",NULL,0);
            kz_aim_clear(p);
        }
        return 1;
    }
    for(int b=0;b<4;b++)if(kz_item_get(c,KZ_LEFT+b)==KZ_PRIEST_RITE){'''),
 ('''            if(n && item_type_script[KZ_PRIEST_RITE] &&
               (!kz_priest_cooling[p] || main_game_frame-kz_priest_last_cast[p]>=16u)){
                const int mana=c[85];
                kz_priest_casting[p]=n;
                fast_run_script(item_type_script[KZ_PRIEST_RITE],FAST_FUNCTION_EVENT,c);
                kz_priest_casting[p]=0;
                if(c[85]<mana){
                    kz_priest_last_cast[p]=main_game_frame;kz_priest_cooling[p]=1;
                    if(n==6){kz_priest_last_area[p]=main_game_frame;kz_priest_area_cast[p]=1;}
                }
            }''','''            if(n){
                int cost=(n==1 || n==4)?1:n==6?4:2;
                if(c[85]<cost || (n==6 && kz_priest_area_cast[p] && main_game_frame-kz_priest_last_area[p]<360u)){
                    kz_priest_cast(p,c,n); // existing no-mana/recharge feedback, never a valid cast
                } else {
                    kz_aim_start(p,s->actor,b,n);
                    message_add("Aim, then press Rite to cast. Other action cancels.",NULL,0);
                }
            }'''),
 ("    return open;\n}","    return open || (kz_aims[p].kind && kz_aims[p].kind!=KZ_AIM_TAME);\n}"))
edit(data/"KZPRITES.SRC",
 ('Caption(WHITE,1.65,"Release to cast")','Caption(WHITE,1.65,"Release to aim")'),
 ('Caption(WHITE,1.65,"Aim to cast")','Caption(WHITE,1.65,"Choose a Rite")'),
 ('''  ally = FindByIndex(AcquireTarget(ACQUIRE_SEE_FRIENDLY | ACQUIRE_STANDING_ONLY, NULL, 6.0))
  if(!ally)
    ally = actor''','''  if(SystemGet(SYS_PRIESTWHEEL,FindIndex(actor),13) == 1)
    ally = FindByIndex(SystemGet(SYS_PRIESTWHEEL,FindIndex(actor),9))
    if(!ally)
      return FALSE
  else
    ally = FindByIndex(AcquireTarget(ACQUIRE_SEE_FRIENDLY | ACQUIRE_STANDING_ONLY, NULL, 6.0))
    if(!ally)
      ally = actor'''),
 ('''  ally = FindByIndex(AcquireTarget(ACQUIRE_SEE_FRIENDLY | ACQUIRE_STANDING_ONLY, NULL, 8.0))
  if(!ally)
    ally = actor''','''  if(SystemGet(SYS_PRIESTWHEEL,FindIndex(actor),13) == 1)
    ally = FindByIndex(SystemGet(SYS_PRIESTWHEEL,FindIndex(actor),9))
    if(!ally)
      return FALSE
  else
    ally = FindByIndex(AcquireTarget(ACQUIRE_SEE_FRIENDLY | ACQUIRE_STANDING_ONLY, NULL, 8.0))
    if(!ally)
      ally = actor'''),
 ('''  float dx, dy, dz
  prior = actor.target''','''  float dx, dy, dz, centerx, centery, centerz
  centerx = actor.x
  centery = actor.y
  centerz = actor.z
  if(SystemGet(SYS_PRIESTWHEEL,FindIndex(actor),13) == 1)
    centerx = SystemGet(SYS_PRIESTWHEEL,FindIndex(actor),10)*0.001
    centery = SystemGet(SYS_PRIESTWHEEL,FindIndex(actor),11)*0.001
    centerz = SystemGet(SYS_PRIESTWHEEL,FindIndex(actor),12)*0.001
  prior = actor.target'''),
 ('''        dx = victim.x-actor.x
        dy = victim.y-actor.y
        dz = victim.z-actor.z''','''        dx = victim.x-centerx
        dy = victim.y-centery
        dz = victim.z-centerz'''),
 ("PCOLLECT.Effect(actor.x,actor.y,actor.z,0.015,5.5,26,200)","PCOLLECT.Effect(centerx,centery,centerz,0.015,5.5,26,200)"),
 ('''  index = 0
  best = 36.001
  target = NULL''','''  index = 0
  best = 36.001
  target = NULL
  if(SystemGet(SYS_PRIESTWHEEL,FindIndex(actor),13) == 1)
    target = FindByIndex(SystemGet(SYS_PRIESTWHEEL,FindIndex(actor),9))
    index = MAX_CHARACTER'''))
edit(data/"KZPBOLT.SRC",
 ("  int shot, rank\n  rank = actor.int/10",'''  int shot, rank, target
  float dx,dy,dz,span
  dx = actor.frontx
  dy = actor.fronty
  dz = 0.0
  if(SystemGet(SYS_PRIESTWHEEL,FindIndex(actor),13) == 1)
    target = FindByIndex(SystemGet(SYS_PRIESTWHEEL,FindIndex(actor),9))
    if(!target)
      return FALSE
    dx = target.x-actor.x
    dy = target.y-actor.y
    dz = target.z+target.height*0.5-(actor.z+actor.height*0.63)
    span = sqrt(dx*dx+dy*dy+dz*dz)
    if(span > 0.01)
      dx = dx/span
      dy = dy/span
      dz = dz/span
  rank = actor.int/10'''),
 ("actor.x+(actor.frontx*0.65),actor.y+(actor.fronty*0.65)","actor.x+(dx*0.65),actor.y+(dy*0.65)"),
 ("  shot.vx = actor.frontx*0.56\n  shot.vy = actor.fronty*0.56\n  shot.vz = 0.0","  shot.vx = dx*0.56\n  shot.vy = dy*0.56\n  shot.vz = dz*0.56"))
edit(data/"KZPSANC.SRC",
 ("  int check, other, zone, rank, index\n  index = FindIndex(actor)","  int check, other, zone, rank, index\n  float centerx,centery,centerz\n  index = FindIndex(actor)\n  centerx = actor.x\n  centery = actor.y\n  centerz = actor.z\n  if(SystemGet(SYS_PRIESTWHEEL,index,13) == 1)\n    centerx = SystemGet(SYS_PRIESTWHEEL,index,10)*0.001\n    centery = SystemGet(SYS_PRIESTWHEEL,index,11)*0.001\n    centerz = SystemGet(SYS_PRIESTWHEEL,index,12)*0.001"),
 ("zone = Spawn(PARTICLE,actor.x,actor.y,actor.z+0.15,0)","zone = Spawn(PARTICLE,centerx,centery,centerz+0.15,0)"))
print("Priest and Elf native Enchant-style targeting applied")
