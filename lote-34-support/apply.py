"""Connect Ward, Cleanse, Bless and Consecration to Priest Rites."""
from pathlib import Path
import shutil, sys

here=Path(__file__).parent
src, data=Path(sys.argv[1])/'source', Path(sys.argv[1])/'datadir'
def sub(p,a,b):
    s=p.read_text('latin1')
    assert s.count(a)==1,(p,a,s.count(a))
    p.write_text(s.replace(a,b),'latin1')

shutil.copyfile(here/'buffs.h',src/'kz_priest_buffs.h')
shutil.copyfile(here/'engine.h',src/'kz_priest_engine.h')
shutil.copyfile(here/'glow.src',data/'KZPGLOW.SRC')

# Two indexed, power-of-two world sprites. Dim outer collar, saturated body
# and a near-white center keep each light readable without map lighting.
for name, palette in (
    ('KPWGLO', 'ff00ff 192c54 1c6cc4 46b7ff a9e6ff f0fcff'),
    ('KPBGLO', 'ff00ff 543019 b67517 ffc73d ffe880 fffbd7'),
):
    h = bytearray(128)
    h[:4] = bytes((10,5,1,8))
    h[8] = h[10] = 31
    h[12] = h[14] = 72
    h[65:69] = bytes((1,32,0,1))
    px = bytearray()
    for y in range(32):
        for x in range(32):
            r2 = (x-15.5)**2+(y-15.5)**2
            highlight = (x-12.5)**2+(y-11.5)**2
            v = 0
            if r2 < 221: v = 1
            if r2 < 180: v = 2
            if r2 < 142: v = 3
            if r2 < 142 and highlight < 77: v = 4
            if r2 < 142 and highlight < 26: v = 5
            px.append(v)
    colors = bytes.fromhex(palette)+bytes(250*3)
    (data/f'={name}.PCX').write_bytes(h+px+bytes((12,))+colors)

# obj_spawn claims an index which might previously have belonged to an ally.
p=src/'object.c'
sub(p,'unsigned char* obj_spawn(unsigned char type,',
      'static void kz_priest_clear_buff(unsigned int i);\nunsigned char* obj_spawn(unsigned char type,')
sub(p,'                // At this point, i should be the correct index to use for this object...\n                temp_character_bone_frame',
      '                // At this point, i should be the correct index to use for this object...\n'
      '                kz_priest_clear_buff(i);\n                temp_character_bone_frame')

p=src/'damage.c'
sub(p,'signed char global_defense_rating[MAX_DAMAGE_TYPE];',
      'signed char global_defense_rating[MAX_DAMAGE_TYPE];\n#include "kz_priest_engine.h"')
sub(p,'    // <ZZ> Sets up stuff for damaging characters...\n    pnumber_file',
      '    // <ZZ> Sets up stuff for damaging characters...\n'
      '    kz_bless_arrow_script=kz_priest_damage_asset("PARROW");\n'
      '    kz_bless_swing_script=kz_priest_damage_asset("PATTACK");\n'
      '    kz_bless_gun_script=kz_priest_damage_asset("PGONNE");\n'
      '    pnumber_file')
sub(p,'            // Apply damage...\n            if(friendly_fire)',
      '            damage_amount = (unsigned short)kz_priest_damage_mod(character, damage_amount, friendly_fire, damage_type, attacker_team);\n'
      '            // Apply damage...\n            if(friendly_fire)')
sub(p,'            // Run the damage event on the target',
      '            if(!character_data[82]) kz_priest_clear_buff(character);\n'
      '            // Run the damage event on the target')

for p in (src/'runsrc.c',data/'DEFINE.TXT'):
    s=p.read_text('latin1')
    assert not any(x.lstrip().startswith('#define SYS_') and len(x.split())>2 and
                   x.split()[2]=='246' for x in s.splitlines())
    sub(p,'#define SYS_PRIESTWHEEL','#define SYS_PRIESTBUFF             246\n#define SYS_PRIESTWHEEL')
sub(src/'runsrc.c','                    case SYS_PRIESTWHEEL:',
      '                    case SYS_PRIESTBUFF:\n                        i = kz_priest_buff_apply(j,k>>2,k&3);\n                        break;\n'
      '                    case SYS_PRIESTWHEEL:')
p=data/'KZPRITES.SRC'
sub(p,'int Event()',
    (here/'rites.src').read_text('latin1')+'\n'+(here/'cleanse.src').read_text('latin1')+'\nint Event()')

# Buff HUD is read-only, resolved from the current validated binding index.
p=data/'WSTATUS.SRC'
sub(p,'  float  x, y, ypos, size\n','  int rite_status\n  float  x, y, ypos, size\n')
sub(p,'    size = 2\n    if(gem0)\n',
    '    size = 2\n'
    '    rite_status = 0\n'
    '    if(!gem0 && self.binding < MAX_CHARACTER && binding.hits > 0)\n'
    '      rite_status = SystemGet(SYS_PRIESTBUFF,self.binding,self.binding<<2)\n'
    '      if(rite_status > 0)\n'
    '        size = 3.35\n'
    '    if(gem0)\n')
sub(p,'        WSTATUS.DrawStatusBar(6.5, 1.0, MANA_BLUE, binding.mana, binding.manamax, binding.manatap, FALSE)\n',
    '        WSTATUS.DrawStatusBar(6.5, 1.0, MANA_BLUE, binding.mana, binding.manamax, binding.manatap, FALSE)\n'
    '      if(rite_status > 0)\n'
    '        RiteHud(rite_status)\n')
with p.open('a', encoding='latin1') as stream:
    stream.write("""
int RiteHud(int info)
  int charges, seconds
  charges = info & 3
  seconds = info >> 2
  if(charges)
    WindowMegaImage(0.65,1.95,1.65,1.95,1.65,2.95,0.65,2.95,0.0,0.0,1.0,1.0,WHITE,ALPHA_NONE,"FILE:=KPWARD.RGB")
    StringClear(String(0))
    StringAppendNumber(String(0),charges,12)
    WindowString(WHITE,1.9,2.0,String(0))
  if(seconds)
    WindowMegaImage(4.15,1.95,5.15,1.95,5.15,2.95,4.15,2.95,0.0,0.0,1.0,1.0,WHITE,ALPHA_NONE,"FILE:=KPBLES.RGB")
    StringClear(String(0))
    StringAppendNumber(String(0),seconds,12)
    StringAppend(String(0),"s",12)
    WindowString(WHITE,5.4,2.0,String(0))
  return TRUE
""")
