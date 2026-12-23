"""Pilot the stock Wuff and Tranch rigs without replacing the player actor."""
from pathlib import Path
from shutil import copyfile
import sys, runpy
root=Path(sys.argv[1])
src,data=root/"source",root/"datadir"

def sub(p,old,new):
    s=p.read_bytes()
    old,new=old.encode("ascii"),new.encode("ascii")
    if s.count(old)!=1:
        raise ValueError(f"{p}: expected one {old!r}, found {s.count(old)}")
    p.write_bytes(s.replace(old,new))

here=Path(__file__).parent
for name in ("form","engine"):
    copyfile(here/(name+".h"),src/("kz_druid_"+name+".h"))
copyfile(here/"wheel.src",data/"KZDRUID.SRC")
copyfile(here/"web.src",data/"KZDWEB.SRC")
copyfile(here/"draco_fx.src",data/"KZDFIRE.SRC")
copyfile(here/"airshot.src",data/"KZDAIR.SRC")
copyfile(here/"bear_fx.src",data/"KZDBEARF.SRC")
copyfile(here/"shift_fx.src",data/"KZDSHIFT.SRC")
for p in (src/"runsrc.c",data/"DEFINE.TXT"):
    assert not any(len(l.split())>2 and l.startswith(b"#define SYS_") and l.split()[2]==b"247" for l in p.read_bytes().splitlines())
    sub(p,"#define SYS_PRIESTWHEEL","#define SYS_DRUIDFORM              247\n#define SYS_PRIESTWHEEL")
sub(src/"runsrc.c","                    case SYS_PRIESTWHEEL:",
    "                    case SYS_DRUIDFORM:\n                        i = kz_druid_read(j,k);\n                        break;\n"
    "                    case SYS_PRIESTWHEEL:")
p=src/"charact.c"
# Route hover through native physics; prototypes host later class adapter.
sub(p,"void character_update_all()\n{",
    "static void kz_druid_flight_tick(unsigned id);\nstatic void kz_druid_flight_steer(unsigned id);\nvoid character_update_all()\n{")
sub(p,"                // Update motion...  Gravity...\n",
    "                kz_druid_flight_tick(i);\n                // Update motion...  Gravity...\n")
sub(p,"            // Do frame events and callback...\n",
    "            kz_druid_flight_steer(i);\n            // Do frame events and callback...\n")
# The input adapter uses helper functions from the existing Tame and Priest wheel.
sub(p,'#include "kz_priest_native.h"\nvoid character_local_player_control',
    'void character_local_player_control')
sub(p,"void character_button_function(unsigned short character, unsigned char code, unsigned char button, unsigned char axis)\n{",
    '#include "kz_priest_native.h"\n#include "kz_druid_engine.h"\n'
    "void character_button_function(unsigned short character, unsigned char code, unsigned char button, unsigned char axis)\n{")
sub(p,"        if((code == BUTTON_PRESS || code == BUTTON_PRESS_AND_HOLD) && kz_tame_hesitate(character)) return;",
    "        if(kz_druid_button(character,code,button)) return;\n"
    "        if((code == BUTTON_PRESS || code == BUTTON_PRESS_AND_HOLD) && kz_tame_hesitate(character)) return;")
sub(p,"                    if(kz_priest_init[i]) on_dial |= kz_priest_input(i,character_data);",
    "                    if(kz_priest_init[i]) on_dial |= kz_priest_input(i,character_data);\n"
    "                    on_dial |= kz_druid_input(i,character);")
# Apply only to on-ground movement, not water/air velocity paths.
raw=p.read_bytes()
begin=raw.index(b"// Give character velocity for next time, based on frame")
anchor=b"                    vely = (vely + (vely*dexterity*0.02f));"
at=raw.index(anchor,begin)+len(anchor)
p.write_bytes(raw[:at]+b"\n                    if(character_data[204]==8 && character_data[218] && character_data[65]==ACTION_WALK)"
    b"\n                    { const float pace=character_data[218]==1?1.42f:character_data[218]==3?1.02f:character_data[218]==4?2.85f:character_data[218]==5?2.80f:2.60f; velx*=pace; vely*=pace; }"+raw[at:])

sub(src/"damage.c","            resistance = (signed char) character_data[97+DAMAGE_WOUND];",
    "            if(damage_amount && !friendly_fire && (damage_type==DAMAGE_EDGE || damage_type==DAMAGE_BASH) &&\n"
    "               character_data[204]==8 && character_data[218]==1 && character_data[219])++damage_amount;\n"
    "            resistance = (signed char) character_data[97+DAMAGE_WOUND];")

