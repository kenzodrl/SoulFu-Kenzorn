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

# Compact status row uses the receiving local player's HUD, including non-Priests.
p=data/'WSTATUS.SRC'
sub(p,'    size = 2\n    if(gem0)\n',
    '    size = 2\n'
    '    if(!gem0 && KZPRITES.BuffStatus(binding))\n'
    '      size = 3.35\n'
    '    if(gem0)\n')
sub(p,'        WSTATUS.DrawStatusBar(6.5, 1.0, MANA_BLUE, binding.mana, binding.manamax, binding.manatap, FALSE)\n',
    '        WSTATUS.DrawStatusBar(6.5, 1.0, MANA_BLUE, binding.mana, binding.manamax, binding.manatap, FALSE)\n'
    '      KZPRITES.BuffHud(binding)\n')
