from pathlib import Path
import sys, hashlib
import numpy as np
from sfpipe import srf,sdf
archive=sdf.open_source(Path(sys.argv[1]));raw=archive.read("ELFTWN0.SRF")
assert hashlib.sha256(raw).hexdigest()=="e501bc29dbd8e0788d4b5e8431cf9959833993301bf1861ec0b0d0a2f6dd19f6"
r=srf.decode(raw,"ELFTWN0.SRF");assert r.label=="The Verdant Ruins"
assert r.triangles()==36336 and len(r.verts)==27569 and len(r.uvs)==4864
assert not any(r.groups) and len(r.walls)==90 and len(r.waypoints)==15
assert all(t.max()<65535 for t in r.tris if len(t))
assert all(max(t[:,:,0].flat)<len(r.verts) and max(t[:,:,1].flat)<len(r.uvs) for t in r.tris if len(t))
assert np.all(np.isfinite(r.verts))
for i,t in enumerate(r.tris):
    if len(t) and i<30:assert r.texture(i)+".JPG" in archive.names(),r.texture(i)
assert r.water["type"]==0 and r.water["level"]<0 and len(r.tris[31])>0
assert r.head[4:]==bytes([0]*4)
print(r.label,r.triangles(),"faces",len(r.verts),"vertices; standalone static visuals and two reserved gate approaches.")
