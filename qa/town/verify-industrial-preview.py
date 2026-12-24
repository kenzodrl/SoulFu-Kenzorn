"""Focused native-room artifact integrity for the visual-only candidate."""
from sfpipe import sdf,srf
import hashlib,sys,numpy as np
data=sdf.open_source(sys.argv[1])
asset=data.read('CAVESTN0.SRF')
assert hashlib.sha256(asset).hexdigest()=='f0b5754633153eab5cdc18c079cad7a877637feac4372aa2aadb3cbb2494b8c9'
r=srf.decode(asset,'CAVESTN0.SRF')
assert r.triangles()==36287 and len(r.verts)==25912
assert np.max(np.linalg.norm(r.verts[:,:2]/256.,axis=1))<109.5
assert sum((f&15)>=3 for _,f in r.walls)==1
assert len(r.tris[17])==328
assert r.names[6].rstrip(b'\0')==b'GNDOOR' and len(r.tris[6])==128
assert r.names[18].rstrip(b'\0')==b'GNROCK'
objects=r.groups[0]
karts=[o for o in objects if o.name=='CKART.RUN']
assert len(karts)==4 and all(o.facing==192 for o in karts)
assert [o.place for o in karts]==[(832,-15923,77),(832,-18125,77),(-1600,-15923,77),(-1600,-18125,77)]
assert not r.blocks(5) and not r.blocks(6) and not r.blocks(14)
assert r.names[5].rstrip(b'\0')==b'GNPAINT' and len(r.tris[5])==120
for item,n in [('PSHOP.RUN',4),('CKART.RUN',4),('PRACE.RUN',1),('CGNWORK.RUN',11),('PGNVENT.RUN',11),('CGNARMR.RUN',1)]:
    assert sum(o.name==item for o in objects)==n,(item,n)
assert not any(any(w in o.name for w in ('CRATE','CHEST','BARREL')) for o in objects)
for name in ['GNROCK','GNSTONE','GNFLOOR','GNIRON','GNROOF','GNDECK','GNGLOW','GNTOOLS','GNSIGNS','GNDOOR','GNPAINT']:
    assert data.read(name+'.JPG')[:2]==b'\xff\xd8',name
print('PASS visual native mesh, native bounds, original race/shops/exit and room-local industrial assets')

# Native stocky variants must differ ONLY in existing vertex X/Y values.
# No changed joints, skin binds, textures, faces, animation frames, or
# shared player/SRF asset modifications. The derived clothing remains
# a playable-rig model, rather than an unrelated static prop.
from sfpipe import ddd
for old,new,min_width in [('PLRTUNI0','GNPTUNI',1.35),('PLRLEGS0','GNPLEGS',1.30)]:
    a,b=data.read(old+'.DDD'),data.read(new+'.DDD')
    m,n=ddd.decode(a,old),ddd.decode(b,new)
    ddd.check(n,new,known=m)
    assert len(a)==len(b) and len(m.shapes)==len(n.shapes)==1
    start=20 if not m.link else 28
    permitted={i for vert in range(len(m.shapes[0].verts)) for i in range(start+9*vert,start+9*vert+4)}
    assert all(i in permitted or x==y for i,(x,y) in enumerate(zip(a,b)))
    if old=='PLRTUNI0':
        assert np.ptp(n.shapes[0].verts[:,0])>np.ptp(m.shapes[0].verts[:,0])*min_width
    else:
        mask=m.shapes[0].verts[:,2]*m.unit>-.8
        assert np.ptp(n.shapes[0].verts[mask,0])>np.ptp(m.shapes[0].verts[mask,0])*min_width
    assert n.shapes[0].triangles==m.shapes[0].triangles
assert data.read('CGNWORK.RUN')
print('PASS two room-local plump clothing meshes: vertex-only, shared native rig/UV/animation unchanged')

# Widened native arm/hand placement only in motion frames; the boning pose,
# original base rig joints, geometry, bones, shadow quads and timing remain.
rig=ddd.decode(data.read('PLAYERSM.DDD'),'PLAYERSM')
wide=ddd.decode(data.read('GNPLUMP.DDD'),'GNPLUMP')
assert len(rig.frames)==len(wide.frames)==690
assert np.array_equal(rig.shapes[0].bone_joints,wide.shapes[0].bone_joints)
assert np.array_equal(rig.shapes[0].bone_ids,wide.shapes[0].bone_ids)
assert np.array_equal(rig.shapes[0].joint_sizes,wide.shapes[0].joint_sizes)
joints={0,1,2,3,4,5,6,7,8,9,53,54,55,56}
for a,b in zip(rig.frames,wide.frames):
    assert (a.action,a.events,a.base)==(b.action,b.events,b.base)
    assert np.array_equal(a.offset,b.offset) and np.array_equal(a.fronts,b.fronts)
    assert np.array_equal(a.joints[:,1:],b.joints[:,1:])
    diff=set(np.nonzero(a.joints[:,0]!=b.joints[:,0])[0])
    assert diff==(set() if a.action==0 else joints)
    assert len(a.shadows)==len(b.shadows)
    for (alpha,x),(b_alpha,y) in zip(a.shadows,b.shadows):
        assert alpha==b_alpha and np.array_equal(x,y)
print('PASS stocky room-local rig: native motion and timing, wider arm clearance only')
