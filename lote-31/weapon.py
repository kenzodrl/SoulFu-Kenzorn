"""Generate the inventory's read-only melee comparison from the shipped scripts."""
import re

KINDS = {"EDGE": 0, "BASH": 1, "FIRE": 3, "ICE": 4, "VOLT": 5}
VARIANTS = ("NONE", "MAGIC", "FIRE", "ICE", "VOLT", "POISON", "HOLY", "UNHOLY")


def generate(root):
    def read(name):
        return (root / name).read_text("latin1")

    defs = read("DEFINE.TXT")
    # Dedicated preview evidence bytes are in the unassigned window area.
    for offset in range(72, 76):
        assert f"// Byte at {offset} is unused" in defs, offset
    for kind, n in KINDS.items():
        assert re.search(rf"^#define DAMAGE_{kind}\s+{n}\b", defs, re.M)
    for n, variant in enumerate(VARIANTS):
        assert re.search(rf"^#define WEAPON_VARIANT_{variant}\s+{n}\b", defs, re.M)

    # Cross-check the same pre-defense modifier block used for real swings.
    attack = read("PATTACK.SRC").split("int FrameEvent(", 1)[1]
    attack = attack.split("// Adjust stuff for enchantment types...", 1)[1]
    attack = attack.split("// Random bonus for Luck", 1)[0]
    ops = [s.strip().split("//")[0].rstrip() for s in attack.splitlines() if s.strip()]
    assert ops == [
        "enchantment = SystemGet(SYS_ITEMINDEX, 0, 0)&7",
        "if(enchantment == WEAPON_VARIANT_MAGIC)", "damage++",
        "flags = flags | SPECIAL_FLAG_INVERT_DEFWOUN",
        "if(enchantment == WEAPON_VARIANT_FIRE)", "damage = damage + 2", "type = DAMAGE_FIRE",
        "if(enchantment == WEAPON_VARIANT_ICE)", "damage = damage + 2", "type = DAMAGE_ICE",
        "if(enchantment == WEAPON_VARIANT_VOLT)", "damage = damage + 2", "type = DAMAGE_VOLT",
        "if(enchantment == WEAPON_VARIANT_POISON)", "flags = flags | SPECIAL_FLAG_POISON",
        "if(enchantment == WEAPON_VARIANT_HOLY)", "wound++", "flags = flags | SPECIAL_FLAG_INVERT_DEFWOUN",
        "if(enchantment == WEAPON_VARIANT_UNHOLY)", "damage = damage + 3", "flags = flags | SPECIAL_FLAG_DRAIN",
        "damage = damage + (self.str/10)",
    ], "Melee damage modifiers changed; update the preview"

    items = re.findall(
        r'^  RegisterWeapon\((ITEM_\w+),\s*"FILE:(I\w+)\.RUN"[^\n]+, ITEM_FLAG_WEAPON,',
        read("ITEMREG.SRC"), re.M,
    )
    assert len(items) == 12 and len(set(items)) == 12
    ratings = {}
    for item, name in items:
        src = read(name + ".SRC")
        assert re.search(r"^  PATTACK\.FrameEvent\(DAMAGE_TYPE, damage, wound, grip, ", src, re.M), name
        assert "damage = RollDice(1, DAMAGE_HIGH-DAMAGE_LOW+1)+DAMAGE_LOW-1" in src, name

        def define(key):
            return re.search(rf"^#define {key}\s+(\S+)", src, re.M)[1]

        lo, hi = int(define("DAMAGE_LOW")), int(define("DAMAGE_HIGH"))
        kind = KINDS[define("DAMAGE_TYPE").split("_")[1]]
        assert 0 <= lo <= hi <= 12, name
        ratings[item] = (lo, hi, kind)

    assert ratings["ITEM_DAGGER"] == (0, 2, 0)
    assert ratings["ITEM_SHORT_SWORD"] == (1, 3, 0)
    assert ratings["ITEM_SWORD"] == (1, 4, 0)
    assert ratings["ITEM_HAMMER"] == (0, 2, 1)
    lines = ["int MeleeRating(int item, int field)", "  item = item & 248"]
    for name, (lo, hi, kind) in ratings.items():
        lines.extend((f"  if(item == {name})", "    if(field == 1)", f"      return {lo}",
                      "    if(field == 2)", f"      return {hi}", "    if(field == 3)",
                      f"      return {kind}", "    return TRUE"))
    return "\n".join(lines) + "\n  return 0\n\n"


