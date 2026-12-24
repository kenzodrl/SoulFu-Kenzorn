"""Focused native-room artifact integrity for the visual-only candidate."""
from sfpipe import sdf,srf
import hashlib,sys,numpy as np
data=sdf.open_source(sys.argv[1])
asset=data.read('CAVESTN0.SRF')
assert hashlib.sha256(asset).hexdigest()=='7a51b39a6255bbbd5f22f883393cc41d5188c4df521077ce5820062719e54819'
r=srf.decode(asset,'CAVESTN0.SRF')
assert r.triangles()==35665 and len(r.verts)==25596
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
