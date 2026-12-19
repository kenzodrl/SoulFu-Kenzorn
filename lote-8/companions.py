"""Apply after Lote 6 stabilization, before compiling the complete scripts."""
import sys
from pathlib import Path

root=Path(sys.argv[1])
def change(text,old,new,n=1):
    if text.count(old)!=n: raise ValueError((old,n,text.count(old)))
    return text.replace(old,new)
def update(name,text):
    assert max(map(len,text.splitlines())) < 256
    (root/(name+'.SRC')).write_text(text,encoding='latin1')

def hearts(s,squire):
    # FindPath updates BOTH the immediate destination and the route cache.
    s=change(s,'target.daction != ACTION_KNOCK_OUT)\n          // '+('Give way' if squire else 'Defer only'),
             'target.daction != ACTION_KNOCK_OUT && target.daction != ACTION_STUN)\n          // '+('Give way' if squire else 'Defer only'))
    if squire:
        s=change(s,'  // Find the nearest heart\n','''  if(self.hits == 0 || self.daction == ACTION_KNOCK_OUT || self.daction == ACTION_STUN)
    return 0
  if(FindByIndex(self.mount) || FindByIndex(self.rider))
    return 0
  if(self.aistate == STANDARD_AISTATE_CHARGE || self.aistate == STANDARD_AISTATE_DOOR || self.aistate == STANDARD_AISTATE_RALLY || self.aistate == STANDARD_AISTATE_STAND)
    return 0

  // Find the nearest heart
''')
        s=change(s,'  float x, y, position, distance, monsterdistance, heartdistance','  float x, y, position, distance, monsterdistance, heartdistance, previous_x, previous_y\n  int previous_last, previous_next')
        s=change(s,'    // If this team member is most in need, he should get it','    previous_x = self.gotox\n    previous_y = self.gotoy')
        s=change(s,'''    if(!FindPath())
      self.gotox = self.x
      self.gotoy = self.y
      return 0''','''    if(!FindPath())
      self.gotox = previous_x
      self.gotoy = previous_y
      return 0''')
    else:
        s=change(s,'int AISeekHeart()\n','int AISeekHeart()\n  int previous_last, previous_next\n')
    s=change(s,'    previous_x = self.gotox','    previous_last = self.lastway\n    previous_next = self.nextway\n    previous_x = self.gotox')
    check=('STANDARD.' if squire else '')+'KZSafeRoute(self.gotox, self.gotoy)'
    s=change(s,'    if(!FindPath())\n      self.gotox = previous_x',
        '    if(!FindPath() || !'+check+')\n      self.lastway = previous_last\n      self.nextway = previous_next\n      self.gotox = previous_x')
    return s

s=hearts((root/'STANDARD.SRC').read_text(encoding='latin1'),False)
s=change(s,'int KZJump(int hold)',Path(__file__).with_name('route.src').read_text()+'int KZJump(int hold)')
s=change(s,'  if(self.eqspec1 == ITEM_JUMP)\n    key = BUTTON_SPECIAL1',
         '  if(!KZSafeRoute(self.gotox, self.gotoy))\n    return FALSE\n  if(self.eqspec1 == ITEM_JUMP)\n    key = BUTTON_SPECIAL1')
# A null mount and a null target both use 65535. They are not a follow cycle.
s=change(s,'target.target == FindIndex(self) || target.target == self.mount','target.target == FindIndex(self) || (self.mount < MAX_CHARACTER && target.target == self.mount)')
s=change(s,'        index = FindIndex(self)\n        temp = index%3','        index = FindIndex(self)%9\n        temp = index%3')
s=change(s,'''          // Hold position and retry next AI cycle instead of walking into a wall.
          self.gotox = self.x
          self.gotoy = self.y''','''          // The formation offset may be on a disconnected platform.
          self.gotox = target.x
          self.gotoy = target.y
          path_found = FindPath()
          if(!path_found)
            self.gotox = self.x
            self.gotoy = self.y
            self.aitimer = 2''')
s=change(s,'          if(distance > -2.0 && distance < 2.0)','          if(path_found && distance > -2.0 && distance < 2.0)')
s=change(s,'if (distance < ((self.boxsize + target.boxsize) / 2))','if (distance < ((self.boxsize + target.boxsize)*(self.boxsize + target.boxsize)*0.25))')
s=change(s,'if (x == 0 || y == 0)','if (x == 0 && y == 0)')
s=change(s,'ButtonPress(BUTTON_PRESS_AND_HOLD, BUTTON_SPECIAL1, 30)','KZJump(30)',2)
s=change(s,'    AILavaAvoidance()\n    AIPitAvoidance()','    AILavaAvoidance()\n    AIPitAvoidance()\n  KZGuardRoute()')
# Restrict target filtering to combat acquisition in AIScript.
a,rest=s.split('int AIScript()\n',1)
body,b=rest.split('// Standard pit avoidance hack...',1)
body=body.replace('ACQUIRE_SEE_BEHIND | ACQUIRE_SEE_ENEMY,','ACQUIRE_SEE_BEHIND | ACQUIRE_SEE_ENEMY | ACQUIRE_STANDING_ONLY,')
update('STANDARD',a+'int AIScript()\n'+body+'// Standard pit avoidance hack...'+b)
s=hearts((root/'CSQUIRE.SRC').read_text(encoding='latin1'),True)
# Do not bypass the route guard on an early success (weapon, heart, spell or shield).
s=change(s,'int AIScript()\n','''int AIScript()
  int self
  self = FindSelf()
  if(self.aistate == STANDARD_AISTATE_STAND || self.aistate == STANDARD_AISTATE_DOOR || self.aistate == STANDARD_AISTATE_RALLY)
    STANDARD.AIScript()
    return 0
  KZDecide()
  STANDARD.KZGuardRoute()
  return 0

int KZDecide()
''')
s=s.replace('ACQUIRE_SEE_BEHIND | ACQUIRE_SEE_ENEMY,','ACQUIRE_SEE_BEHIND | ACQUIRE_SEE_ENEMY | ACQUIRE_STANDING_ONLY,')
s=change(s,'target.team != self.team && target.daction != ACTION_KNOCK_OUT && GetDirection','target.team != self.team && target.team != TEAM_NEUTRAL && target.hits > 0 && target.daction != ACTION_KNOCK_OUT && GetDirection',2)
update('CSQUIRE',s)
