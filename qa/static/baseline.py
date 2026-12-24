"""Exercise the restricted decision blocks from the compiled package with simulated engine calls."""
from pathlib import Path
import sys,re,itertools
from types import SimpleNamespace as Obj
p=Path(sys.argv[1])
def read(name):return (p/(name+'.SRC')).read_text(encoding='latin1')
def translate(text):
    out=[]
    for raw in text.splitlines():
        line=raw.split('//')[0].rstrip()
        s=line.strip()
        if not s or s.startswith(('int ','float ')):continue
        if s.startswith('if(') or s=='else':line+=':'
        line=line.replace('&&',' and ').replace('||',' or ')
        line=re.sub('!(?!=)',' not ',line)
        out.append(line)
    return '\n'.join(out)
s=read('STANDARD')
assert s.count('KZJump(0)')==7 and read('CSQUIRE').count('STANDARD.KZJump(10)')==3
assert 'self.gotox = previous_x' in s and 'self.gotoy = previous_y' in s
assert '== "FILE:CWUFF.RUN")\n              blockable = FALSE' in s
loader=read('WLOADER')
assert 'slot_load     self.stat01l' in loader and 'slot          self.stat00w' in loader
assert 'if(slot_load != old_slot)\n    button_two = 0' in loader
assert 'if(fader)\n      fader.stat02l' in read('WSAVE')
data=s.split('int KZJump(int hold)')[1].split('int AISeekHeart()')[0]
ctx=dict(TRUE=True,FALSE=False,ACTION_KNOCK_OUT=2,ACTION_STUN=1,ITEM_JUMP=9,BUTTON_LEFT=0,BUTTON_RIGHT=1,BUTTON_SPECIAL1=2,BUTTON_SPECIAL2=3,BUTTON_PRESS=0,BUTTON_PRESS_AND_HOLD=1,FindByIndex=bool,KZSafeRoute=lambda x,y: True)
exec('def jump(hold):\n'+translate(data),ctx)
count=0
for mask,mount,action,hold in itertools.product(range(16),[0,1],range(3),[0,10]):
    actor=Obj(mount=mount,daction=action,gotox=0,gotoy=0)
    for i,name in enumerate(['eqleft','eqright','eqspec1','eqspec2']):setattr(actor,name,9 if mask&(1<<i) else 44)
    events=[]
    ctx.update(FindSelf=lambda:actor,ButtonPress=lambda *args:events.append(args))
    result=ctx['jump'](hold)
    expected=bool(mask and not mount and not action)
    assert result==expected and len(events)==int(expected)
    if expected:assert events[0]==(int(bool(hold)),next(k for k in (2,3,0,1) if mask&(1<<k)),hold)
    count+=1
print(count,'jump decisions passed')
w=read('WSAVE').split('Refresh()')[1]
# The menu layer (lote 48) replaces the Escape check that follows the save block.
cancel=next(a for a in ('  SystemSet(SYS_UINAV, UI_MODAL','  if(SystemGet(SYS_KEYPRESSED') if a in w)
segment=w[w.index('  if(slot_save'):w.index(cancel)]+w[w.index('  curroom ='):w.index('  //Continue Button')]
ctx=dict(SYS_LOAD=1,SYS_SAVE=2,SYS_MAINFRAMESKIP=3,SYS_PAUSE=4,MAP_ROOM_FLAG_TOWN=32,FALSE=False,CHEAT=False,POOF_SELF=1,ButtonSound=lambda:None,BuzzerSound=lambda:None)
exec('def check(slot,slot_save,pending_slot,save_timer,button_one):\n'+translate(segment)+'\n  return slot_save,pending_slot,save_timer',ctx)
def check(n=146,room=0,town=True,occupied=True,slot=0,previous=0,pending=0,timer=0,click=250):
    ops=[]
    ctx.update(MAPGEN=Obj(GetCurrentRoom=lambda:room,GetNumberOfRooms=lambda:n,GetRoomFlags=lambda i:32 if town else 0),SystemGet=lambda op,*args:1 if op in (2,3) else occupied,SystemSet=lambda *a:ops.append(a),GoPoof=lambda x:None)
    row=ctx['check'](slot<<8,previous,pending,timer,click)
    return row,[o[1] for o in ops if o[0]==2]
assert check()[0]==(0,1,300) and not check()[1]
assert check(pending=1,timer=299)[1]==[1]
assert check(pending=1,timer=1)[1]==[]
assert check(slot=1,pending=1,timer=100,occupied=False)[1]==[]
assert check(occupied=False)[1]==[1]
assert check(town=False,occupied=False)[1]==[]
for n,room in [(256,0),(0,0),(10,10),(10,-1)]:assert not check(n,room,occupied=False)[1]
assert check(255,254,occupied=False)[1]==[1]
assert check(slot=11,previous=11,pending=12,timer=99)[1]==[12]
print('12 save scenarios passed, slot storage and AI invariants checked')
