"""Small behavior changes against the stabilized scripts. Refuse anchor drift."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def read(name): return (root/(name+'.SRC')).read_text(encoding='latin1')
def save(name,s):
    assert max(map(len,s.splitlines()))<256
    (root/(name+'.SRC')).write_text(s,encoding='latin1')
def edit(s,a,b):
    if s.count(a)!=1: raise ValueError((a,s.count(a)))
    return s.replace(a,b)
orders='''  if(self.team == TEAM_GOOD)
    if(self.aistate == STANDARD_AISTATE_RALLY || self.aistate == STANDARD_AISTATE_DOOR || self.aistate == STANDARD_AISTATE_STAND)
      STANDARD.AIScript()
      return 0
'''
s=read('CPORC')
s=edit(s,'    self.aistate = STATE_HIT_WALL','''    if(self.team != TEAM_GOOD)
      self.aistate = STATE_HIT_WALL''')
s=edit(s,'            self.aitimer = 10 + RollDice(1, 8)','''            self.aitimer = 10 + RollDice(1, 8)
            STANDARD.KZGuardRoute()''')
s=edit(s,'  // Twiddle some stuff...', '''  if(self.team == TEAM_GOOD)
    // Allied Porcs use the same order states as the other companions.
    STANDARD.AIScript()
    return 0

  // Twiddle some stuff...''')
s=edit(s,'AcquireTarget(ACQUIRE_SEE_ENEMY,','AcquireTarget(ACQUIRE_SEE_ENEMY | ACQUIRE_STANDING_ONLY,')
s=edit(s,'      if(distance > 400.0)','''      // The previous target can now be a neutral mount or another ally.
      if(distance > 400.0 || target.hits == 0 || target.team == TEAM_NEUTRAL || target.team == self.team || target.daction == ACTION_KNOCK_OUT)''')
s=edit(s,'        FindPath()','''        if(!FindPath())
          self.gotox = self.x
          self.gotoy = self.y
          self.aitimer = 5''')
save('CPORC',s)

s=read('CTRANCH')
s=edit(s,'  STANDARD.AIUseTripe()',orders+'  STANDARD.AIUseTripe()')
s=edit(s,'ACQUIRE_SEE_BEHIND | ACQUIRE_SEE_ENEMY,','ACQUIRE_SEE_BEHIND | ACQUIRE_SEE_ENEMY | ACQUIRE_STANDING_ONLY,')
s=edit(s,'''      self.gotoy = self.y

    x = self.x - target.x''','''      self.gotoy = self.y
      self.aitimer = 5
      return 0

    x = self.x - target.x''')
s=edit(s,'        if(GetDirection(target.x, target.y) == DIRECTION_FRONT && target.daction != ACTION_KNOCK_OUT)','''        if(GetDirection(target.x, target.y) == DIRECTION_FRONT && target.daction != ACTION_KNOCK_OUT && STANDARD.KZSafeRoute(target.x,target.y))''')
s=edit(s,'''    self.gotoy = self.y
  self.aitimer = 10 + RollDice(1, 10)''','''    self.gotoy = self.y
    self.aitimer = 10 + RollDice(1, 10)
  STANDARD.KZGuardRoute()''')
s=edit(s,'  if(self.event == EVENT_DISMOUNTED)\n    index', '''  if(self.event == EVENT_DISMOUNTED)
    self.gotox = self.x
    self.gotoy = self.y
    self.target = 65535
    if(self.action == ACTION_BASH_LEFT)
      self.action = ACTION_STAND
      self.sflags = self.sflags & (255-SCRIPT_BUMP_DAMAGE)
      self.setimer = 0
    index''')
save('CTRANCH',s)

s=read('CWUFF')
s=edit(s,'    // Release every Wuff','''    self.gotox = self.x
    self.gotoy = self.y
    self.target = 65535
    // Release every Wuff''')
s=edit(s,'''    if(self.daction == ACTION_BLOCK)
      self.daction = ACTION_STAND
      self.charge = 0''','''    if(self.daction == ACTION_BLOCK)
      self.action = ACTION_BLOCK_END
      self.daction = ACTION_STAND
      self.charge = 0
    if(self.daction == ACTION_THRUST_LEFT)
      self.action = ACTION_THRUST_RIGHT
      self.daction = ACTION_STAND
      self.charge = 0
      self.vspin = 768''')
save('CWUFF',s)
s=read('CCARRION')
a=s.index('  if(STANDARD.RestrictedButtonEvent())')
b=s.index('      if((self.action == ACTION_WALK',a)
s=s[:a]+'''  self = FindSelf()
  event = self.event & 3
  i = FileReadByte(self, 242+event)
  // Jump on any equipped button, with the native empty Special 1 fallback.
  if(i == ITEM_JUMP || (event == BUTTON_SPECIAL1 && i == ITEM_NONE))
    if(self.event & 8)
      self.flags = self.flags & (65535-CHAR_HOVER_ON)
      self.flags = self.flags | CHAR_GRAVITY_ON
      self.vspin = 1024
      ButtonHandled()
      return TRUE
    else
'''+s[b:]
s=edit(s,'  STANDARD.ButtonEvent()', '''  if(!(self.event & 8) && (self.flags & CHAR_HOVER_ON))
    self.flags = self.flags & (65535-CHAR_HOVER_ON)
    self.flags = self.flags | CHAR_GRAVITY_ON
    self.vspin = 1024
  if(STANDARD.RestrictedButtonEvent())
    return TRUE
  STANDARD.ButtonEvent()''')
s=edit(s,'      self.flags = self.flags | CHAR_GRAVITY_ON\n    return 0','      self.flags = self.flags | CHAR_GRAVITY_ON\n      self.vspin = 1024\n    return 0')
s=edit(s,'  // Ranged state checks...',orders+'  // Ranged state checks...')
s=edit(s,'''    ButtonPress(BUTTON_PRESS_AND_HOLD, BUTTON_SPECIAL1, 40)''','''    if(self.eqspec1 == ITEM_NONE)
      ButtonPress(BUTTON_PRESS_AND_HOLD, BUTTON_SPECIAL1, 40)
    else
      STANDARD.KZJump(40)''')
s=edit(s,'ACQUIRE_SEE_BEHIND | ACQUIRE_SEE_ENEMY,','ACQUIRE_SEE_BEHIND | ACQUIRE_SEE_ENEMY | ACQUIRE_STANDING_ONLY,')
save('CCARRION',s)
