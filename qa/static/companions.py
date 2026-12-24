"""Simulate restricted SoulFu decisions using the actual post-patch scripts."""
from pathlib import Path
from types import SimpleNamespace as Obj
import math, re, sys

root=Path(sys.argv[1])
std=(root/'STANDARD.SRC').read_text(encoding='latin1')
sq=(root/'CSQUIRE.SRC').read_text(encoding='latin1')
defs=(root/'DEFINE.TXT').read_text(encoding='latin1')
ctx={name:int(v) for name,v in re.findall(r'^#define\s+(\w+)\s+(\d+)\b',defs,re.M)}
ctx.update(TRUE=True,FALSE=False,FindSelf=lambda:actor,FindByIndex=lambda x:x<128,
           sqrt=math.sqrt,RoomWaterLevel=lambda:level,RoomWaterType=lambda:kind,
           RoomHeightXY=lambda x,y:terrain(x,y))

def compile_body(signature,fragment):
    lines=[]
    for raw in fragment.splitlines():
        row=raw.split('//')[0].rstrip()
        if not row.strip() or row.strip().startswith(('float ','int ')): continue
        if row.lstrip().startswith(('while(','if(')) or row.strip()=='else': row+=':'
        row=row.replace('&&',' and ').replace('||',' or ')
        row=row.replace("index/3","index//3")
        lines.append(re.sub('!(?!=)',' not ',row))
    exec('def '+signature+':\n'+'\n'.join(lines),ctx)

compile_body('KZSafeRoute(destx,desty)',std.split('int KZSafeRoute(float destx, float desty)')[1].split('KZGuardRoute()')[0])
compile_body('guard()',std.split('KZGuardRoute()')[1].split('int KZJump(')[0])
safe=ctx['KZSafeRoute']
actor=Obj(team=2,flags=4,x=0.,y=0.,z=0.,mount=65535,height=4,vflags=0,deffire=0,aistate=1,gotox=4.,gotoy=0.,aitimer=30)
level=-100
kind=0
for x,y in [(4.,0.),(-4.,0.),(0.,4.),(0.,-4.),(3.,3.),(-3.,3.),(3.,-3.),(-3.,-3.)]:
    terrain=lambda u,v: -15 if 1.3 < math.hypot(u,v) < 1.7 else 0
    assert not safe(x,y)
    assert safe(x/10,y/10)
    terrain=lambda u,v: 0
    assert safe(x,y)
terrain=lambda x,y: -4 if x>1 else 0
level=0.
assert not safe(4,0)
actor.vflags=8
assert safe(4,0)
kind=1
for resistance in [0,1,2,3,4,5,127,128,255]:
    actor.deffire=resistance
    assert safe(4,0)==(4<=resistance<=127)
actor.deffire=0
actor.vflags=0
for flag in (0,16384,ctx['CHAR_IN_WATER']|4):
    actor.flags=flag
    assert safe(4,0)
actor.flags=4
actor.mount=1
assert safe(4,0)
actor.mount=65535
ctx['guard']()
assert (actor.gotox,actor.gotoy,actor.aitimer)==(0.,0.,4)
actor.aistate=6
actor.gotox=-2
ctx['guard']()
assert (actor.gotox,actor.gotoy)==(0.,0.)
print('Route simulation passed: 8 headings, pits, water, lava, signed resistance, mounts, hold position')

# Check that both routines restore the waypoint cache modified by a failed FindPath.
for source in (std,sq):
    segment=source.split('    previous_last = self.lastway')[1].split('    self.aitimer = 1')[0]
    segment='    previous_last = self.lastway'+segment
    compile_body('seek(self,heart,STANDARD)',segment+'\n    return TRUE')
    def fail():
        actor.lastway=42
        actor.nextway=32
        return False
    actor.gotox,actor.gotoy,actor.lastway,actor.nextway=1,2,3,4
    for path in [fail,lambda:True]:
        ctx['FindPath']=path
        assert not ctx['seek'](actor,Obj(x=4,y=0),Obj(KZSafeRoute=safe))
        assert (actor.gotox,actor.gotoy,actor.lastway,actor.nextway)==(1,2,3,4)
    assert ctx['seek'](actor,Obj(x=-4,y=0),Obj(KZSafeRoute=safe))
    assert (actor.gotox,actor.gotoy)==(-4,0)
print('Heart simulation passed: both routines, disconnected, hazardous and valid routes')

part=std.split('// every follower to the exact same point behind the leader.')[1].split('        path_found = FindPath()')[0]
compile_body('follow(self,target)',part)
# SoulFu divides integers before converting the result to float.
assert 'index = FindIndex(self)%9' in part and 'angle = (index/3)*5.0' in part
for index in range(128):
    ctx['FindIndex']=lambda obj:index
    ctx['follow'](actor,Obj(x=0,y=0,frontx=0,fronty=1,sidex=1,sidey=0))
    assert abs(actor.gotox)<=5 and -20<=actor.gotoy<=-10
assert 'self.mount < MAX_CHARACTER && target.target == self.mount' in std
assert 'path_found && distance > -2.0' in std
for name in ['STAND','DOOR','RALLY','CHARGE']:
    assert 'STANDARD_AISTATE_'+name in sq.split('int CollectHeart')[1].split('// Find the nearest heart')[0]
print('Formation simulation passed for all 128 character indices. Order guards present.')
