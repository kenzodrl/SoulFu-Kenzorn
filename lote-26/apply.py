"""Give the player a short, throttled hint on a refused opening."""
from pathlib import Path
import sys
root=Path(sys.argv[1])/'datadir'
def replace(path,original,addition):
    file=root/(path+'.SRC')
    text=file.read_text(encoding='latin1')
    assert text.count(original)==1,(path,original)
    file.write_text(text.replace(original,addition),encoding='latin1')

# Use the door's unused right hand reload timer. It does not control the
# mechanism, so a key can be used on the very next contact.
anchor='        unlock_okay = (target.keys > 0)'
replace('CDOOR',anchor,anchor+'''
        if(!unlock_okay && self.rrtimer == 0 && IndexIsLocalPlayer(FindIndex(target)))
          LocalMessage("Locked", "Town keys cost 10 coins.")
          self.rrtimer = 240''')
for name in ('CCHEST','CCHESTA'):
    # UnlockEffect is used by chests, including the metal variant. The
    # mimic's attack uses rrtimer in a separate path. Leave that timer alone.
    anchor='  subtype = self.eqcol01 >> 6\n  if((target.keys > 0 || cost_key == FALSE)'
    replace(name,anchor,'''  subtype = self.eqcol01 >> 6
  if(cost_key && target.keys == 0 && target.team == TEAM_GOOD && target.aitimer == 0)
    if(subtype != 1 && self.rrtimer == 0 && IndexIsLocalPlayer(FindIndex(target)))
      LocalMessage("Chest", "Buy a key for 10 coins.")
      self.rrtimer = 240
  if((target.keys > 0 || cost_key == FALSE)''')
    anchor='''      if(target.aitimer == 0)
        BuzzerSound()
      self.rltimer = 60'''
    replace(name,anchor,'''      if(target.aitimer == 0)
        BuzzerSound()
        if(subtype != 1 && self.rrtimer == 0 && IndexIsLocalPlayer(FindIndex(target)))
          LocalMessage("Bag full", "Free a slot. Key kept.")
          self.rrtimer = 180
      self.rltimer = 60''')
print('Door and chest feedback, no price or inventory changes')
