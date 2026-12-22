"""Patch SDL input boundaries, remapping and existing vehicle scripts."""
from pathlib import Path
import shutil,sys

root=Path(sys.argv[1])
def once(s,x,y):
    if s.count(x)!=1: raise ValueError((x,s.count(x)))
    return s.replace(x,y)
def section(s,a,b,y):
    start=s.index(a)
    return once(s,s[start:s.index(b,start)],y)
p=root/'source/input.c'
shutil.copyfile(Path(__file__).with_name('kz_input.h'),p.with_name('kz_input.h'))
s=p.read_text(encoding='latin1')
s=once(s,'void input_update(void)','#include "kz_input.h"\n\nvoid input_update(void)')
s=once(s,'    repeat(i, MAX_JOYSTICK)\n    {\n        if (joystick_instance_id_mapping[i] == instance_id)',
       '    if(instance_id<0) return MAX_JOYSTICK;\n    repeat(i, num_joystick)\n    {\n        if (joystick_instance_id_mapping[i] == instance_id)')
s=section(s,'    // Turn on the joysticks','    atexit(input_free_joysticks);','''    SDL_JoystickEventState(SDL_ENABLE);
    kz_refresh_pads(0);
''')
s=section(s,'                // refresh joystick mapping','#ifdef __ANDROID__','''                kz_refresh_pads(1);
                break;

''')
s=section(s,'                    } else if (event.jaxis.axis == 2','            case SDL_JOYHATMOTION:', '''                    } else if (event.jaxis.axis == 2 || event.jaxis.axis == 5) {
                        kz_button(event.jaxis.which, event.jaxis.axis+trigger_offset, event.jaxis.value>trigger_threshold);
                    } else {
                        kz_right_stick(event.jaxis.which, event.jaxis.axis, event.jaxis.value);
                    }
                }
                break;
            case SDL_JOYBUTTONUP:
            case SDL_JOYBUTTONDOWN:
                if(event.jbutton.button<19) {
                    int pad=input_map_joystick_instance_id(event.jbutton.which);
                    kz_button(pad, event.jbutton.button+1, event.type==SDL_JOYBUTTONDOWN);
                }
                break;
''')
for kind,member in [('AXIS','jaxis'),('HAT','jhat')]:
    old='case SDL_JOY'+kind+'MOTION:\n                event.jbutton.which = input_map_joystick_instance_id(event.jbutton.which);'
    s=once(s,old,old.replace('jbutton',member))
s=once(s, "event.jaxis.which = input_map_joystick_instance_id(event.jaxis.which);", "event.jaxis.which = input_map_joystick_instance_id(event.jaxis.which);\n                event.jaxis.axis = kz_axis(event.jaxis.which,event.jaxis.axis);")
s=section(s,'                if(event.jhat.which < MAX_JOYSTICK) {','            case SDL_JOYDEVICEADDED:',"""                if (event.jhat.hat==0) {
                    kz_button(event.jhat.which,dpad_offset,event.jhat.value & SDL_HAT_UP);
                    kz_button(event.jhat.which,dpad_offset+1,event.jhat.value & SDL_HAT_DOWN);
                    kz_button(event.jhat.which,dpad_offset+2,event.jhat.value & SDL_HAT_LEFT);
                    kz_button(event.jhat.which,dpad_offset+3,event.jhat.value & SDL_HAT_RIGHT);
                }
                break;
""")
s=once(s,'unsigned short last_btn_pressed = 0;','')
p.write_text(s,encoding='latin1')

p=root/'source/runsrc.c'
s=p.read_text(encoding='latin1')
s=section(s,'                    case SYS_LASTKEYPRESSED:', '                    case SYS_CURSORLASTPOS:',"""                    case SYS_LASTKEYPRESSED:
                        i=kz_remap_key(j);
                        break;
""")
p.write_text(s,encoding='latin1')

p=root/'datadir/WCONTROL.SRC'
s=p.read_text(encoding='latin1')
s=once(s,'  // Pick mode by device number...',"""  // Keep the visible choice aligned with the device after hotplug.
  i = SystemGet(SYS_PLAYERDEVICE, player, PLAYER_DEVICE_TYPE)
  if((device>>8) != i)
    device = i << 8
  // Pick mode by device number...""")
p.write_text(s,encoding='latin1')

p=root/'datadir/CROWBOAT.SRC' 
s=p.read_text(encoding='latin1')
s=once(s,'  if(self.event == EVENT_DISMOUNTED)\n    self.aitimer = 5','''  if(self.event == EVENT_DISMOUNTED)
    self.gotox = self.x
    self.gotoy = self.y
    self.target = 65535
    self.aitimer = 1''')
s=once(s,'    if(self.flags & CHAR_IN_WATER)\n      // Turn in water...', '''    if(self.flags & CHAR_HOVER_ON)
      self.flags = self.flags & (65535-CHAR_HOVER_ON)
      self.flags = self.flags | CHAR_GRAVITY_ON
    if(self.flags & CHAR_IN_WATER)
      // Turn in water...''')
p.write_text(s,encoding='latin1')

# Cap only Gonne vertical tracking. Keep XY speed and the aiming cone.
p=root/'datadir/IGONNE.SRC'
s=p.read_text(encoding='latin1')
s=once(s,'AutoAim(1.5, 0.0, self.spin','AutoAim(1.5, 0.15, self.spin')
p.write_text(s,encoding='latin1')
