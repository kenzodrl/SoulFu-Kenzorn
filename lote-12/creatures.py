"""Apply creature behavior only to the pinned script source."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/'CLUMPKIN.SRC'
src=p.read_text(encoding='latin1')
anchor='int Event()\n'
assert src.count(anchor)==1
extra=Path(__file__).with_name('retreat.src').read_text()
p.write_text(src.replace(anchor,extra+anchor+'  KZAlarm()\n'),encoding='latin1')
arc=Path(__file__).with_name('arc.src').read_text()
for name,watcher in [('CWATCHER','TRUE'),('CWRAITHE','FALSE')]:
    p=root/(name+'.SRC')
    src=p.read_text(encoding='latin1')
    is_eye=name=='CWATCHER'
    if is_eye:
        src=arc+src
        src=src.replace('  self.timer = 1\n','  self.timer = 1\n  self.aitimer = 1\n')
    condition='self.team == TEAM_MONSTER' if is_eye else 'self.team == TEAM_MONSTER && (self.eqcol01>>6) == 3'
    call=('' if is_eye else 'CWATCHER.')+'KZArc'
    event='int Event()\n'
    ai='int AIScript()\n'
    assert src.count(event)==1 and src.count(ai)==1
    pos=src.index('  self = FindSelf()\n',src.index(event))+len('  self = FindSelf()\n')
    src=src[:pos]+f'''  if(self.event == EVENT_SECONDARY_TIMER && {condition})
    {call}(TRUE, {watcher})
    return 0
'''+src[pos:]
    src=src.replace(ai,ai+f'''  int self
  self = FindSelf()
  if({condition})
    if(self.setimer)
      self.aitimer = self.setimer+2
      return 0
    if(!self.tetimer)
      self.target = AcquireTarget(ACQUIRE_SEE_ENEMY | ACQUIRE_SEE_BEHIND | ACQUIRE_STANDING_ONLY, NULL, 32.0)
      if({call}(FALSE, {watcher}))
        return 0
''')
    p.write_text(src,encoding='latin1')
