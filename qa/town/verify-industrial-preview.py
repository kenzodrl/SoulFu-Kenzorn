"""Focused native-room artifact integrity for the visual-only candidate."""
from sfpipe import sdf,srf
import hashlib,sys,numpy as np
data=sdf.open_source(sys.argv[1])
asset=data.read('CAVESTN0.SRF')
assert hashlib.sha256(asset).hexdigest()=='f52763ab55430e72b5344c894f3a1cf11175e3b732a648cbe3e0316f27482ed5'
r=srf.decode(asset,'CAVESTN0.SRF')
assert r.triangles()==35481 and len(r.verts)==25482
assert np.max(np.linalg.norm(r.verts[:,:2]/256.,axis=1))<109.5
assert sum((f&15)>=3 for _,f in r.walls)==1
assert len(r.tris[17])==328
assert r.names[6].rstrip(b'\0')==b'GNDOOR' and len(r.tris[6])==100
assert r.names[18].rstrip(b'\0')==b'GNROCK'
objects=r.groups[0]
for item,n in [('PSHOP.RUN',4),('CKART.RUN',4),('PRACE.RUN',1),('CGNWORK.RUN',11),('PGNVENT.RUN',11),('CGNARMR.RUN',1)]:
    assert sum(o.name==item for o in objects)==n,(item,n)
assert not any(any(w in o.name for w in ('CRATE','CHEST','BARREL')) for o in objects)
for name in ['GNROCK','GNSTONE','GNFLOOR','GNIRON','GNROOF','GNDECK','GNGLOW','GNTOOLS','GNSIGNS','GNDOOR']:
    assert data.read(name+'.JPG')[:2]==b'\xff\xd8',name
print('PASS visual native mesh, native bounds, original race/shops/exit and room-local industrial assets')
