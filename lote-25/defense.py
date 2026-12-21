"""Limited armor penetration for the two late-game workshop rounds."""
import sys
from pathlib import Path
d=Path(sys.argv[1])/'datadir'
p=d/'KZGEAR.SRC'
s=p.read_text('latin1')
assert s.count('int Blast(int shot)')==1 and s.count('DamageTarget(DAMAGE_FIRE, 6, 1)')==1
s=s.replace('// Cosmetic explosion only.', '''// A native defense stat is a signed byte, exposed as 0..255 in scripts.
// Keep weaknesses, ordinary armor, and extreme resistances intact. This
// amount applies to one impact and never changes the target's stats.
int Pierce(int defense, int limit)
  if(defense <= 4 || defense >= 128)
    return 0
  if(defense > (4+limit))
    return limit
  return defense-4

// Cosmetic explosion only.''')
s=s.replace('DamageTarget(DAMAGE_FIRE, 6, 1)','DamageTarget(DAMAGE_FIRE, 6+Pierce(victim.deffire, 3), 1)')
p.write_text(s,'latin1')
p=d/'PGONNE.SRC'
s=p.read_text('latin1')
assert s.count('  int self, child, damage, wound\n')==1
assert s.count('      damage = damage+5\n      wound = 1')==1
s=s.replace('  int self, child, damage, wound\n','  int self, child, damage, wound, armored\n')
s=s.replace('      damage = damage+5\n      wound = 1','''      damage = damage+5
      armored = FindTarget()
      if(armored)
        damage = damage+KZGEAR.Pierce(armored.defedge, 5)
      wound = 1''')
p.write_text(s,'latin1')
print('Workshop impacts use per-target resistance without altering base rounds')
