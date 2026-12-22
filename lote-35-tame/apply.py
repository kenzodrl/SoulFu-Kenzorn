"""Wire Elf Tame into the legacy item and character paths."""
from pathlib import Path
import shutil
from tame_art import write_tame_icon
import sys

root = Path(sys.argv[1])
src = root / "source"
data = root / "datadir"
here = Path(__file__).parent

def patch(path, old, new):
    value = path.read_text("latin1")
    assert value.count(old) == 1, (path, old, value.count(old))
    path.write_text(value.replace(old, new, 1), "latin1")

for name in ("rules", "engine"):
    shutil.copyfile(here / (name+".h"), src / ("kz_tame_"+name+".h"))
patch(src/"object.c", "unsigned char  main_character_on[MAX_CHARACTER];",
      "unsigned char  main_character_on[MAX_CHARACTER];\n"
      "static unsigned int kz_tame_generation[MAX_CHARACTER];\n"
      "static unsigned int kz_tame_damage_serial[MAX_CHARACTER];")
patch(src/"object.c", "                kz_priest_clear_buff(i);\n                temp_character_bone_frame",
      "                kz_priest_clear_buff(i);\n"
      "                if(!++kz_tame_generation[i]) ++kz_tame_generation[i];\n"
      "                kz_tame_damage_serial[i] = 0;\n"
      "                temp_character_bone_frame")
patch(src/"damage.c", "            // Run the damage event on the target",
      "            if(character_data[82] < start_hits) ++kz_tame_damage_serial[character];\n"
      "            // Run the damage event on the target")
patch(src/"charact.c", "void character_draw_all(unsigned char after_water, unsigned char draw_only_doors)",
      "static void kz_tame_draw_ui(void);\nstatic int kz_tame_outline(unsigned animal);\n"
      "void character_draw_all(unsigned char after_water, unsigned char draw_only_doors)")
patch(src/"charact.c", "                        onscreen_joint_character_data = character_data;\n",
      "                        onscreen_joint_character_data = character_data;\n"
      "                        const unsigned char saved_line_mode = line_mode;\n"
      "                        const unsigned char old_r=line_color[0], old_g=line_color[1], old_b=line_color[2];\n"
      "                        const int tame_line=play_game_active && !pause_active && !draw_only_doors ? kz_tame_outline(i) : 0;\n"
      "                        if(tame_line){\n"
      "                            line_mode |= 1;\n"
      "                            line_color[0]=255; line_color[1]=tame_line==2?231:204; line_color[2]=tame_line==2?75:31;\n"
      "                        }\n")
patch(src/"charact.c", "                            line_color[2] = 0;\n                        }\n",
      "                            line_color[2] = 0;\n                        }\n"
      "                        if(tame_line){\n"
      "                            line_mode=saved_line_mode;\n"
      "                            line_color[0]=old_r; line_color[1]=old_g; line_color[2]=old_b;\n"
      "                        }\n")
patch(src/"charact.c", "    // Reset the depth buffer stuff (funky thing for making layer'd textures not blip...)\n    display_depth_scene();",
      "    if(after_water && !draw_only_doors)kz_tame_draw_ui();\n"
      "    // Reset the depth buffer stuff (funky thing for making layer'd textures not blip...)\n    display_depth_scene();")
patch(src/"charact.c", "void character_update_all()",
      '#include "kz_tame_engine.h"\nvoid character_update_all()')
patch(src/"charact.c", "                    fast_run_script(main_character_script_start[i], FAST_FUNCTION_AISCRIPT, character_data);",
      "                    if(!kz_tame_hesitate(i))\n"
      "                        fast_run_script(main_character_script_start[i], FAST_FUNCTION_AISCRIPT, character_data);")
patch(src/"charact.c", "        button&=3;\n        code&=3;\n        switch(code)",
      "        button&=3;\n        code&=3;\n"
      "        if((code == BUTTON_PRESS || code == BUTTON_PRESS_AND_HOLD) && (kz_tame_actor_busy(character) || kz_tame_hesitate(character))) return;\n"
      "        switch(code)")
patch(src/"charact.c", "        kz_priest_sync(i,character,",
      "        kz_tame_input(i,character);\n        kz_priest_sync(i,character,")
patch(data/"DEFINE.TXT", "// 135 is Unused", "#define ITEM_TAME 135")
patch(data/"ITEMREG.SRC", "  RegisterItem(ITEM_TALK,",
      '  RegisterItem(ITEM_TAME, "FILE:KZTAME.RUN", "FILE:=ITAME.RGB", NULL, -1, ITEM_FLAG_ITEM | ITEM_FLAG_SPECIAL, 0, 0, 0, 0, 0)\n'
      "  RegisterItem(ITEM_TALK,")
(data/"KZTAME.SRC").write_text(
    'int GetName()\n  STANDARD.ItemName("TAME", "HOLD NEAR AN ANIMAL", 255, 0, 0, 0, 0)\n\n'
    'int Event()\n  return FALSE\n', "latin1")
patch(data/"CPLAYER.SRC", "    self.item04 = ITEM_TRIPE\n    self.item05 = ITEM_TRIPE",
      "    self.item04 = ITEM_TALK\n    self.item05 = ITEM_NONE")
patch(data/"CPLAYER.SRC", "  self.eqspec2 = ITEM_TALK\n  if(self.class == CLASS_HEALER)",
      "  self.eqspec2 = ITEM_TALK\n  if(self.class == CLASS_ELF)\n    self.eqspec2 = ITEM_TAME\n  if(self.class == CLASS_HEALER)")
patch(data/"PDROP.SRC", "                if(SystemGet(SYS_PAYINGCUSTOMER, 0, 0))\n                  // Tougher monsters",
      "                if(SystemGet(SYS_PAYINGCUSTOMER, 0, 0) && owner.class != CLASS_ELF)\n                  // Tougher monsters")
write_tame_icon(data)
# These stock animal behaviors include bespoke combat/summoning. Friendly Elf animals
# need the normal companion attack/follow loop, and released animals wander.
for name in ("CTRANCH.SRC","CGRUBMUM.SRC"):
    path = data/name
    script = path.read_text("latin1")
    start = script.index("int AIScript()")
    end = script.index("//-----------------------------------------------------------------------", start)
    ai = script[start:end]
    assert ai.count("  self = FindSelf()\n") == 1
    ai = ai.replace("  int self,", "  int owner, self,", 1)
    ai = ai.replace("  self = FindSelf()\n",
        "  self = FindSelf()\n"
        "  if(self.team == TEAM_NEUTRAL && self.aistate == STANDARD_AISTATE_WANDER)\n"
        "    STANDARD.AIScript()\n"
        "    return TRUE\n"
        "  if(self.team == TEAM_GOOD)\n"
        "    owner = FindByIndex(self.owner)\n"
        "    if(owner)\n"
        "      if(owner.class == CLASS_ELF)\n"
        "        STANDARD.AIScript()\n"
        "        return TRUE\n", 1)
    path.write_text(script[:start]+ai+script[end:], "latin1")

print("ELF_TAME: native item and full-health animal bond enabled")
