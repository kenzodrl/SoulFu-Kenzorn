"""Post-OS-ID16 throwing-weapon presentation and gesture improvements."""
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

p=src/"kz_throwkit.h"
edit(p,
 ("KZ_THROW_HOLD=12","KZ_THROW_HOLD=30"),
 ("    unsigned pressed[2];","    unsigned pressed[2];\n    unsigned char axis[2];"),
 ("static void kz_throw_sync(unsigned p,unsigned id){",'''// Queue on reaching the threshold, rather than waiting for the button release.
static int kz_throw_queue(KzThrowInput *s,unsigned char *a,unsigned b,unsigned axis,int ranged);
static int kz_throw_spear_live(unsigned id,unsigned hand,unsigned item){
    const unsigned char *script=kz_thrown_script();
    if(!script)return 0;
    for(unsigned i=0;i<MAX_PARTICLE;i++){
        unsigned char *p=main_particle_data[i];
        if(main_particle_on[i] && main_particle_script_start[i]==script &&
           kz_tame_u16(p+76)==id && p[71]==hand && kz_item_get(p,KZ_SHOT_THROWN)==item)return 1;
    }
    return 0;
}
static void kz_throw_sync(unsigned p,unsigned id){'''),
 ('''    if(s->cooling && main_game_frame-s->last_throw>=s->cooldown){
        for(unsigned h=0;h<2;h++)if(s->hidden[h]){
            s->hidden[h]=0;redraw=1;
        }
        s->cooling=0;
    }''','''    // Axes retain the existing cooldown. Spears remain hidden until the
    // actual projectile has landed, disappeared, and its return delay ended.
    unsigned elapsed=main_game_frame-s->last_throw;
    for(unsigned h=0;h<2;h++)if(s->hidden[h]){
        int spear=!kz_throw_axe(s->item[h]);
        if((!spear && elapsed>=s->cooldown) ||
           (spear && (!kz_throw_spear_live(id,h,s->item[h]) || elapsed>180))){
            s->hidden[h]=0;redraw=1;
        }
    }
    if(s->cooling && elapsed>=s->cooldown)s->cooling=0;'''),
 ('''    if(!player_device_controls_active[p] || pause_active || player_device_inventory_toggle[p]){
        s->active[0]=s->active[1]=0;
    }
    if(redraw && a[82])kz_throw_refresh(id);''','''    if(!player_device_controls_active[p] || pause_active || player_device_inventory_toggle[p] ||
       (a[204]==8 && a[218]) || !a[82]){
        s->active[0]=s->active[1]=0;
    } else {
        for(unsigned h=0;h<2;h++)if(s->active[h]==1 && main_game_frame-s->pressed[h]>=KZ_THROW_HOLD){
            s->active[h]=2; // consumed even if blocked: release never creates another attack
            kz_throw_queue(s,a,h,s->axis[h],1);
        }
    }
    if(redraw && a[82])kz_throw_refresh(id);'''),
 ("    if(a[86]<req || !kz_throw_stable(a) || kz_tame_u16(a+194+2*b))return 1;",
  "    if(s->hidden[b] || a[86]<req || !kz_throw_stable(a) || kz_tame_u16(a+194+2*b))return 1;"),
 ("        if(s->cooling && main_game_frame-s->last_throw<s->cooldown)return 1;",
  "        if(s->hidden[0] || s->hidden[1] || (s->cooling && main_game_frame-s->last_throw<s->cooldown))return 1;"),
 ("s->active[b]=1;s->pressed[b]=main_game_frame;s->item[b]=item;",
  "s->active[b]=1;s->pressed[b]=main_game_frame;s->item[b]=item;s->axis[b]=axis;"),
 ('''        if(s->active[b] && s->item[b]==item){
            s->active[b]=0;
            return kz_throw_queue(s,a,b,axis,main_game_frame-s->pressed[b]>=KZ_THROW_HOLD);
        }
        return 1;''','''        // sync above has already launched long holds. A release during
        // the first half-second is the one and only melee thrust.
        if(s->active[b]==1 && s->item[b]==item){
            s->active[b]=0;
            return kz_throw_queue(s,a,b,axis,0);
        }
        s->active[b]=0;
        return 1;'''))

# Keep the same damage and original native animation. Extend the attached
# attack sample along the spear bone, not the hit radius or behind the hero.
edit(data/"KZTHROW.SRC",
 ("PATTACK.FrameEvent(DAMAGE_EDGE,raw,1,grip,WEAPON_RANGE_EXTRA_LONG,WEAPON_RADIUS_MEDIUM,0,0)",
  "PATTACK.FrameEvent(DAMAGE_EDGE,raw,1,grip,148,WEAPON_RADIUS_MEDIUM,0,0)"),
 ("    speed = 0.72\n    AutoAim(speed,65.0,self.spin,self.team,dex,9500,AUTOAIM_CRUNCH_BALLISTIC)",
  "    speed = 0.98\n    AutoAim(speed,0.65,self.spin,self.team,dex,9500,AUTOAIM_CRUNCH)"),
 ("    KZPTHROW.Setup(child,item,str,self.spin)","    KZPTHROW.Setup(child,item,str,self.spin)\n    child.misc3 = side"))
edit(data/"WSTATUS.SRC",("Tap: thrust / Hold: throw","Tap: thrust / Hold 0.5s: throw"))

