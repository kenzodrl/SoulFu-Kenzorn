"""Patch the pinned, already balanced game after Lot 16."""
import sys
from pathlib import Path
root=Path(sys.argv[1])
data=root/'datadir'
here=Path(__file__).parent
def patch(file,old,new,n=1):
    p=data/(file+'.SRC') if '/' not in file else root/file
    s=p.read_text('latin1')
    assert s.count(old)==n,(file,old,s.count(old))
    p.write_text(s.replace(old,new),encoding='latin1')
def before(file,anchor,text):
    patch(file,anchor,text+'\n'+anchor)
def after(file,anchor,text):
    patch(file,anchor,anchor+'\n'+text)
def part(name):
    return (here/name).read_text().rstrip()
(data/'KZGEAR.SRC').write_text(part('gear.src')+'\n')
patch('WSTATUS','state = FileReadByte(customer, 93+merchant)','state = FileReadByte(customer, 93+merchant)&3')
for n in (1,2):
    patch('WSTATUS',f'FileWriteByte(customer, 93+merchant, {n})',f'FileWriteByte(customer, 93+merchant, (FileReadByte(customer, 93+merchant)&252)|{n})')
before('WSTATUS','int KZRequest(int customer,',part('panel.src')+'\n')
before('WSTATUS','    timer = timer + SystemGet(SYS_MAINFRAMESKIP, 0, 0)*900', '''    if(binding.class == CLASS_GNOME && (FileReadByte(binding, 95)&32) && !gem0 && !gem3)
      Workshop(binding)''')
before('WSTATUS','      DefenseString(0.00, 9.0', '''      if(binding.class == CLASS_GNOME)
        CenterString(WHITE, 4.0, 0.0, KZGEAR.Title(KZGEAR.Hat(binding)))''')
before('WSTATUS','  // Check minimum stat requirements...\n  if(icon2 > 239', '''  if(icon2 == 243 && !KZGEAR.Allow(binding, value1))
    BuzzerSound()
    return FALSE
  if(icon1 == 243 && !KZGEAR.Allow(from_binding, value2))
    BuzzerSound()
    return FALSE''')
after('WSTATUS','  if(item_flags != 65535)','''    if(!KZGEAR.Allow(binding, item_type))
      color = DARK_RED''')
patch('ITEMREG','  // 132 is unused\n  // 133 is unused','''  RegisterItem(132, "FILE:IGONNE.RUN", "FILE:=IGONNE.RGB", "FILE:=OICE.RGB", 0, ITEM_FLAG_RIGHT, 0, 0, 30, 0, 0)
  RegisterItem(133, "FILE:IGONNE.RUN", "FILE:=IGONNE.RGB", "FILE:=OFIRE.RGB", 0, ITEM_FLAG_RIGHT, 0, 0, 35, 0, 0)''')
patch('ITINKER','        if(expression == 0)\n          child.image', '''        if(self.class == CLASS_GNOME && (FileReadByte(self, 95)&32))
          child.image = "FILE:=ITINKER.RGB"
          if(expression >= 1 && expression <= 6)
            child.image = "FILE:=IHELM3.RGB"
          if(expression == 7 || expression == 8)
            child.image = "FILE:=IGONNE.RGB"
          return TRUE
        if(expression == 0)
          child.image''')
before('ITINKER','    if(expression == 0)\n      // !!!BAD!!!','''    if(self.class == CLASS_GNOME)
      if(!expression || (FileReadByte(self,95)&32))
        return KZGEAR.Build(self, expression)''')
# Apply the workshop bonus to both the bulb and the real roll.
for indent in [10,4]:
    line=' '*indent+'chance = ChanceOfWorking(expression, self.int, self.class, self.level)'
    patch('ITINKER','\n'+line+'\n','\n'+line+'\n'+' '*indent+'chance = KZGEAR.Improve(self, expression, chance)\n')
patch('CPLAYER','int Refresh()\n  STANDARD.Refresh()', '''int Refresh()
  int self
  self = FindSelf()
  if(self.class == CLASS_GNOME)
    KZGEAR.Pulse(self)
  else
    STANDARD.Refresh()''')
# Compose the six head attachments from the classic models and materials.
after('CPLAYER','  // Give the character a head...', '''  if(self.class == CLASS_GNOME)
    hat_type = KZGEAR.Hat(self)
    if(hat_type == 1)
      helm_type = ITEM_HELM_1
    if(hat_type == 2)
      helm_type = ITEM_HELM_2
      steel_color = "FILE:CYELLOW.RGB"
    if(hat_type == 3)
      helm_type = ITEM_HELM_4
    if(hat_type == 4)
      helm_type = ITEM_HELM_3
    if(hat_type == 5)
      helm_type = ITEM_HELM_1
    if(hat_type == 6)
      helm_type = ITEM_HELM_5
    hat_type = FileReadByte(openfile, offset+64+subtype)''')
