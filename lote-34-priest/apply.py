"""Priest foundation: preserve the Healer class ID and separate orb casting."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
data = root / "datadir"

def tweak(path, old, new, count=1):
    s = path.read_bytes()
    if s.count(old) != count:
        raise SystemExit(f"{path.name}: expected {count} matches for {old!r}")
    path.write_bytes(s.replace(old, new))

def patch_function(text, name, lines):
    found = list(re.finditer(r"(?m)^int " + name + r"\([^\n]*\)\n", text))
    if len(found) != 1:
        raise SystemExit(f"expected one {name} declaration")
    pos = found[0].end()
    # SSC requires all declarations before executable statements.
    while True:
        line_end = text.find("\n", pos)
        if line_end < 0:
            raise SystemExit(f"missing body for {name}")
        line = text[pos:line_end].strip()
        if line and not line.startswith(("int ", "float ", "//")):
            break
        pos = line_end + 1
    return text[:pos] + lines + text[pos:]

# Only the English display label changes; saves continue to use CLASS_HEALER.
lang = root / "language" / "ENGLISH.txt"
for eol in (b"\r\n", b"\n"):
    old = eol.join((b"Wizard", b"Healer", b"G'nome"))
    if old in lang.read_bytes():
        tweak(lang, old, eol.join((b"Wizard", b"Priest", b"G'nome")))
        break
else:
    raise SystemExit("Missing English class-name anchor")
tweak(data / "IKISS.SRC", b"HEALER'S KISS", b"PRIEST'S KISS")
actor = data / "CPLAYER.SRC"
source = actor.read_bytes()
begin = source.index(b"  if(self.class == CLASS_HEALER)\n", source.index(b"  // Stats based on class"))
end = source.index(b"  if(self.class == CLASS_GNOME)\n", begin)
old = source[begin:end]
if old.count(b"    self.manamax = 0\n") != 1:
    raise SystemExit("Missing Priest starting mana anchor")
new = old.replace(b"self.hitsmax + self.manamax + 8", b"self.hitsmax + 7").replace(b"self.dex + 6", b"self.dex + 4").replace(b"self.int + 6", b"self.int + 12").replace(b"self.manamax = 0", b"self.manamax = 8").replace(b"Bonus of 30", b"Support starting attributes")
actor.write_bytes(source[:begin] + new + source[end:])

# Loaded legacy Healers had a zero-sized pool; do not refill a depleted pool.
tweak(actor,
      b"int Refresh()\n  int self\n  self = FindSelf()\n",
      b"int Refresh()\n  int self\n  self = FindSelf()\n"
      b"  if(self.class == CLASS_HEALER && self.hits > 0 && self.manamax == 0)\n"
      b"    self.manamax = 8\n"
      b"    self.manatap = 0\n"
      b"    self.mana = 8\n"
      b"  KZPRIEST.MigrateRites(self)\n")

# Gate item actions, not possession, selling or trading.
helper = b"""int IsPriest(int actor)
  if(actor)
    if(actor.class == CLASS_HEALER)
      return CharacterScriptFile(FindIndex(actor)) == "FILE:CPLAYER.RUN"
  return FALSE

int FindRiteSlot(int actor, int item)
  int i
  i = 242
  while(i < 246)
    if(FileReadByte(actor,i) == item)
      return i
    i++
  i = 224
  while(i < 240)
    if(FileReadByte(actor,i) == item)
      return i
    i++
  return 0

int MigrateRites(int actor)
  int kiss, rite
  if(!IsPriest(actor))
    return FALSE
  kiss = FindRiteSlot(actor,ITEM_KISS)
  if(!kiss)
    return FALSE
  rite = FindRiteSlot(actor,ITEM_PRIEST_RITES)
  if(!rite)
    rite = kiss
    FileWriteByte(actor,rite,ITEM_PRIEST_RITES)
  else
    FileWriteByte(actor,kiss,ITEM_NONE)
  if(rite >= 224 && rite < 240 && actor.eqspec2 == ITEM_TALK)
    FileWriteByte(actor,rite,ITEM_TALK)
    actor.eqspec2 = ITEM_PRIEST_RITES
  return TRUE

int LegacyOrb(int item)
  if(item < ITEM_SPELL_MISSILE)
    return FALSE
  if(item > ITEM_SPELL_ICE_BRAND)
    return FALSE
  return TRUE

int BlockLegacyOrb(int actor, int item)
  if(!LegacyOrb(item))
    return FALSE
  if(!IsPriest(actor))
    return FALSE
  LocalMessage("Priest", "Use Priest spells instead of spell orbs.")
  BuzzerSound()
  return TRUE
"""
out = data / "KZPRIEST.SRC"
if out.exists():
    raise SystemExit("Priest helper already exists")
out.write_bytes(helper)
tweak(data / "WSTATUS.SRC",
      b"              // Try to do the direct usage for this item...\n",
      b"              if(KZPRIEST.BlockLegacyOrb(binding, item_type))\n"
      b"                return item_type\n"
      b"              // Try to do the direct usage for this item...\n", 2)

# Derive coverage from the shipped orb registry. 24 items share 22 scripts.
registry = (data / "ITEMREG.SRC").read_text(encoding="latin1")
entries = re.findall(r'RegisterItem\(ITEM_SPELL_\w+,\s*"FILE:(\w+)\.RUN"', registry)
scripts = set(entries)
if len(entries) != 24 or len(scripts) != 22:
    raise SystemExit("Orb registry changed; review Priest coverage")
providers = {
    "Event": ("FindSelf()", "TRUE", True),
    "Unpressed": ("FindSelf()", "FALSE", False),
    "DirectUsage": ("FindBinding()", "TRUE", True),
    "EnchantUsage": ("FindSelf()", "TRUE", False),
    "Effect": ("self", "FALSE", False),
    "FirestormXY": ("self", "FALSE", False),
    "MakePortalXY": ("self", "FALSE", False),
    "TeleportCharacterXY": ("self", "FALSE", False),
}
for script in sorted(scripts):
    path = data / (script + ".SRC")
    body = path.read_text(encoding="latin1")
    if "\nint Event()\n" not in body:
        raise SystemExit(f"{script}: missing Event")
    for name, (target, result, announce) in providers.items():
        if not re.search(r"(?m)^int " + name + r"\(", body):
            continue
        cond = (
            f"KZPRIEST.BlockLegacyOrb({target}, SystemGet(SYS_ITEMINDEX, 0, 0))"
            if announce else f"KZPRIEST.IsPriest({target})"
        )
        if name in ("MakePortalXY", "TeleportCharacterXY"):
            cond = "cost_mana && " + cond
        extra = "    ButtonHandled()\n" if name == "Event" else ""
        body = patch_function(body, name, f"  if({cond})\n{extra}    return {result}\n")
    path.write_text(body, encoding="latin1")
print(f"Priest foundation: English name, base mana 8, {len(entries)} orb entries across {len(scripts)} scripts")
