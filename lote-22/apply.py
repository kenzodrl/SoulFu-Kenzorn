"""Apply the single-gesture Tinker UI after the classic model pass."""
from pathlib import Path
import sys,shutil
here=Path(__file__).parent
src=Path(sys.argv[1])/'source'
data=Path(sys.argv[1])/'datadir'
def sub(path,a,b):
    s=path.read_text('latin1')
    assert s.count(a)==1,(path,a)
    path.write_text(s.replace(a,b),'latin1')
def region(path,a,b,value):
    s=path.read_text('latin1')
    start=s.index(a)
    end=s.index(b,start+len(a))
    sub(path,s[start:end],value)

shutil.copyfile(here/'wheel.h',src/'kz_wheel.h')
c=src/'charact.c'
sub(c,'void character_local_player_control(void)','#include "kz_wheel.h"\nvoid character_local_player_control(void)')
sub(c,'        character = local_player_character[i];\n        if(character < MAX_CHARACTER)',
      '''        character = local_player_character[i];
        if(kz_wheels[i].open && (character >= MAX_CHARACTER || !main_character_on[character] ||
            !player_device_controls_active[i])) kz_wheel_clear(i);
        if(character < MAX_CHARACTER)''')
sub(c,'                    // Generate gotoxy, based on camera rotation...',
    '''                    int on_dial=kz_wheel_input(i,character_data);
                    // Generate gotoxy, based on camera rotation...''')
sub(c,'                    *((float*) (character_data+12)) = x;\n                    *((float*) (character_data+16)) = y;\n\n\n                    // Turn off the AI timer...', '''                    if(on_dial){x=*((float*)character_data);y=*((float*)(character_data+4));}
                    *((float*) (character_data+12)) = x;
                    *((float*) (character_data+16)) = y;


                    // Turn off the AI timer...''')
for path in [src/'runsrc.c',data/'DEFINE.TXT']:
    s=path.read_text('latin1')
    assert 'SYS_TINKERWHEEL' not in s and not any(r.startswith('#define SYS_') and r.split()[2]=='231' for r in s.splitlines())
    sub(path,'#define SYS_MODELCHECKHACK', '#define SYS_TINKERWHEEL             231\n#define SYS_MODELCHECKHACK')
sub(src/'runsrc.c','                    case SYS_LOCALPLAYER:\n                        // j is the local player (0-3)...  Return value', '''                    case SYS_TINKERWHEEL:
                        i = kz_wheel_read(j,k);
                        break;
                    case SYS_LOCALPLAYER:
                        // j is the local player (0-3)...  Return value''')

# Existing buttons and callbacks still own the action and the roll. A quick
# release in a selected sector is valid even during the wind-up pose.
p=data/'ITINKER.SRC'
sub(p,'self.action == ACTION_SPECIAL_10 || self.action == ACTION_SPECIAL_11)','self.action == ACTION_SPECIAL_10 || self.action == ACTION_SPECIAL_11 || (self.class == CLASS_GNOME && self.action == ACTION_SPECIAL_12))')
sub(p,'      PDUST.Effect(1)','      if(self.class == CLASS_GNOME)\n        return TRUE\n      PDUST.Effect(1)')
region(p,'        if(self.class == CLASS_GNOME && (FileReadByte(self, 95)&32))','        if(expression == 0)\n          child.image = "FILE:=TINKASK.RGB"','')
sub(p,'  if(self.action == ACTION_SPECIAL_10)\n    // Too little time...', '''  if(self.class == CLASS_GNOME)
    expression = KZWHEEL.Plan(SystemGet(SYS_TINKERWHEEL, FindIndex(self), 1))
    if(self.action != ACTION_SPECIAL_10 && self.action != ACTION_SPECIAL_11)
      return FALSE
    if(!expression)
      self.action = ACTION_SPECIAL_12
      self.daction = ACTION_STAND
      return FALSE
    self.action = ACTION_SPECIAL_11
  if(self.action == ACTION_SPECIAL_10)
    // Too little time...''')
region(p,'    expression = ITALK.ExpressionFromAxis(self.baxis)\n    if(self.class == CLASS_GNOME)','    if(expression == 0)', '''    if(self.class == CLASS_GNOME)
      if(expression > 8)
        return KZGEAR.Build(self, expression-8)
    else
      expression = ITALK.ExpressionFromAxis(self.baxis)
''')
p=data/'KZGEAR.SRC'
region(p,'  state = FileReadByte(actor, 95)\n  if(!(state & 32))','  if(!Ready(actor, plan))','''  state = FileReadByte(actor, 95)&31
  if(plan < 1 || plan > 8)
    return FALSE
''')
sub(p,'hold plans, rig and workshop mode.','hold learned plans and the current hat. The wheel lives only during input.')
p=data/'WSTATUS.SRC'
region(p,'int Workshop(int actor)','int KZRequest(int customer,','')
sub(p,'''    if(binding.class == CLASS_GNOME && (FileReadByte(binding, 95)&32) && !gem0 && !gem3)
      Workshop(binding)''','''    if(binding.class == CLASS_GNOME && !gem0 && !gem3)
      if(SystemGet(SYS_TINKERWHEEL, self.binding, 0) >= 0)
        KZWHEEL.Draw(self, binding, player)''')
for a,b in [('Workshop W for cartridges.','Tinker > Sniper for cartridges.'),('Workshop NW for rockets.','Tinker > Bazooka for rockets.')]:
    sub(data/'PGONNE.SRC',a,b)
# Retain the eight classic blueprint numbers and eight KZGEAR plan numbers.
order=[1,2,3,4,15,16,9,10,11,12,13,14,5,6,8,7]
assert sorted(order)==list(range(1,17))
s=(here/'wheel.src').read_text()
def table(values):
    return '\n'.join(f'  if(n == {i})\n    return {v}' for i,v in enumerate(values,1))
s=s.replace('@@PLAN@@',table(order)).replace('@@ICON@@',table([f'"FILE:=RW{i}.RGB"' for i in range(1,17)]))
import math
s=s.replace("@@SECTORS@@","\n".join(f"  Segment(actor,{i+1},focus,{math.sin(i*math.pi/8):.7f},{-math.cos(i*math.pi/8):.7f})" for i in range(16)))
assert max(map(len,s.splitlines()))<250
(data/'KZWHEEL.SRC').write_text(s,'latin1')
