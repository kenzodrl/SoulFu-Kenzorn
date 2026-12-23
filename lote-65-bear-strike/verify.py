"""Verify production DDD, pose trajectory, and reconstruct the exact previous version."""
from pathlib import Path
from hashlib import sha256
import sys,json,numpy as np
from sfpipe import ddd,rig,sdf,staging
from apply import transform,P
source=sdf.open_source(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
raw=source.read('KZDBEAR.DDD');old_raw=transform(raw,True)
old,m=ddd.decode(old_raw),ddd.decode(raw)
ddd.check(m,'KZDBEAR.DDD');assert ddd.encode(m)==raw
assert len(m.frames)==342 and len(m.shapes[0].verts)==576
assert m.runs()[-6:]==[(2,224,36),(10,260,31),(11,291,35),(20,326,5),(21,331,4),(22,335,7)]
assert old_raw[8:P['offset']]==raw[8:P['offset']]
assert old_raw[P['old_end']:]==raw[P['new_end']:]
s=m.shapes[0];b=m.frames[0];left=m.frames[260:291];slam=m.frames[291:326]
assert left[10].joints[2,0]>6000 and left[14].joints[2,0]<2500 and left[16].joints[2,0]<0
assert left[14].joints[2,1]>8000 and left[14].joints[2,1]>old.frames[274].joints[2,1]*1.4
assert slam[19].joints[2,2]>6000 and slam[23].joints[2,2]<600
floor={}
for name,fs in [('swipe',left),('slam',slam)]:
    floor[name]=round(float(min(rig.pose(s,b,f)[:,2].min()*m.unit for f in fs)),5)
    assert floor[name]>=-.002
report={'old_sha256':sha256(old_raw).hexdigest(),'new_sha256':sha256(raw).hexdigest(),'frames':len(m.frames),
        'sweep_paw_at_hit':left[14].joints[2].tolist(),'previous_paw_at_hit':old.frames[274].joints[2].tolist(),
        'swipe_floor':floor['swipe'],'slam_floor':floor['slam'],'slam_apex':slam[19].joints[2].tolist(),
        'slam_contact':slam[23].joints[2].tolist()}
(out/'verify.json').write_text(json.dumps(report,indent=2)+'\n')
stage=staging.new(out/'before',source);stage.apply('KZDBEAR.DDD',old_raw);assert stage.verify()==[];stage.package()
print('PASS approved geometry exact, outside-to-inside paw, forward extension, slower slam, floor and other animations preserved')
