"""Focused native-room artifact integrity for the visual-only candidate."""
from sfpipe import sdf,srf
import hashlib,sys,numpy as np
data=sdf.open_source(sys.argv[1])
asset=data.read('CAVESTN0.SRF')
assert hashlib.sha256(asset).hexdigest()=='e7cb37bff44331068f0e2fe5dc97e965cf130cd6e656f97f1cd157d912e253ee'
r=srf.decode(asset,'CAVESTN0.SRF')
assert r.triangles()==33765 and len(r.verts)==25393
assert np.max(np.linalg.norm(r.verts[:,:2]/256.,axis=1))<109.5
assert sum((f&15)>=3 for _,f in r.walls)==1
assert len(r.tris[17])==266
objects=r.groups[0]
for item,n in [('PSHOP.RUN',4),('CKART.RUN',4),('PRACE.RUN',1),('CGNWORK.RUN',11),('PGNVENT.RUN',13)]:
    assert sum(o.name==item for o in objects)==n,(item,n)
for name in ['GNROCK','GNSTONE','GNFLOOR','GNIRON','GNROOF','GNDECK','GNGLOW','GNTOOLS']:
    assert data.read(name+'.JPG')[:2]==b'\xff\xd8',name
print('PASS visual native mesh, native bounds, original race/shops/exit and room-local industrial assets')
