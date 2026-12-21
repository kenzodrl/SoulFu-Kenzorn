"""Generate the inventory's read-only melee comparison from the shipped scripts."""
import re

KINDS = {"EDGE": 0, "BASH": 1, "FIRE": 3, "ICE": 4, "VOLT": 5}
VARIANTS = ("NONE", "MAGIC", "FIRE", "ICE", "VOLT", "POISON", "HOLY", "UNHOLY")


def generate(root):
    def read(name):
        return (root / name).read_text("latin1")

    defs = read("DEFINE.TXT")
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
    lines = ["int MeleeBase(int item)", "  item = item & 248"]
    for name, (lo, hi, kind) in ratings.items():
        lines.extend((f"  if(item == {name})", f"    return {1 + lo + (hi << 4) + (kind << 8)}"))
    return "\n".join(lines) + "\n  return 0\n\n"


DRAW = """int MeleeDamage(int actor, int item)
  int rating, variant, lo, hi, kind, bonus
  rating = MeleeBase(item)
  if(!rating)
    return 0
  rating--
  lo = rating & 15
  hi = (rating >> 4) & 15
  kind = rating >> 8
  variant = item & 7
  bonus = actor.str/10
  if(variant == WEAPON_VARIANT_MAGIC)
    bonus++
  if(variant >= WEAPON_VARIANT_FIRE && variant <= WEAPON_VARIANT_VOLT)
    bonus = bonus+2
    kind = variant+1
  if(variant == WEAPON_VARIANT_UNHOLY)
    bonus = bonus+3
  return 1+(lo+bonus)+((hi+bonus)<<8)+(kind<<16)

int MeleeRange(float x, float y, int item, int damage, int hue)
  int line, icon, effect
  if(!damage)
    if(item == ITEM_NONE)
      WindowString(WHITE, x, y, "Empty")
    else
      WindowString(WHITE, x, y, "Other item")
    return FALSE
  damage--
  icon = ArmorDamageIcon(damage>>16)
  WindowMegaImage(x,y-0.12, x+1.05,y-0.12, x+1.05,y+0.93, x,y+0.93, 0.0,0.0, 1.0,1.0, WHITE, ALPHA_TRANS | 255, icon)
  line = String(13)
  StringClear(line)
  StringAppendNumber(line, damage & 255, 18)
  StringAppend(line, "-", 18)
  StringAppendNumber(line, (damage>>8) & 255, 18)
  WindowString(hue, x+1.2, y, line)
  // Elemental overlays are already represented by the damage icon.
  effect = item & 7
  if(effect == WEAPON_VARIANT_MAGIC || effect >= WEAPON_VARIANT_POISON)
    icon = SystemGet(SYS_ITEMREGISTRYOVERLAY, item, 0)
    if(icon)
      x = x+4.55
      WindowMegaImage(x,y-0.12, x+1.05,y-0.12, x+1.05,y+0.93, x,y+0.93, 0.0,0.0, 1.0,1.0, WHITE, ALPHA_TRANS | 255, icon)
  return TRUE

int DrawMeleeRow(int actor, int current, int chosen, float y, int label)
  int old, new, hue, prior, proposal
  old = MeleeDamage(actor, current)
  new = MeleeDamage(actor, chosen)
  hue = WHITE
  // Only color a clear range improvement/loss for the same type and effect.
  if(old && new && ((current & 7) == (chosen & 7)))
    prior = old-1
    proposal = new-1
    if((prior >> 16) == (proposal >> 16))
      if((proposal & 255) >= (prior & 255) && ((proposal>>8) & 255) >= ((prior>>8) & 255) && proposal != prior)
        hue = GREEN
      if((proposal & 255) <= (prior & 255) && ((proposal>>8) & 255) <= ((prior>>8) & 255) && proposal != prior)
        hue = RED
  WindowString(WHITE, 0.65, y, label)
  MeleeRange(6.35, y, current, old, WHITE)
  WindowString(WHITE, 12.05, y, ">")
  MeleeRange(13.0, y, chosen, new, hue)
  return TRUE

int DrawWeaponPreview(int actor, int chosen, int hands, float top)
  WindowBorder(FALSE, -9.5, top, 19, 5.75, BORDER_BOX)
  WindowString(WHITE, 0.65, 0.25, "Weapon Hit Damage")
  if(!hands)
    WindowString(YELLOW, 0.65, 1.75, "Requirements not met")
    return TRUE
  WindowString(YELLOW, 6.35, 1.45, "Equipped")
  WindowString(YELLOW, 13.0, 1.45, "Selected")
  if(hands & 1)
    DrawMeleeRow(actor, actor.eqright, chosen, 2.80, "Right Hand")
  if(hands & 2)
    DrawMeleeRow(actor, actor.eqleft, chosen, 4.13, "Left Hand")
  return TRUE

//-----------------------------------------------------------------------
"""
