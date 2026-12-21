"""Generate read-only armor comparisons from the game's defense scripts."""
import re
import sys
from pathlib import Path

import weapon

KINDS = ("EDGE", "BASH", "ACID", "FIRE", "ICE", "VOLT", "WOUND")
SLOTS = ("HELM", "BODY", "LEGS")


def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError(f"Expected one anchor: {old!r}")
    return s.replace(old, new, 1)


def read(root, name):
    return (root / (name + ".SRC")).read_text("latin1")


def generate(root):
    standard = read(root, "STANDARD")
    boost = standard.split("int DefenseBoost(", 1)[1].split("//-----", 1)[0]
    boost_ops = [line.strip() for line in boost.splitlines()[1:] if line.strip()]
    assert boost_ops == [
        "if(variant == ARMOR_VARIANT_NONE)", "return FALSE",
        "SystemSet(SYS_DEFENSERATING, 0, DAMAGE_EDGE, 1)",
        "SystemSet(SYS_DEFENSERATING, 0, DAMAGE_BASH, 1)",
        "if(variant == ARMOR_VARIANT_FIRE)",
        "SystemSet(SYS_DEFENSERATING, 0, DAMAGE_FIRE, multiplier)", "return TRUE",
        "if(variant == ARMOR_VARIANT_ICE)",
        "SystemSet(SYS_DEFENSERATING, 0, DAMAGE_ICE, multiplier)", "return TRUE",
    ], "Armor variant rules changed; update the comparison"
    defs = (root / "DEFINE.TXT").read_text("latin1")
    for idx, kind in enumerate(KINDS):
        assert re.search(rf"^#define DAMAGE_{kind}\s+{idx}\b", defs, re.M)
    for idx, variant in enumerate(("NONE", "MAGIC", "FIRE", "ICE")):
        assert re.search(rf"^#define ARMOR_VARIANT_{variant}\s+{idx}\b", defs, re.M)
    table = []
    equipment = read(root, "ITEMREG")
    for slot in SLOTS:
        for grade in range(1, 6):
            name = f"{slot}_{grade}"
            match = re.search(rf"RegisterArmor\(ITEM_{name},\s+\"FILE:(I\w+)\.RUN\"", equipment)
            assert match, name
            rows = read(root, match[1]).split("DefenseRating()", 1)[1].split("//-----", 1)[0]
            ops = [line.strip() for line in rows.splitlines() if line.strip() and not line.lstrip().startswith("//")]
            assert ops[:2] == ["int variant", "variant = SystemGet(SYS_ITEMINDEX, 0, 0) & 3"], name
            multiplier = re.fullmatch(r"STANDARD\.DefenseBoost\(variant, (\d+)\)", ops[2])
            vals = dict(re.findall(r"SystemSet\(SYS_DEFENSERATING, 0, DAMAGE_(\w+),\s*(-?\d+)\)", "\n".join(ops[3:])))
            assert multiplier and set(vals) == set(KINDS) and len(ops) == 10, name
            for variant in range(4):
                rating = [int(vals[k]) for k in KINDS]
                if variant:
                    rating[0] += 1
                    rating[1] += 1
                if variant in (2, 3):
                    rating[variant + 1] += int(multiplier[1])
                assert all(-8 <= v <= 7 for v in rating), (name, rating)
                packed = sum((v + 8) << (4*i) for i, v in enumerate(rating))
                assert [((packed >> (4*i)) & 15)-8 for i in range(7)] == rating
                table += [(f"(ITEM_{name}|{variant})" if variant else f"ITEM_{name}", packed, rating)]
    expected = dict((name, rating) for name, _, rating in table)
    delta = [a-b for a,b in zip(expected["ITEM_BODY_3"], expected["ITEM_BODY_1"])]
    assert delta == [2,1,-1,-1,-1,1,0], delta
    assert len(table) == 60
    body = "".join(f"  if(item == {item})\n    return {packed}\n" for item, packed, _ in table)
    return "int ArmorRatings(int item)\n" + body + "  return 143165576\n\n"


