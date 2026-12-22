"""Add the Druid as class ID 8, while leaving all eight existing IDs intact."""
from pathlib import Path
import re
from shutil import copyfile
import sys

data = Path(sys.argv[1]) / "datadir"

def replace(name, old, new, count=1):
    path = data / name
    body = path.read_bytes()
    prior = old.encode("ascii")
    if body.count(prior) != count:
        raise ValueError(f"{name}: expected {count} matches of {old!r}, found {body.count(prior)}")
    path.write_bytes(body.replace(prior, new.encode("ascii")))

replace("DEFINE.TXT", "#define CLASS_HUBBIN         7",
        "#define CLASS_HUBBIN         7\n#define CLASS_DRUID          8\n#define NUM_PLAYER_CLASSES   9")
for menu in ("WSPAWN.SRC", "WLOAD.SRC"):
    replace(menu, "num_class = 8", "num_class = NUM_PLAYER_CLASSES", 2 if menu == "WSPAWN.SRC" else 1)
    replace(menu, "      StringAppend(class_string, StringLanguage(84+i), 256)",
        '      if(i == CLASS_DRUID)\n        StringAppend(class_string, "Druid", 256)\n'
        '      else\n        StringAppend(class_string, StringLanguage(84+i), 256)')
replace("WSPAWN.SRC", "  if(class > 7)\n    class = 7",
        "  if(class == CLASS_DRUID)\n    StringRandomName(string_to_overwrite, \"FILE:MYSTIC0.TXT\")\n"
        "    return TRUE\n  if(class > 7)\n    class = 7")
replace("WHISCORE.SRC", "#define MAX_CLASS 8", "#define MAX_CLASS 9")
replace("WHISCORE.SRC", "            StringAppend(String(0), StringLanguage(84+class), 255)",
        '            if(class == CLASS_DRUID)\n              StringAppend(String(0), "Druid", 255)\n'
        '            else\n              StringAppend(String(0), StringLanguage(84+class), 255)')
replace("CPLAYER.SRC", "  offset = (self.class & 7) * 80",
        "  offset = (self.class & 7) * 80\n  if(self.class == CLASS_DRUID)\n    offset = CLASS_MYSTIC * 80")
replace("CPLAYER.SRC", "  self.hits = self.hitsmax\n  self.mana = self.manamax",
        "  if(self.class == CLASS_DRUID)\n"
        "    self.hitsmax = self.hitsmax + self.manamax + 13\n"
        "    self.str = self.str + 13\n    self.dex = self.dex + 2\n    self.int = self.int + 2\n"
        "    self.manamax = 0\n    self.manatap = 0\n"
        "  self.hits = self.hitsmax\n  self.mana = self.manamax")
replace("CPLAYER.SRC", "  self.item00 = ITEM_PRAY\n  self.food",
        "  self.item00 = ITEM_PRAY\n  if(self.class == CLASS_DRUID)\n"
        "    self.item00 = ITEM_NONE\n    self.eqleft = ITEM_NONE\n    self.eqright = ITEM_DAGGER\n"
        "    self.eqbody = ITEM_BODY_1\n    self.item01 = ITEM_HEAL\n    self.item02 = ITEM_FOOD\n"
        "  self.food")
replace("CPLAYER.SRC", "  KZPRIEST.MigrateRites(self)\n",
        "  KZPRIEST.MigrateRites(self)\n"
        "  if(self.class == CLASS_DRUID)\n    self.manamax = 0\n    self.manatap = 0\n    self.mana = 0\n")
replace("WSTATUS.SRC", "      NumberString(binding.mana, binding.manamax, 51, 17, x, 4.0)",
        '      if(binding.class == CLASS_DRUID)\n        WindowString(WHITE, x, 4.0, "No mana")\n'
        '      else\n        NumberString(binding.mana, binding.manamax, 51, 17, x, 4.0)')
replace("WSTATUS.SRC", "          if(binding.manamax < statmax)",
        "          if(binding.class != CLASS_DRUID && binding.manamax < statmax)")
# Keep controller rows in their original positions, but hide the mana plus.
status = data/"WSTATUS.SRC"
raw = status.read_bytes()
start = raw.index(b"        if(binding.manamax == 0 && binding.manacst > 1)\n          StringClear(String(0))")
end = raw.index(b"        button4 = ButtonImage",start)
block = raw[start:end]
status.write_bytes(raw[:start] +
    b"        if(binding.class == CLASS_DRUID)\n          button3 = 0\n        else\n" +
    b"".join(b"  "+line for line in block.splitlines(keepends=True)) + raw[end:])

# Reuse the existing legacy-orb enforcement without altering Priest Rites or
# assigning the Druid any of the Priest's migrations/equipment.
helper = (data/"KZPRIEST.SRC").read_bytes()
gate = b"int BlockLegacyOrb(int actor, int item)\n  if(!LegacyOrb(item))\n    return FALSE\n"
if helper.count(gate) != 1:
    raise ValueError("legacy orb helper shape changed")
(data/"KZPRIEST.SRC").write_bytes(helper.replace(gate, gate +
    b'  if(NoWizardOrbsDruid(actor))\n    LocalMessage("Druid", "Druids do not use spell orbs.")\n    BuzzerSound()\n    return TRUE\n'))
with (data/"KZPRIEST.SRC").open("ab") as f:
    f.write(b'\nint NoWizardOrbsDruid(int actor)\n  if(actor)\n    if(actor.class == CLASS_DRUID)\n      return CharacterScriptFile(FindIndex(actor)) == "FILE:CPLAYER.RUN"\n  return FALSE\n')
# Covers orb effect paths and direct usage whose Priest-only check is silent.
for script in data.glob("I*.SRC"):
    raw = script.read_bytes()
    cooked = re.sub(rb"KZPRIEST.IsPriest\((self|FindSelf\(\)|FindBinding\(\))\)",
                    rb"(KZPRIEST.IsPriest(\1) || KZPRIEST.NoWizardOrbsDruid(\1))", raw) if b"KZPRIEST.BlockLegacyOrb" in raw else raw
    if cooked != raw:
        script.write_bytes(cooked)

# Import the accepted inventory assets but do not add a nonfunctional ability.
for icon in sorted(Path(__file__).with_name("icons").glob("*.PCX")):
    copyfile(icon, data/icon.name)
print("DRUID: ninth class, zero mana, existing human model and native 2D icons")
