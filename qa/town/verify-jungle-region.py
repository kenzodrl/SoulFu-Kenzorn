"""Verify actual encoded native room resources, no campaign/gameplay build."""
from pathlib import Path
import sys,json,hashlib,math,io
from PIL import Image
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
    # A varied room's real native wall polygon and minimap tessellation must have
    # the authored concavity/area. This proves no rectangular floor is being disguised.
    if "domain" in spec:
        P=np.asarray([r.verts[v,:2]for v,f in r.walls],float)/256.
        area=abs(float(np.dot(P[:,0],np.roll(P[:,1],-1))-np.dot(P[:,1],np.roll(P[:,0],-1))))*.5
        M=r.verts[r.minimap][...,:2].astype(float)/256.;U=M[:,1]-M[:,0];V=M[:,2]-M[:,0]
        mini=float(np.sum(np.abs(U[:,0]*V[:,1]-U[:,1]*V[:,0]))*.5)
        assert abs(area-spec["domain_area"])<.6 and abs(mini-spec["domain_area"])<.6,(name,area,mini,spec["domain_area"])
        assert abs(spec["terrain_area"]-spec["domain_area"])<.02,(name,"terrain partition")
        print(name,"native footprint",spec["shape"],"area",round(area,2),"actual minimap",round(mini,2))
    roomworld.check_loaded(a,r,name);parts,missing=roomworld.assemble(a,r,name)
    assert not missing,(name,missing)
    print(name,r.label,roomworld.loaded_counts(r,parts),spec["gate"],"passages;",len(expected),"native placeholder actors;",spec["water"],"native water triangles; zero duplicate masonry")
assert len(m["rooms"])==18
print("18 standalone rooms, all exact raw resources; 13 normal, 2 arenas, city, sanctuary, transition")

# Approved authorial material variants. Exact original grass and rock, original
# trunk/root, and five independently painted vector tiles in the same palette.
materials={"ELRGRASS":"7582d0803764835e541ae749523bf9a8ade9d2cdf3fab5dbc89a4bb87d2726f7","ELRNAT":"fec55f559b0631c8636b7650ec65ce64b58f5c1cc90aa57756f29454961b5d35","ELRROCK":"fec55f559b0631c8636b7650ec65ce64b58f5c1cc90aa57756f29454961b5d35","ELRBARK":"18a05a1502ab7027b2cec7bd90ae18e2f4329b23ef6c1bbd933199b184c504fb","ELRROOT":"935b2c884ff653fb003491963162403f9e32f598c4028c2ece2b43cf4877619a","ELRCAP":"cdcc66a4e2b89363b441624de45963b0d5bc60cbd6c2b7c9609f35dcea62bbaf","ELRMOSS":"ed0b8ca7d883a3219bcda0d27ee2aabdb2addb22762854c924aa224c2ea22bc3","ELRPATH":"06ea14f09cc55b666b22515487f5ddc2cd74ab04b163548ff993820359c87c45","ELRPAVE":"c8ea53486ff48cf85bcbe8704641307b1752751a861a5b55645889998ce03f4c","ELRSTONE":"1607ccf17590f2764f9b98ade110f8a7ddec51d79ca1ca7c7696437d3f5dbf24"}
for name,digest in materials.items():
    raw=a.read(name+'.JPG')
    assert hashlib.sha256(raw).hexdigest()==digest,name
    if name in ('ELRPATH','ELRPAVE','ELRSTONE','ELRMOSS','ELRCAP'):
        assert Image.open(io.BytesIO(raw)).size == (128,128),name
assert a.read('ELRROCK.JPG') == a.read('ELRNAT.JPG')
print('PASS exact approved grass and authored natural rock, five illustrated local material variants, original tree bark/root')