before('CPLAYER','  // Give the character a chest and arms...', '''  if(self.class == CLASS_GNOME)
    if(KZGEAR.Hat(self) == 1)
      ModelAssign(self+MODEL_HEAD_TEX1, "FILE:GOLD.RGB")
      ModelAssign(self+MODEL_HEAD_COLOR, YELLOW)
    if(KZGEAR.Hat(self) == 5)
      ModelAssign(self+MODEL_HEAD_TEX1, "FILE:DBLACK.RGB")
      ModelAssign(self+MODEL_HEAD_COLOR, CYAN)''')
after('PTRAP','  if(self.event == EVENT_TIMER)', '''    if(!self.misc5 && !self.misc4 && (SystemGet(SYS_MAINGAMEFRAME, 0, 0)%24) == 0)
      KZGEAR.Trap(self)''')
after('CCOPTER','        self.hoverz = self.z + 1.50','''        target = FindByIndex(self.rider)
        if(target)
          if(KZGEAR.Hat(target) == 5)
            self.hoverz = self.z + 1.90''')
# Snapshot the local characters where both room and actor arrays are visible.
after('source/room.c','#include "kz_light.h"',part('lamps.h'))
after("source/room.c","                                color_temp[0] = color_temp[1] = color_temp[2] = light;\n                            }", """                            if(kz_lamp_count && !(flags & ROOM_TEXTURE_FLAG_PAPERDOLL))
                                kz_lamp_vertex(color_temp,current_vertex_data);""")
before('source/soulfu.c','      unsigned int town_slot=0;', '''      kz_lamp_count=0;
      for(int seat=0;seat<4;seat++){
          int id=local_player_character[seat];
          if(id>=MAX_CHARACTER || !main_character_on[id]) continue;
          unsigned char *actor=main_character_data[id];
          if(actor[204]!=3 || !actor[82] || actor[88]<20 ||
              (actor[95]&28)!=4 || !(actor[94]&4) || memcmp(main_character_script_name[id],"CPLAYER",8)) continue;
          float *lamp=kz_lamps[kz_lamp_count];
          memcpy(lamp,actor,12);
          lamp[2]+=actor[175];
          if(lamp[2]>room_water_level) kz_lamp_count++;
      }''')

# Two previously unused item IDs. Preserve the original per-shot Gonne logic.
patch('IGONNE','  STANDARD.ItemName("GONNE", NULL, DAMAGE_EDGE, 2, 4, 1, 3)', '''  int kind
  kind = SystemGet(SYS_ITEMINDEX, 0, 0)
  if(kind == 132)
    STANDARD.ItemName("SNIPER", NULL, DAMAGE_EDGE, 7, 9, 1, 1)
    return TRUE
  if(kind == 133)
    STANDARD.ItemName("BAZOOKA", NULL, DAMAGE_FIRE, 6, 6, 1, 1)
    return TRUE
  STANDARD.ItemName("GONNE", NULL, DAMAGE_EDGE, 2, 4, 1, 3)''')
after('IGONNE','    ModelAssign(self+grip+20, WHITE)', '''    if(self.eqright == 132)
      ModelAssign(self+grip+4, "FILE:STEEL.RGB")
      ModelAssign(self+grip+12, "FILE:STEEL.RGB")
      ModelAssign(self+grip+20, CYAN)
    if(self.eqright == 133)
      ModelAssign(self+grip+4, "FILE:GOLD.RGB")
      ModelAssign(self+grip+20, YELLOW)''')
before('IGONNE','  return (self.dex+bonus)', '''  if(KZGEAR.Hat(self) == 3)
    bonus = bonus+5''')
before('IGONNE','  // Aim at the best enemy target...', '''  if(!KZGEAR.Allow(self, self.eqright))
    return FALSE''')
after('IGONNE','  grip = SystemGet(SYS_WEAPONGRIP, 0, 0)\n  reload_time = WEAPON_RELOAD_LONG', '''  if(!KZGEAR.Allow(self, self.eqright))
    BuzzerSound()
    return FALSE''')
after('IGONNE','        // Fire off a shot...', '''        if(self.eqright == 132)
          self.rrtimer = 32+reload_time
        if(self.eqright == 133)
          self.rrtimer = 60+reload_time''')
# A tighter aim cone with a precision floor. Keep the base Gonne unchanged.
patch('IGONNE','  AutoAim(1.5, 0.15, self.spin, self.team, dex, 8192 + (164*dex), AUTOAIM_CRUNCH)', '''  if(self.eqright == 132)
    if(dex < 42)
      dex = 42
    AutoAim(2.1, 0.15, self.spin, self.team, dex, 6000, AUTOAIM_CRUNCH)
  else
    if(self.eqright == 133)
      AutoAim(0.85, 0.15, self.spin, self.team, dex, 8192, AUTOAIM_CRUNCH)
    else
      AutoAim(1.5, 0.15, self.spin, self.team, dex, 8192 + (164*dex), AUTOAIM_CRUNCH)''')
