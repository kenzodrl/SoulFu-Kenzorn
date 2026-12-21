"""Wire Elf Tame into the legacy item and character paths."""
from pathlib import Path
import shutil
from struct import pack_into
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
patch(src/"charact.c", "void character_update_all()",
      '#include "kz_tame_engine.h"\nvoid character_update_all()')
patch(src/"charact.c", "                    fast_run_script(main_character_script_start[i], FAST_FUNCTION_AISCRIPT, character_data);",
      "                    if(!kz_tame_hesitate(i))\n"
      "                        fast_run_script(main_character_script_start[i], FAST_FUNCTION_AISCRIPT, character_data);")
patch(src/"charact.c", "        button&=3;\n        code&=3;\n        switch(code)",
      "        button&=3;\n        code&=3;\n"
      "        if((code == BUTTON_PRESS || code == BUTTON_PRESS_AND_HOLD) && kz_tame_hesitate(character)) return;\n"
      "        switch(code)")
patch(src/"charact.c", "        kz_priest_sync(i,character,",
      "        kz_tame_input(i,character);\n        kz_priest_sync(i,character,")
patch(data/"DEFINE.TXT", "// 135 is Unused", "#define ITEM_TAME 135")
patch(data/"ITEMREG.SRC", "  RegisterItem(ITEM_TALK,",
      '  RegisterArmor(ITEM_TAME, "FILE:KZTAME.RUN", "FILE:=ITAME.RGB", NULL, -1, ITEM_FLAG_ITEM | ITEM_FLAG_SPECIAL, 0, 0, 0, 0, 0)\n'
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
# Native 16x16 item mark: a cream paw on transparent black ink.
mask = (
    "................", "................", "....##..##......",
    "...####.###.....", "...#oo#.#o#.##..", ".##.##..###.###.",
    ".#o#........#o#.", ".###..#####.###.", "..#..##ooo##.#..",
    "....##ooooo##...", "....#ooooooo#...", "....##ooooo##...",
    ".....###o###....", ".......###......", "................",
    "................",
)
pcx = bytearray(128)
pcx[:4] = bytes((10,5,1,8))
pack_into("<6H", pcx, 4, 0,0,15,15,16,16)
pcx[65] = 1
pack_into("<2H", pcx, 66, 16,1)
pix = bytes(".#o".index(c) for row in mask for c in row)
palette = bytes.fromhex("ff00ff 16170d f9e2a2") + bytes(253*3)
(data/"=ITAME.PCX").write_bytes(pcx + pix + bytes([12]) + palette)

# The stock Tranch and Porc AI is monster-specific. Friendly Elf animals
# need the normal companion attack/follow loop, and released animals wander.
for name in ("CTRANCH.SRC","CPORC.SRC"):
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
