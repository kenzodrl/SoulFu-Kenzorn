"""Single-target INT mastery. Keep Gonne/Bazooka behavior and undead immunity."""
from pathlib import Path
import sys
data=Path(sys.argv[1])/"datadir"
def edit(path,*pairs):
    p=data/path
    s=p.read_text("latin1")
    for old,new in pairs:
        assert s.count(old)==1,(path,old,s.count(old))
        s=s.replace(old,new)
    p.write_text(s,"latin1")
edit("IGONNE.SRC",
    ('''    if(dex < 42)
      dex = 42
    AutoAim(2.1, 0.15, self.spin, self.team, dex, 6000, AUTOAIM_CRUNCH)''',
     '''    if(dex < 42+2*KZGEAR.AdvancedTraining(self,30))
      dex = 42+2*KZGEAR.AdvancedTraining(self,30)
    AutoAim(2.1, 1.8, self.spin, self.team, dex, 8192, AUTOAIM_CRUNCH)'''),
    ("self.rrtimer = 32+reload_time","self.rrtimer = 32+reload_time-6*KZGEAR.AdvancedTraining(self,30)"))
edit("PGONNE.SRC",
    ('''      damage = damage+5
      armored = FindTarget()
      if(armored)
        damage = damage+KZGEAR.SniperPierce(armored.defedge, self.misc5)''',
     '''      damage = damage+5+self.misc5
      armored = FindTarget()
      if(armored)
        damage = damage+KZGEAR.SniperPierce(armored.defedge, self.misc5)
        // Extra precision against ordinary heavy armor; do not bypass undead immunity.
        if(armored.defedge >= 6 && armored.defedge < 30)
          damage = damage+2*self.misc5+(self.misc5/2)'''))
edit("WSTATUS.SRC",
    ('''  if(item == 132)
    return 7''','''  if(item == 132)
    lo = FileReadByte(actor,88)
    if(lo > 50)
      lo = 50
    if(lo < 30 || FileReadByte(actor,204) != CLASS_GNOME)
      lo = 30
    lo = (lo - 30)/5
    lo = lo+7
    return lo'''),
    ('''  if(item == 132)
    return 9''','''  if(item == 132)
    high = RangedLow(actor,item)
    high = high+2
    return high'''),
    ('''    WindowString(YELLOW, 0.65, 5.33, "Armor piercing")''',
     '''    WindowString(YELLOW, 0.65, 5.33, "Bonus vs heavy armor")'''))
print("Sniper mastery tuning applied; Gonne and Bazooka unchanged")