before('PGONNE','    DamageTarget(DAMAGE_EDGE, damage, wound)', '''    if(self.misc7 == 132)
      damage = damage+5
      wound = 1''')
before('PGONNE','  if(self.event == EVENT_BLOCKED)', '''  if(self.misc7 == 133)
    if(self.event == EVENT_HIT_CHARACTER || self.event == EVENT_HIT_WALL || self.event == EVENT_HIT_FLOOR || self.event == EVENT_TIMER)
      KZGEAR.Blast(self)
    GoPoof(POOF_SELF)
    return TRUE''')
patch('PGONNE','''      i = 224
      while(i < 246)''','''      i = 224
      if(self.misc7 == 132 || self.misc7 == 133)
        i = 255
        if(owner.eqright == self.misc7 && KZGEAR.Allow(owner, self.misc7))
          found = KZGEAR.Spend(owner, self.misc7)
      while(i < 246)''')
before('PGONNE','    SmokeCloud(20, 0.10, 1.0, x, y, z)', '''    if(self.misc7 == 132)
      self.image = "FILE:LITEGONN.RGB"
      self.flags = self.flags | PART_LIGHT_ON | PART_SPIN_ON
      self.width = 0.8
      self.length = 0.8
      self.evtimer = 96
      PlaySound("FILE:BAD3.RAW", 340, 190)
      return TRUE
    if(self.misc7 == 133)
      self.image = "FILE:=GRON0.RGB"
      self.flags = self.flags | PART_SPIN_ON
      self.width = 1.3
      self.length = 1.3
      self.evtimer = 46
      self.colsize = 0.6
      SmokeCloud(12, 0.14, 1.1, x, y, z)
      PlaySound("FILE:BAD3.RAW", 170, 208)
      return TRUE''')
after('PGONNE','''  child = Spawn(PARTICLE,  0.0, 0.0, 0.0, 0)
  if(child)''','''    child.misc7 = self.eqright''')

patch('WSTATUS','  if(item_ammo > 0)', '''  if(item_type == 132 || item_type == 133)
    item_ammo = KZGEAR.Stock(binding, item_type)
  if(item_ammo > 0 || item_type == 132 || item_type == 133)''')
after('PGONNE','        // Owner is out of ammo...', '''        if(self.misc7 == 132)
          LocalMessage("Empty", "Workshop W for cartridges.")
        if(self.misc7 == 133)
          LocalMessage("Empty", "Workshop NW for rockets.")''')

# Magnetic collector: move settled loot through the original collision/collection path.
before('source/particle.c','                // Do water collisions...', '''                if((flags & PART_SLOW_ON) && (flags & PART_CHAR_COLLISION_ON) &&
                    (!memcmp(main_particle_script_name[i],"PCOIN",5) ||
                     (!memcmp(main_particle_script_name[i],"PDROP",5) &&
                      particle_data[74]>=20 && particle_data[74]<=29)))
                {
                    float *pos=(float*)particle_data;
                    float best=16.0f, dx=0.0f, dy=0.0f;
                    for(int seat=0;seat<MAX_LOCAL_PLAYER;seat++){
                        int id=local_player_character[seat];
                        if(id>=MAX_CHARACTER || !main_character_on[id]) continue;
                        unsigned char *a=main_character_data[id];
                        if(a[204]!=3 || !a[82] || a[88]<20 ||
                           (a[95]&28)!=4 || !(a[94]&4)) continue;
                        float *ap=(float*)a;
                        float tx=ap[0]-pos[0],ty=ap[1]-pos[1];
                        float d=tx*tx+ty*ty;
                        if(d>=best || fabsf(ap[2]-pos[2])>1.0f) continue;
                        int blocked=0;
                        for(int k=1;k<=16;k++){
                            float f=k/16.0f;
                            if(room_heightmap_height(roombuffer,pos[0]+tx*f,pos[1]+ty*f)>pos[2]+0.15f) blocked=1;
                        }
                        for(int k=0;k<MAX_CHARACTER;k++){
                            if(!main_character_on[k] || !(main_character_data[k][104]&MORE_FLAG_DOOR)) continue;
                            float *door=(float*)main_character_data[k];
                            for(int j=0;j<=16;j++){
                                float f=j/16.0f,ex=pos[0]+tx*f-door[0],ey=pos[1]+ty*f-door[1];
                                if(ex*ex+ey*ey<4.0f) blocked=1;
                            }
                        }
                        if(!blocked){best=d;dx=tx;dy=ty;}
                    }
                    float scale=best>0.01f && best<16.0f ? 0.08f/sqrtf(best):0.0f;
                    pos[6]=dx*scale;
                    pos[7]=dy*scale;
                }''')
