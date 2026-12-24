"""Verify actual encoded native room resources, no campaign/gameplay build."""
from pathlib import Path
import sys,json,hashlib,math
import numpy as np
from sfpipe import sdf,srf,roomworld
from jungle_stone_edges import masonry_edges,encode_edges
m=json.loads((Path(__file__).with_name("jungle-region-manifest.json")).read_text())
a=sdf.open_source(Path(sys.argv[1]))
for spec in m["rooms"]:
    name=spec["stem"]+".SRF";raw=a.read(name)
    assert hashlib.sha256(raw).hexdigest()==spec["sha"],name
    r=srf.decode(raw,name);assert r.label==spec["title"],name
    assert r.triangles()==spec["tri"] and len(r.verts)==spec["vert"],name
    assert len(r.verts)<65536 and r.triangles()<65536,name
    assert sum(1 for _,f in r.walls if f&15==5)==spec["gate"],name
    assert len(r.groups[0])==len(spec["spawns"]),name
    if spec["batch"]=="approved":continue
    assert r.flags[1:4]==[43,43,43] and r.flags[25]==35 and r.texture(25)=="ELRBLACK",name
    assert len(r.tris[25])==7*spec["gate"] and len(r.tris[31])==spec["water"],name
    assert all(abs(int(r.verts[v,2])/256-.20)<.01 and abs(int(r.verts[r.walls[j-1][0],2])/256-.20)<.01 for j,(v,f) in enumerate(r.walls)if f&15==5),name
    expected=spec["actors"]
    for o,actor in zip(r.groups[0],expected):
        assert o.name==actor[0] and o.team==1 and o.detail&240==240 and o.name in a.names(),name
        assert all(abs(v/256-z)<.004 for v,z in zip(o.place,actor[1:])),name
    ed=a.read(spec["edge"]);assert hashlib.sha256(ed).hexdigest()==spec["edge_sha"] and ed==encode_edges(masonry_edges(r)),name
    seen=set()
    for s in (4,6,9,10,26,27):
        if len(r.tris[s]):assert r.flags[s]&1,(name,s)
        for t in r.tris[s]:
            key=tuple(sorted(tuple(r.verts[v])for v,u in t));assert key not in seen,(name,s,"overlapping duplicate")
            seen.add(key)
    roomworld.check_loaded(a,r,name);parts,missing=roomworld.assemble(a,r,name)
    assert not missing,(name,missing)
    print(name,r.label,roomworld.loaded_counts(r,parts),spec["gate"],"passages;",len(expected),"native placeholder actors;",spec["water"],"native water triangles; zero duplicate masonry")
assert len(m["rooms"])==18
print("18 standalone rooms, all exact raw resources; 13 normal, 2 arenas, city, sanctuary, transition")
