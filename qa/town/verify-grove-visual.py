from pathlib import Path
import sys, hashlib
import numpy as np
from sfpipe import srf,sdf
archive=sdf.open_source(Path(sys.argv[1]));raw=archive.read("ELFTWN0.SRF")
assert hashlib.sha256(raw).hexdigest()=="bd61512f141d507b9042edc09ef808c384e2989a4968673c1233a6332ea7917b"
r=srf.decode(raw,"ELFTWN0.SRF");assert r.label=="Willowheart Grove"
assert r.triangles()==59775 and len(r.verts)==47025
assert not any(r.groups) and len(r.walls)==96 and len(r.waypoints)==10
assert all(t.max()<65535 for t in r.tris if len(t))
assert all(max(t[:,:,0].flat)<len(r.verts) and max(t[:,:,1].flat)<len(r.uvs) for t in r.tris if len(t))
assert np.all(np.isfinite(r.verts))
for i,t in enumerate(r.tris):
    if len(t) and i<30:assert r.texture(i)+".JPG" in archive.names(),r.texture(i)
assert r.water["type"]==0 and r.water["level"]<0 and len(r.tris[31])>0
assert r.flags[19]&2==0
print(r.label,r.triangles(),"faces",len(r.verts),"vertices; standalone independent visuals.")
