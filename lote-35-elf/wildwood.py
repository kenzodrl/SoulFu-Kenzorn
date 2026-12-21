"""Add the Wildwood Bow without changing the earlier bows or global loot table."""
from pathlib import Path
import sys

data = Path(sys.argv[1]) / 'datadir'

def patch(name, edits):
    path = data / name
    text = path.read_text('latin1')
    for old, new in edits:
        assert text.count(old) == 1, (name, old, text.count(old))
        text = text.replace(old, new, 1)
    path.write_text(text, 'latin1')

patch('DEFINE.TXT', (
    ('// 134 is Unused', '#define ITEM_WILDWOOD_BOW   134'),
))
patch('ITEMREG.SRC', (
    ('  RegisterArmor(ITEM_LONG_BOW,', '  RegisterArmor(ITEM_WILDWOOD_BOW, "FILE:IBOW.RUN",    "FILE:=IWILD.RGB",    NULL,    300, ITEM_FLAG_LEFT, 0, 40, 0, 0, 0)\n  RegisterArmor(ITEM_LONG_BOW,'),
))
patch('IBOW.SRC', (
    ('  if(enchantment == WEAPON_VARIANT_MAGIC)\n    damage_low++',
     '  if(SystemGet(SYS_ITEMINDEX, 0, 0) == ITEM_WILDWOOD_BOW)\n    name = "WILDWOOD BOW"\n    damage_low = 4\n    damage_high = 6\n    enchantment = WEAPON_VARIANT_NONE\n  if(enchantment == WEAPON_VARIANT_MAGIC)\n    damage_low++'),
    ('      ModelAssign(self+grip, "FILE:LBOW.RDY")',
     '      if(SystemGet(SYS_ITEMINDEX, 0, 0) == ITEM_WILDWOOD_BOW)\n        ModelAssign(self+grip, "FILE:KZWILDBW.RDY")\n      else\n        ModelAssign(self+grip, "FILE:LBOW.RDY")'),
    ('      ModelAssign(self+grip+20, WHITE)\n\n\n    // See if', '      ModelAssign(self+grip+20, WHITE)\n      if(SystemGet(SYS_ITEMINDEX, 0, 0) == ITEM_WILDWOOD_BOW)\n        ModelAssign(self+grip+4, "FILE:KZWILD.RGB")\n\n\n    // See if'),
    ('  if(type == ITEM_LONG_BOW)\n    speed = speed + 0.6',
     '  if(type == ITEM_LONG_BOW || SystemGet(SYS_ITEMINDEX, 0, 0) == ITEM_WILDWOOD_BOW)\n    speed = speed + 0.6'),
    ('  PARROW.Effect(type|8, vx, vy, vz, TRUE)',
     '  if(SystemGet(SYS_ITEMINDEX, 0, 0) == ITEM_WILDWOOD_BOW)\n    PARROW.Effect(4|8|16, vx, vy, vz, TRUE)\n  else\n    PARROW.Effect(type|8, vx, vy, vz, TRUE)'),
    ('    enchantment = SystemGet(SYS_ITEMINDEX, 0, 0)&3',
     '    if(SystemGet(SYS_ITEMINDEX, 0, 0) == ITEM_WILDWOOD_BOW)\n      return FALSE\n    enchantment = SystemGet(SYS_ITEMINDEX, 0, 0)&3'),
))
patch('PARROW.SRC', (
    ('    child.misc6 = type & 8', '    child.misc6 = type & 24'),
    ('        damage++\n      if((arrow_type & 3) == WEAPON_VARIANT_MAGIC)\n        if(target.defwoun < 128)',
     '        damage++\n      if((self.misc6 & 16))\n        damage = damage + 2\n      if((arrow_type & 3) == WEAPON_VARIANT_MAGIC)\n        if(target.defwoun < 128)'),
))
patch('CCHEST.SRC', (
    ('int UnlockEffect(int self, int target, int cost_key)\n  int item, level, metal_box_item',
     'int WildwoodTreasure(int area, int subtype, int item, int roll)\n  if(area == AREA_UPPER && subtype == 3 && (item & 252) == ITEM_LONG_BOW)\n    return ITEM_WILDWOOD_BOW\n  if(area == AREA_LOWER && (subtype == 0 || subtype == 2) && roll == 1)\n    return ITEM_WILDWOOD_BOW\n  return item\n\nint UnlockEffect(int self, int target, int cost_key)\n  int item, level, metal_box_item, area, roll'),
    ('    if(GiveItemToCharacter(target, item))',
     '    area = MAPGEN.GetCurrentArea()\n    roll = 0\n    if(area == AREA_LOWER && (subtype == 0 || subtype == 2))\n      roll = RollDice(1, 16)\n    item = WildwoodTreasure(area, subtype, item, roll)\n    if(GiveItemToCharacter(target, item))'),
))
print('ELF_WILDWOOD: DEX 40, +2 over Long Bow, scoped Upper/Lower Dungeon loot')