DRAW = """int ArmorCurrent(int actor, int item)
  int base
  base = item & 252
  if(base >= ITEM_HELM_1 && base <= ITEM_HELM_5)
    if(actor.sflags & SCRIPT_ALLOW_HELM)
      return actor.eqhelm
    return -1
  if(base >= ITEM_BODY_1 && base <= ITEM_BODY_5)
    if(actor.sflags & SCRIPT_ALLOW_BODY)
      return actor.eqbody
    return -1
  if(base >= ITEM_LEGS_1 && base <= ITEM_LEGS_5)
    if(actor.sflags & SCRIPT_ALLOW_LEGS)
      return actor.eqlegs
  return -1

int ArmorDamageIcon(int kind)
  if(kind == DAMAGE_EDGE)
    return "FILE:=ISSWORD.RGB"
  if(kind == DAMAGE_BASH)
    return "FILE:=IHAMMER.RGB"
  if(kind == DAMAGE_ACID)
    return "FILE:=KZACID.RGB"
  if(kind == DAMAGE_FIRE)
    return "FILE:=OFIRE.RGB"
  if(kind == DAMAGE_ICE)
    return "FILE:=OICE.RGB"
  if(kind == DAMAGE_VOLT)
    return "FILE:=OVOLT.RGB"
  return NULL

int ArmorDelta(float x, float y, int kind, int change)
  int line, hue, marker
  marker = ArmorDamageIcon(kind)
  line = String(13)
  hue = GREEN
  StringClear(line)
  if(marker)
    WindowMegaImage(x,y-0.1, x+1.4,y-0.1, x+1.4,y+1.3, x,y+1.3, 0.0,0.0, 1.0,1.0, WHITE, ALPHA_TRANS | 255, marker)
  else
    WindowString(WHITE, x, y, "W")
  if(change > 0)
    StringAppend(line, "+", 18)
  else
    StringAppend(line, "-", 18)
    change = 0-change
    hue = RED
  StringAppendNumber(line, change, 18)
  WindowString(hue, x+1.65, y+0.1, line)
  return TRUE

int DrawArmorPreview(int actor, int item, float top)
  int current, proposed, previous, kind, delta, count, caption
  float x, y
  current = ArmorCurrent(actor, item)
  if(current < 0)
    return FALSE
  proposed = ArmorRatings(item)
  previous = ArmorRatings(current)
  WindowBorder(FALSE, -9.5, top, 19, 6.9, BORDER_BOX)
  MockText(9.5, 0.78, compare_name)
  kind = item & 252
  if(kind < ITEM_BODY_1)
    caption = "Helmet Defense"
  else
    if(kind < ITEM_LEGS_1)
      caption = "Body Armor Defense"
    else
      caption = "Leg Armor Defense"
  WindowString(WHITE, 0.65, 1.68, caption)
  if(current == ITEM_NONE)
    WindowString(YELLOW, 0.65, 2.72, "No armor equipped")
  else
    WindowString(YELLOW, 0.65, 2.72, "vs. Equipped")
  if(previous == proposed)
    WindowString(WHITE, 0.65, 3.89, "No defense change")
    return TRUE
  count = 0
  kind = 0
  while(kind < 7)
    delta = ((proposed >> (kind*4)) & 15)-((previous >> (kind*4)) & 15)
    if(delta)
      x = 0.65+((count%4)*4.45)
      y = 3.89+((count/4)*1.55)
      ArmorDelta(x, y, kind, delta)
      count++
    kind++
  return TRUE

//-----------------------------------------------------------------------
"""


def make_acid_icon(root):
    """Write a tiny indexed PCX. Palette index 0 is the engine's transparency key."""
    rows = (
        "................",
        ".......##.......",
        ".......##.......",
        "......#oo#......",
        "......#oo#......",
        ".....#ooo+#.....",
        "....#o+ooo+#....",
        "....#++oooo#....",
        "...#+++ooooo#...",
        "...#o+oooooo#...",
        "...#oooooooo#...",
        "....#oooooo#....",
        ".....#oooo#.....",
        "......####......",
        "................",
        "................",
    )
    palette = bytes.fromhex("ff00ff 182218 58b64d c8f192") + bytes(252 * 3)
    header = bytearray(128)
    header[0:4] = bytes((10, 5, 1, 8))
    header[8] = header[10] = 15
    header[12] = header[14] = 72
    header[65:69] = bytes((1, 16, 0, 1))
    assert len(rows) == 16 and all(len(row) == 16 for row in rows)
    pixels = bytes(".#o+".index(p) for row in rows for p in row)
    (root / "=KZACID.PCX").write_bytes(header + pixels + bytes((12,)) + palette)


