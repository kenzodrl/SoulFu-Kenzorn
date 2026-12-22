"""Simulate the actual retreat calculation under controlled terrain."""
from pathlib import Path
from types import SimpleNamespace as Obj
import math,re,sys

root=Path(sys.argv[1])
src=(root/'CLUMPKIN.SRC').read_text(encoding='latin1')
assert 'int Event()\n  KZAlarm()' in src
body=src.split('int KZScatter(int other, float dx, float dy)')[1].split('int KZAlarm()')[0]
lines=[]
for line in body.splitlines():
    if not line.strip() or line.strip().startswith(('int ','float ')): continue
    if line.strip().startswith(('if(','while(')): line+=':'
    lines.append(re.sub('!(?!=)',' not ',line.replace('&&',' and ').replace('||',' or ')))
ctx={k:int(v) for k,v in re.findall(r'^#define\s+(\w+)\s+(\d+)\b',(root/'DEFINE.TXT').read_text(encoding='latin1'),re.M)}
ctx.update(sqrt=math.sqrt,TRUE=True,FALSE=False,RoomHeightXY=lambda x,y:floor(x,y),RoomWaterLevel=lambda:level)
exec('def scatter(other, dx, dy):\n'+'\n'.join(lines),ctx)
def exercise(expect,x=1,y=0,**edits):
    a=Obj(x=0,y=0,gotox=9,gotoy=-7,aitimer=1,action=1,hits=5,mount=65535,pttimer=0,flags=4)
    vars(a).update(edits)
    assert ctx['scatter'](a,x,y)==expect
    if expect:
        assert abs(math.hypot(a.gotox,a.gotoy)-6)<1e-5 and a.aitimer==35
        assert abs(a.gotox*x+a.gotoy*y-6*math.hypot(x,y))<1e-4
    else:
        assert (a.gotox,a.gotoy,a.aitimer)==(9,-7,1)
level=-100
for angle in range(0,360,15):
    x=math.cos(math.radians(angle))
    y=math.sin(math.radians(angle))
    floor=lambda x,y:0
    exercise(True,x,y)
    exercise(True,x,y,action=2)
    for h in [-10,3]:
        floor=lambda x,y:h if 2.4<math.hypot(x,y)<2.6 else 0
        exercise(False,x,y)
floor=lambda x,y:0
exercise(True,18,0)
exercise(False,18.1,0)
exercise(False,0,0)
for changes in [dict(hits=0),dict(flags=0),dict(action=6),dict(mount=1),dict(pttimer=1),dict(flags=20),dict(flags=16388)]:
    exercise(False,**changes)
level=1
exercise(False)
print('Lumpkin retreat checked on 24 headings, hazards, distance and state exclusions')