p=data/"KZPTHROW.SRC"
edit(p,
 ("  self.misc5 = 0","  self.misc0 = 0\n  self.misc1 = 0\n  self.misc2 = 0\n  self.misc5 = 0"),
 ("// One hostile impact then visual return; no ammunition, no item drops.",
  "// One hostile impact; axes return, spears fall, linger and vanish before recall."),
 ("    self.flags = self.flags | PART_GRAVITY_ON | PART_SPIN_ON\n    self.spin = spin\n    self.vspin = 8192\n    self.width = 1.4\n    self.length = 1.4\n    self.evtimer = 18",
  "    self.flags = self.flags | PART_SPIN_ON\n    self.spin = 0\n    self.vspin = 4096\n    self.width = 1.4\n    self.length = 1.4\n    self.evtimer = 23"),
 ("    self.width = 0.65\n    self.length = 3.0","    self.spin = spin\n    self.trail = 0\n    self.width = 0.65\n    self.length = 3.0"),
 ("int BeginReturn()\n",'''int SpearLand()
  int self
  self = FindSelf()
  self.misc5 = 3
  self.flags = 0
  self.vx = 0.0
  self.vy = 0.0
  self.vz = 0.0
  self.timer = 0
  self.evtimer = 18
  return TRUE

int SpearFall()
  int self
  self = FindSelf()
  self.misc5 = 2
  self.flags = PART_GRAVITY_ON | PART_WALL_COLLISION_ON
  self.vx = self.vx*0.55
  self.vy = self.vy*0.55
  if(self.vz > 0.0)
    self.vz = 0.0
  self.timer = 0
  self.evtimer = 28
  return TRUE

int BeginReturn()
'''),
 ("  if(self.misc5)\n    owner = FindOwner()","  if(self.misc5 == 1)\n    owner = FindOwner()"),
 ('''  if(self.misc5)
    if(self.event == EVENT_TIMER)
      GoPoof(POOF_SELF)
    return TRUE''','''  if(self.misc5 == 2)
    if(self.event == EVENT_HIT_FLOOR)
      return SpearLand()
    if(self.event == EVENT_TIMER || self.event == EVENT_HIT_WATER)
      return SpearLand()
    if(self.event == EVENT_HIT_WALL || self.event == EVENT_BLOCKED)
      self.x = self.lastx
      self.y = self.lasty
      self.vx = 0.0
      self.vy = 0.0
    return TRUE
  if(self.misc5 == 3)
    if(self.event == EVENT_TIMER)
      self.misc5 = 4
      self.alpha = 0
      self.evtimer = 12
    return TRUE
  if(self.misc5 == 4)
    if(self.event == EVENT_TIMER)
      GoPoof(POOF_SELF)
    return TRUE
  if(self.misc5 == 1)
    if(self.event == EVENT_TIMER)
      GoPoof(POOF_SELF)
    return TRUE'''),
 ('''    return BeginReturn()
  if(self.event == EVENT_TIMER || self.event == EVENT_HIT_FLOOR || self.event == EVENT_HIT_WALL || self.event == EVENT_HIT_WATER || self.event == EVENT_BLOCKED)
    return BeginReturn()''','''    if(KZTHROW.IsSpear(SystemGet(SYS_ITEMSLOT,self,72)))
      return SpearFall()
    return BeginReturn()
  if(self.event == EVENT_TIMER || self.event == EVENT_HIT_FLOOR || self.event == EVENT_HIT_WALL || self.event == EVENT_HIT_WATER || self.event == EVENT_BLOCKED)
    if(KZTHROW.IsSpear(SystemGet(SYS_ITEMSLOT,self,72)))
      if(self.event == EVENT_HIT_FLOOR)
        return SpearLand()
      if(self.event == EVENT_HIT_WALL || self.event == EVENT_BLOCKED)
        self.x = self.lastx
        self.y = self.lasty
        self.vx = 0.0
        self.vy = 0.0
      return SpearFall()
    return BeginReturn()'''))
edit(src/"charact.c",
 ("        kz_tame_input(i,character);",
  "        kz_tame_input(i,character);\n        kz_throw_sync(i,character);"),
 ("                    kz_throw_sync(i,character);\n",""))
copyfile(here/"render.h",src/"kz_throw_render.h")
edit(src/"particle.c",
 ("void particle_draw(unsigned char* particle_data)\n", '#include "kz_throw_render.h"\n\nvoid particle_draw(unsigned char* particle_data)\n'),
 ("    // Figure out the texture...\n    texture = model_slot_get_ptr(particle_data+44);",
  "    if(kz_throw_draw_3d(particle_data))return;\n    // Figure out the texture...\n    texture = model_slot_get_ptr(particle_data+44);"),
 ("            // Spin\n", """            // Capture the actual initial aim and tick pose independently of rendering.
            if(main_particle_script_start[i] && main_particle_script_start[i]==kz_thrown_script())
                kz_throw_pose_tick(particle_data,kz_item_get(particle_data,KZ_SHOT_THROWN));

            // Spin
"""))
# Validate the asset plane and bounds on which the renderer relies.
from struct import unpack_from
for name in ("HATCHET","BAXE","KZSPEAR","KZLANCE"):
    raw=(data/(name+".DDD")).read_bytes()
    n=unpack_from(">H",raw,12)[0]
    verts=[unpack_from(">hhh",raw,20+9*i) for i in range(n)]
    extents=[max(axis)-min(axis) for axis in zip(*verts)]
    assert extents[2]>extents[0]>extents[1], (name,extents)
    if name in ("KZSPEAR","KZLANCE"):
        scale=unpack_from(">H",raw,0)[0]/20000.0
        limit=(0.49 if name=="KZLANCE" else 0.238,0.124,3.06 if name=="KZLANCE" else 2.59)
        assert all(abs(v[0]*scale)<=limit[0]+1e-5 and abs(v[1]*scale)<=limit[1]+1e-5 and -1.63-1e-5<=v[2]*scale<=limit[2]+1e-5 for v in verts),(name,scale)
print("Throw feedback: exact 3D assets, automatic half-second spear gesture, extended thrust and fall/recall lifecycle")