# After switching the Bear to an opaque atlas, restore the native ink pass.
sub(src/"render.c","        cartoon_line_size = (distance_to_camera+60.0f)*CHAR_LINE_SIZE;",
    "        cartoon_line_size = (distance_to_camera+60.0f)*CHAR_LINE_SIZE;\n"
    "        if(onscreen_joint_character_data[204]==8 && onscreen_joint_character_data[218]==3)\n"
    "            cartoon_line_size *= 1.08f;")

# Exclude only the Bear's complex mesh from stencil volume shadows, and
# still draw a soft native ground contact shadow in both settings.
for p in (src/"volume.c",):
    raw=p.read_bytes()
    old=b"!(main_character_data[i][104] & MORE_FLAG_NOSHADOW))"
    new=b"!(main_character_data[i][104] & MORE_FLAG_NOSHADOW) &&\n                !(main_character_data[i][204]==8 && main_character_data[i][218]==3))"
    assert raw.count(old)==2
    p.write_bytes(raw.replace(old,new))
sub(src/"soulfu.c", "        volume_shadow_draw_all();\n      }",
    "        volume_shadow_draw_all();\n        character_shadow_draw_all();\n      }")
p=src/"charact.c"
raw=p.read_bytes()
start=raw.index(b"void character_shadow_draw_all()")
end=raw.index(b"unsigned char character_draw_on_pass[MAX_CHARACTER];",start)
block=raw[start:end]
old=b"        if(main_character_on[i])"
assert block.count(old)==1
p.write_bytes(raw[:start]+block.replace(old,b"        if(main_character_on[i] && (!volumetric_shadows_on ||\n"
    b"           (main_character_data[i][204]==8 && main_character_data[i][218]==3)))")+raw[end:])
# Actor slots are recycled; the original spawn clears 216/217 but leaves
# 218/219 stale. Always initialize new Druids before their first ModelSetup.
sub(src/"object.c","                main_character_data[i][216] = 0;  // Enchant flags...",
    "                main_character_data[i][216] = 0;  // Enchant flags...\n"
    "                if(new_class==8){main_character_data[i][218]=0;main_character_data[i][219]=0;}")
p=data/"CPLAYER.SRC"
sub(p, "  int openfile, offset\n  self = FindSelf()", "  int openfile, offset, form, colors\n  self = FindSelf()")
sub(p, "  // Animations (bones)", '''  if(self.class == CLASS_DRUID)
    form = FileReadByte(self, 218)
    if(form >= 1 && form <= 5)
      colors = self.eqcol01
      self.eqcol01 = 0
      if(form == 1)
        CWUFF.ModelSetup()
        ModelAssign(self+MODEL_BASE_FILE, "FILE:KZDWOLF.RDY")
      else
        if(form == 3)
          CWUFF.ModelSetup()
          ModelAssign(self+MODEL_BASE_FILE, "FILE:KZDBEAR.RDY")
          ModelAssign(self+MODEL_CHEST_FILE, NULL)
          ModelAssign(self+MODEL_HEAD_FILE, NULL)
          ModelAssign(self+MODEL_BASE_TEX0, "FILE:KZBEAR.RGB")
          ModelAssign(self+MODEL_BASE_TEX1, "FILE:KZBEAR.RGB")
        else
          if(form == 2)
            CTRANCH.ModelSetup()
            ModelAssign(self+MODEL_BASE_FILE, "FILE:KZDSPID.RDY")
          else
            ModelAssign(self+MODEL_HEAD_FILE, NULL)
            ModelAssign(self+MODEL_CHEST_FILE, NULL)
            ModelAssign(self+MODEL_LEFT_FILE, NULL)
            ModelAssign(self+MODEL_RIGHT_FILE, NULL)
            if(form == 4)
              CBAT.ModelSetup()
              ModelAssign(self+MODEL_BASE_FILE, "FILE:KZDBAT.RDY")
            else
              self.eqcol01 = 64
              CDRAGON.ModelSetup()
              ModelAssign(self+MODEL_BASE_FILE, "FILE:KZDDRACO.RDY")
      self.eqcol01 = colors
      return TRUE

  // Animations (bones)''')
sub(p,"  STANDARD.ItemModelSetup(MODEL_LEFT_FILE)\n  STANDARD.ItemModelSetup(MODEL_RIGHT_FILE)",
    "  if(self.class != CLASS_DRUID || !KZDRUID.Shield(self.eqleft))\n"
    "    STANDARD.ItemModelSetup(MODEL_LEFT_FILE)\n  STANDARD.ItemModelSetup(MODEL_RIGHT_FILE)")
