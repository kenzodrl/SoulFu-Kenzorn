"""Regression checks on the shipped script pairs and simulated decisions."""
from pathlib import Path
import re,sys
from types import SimpleNamespace as O
root=Path(sys.argv[1])
def read(name):
    assert (root/(name+'.RUN')).stat().st_size>0
    return (root/(name+'.SRC')).read_text(encoding='latin1')
tranch=read('CTRANCH').split('int AIScript()')[1].split('int Refresh()')[0]
body=tranch.split('    if(FindPath())')[1].split('    x = self.x - target.x')[0]
assert 'return 0' in body.split('    else')[1]
assert 'STANDARD.KZSafeRoute(target.x,target.y)' in tranch
assert '    self.aitimer = 10 + RollDice' in tranch
porc=read('CPORC')
expr=re.search(r'if\((distance > 400\.0[^\n]+)\)',porc)[1].replace('||','or')
reject=eval('lambda self,target,distance: '+expr,dict(TEAM_NEUTRAL=0,ACTION_KNOCK_OUT=7))
for distance,team,hp,action,want in [(400,2,1,1,False),(401,2,1,1,True),(5,0,1,1,True),
                                   (5,1,1,1,True),(5,2,0,1,True),(5,2,1,7,True)]:
    assert reject(O(team=1),O(team=team,hits=hp,daction=action),distance)==want
wuff=read('CWUFF').split('if(self.event == EVENT_DISMOUNTED)')[1].split('if(self.event == EVENT_SECONDARY_TIMER)')[0]
assert wuff.index('self.action = ACTION_BLOCK_END')<wuff.index('ButtonPress(')
assert wuff.count('BUTTON_UNPRESS')==4
assert 'self.action = ACTION_THRUST_RIGHT' in wuff
bird=read('CCARRION')
assert bird.index('i = SystemGet(SYS_ITEMSLOT, self, 242+event)') < bird.index('STANDARD.RestrictedButtonEvent()')
assert 'if(self.eqspec1 == ITEM_NONE)\n      ButtonPress(BUTTON_PRESS_AND_HOLD, BUTTON_SPECIAL1, 40)' in bird
assert 'STANDARD.KZJump(40)' in bird
print('6 Porc target decisions passed. Tranch route, Wuff dismount and Carrion flight guards present.')
