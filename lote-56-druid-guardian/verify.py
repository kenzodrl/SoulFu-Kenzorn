"""Verify native Druid appearance-only patch, reverse a copy for matched captures."""
from pathlib import Path
from hashlib import sha256
import sys,json,shutil,base64,zlib
import numpy as np
from sfpipe import sdf,ddd,assembly,rig,textures
from apply import apply
source=Path(sys.argv[1]);work=Path(sys.argv[2]);work.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(source);before=work/'before';before.mkdir()
for name in src.names(): (before/name).write_bytes(src.read(name))
apply(before,reverse=True)
# Native preview executes the packaged RUN, so the baseline must have its own
# exact pre-edit bytecode, not merely the reverted SRC.
run=zlib.decompress(base64.b64decode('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'))
assert sha256(run).hexdigest()=='9b7c3b8c6cf56e041063bb8307cbde6199542843d84411a13e2710576533220a'
(before/'CPLAYER.RUN').write_bytes(run)
orig=sdf.open_source(before)
payload=json.loads(Path(__file__).with_name('payload.json').read_text())
report={'models':{},'original_creatures_unchanged':{},'forms':{}}
for name,e in payload.items():
    raw=src.read(name)
    assert sha256(raw).hexdigest()==e['after']
    if name.endswith('.PCX'):
        textures.decode(raw,name);continue
    m=ddd.decode(raw,name)
    jewel_base={'KZWLJWL.DDD':'WUFFBODY.DDD','KZSPJWL.DDD':'KZDSPID.DDD','KZBTJWL.DDD':'BAT.DDD','KZDRJWL.DDD':'KZDDRACO.DDD'}
    if name in jewel_base:
        old=ddd.decode(orig.read(jewel_base[name]),jewel_base[name])
        assert len(m.frames)==1 and len(m.shapes[0].verts)==25 and m.shapes[0].triangles==40
        assert np.array_equal(m.shapes[0].bone_joints,old.shapes[0].bone_joints)
        assert np.array_equal(m.frames[0].joints,old.frames[0].joints)
        assert m.shapes[0].layers[0].flags==20
        report['models'][name]={'triangles':40,'frames':1,'bones':len(m.shapes[0].bone_ids)}
        continue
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