sub(p,"int DefenseRating()\n  int self\n  self = FindSelf()\n  STANDARD.DefenseRating()",
    '''int DefenseRating()
  int self, held, form
  self = FindSelf()
  held = self.eqleft
  if(self.class == CLASS_DRUID && KZDRUID.Shield(held))
    self.eqleft = ITEM_NONE
  STANDARD.DefenseRating()
  self.eqleft = held
  if(self.class == CLASS_DRUID)
    form = FileReadByte(self,218)
    if(form)
      self.defedge++
      self.defbash++
      if(form == 3)
        self.defedge++
        self.defbash++''')
sub(p,"int ButtonEvent()\n  STANDARD.ButtonEvent()",
    '''int ButtonEvent()
  int self
  self = FindSelf()
  if(self.class == CLASS_DRUID && KZDRUID.Shield(self.eqleft) && ((self.event & 3) == BUTTON_LEFT))
    ButtonHandled()
    return TRUE
  STANDARD.ButtonEvent()''')
# For stale equipped shields: keep ownership, but ignore stats, visuals and block
# input. Choosing the item in the tools remains possible to move/sell it.
# New characters carry Talk in their bag. Existing saves migrate in the
# controller path, including saves with a nonstandard item in that slot.
sub(data/"CPLAYER.SRC", "  if(self.class == CLASS_DRUID)\n    self.item00 = ITEM_NONE",
    "  if(self.class == CLASS_DRUID)\n    self.eqspec2 = ITEM_NONE\n    self.item00 = ITEM_TALK")

p=data/"WSTATUS.SRC"
anchor="  // Check for transfering unsellable/undroppable items 'tween characters..."
sub(p,anchor,'''  if(!KZDRUID.EquipOkay(binding, value1, icon2))
    return FALSE
  if(!KZDRUID.EquipOkay(from_binding, value2, icon1))
    return FALSE

'''+anchor)
sub(p,"      KZPRITES.Draw(self, binding)",
    "      KZPRITES.Draw(self, binding)\n    if(binding.class == CLASS_DRUID && !gem0 && !gem3)\n      KZDRUID.Draw(self, binding)")
# Show the class action in the same control position as other Specials,
# with the existing Druid icon. No registration or fake item required.
sub(p, "  // Get the image...  Some slots have special images...",
    '  if(icon_index == 245 && binding.class == CLASS_DRUID && item_type == ITEM_NONE)\n'
    '    return KZDRUID.AbilityIcon(x, y)\n\n'
    "  // Get the image...  Some slots have special images...")
p=data/"INONE.SRC"
sub(p,"if(self.str >= min_str && self.dex >= min_dex && self.int >= min_int && self.manamax >= min_mana)",
      "if(self.str >= min_str && self.dex >= min_dex && self.int >= min_int && self.manamax >= min_mana && KZDRUID.EquipOkay(self, item_type, offset))")

# The save contains the same actor, but never a temporary form or rig frame.
p=src/"engine.h"
sub(p,"        memcpy(a->data,main_character_data[i],sizeof a->data);",
    '''        memcpy(a->data,main_character_data[i],sizeof a->data);
        if(a->data[204]==8 && !strncmp((const char*)a->script,"CPLAYER",8) && a->data[218]){
            // A saved flying hero must never load as a hovering human.
            unsigned short flags;
            memcpy(&flags,a->data+60,2);
            if(flags&CHAR_HOVER_ON){
                flags=(flags&~(CHAR_HOVER_ON|CHAR_ON_GROUND|CHAR_ON_PLATFORM))|CHAR_GRAVITY_ON|CHAR_FALL_ON;
                memcpy(a->data+60,&flags,2);
                memset(a->data+20,0,4);
            }
            a->data[218]=0; a->data[219]=0;
            if(a->data[82])a->data[65]=a->data[66]=ACTION_STAND;
            memset(a->data+178,0,2);
            a->data[198]=a->data[199]=0;
        }''')
sys.argv=[str(here/"bear_art.py"),str(data)]
bear=runpy.run_path(str(here/"bear_art.py"),run_name="__main__")
runpy.run_path(str(here.parent/"lote-55-bear-polish"/"apply.py"))["apply"](data)
runpy.run_path(str(here/"flight_art.py"))["write_forms"](data,bear["motion"]["model_parts"])
runpy.run_path(str(here/"wheel_art.py"))["write_icons"](data)
runpy.run_path(str(here.parent/"lote-56-druid-guardian"/"apply.py"))["apply"](data)
runpy.run_path(str(here.parent/"lote-65-bear-strike"/"apply.py"))["apply"](data)
print("WILDSHAPE: native Wuff and Tranch rigs, strength gates and stat damage")


