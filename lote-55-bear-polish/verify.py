"""Verify the staged production assets and make a baseline archive for engine comparisons."""
import sys,json
from pathlib import Path
import numpy as np
from sfpipe import ddd,sdf,staging,rig
from apply import transform
source=sdf.open_source(sys.argv[1])
out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
model=source.read('KZDBEAR.DDD'); texture=source.read('KZBEAR.PCX')
oldmodel=transform('KZDBEAR.DDD',model,True)
oldtexture=transform('KZBEAR.PCX',texture,True)
old,new=ddd.decode(oldmodel),ddd.decode(model)
ddd.check(new,'KZDBEAR.DDD',old)
assert old.runs()==new.runs() and len(old.frames)==len(new.frames)==327
assert np.array_equal(old.shapes[0].bone_joints,new.shapes[0].bone_joints)
assert np.array_equal(old.shapes[0].joint_sizes,new.shapes[0].joint_sizes)
assert len(new.shapes[0].verts)==452 and new.shapes[0].triangles==768
for a,b in zip(old.shapes,new.shapes):
 for x,y in zip(a.layers,b.layers):
  assert x.flags==y.flags and x.mode==y.mode and x.alpha==y.alpha 
for a,b in zip(old.frames,new.frames):
 assert a.events==b.events and np.array_equal(a.offset,b.offset)
 assert all(x[0]==y[0] and np.array_equal(x[1],y[1]) for x,y in zip(a.shadows,b.shadows))
 if a.action not in {2,10,11,20,21,22}:
  assert np.array_equal(a.joints,b.joints) and np.array_equal(a.fronts,b.fronts)
report=ddd.compare(old,new);assert len(report['clips'])==6 and len(report['shapes'])==1
floor={}
for act,start,count in new.runs():
 if act not in {2,10,11,20,21,22}:continue
 z=min(rig.pose(new.shapes[0],new.frames[0],f)[:,2].min() for f in new.frames[start:start+count])*new.unit
 assert z>=-.002,(act,z)
 floor[ddd.action_name(act)]=round(float(z),4)
report['floor_min']=floor
(out/'verify.json').write_text(json.dumps(report,indent=2)+'\n')
stage=staging.new(out/'before',source)
stage.apply('KZDBEAR.DDD',oldmodel);stage.apply('KZBEAR.PCX',oldtexture)
assert stage.verify()==[]
stage.package()
print('PASS bear geometry, six clips, event/offset/shadow stability, exact hash, floor contact; baseline recreated.')
