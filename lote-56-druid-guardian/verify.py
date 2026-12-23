"""Verify native Druid appearance-only patch, reverse a copy for matched captures."""
from pathlib import Path
from hashlib import sha256
import sys,json,shutil
import numpy as np
from sfpipe import sdf,ddd,assembly,rig,textures
from apply import apply
source=Path(sys.argv[1]);work=Path(sys.argv[2]);work.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(source);before=work/'before';before.mkdir()
for name in src.names(): (before/name).write_bytes(src.read(name))
apply(before,reverse=True)
orig=sdf.open_source(before)
payload=json.loads(Path(__file__).with_name('payload.json').read_text())
report={'models':{},'original_creatures_unchanged':{},'forms':{}}
for name,e in payload.items():
    raw=src.read(name)
    assert sha256(raw).hexdigest()==e['after']
    if name.endswith('.PCX'):
        textures.decode(raw,name);continue
    m=ddd.decode(raw,name)
    oldname={'KZDWFBOD.DDD':'WUFFBODY.DDD','KZDBTBOD.DDD':'BAT.DDD'}.get(name,name)
    old=ddd.decode(orig.read(oldname),oldname)
    ddd.check(m,name,known=old)
    assert m.runs()==old.runs()
    for shape,base in zip(m.shapes,old.shapes):
        assert np.array_equal(shape.bone_joints,base.bone_joints)
        assert np.array_equal(shape.bone_ids,base.bone_ids)
    for f,g in zip(m.frames,old.frames):
        assert (f.action,f.events,f.base)==(g.action,g.events,g.base)
        assert np.array_equal(f.offset,g.offset) and np.array_equal(f.fronts,g.fronts)
        if name!='KZDBEAR.DDD': assert np.array_equal(f.joints,g.joints)
    if name=='KZDBEAR.DDD':
        for act,s,c in m.runs():
            if act not in (2,10,11,20,22):continue
            for f in m.frames[s:s+c]: assert rig.pose(m.shapes[0],m.frames[0],f)[:,2].min()>=0
    report['models'][name]={'triangles':m.shapes[0].triangles,'frames':len(m.frames),'bones':len(m.shapes[0].bone_ids)}
# Confirm only the Druid class assigns the new visual assets, leaving monsters identical.
for script in ('CWUFF','CTRANCH','CBAT','CDRAGON','CWHELP'):
    before_c=assembly.character(assembly.open_world(orig),script,eqcol01=0)
    after_c=assembly.character(assembly.open_world(src),script,eqcol01=0)
    assert before_c['pieces']==after_c['pieces']
    for piece in after_c['pieces']:
        for name in [piece['model'],*piece['textures']]:
            if name and name in src: assert src.read(name)==orig.read(name)
    report['original_creatures_unchanged'][script]=True
for f,name in enumerate(('Wolf','Spider','Bear','Bat','Draco'),1):
    c=assembly.character(assembly.open_world(src),'CPLAYER',class_=8,byte_218=f)
    report['forms'][name]=c['pieces']
    assert any(x['model'] in ('KZDWFBOD.DDD','KZDSPID.DDD','KZDBEAR.DDD','KZDBTBOD.DDD','KZDDRACO.DDD') for x in c['pieces'])
sdf.write_archive(orig,work/'before.sdf')
(work/'verify.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