def apply(root):
    make_acid_icon(root)
    generic = read(root, "GENERIC")
    start = generic.index("int ItemNameDamage(")
    stop = generic.index("//-----------------------------------------------------------------------", start)
    name = generic[start:stop]
    name = name[:name.index("  if(wound_low > 0 || wound_high > 0)")] + '  StringAppend(NAME_STRING, ")", 256)\n\n\n'
    name = once(name, '  StringAppend(NAME_STRING, " (", 256)\n',
                '  if(damage_type == DAMAGE_WOUND || (damage_low <= 0 && damage_high <= 0))\n    return FALSE\n  StringAppend(NAME_STRING, " (", 256)\n')
    name = once(name, '    if(damage_type == DAMAGE_WOUND)\n      StringAppend(NAME_STRING, "WOUND: ", 256)\n', '')
    assert '"WOUND: "' not in name
    (root / "GENERIC.SRC").write_text(generic[:start] + name + generic[stop:], "latin1")
    w = read(root, "WSTATUS")
    w = once(w, "// stat09w unused", "#define compare_item self.stat09l\n#define compare_hands self.stat09h\n#define compare_name String(12)")
    w = once(w, "int RowIcon(int icon_index, float x, float y)\n",
             generate(root) + DRAW + weapon.generate(root) + weapon.DRAW + "int RowIcon(int icon_index, float x, float y)\n")
    w = once(w, "      AddEquipHint(binding, min_str, min_dex, min_int, min_mana)\n",
             """      AddEquipHint(binding, min_str, min_dex, min_int, min_mana)
      if(gem3 && !icon_drag && (icon_index == joy_index || (mouseover && !joy_mode)))
        if((icon_index >= 224 && icon_index < 240) || (icon_index >= 140 && icon_index < 146))
          if(ArmorCurrent(binding, item_type) >= 0)
            show_compare = TRUE
            compare_item = item_type
          else
            if(MeleeBase(item_type) || RangedFamily(item_type))
              show_compare = TRUE
              compare_item = item_type
              if(binding.str >= min_str && binding.dex >= min_dex && binding.int >= min_int && binding.manamax >= min_mana && KZGEAR.Allow(binding, item_type))
                if(item_flags & GetSlotFlags(243))
                  compare_hands = compare_hands | 1
                if(item_flags & GetSlotFlags(242))
                  compare_hands = compare_hands | 2
          if(show_compare)
            StringClear(compare_name)
            StringAppend(compare_name, NAME_STRING, 256)
""")
    w = once(w, "    // Title bar\n    TitleBar(TRUE, 0.0, 0.0, name)",
             "    compare_item = ITEM_NONE\n    compare_hands = 0\n    // Title bar\n    TitleBar(TRUE, 0.0, 0.0, name)")
    w = once(w, "  int mouseover\n", "  int mouseover, show_compare\n")
    w = once(w, "  name_valid = FALSE\n", "  name_valid = FALSE\n  show_compare = FALSE\n")
    w = once(w, "      if(name_valid && (icon_index == joy_index || (mouseover && !joy_mode && !icon_drag)))",
             "      if(!show_compare && name_valid && (icon_index == joy_index || (mouseover && !joy_mode && !icon_drag)))")
    # The footer gets bottom space, not a floating overlay between HP and Items.
    w = once(w, "    // Draw conditional windows...\n", "    ypos = y\n    // Draw conditional windows...\n")
    w = once(w, "  size = size + 1.75 + 11.75\n", "  size = size + 1.75 + 19.15\n")
    w = once(w, "    size = size+11.75\n  if(shop_on && gem3)",
             "    size = size+19.15\n  if(shop_on && gem3)")
    w = once(w, "    timer = timer + SystemGet(SYS_MAINFRAMESKIP, 0, 0)*900",
             """    if(gem3 && compare_item != ITEM_NONE)
      if(MeleeBase(compare_item))
        DrawWeaponPreview(binding, compare_item, compare_hands, ypos+0.15)
      else
        if(RangedFamily(compare_item))
          DrawRangedPreview(binding, compare_item, compare_hands, ypos+0.15)
        else
          DrawArmorPreview(binding, compare_item, ypos+0.15)
    timer = timer + SystemGet(SYS_MAINFRAMESKIP, 0, 0)*900""")
    (root / "WSTATUS.SRC").write_text(w, "latin1")
    print("Compared 60 armor variants without mutating gear, stats, or prices")


if __name__ == "__main__":
    apply(Path(sys.argv[1]))
