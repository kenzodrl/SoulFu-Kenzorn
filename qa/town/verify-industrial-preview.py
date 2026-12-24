"""Focused native-room artifact integrity for the visual-only candidate."""
from sfpipe import sdf,srf
import hashlib,sys,numpy as np
data=sdf.open_source(sys.argv[1])
asset=data.read('CAVESTN0.SRF')
assert hashlib.sha256(asset).hexdigest()=='9453475167ffb859b21c7fa200085f75a6a501d8651b6e58737828a68d8c854b'
r=srf.decode(asset,'CAVESTN0.SRF')
assert r.triangles()==37291 and len(r.verts)==27998
assert np.max(np.linalg.norm(r.verts[:,:2]/256.,axis=1))<109.5
assert sum((f&15)>=3 for _,f in r.walls)==1
assert len(r.tris[17])==328
assert r.names[6].rstrip(b'\0')==b'GNDOOR' and len(r.tris[6])==100
assert r.names[18].rstrip(b'\0')==b'GNROCK'
objects=r.groups[0]
for item,n in [('PSHOP.RUN',4),('CKART.RUN',4),('PRACE.RUN',1),('CGNWORK.RUN',11),('PGNVENT.RUN',13),('CNKMANC.RUN',1)]:
    assert sum(o.name==item for o in objects)==n,(item,n)
for name in ['GNROCK','GNSTONE','GNFLOOR','GNIRON','GNROOF','GNDECK','GNGLOW','GNTOOLS','GNSIGNS','GNDOOR']:
    assert data.read(name+'.JPG')[:2]==b'\xff\xd8',name
print('PASS visual native mesh, native bounds, original race/shops/exit and room-local industrial assets')