DRAW = """int MeleeBase(int item)
  return MeleeRating(item, 0)

int MeleeKind(int item)
  int variant
  variant = item & 7
  if(variant >= WEAPON_VARIANT_FIRE && variant <= WEAPON_VARIANT_VOLT)
    return variant+1
  return MeleeRating(item, 3)

int MeleeBound(int item, int field)
  int variant, amount
  amount = MeleeRating(item, field)
  variant = item & 7
  if(variant == WEAPON_VARIANT_MAGIC)
    amount++
  if(variant >= WEAPON_VARIANT_FIRE && variant <= WEAPON_VARIANT_VOLT)
    amount = amount + 2
  if(variant == WEAPON_VARIANT_UNHOLY)
    amount = amount + 3
  return amount

int MeleeRange(float x, float y, int item, int lo, int hi, int hue)
  int line, icon, effect, kind
  if(!MeleeBase(item))
    if(item == ITEM_NONE)
      WindowString(WHITE, x, y, "Empty")
    else
      WindowString(WHITE, x, y, "Other")
    return FALSE
  kind = MeleeKind(item)
  icon = ArmorDamageIcon(kind)
  WindowMegaImage(x,y-0.12, x+1.05,y-0.12, x+1.05,y+0.93, x,y+0.93, 0.0,0.0, 1.0,1.0, WHITE, ALPHA_TRANS | 255, icon)
  line = String(13)
  StringClear(line)
  StringAppendNumber(line, lo, 18)
  StringAppend(line, "-", 18)
  StringAppendNumber(line, hi, 18)
  WindowString(hue, x+1.2, y, line)
  // Elemental overlays are already represented by the damage icon.
  effect = item & 7
  if(effect == WEAPON_VARIANT_MAGIC || effect >= WEAPON_VARIANT_POISON)
    icon = SystemGet(SYS_ITEMREGISTRYOVERLAY, item, 0)
    if(icon)
      x = x+4.55
      WindowMegaImage(x,y-0.12, x+1.05,y-0.12, x+1.05,y+0.93, x,y+0.93, 0.0,0.0, 1.0,1.0, WHITE, ALPHA_TRANS | 255, icon)
  return TRUE

int DrawMeleeRow(int actor, int current, int chosen, float y, int hand)
  int lo, hi, newlo, newhi, hue, bonus, self
  self = FindSelf()
  bonus = actor.str
  bonus = (bonus / 10)
  lo = MeleeBound(current, 1)
  hi = MeleeBound(current, 2)
  newlo = MeleeBound(chosen, 1)
  newhi = MeleeBound(chosen, 2)
  lo = lo + bonus
  hi = hi + bonus
  newlo = newlo + bonus
  newhi = newhi + bonus
  // Keep preview evidence in the dedicated free byte block, never the
  // merchant state (stat08) or other WSTATUS flags.
  FileWriteByte(self, 72, newlo)
  FileWriteByte(self, 73, newhi)
  if(hand == 1)
    FileWriteByte(self, 74, hi)
    WindowString(WHITE, 0.65, y, "Right")
  else
    FileWriteByte(self, 75, hi)
    WindowString(WHITE, 0.65, y, "Left")
  hue = WHITE
  // Only color a clear range improvement/loss for the same type and effect.
  if(MeleeBase(current) && ((current & 7) == (chosen & 7)))
    if(MeleeKind(current) == MeleeKind(chosen))
      if(newlo >= lo && newhi >= hi && (newlo > lo || newhi > hi))
        hue = GREEN
      if(newlo <= lo && newhi <= hi && (newlo < lo || newhi < hi))
        hue = RED
  MeleeRange(6.35, y, current, lo, hi, WHITE)
  WindowString(WHITE, 12.15, y, ">")
  MeleeRange(13.3, y, chosen, newlo, newhi, hue)
  return TRUE

int DrawWeaponPreview(int actor, int chosen, int hands, float top)
  int self
  self = FindSelf()
  FileWriteByte(self, 72, 0)
  FileWriteByte(self, 73, 0)
  FileWriteByte(self, 74, 0)
  FileWriteByte(self, 75, 0)
  WindowBorder(FALSE, -9.5, top, 19, 6.9, BORDER_BOX)
  MockText(9.5, 0.78, compare_name)
  WindowString(WHITE, 0.65, 1.68, "Damage per hit")
  if(!hands)
    WindowString(YELLOW, 0.65, 2.85, "Requirements not met")
    return TRUE
  WindowString(YELLOW, 6.35, 2.78, "Now")
  WindowString(YELLOW, 13.3, 2.78, "New")
  if(hands & 1)
    DrawMeleeRow(actor, actor.eqright, chosen, 4.00, 1)
  if(hands & 2)
    DrawMeleeRow(actor, actor.eqleft, chosen, 5.33, 2)
  return TRUE

//-----------------------------------------------------------------------
"""
