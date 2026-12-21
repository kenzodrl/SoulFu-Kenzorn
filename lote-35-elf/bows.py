"""Use Dexterity for weapon-fired arrows without changing other projectiles."""
from pathlib import Path
import sys

data=Path(sys.argv[1])/'datadir'
def patch(name, edits):
    path=data/name
    text=path.read_text(encoding='latin1')
    for old,new in edits:
        assert text.count(old)==1,(name,old,text.count(old))
        text=text.replace(old,new,1)
    path.write_text(text,encoding='latin1')

# RegisterArmor copies these requirements to magic, fire and ice variants.
# The starter Elf has at least 15 DEX, so it can always use its starting Bow.
patch('ITEMREG.SRC',(
    ('50, ITEM_FLAG_LEFT,  0, 0, 0, 0, 0)\n  RegisterArmor(ITEM_LONG_BOW,',
     '50, ITEM_FLAG_LEFT,  0, 10, 0, 0, 0)\n  RegisterArmor(ITEM_LONG_BOW,'),
    ('200, ITEM_FLAG_LEFT, 20, 0, 0, 0, 0)',
     '200, ITEM_FLAG_LEFT, 0, 20, 0, 0, 0)'),
))

# Launch bit 8 is copied to a spare byte instead of mixing it with the
# existing enchantment bits and long-bow bonus.
patch('IBOW.SRC',(
    ('int name, enchantment, binding, strength','int name, enchantment, binding, bonus'),
    ('  strength = 0','  bonus = 0'),
    ('    strength = binding.str','    bonus = binding.dex/10'),
    ('  damage_low = damage_low + (strength/10)\n  damage_high = damage_high + (strength/10)',
     '  damage_low = damage_low + bonus\n  damage_high = damage_high + bonus'),
    ('  PARROW.Effect(type, vx, vy, vz, TRUE)','  PARROW.Effect(type|8, vx, vy, vz, TRUE)'),
))
patch('PARROW.SRC',(
    ('      if(owner)\n        damage = damage + (owner.str/10)',
     '      if(owner)\n        if(self.misc6)\n          damage = damage + (owner.dex/10)\n        else\n          damage = damage + (owner.str/10)'),
    ('    child.misc7 = type\n','    child.misc6 = FALSE\n    child.misc7 = type\n'),
    ('    child.misc7 = type & 7','    child.misc6 = type & 8\n    child.misc7 = type & 7'),
))
print('ELF_BOW_DEX: only weapon-fired arrows use the Dexterity bonus')
