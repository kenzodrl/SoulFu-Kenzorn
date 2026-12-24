"""Prove the false pool fix is purely a native floor texture reassignment."""
from pathlib import Path
import sys,subprocess,json
from collections import Counter
import numpy as np
from sfpipe import sdf,srf
a=sdf.open_source(Path(sys.argv[1]))
old=srf.decode(subprocess.check_output(["git","show","003aac0235c8efb27b593ae6e32e7fc865ae2c62:datadir/JUNGLE04.SRF"]),"old gorge")
r=srf.decode(a.read("JUNGLE04.SRF"),"gorge")
assert old.head==r.head and old.title==r.title and old.water==r.water
assert np.array_equal(old.verts,r.verts) and np.array_equal(old.uvs,r.uvs)
assert old.walls==r.walls and old.flags==r.flags and old.names==r.names
assert np.array_equal(old.minimap,r.minimap) and np.array_equal(old.waypoints,r.waypoints) and np.array_equal(old.routes,r.routes) and old.links==r.links
assert [o.pack() for o in old.groups[0]]==[o.pack() for o in r.groups[0]]
def subset(room,slots):return Counter(tuple(map(int,t.flatten())) for slot in slots for t in room.tris[slot])
assert subset(r,(7,8,19,20))==subset(old,(7,8,19,20))
for slot in range(32):
 if slot not in (7,8,19,20):assert np.array_equal(r.tris[slot],old.tris[slot]),slot
assert len(r.tris[31])==396 and len(r.tris[30])==0
assert all(r.verts[t[:,0],2].max()/256.<=r.water["level"] for t in r.tris[20])
assert len(old.tris[20])-len(r.tris[20])==220
state=(Path(sys.argv[2])/"JUNGLE04"/"JUNGLE04-game.state").read_text().splitlines()
assert "skybox 2" in state
chars=[l.split() for l in state if l.startswith("character ")]
doors=[l for l in chars if l[1]=="CDOOR"]; actors=[l for l in chars if l[1] in ("CSNAKE","CGRUBBUG","CTRANCH","CBAT","CROACHIE")]
assert len(doors)==3 and all(abs(float(l[5])-.2)<1 for l in doors)
assert len(actors)==5
for l in actors:
 o=r.groups[0][int(l[-1])]
 assert l[1]+".RUN"==o.name and abs(float(l[3])-o.place[0]/256)<.15 and abs(float(l[4])-o.place[1]/256)<.15 and abs(float(l[5])-o.place[2]/256)<1
print("Exact geometry, UVs, water, all 396 water faces, 3 native doors, 5 native actors; 220 exposed floor triangles reclassified; no exposed pond-bed texture remains.")
