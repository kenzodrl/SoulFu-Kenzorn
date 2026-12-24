from pathlib import Path
import sys, hashlib
import numpy as np
from sfpipe import srf,sdf
archive=sdf.open_source(Path(sys.argv[1]))
raw=archive.read("ELFTWN0.SRF")
assert hashlib.sha256(raw).hexdigest()=="a68867d8e75088a9d1c959afbcd22e225e1ac001f75ac81ea4109478abebcd90"
r=srf.decode(raw,"ELFTWN0.SRF")
assert r.label=="Willowheart Grove"
assert r.triangles()==34419 and len(r.verts)==25701
assert not any(r.groups)
assert len(r.walls)==72 and len(r.waypoints)==10
assert all(t.max()<65535 for t in r.tris if len(t))
assert all(max(t[:,:,0].flat)<len(r.verts) and max(t[:,:,1].flat)<len(r.uvs) for t in r.tris if len(t))
assert np.all(np.isfinite(r.verts))
for i,t in enumerate(r.tris):
    if len(t) and i<30:assert r.texture(i)+".JPG" in archive.names(),r.texture(i)
assert r.water["type"]==0 and r.water["level"]<0
print(r.label, r.triangles(), "faces",len(r.verts),"vertices; independent room with no interactive actors or stock.")
