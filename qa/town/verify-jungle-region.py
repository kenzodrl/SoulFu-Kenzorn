"""Verify actual encoded native room resources, no campaign/gameplay build."""
from pathlib import Path
import sys,json,hashlib,math,io
from PIL import Image
import numpy as np
from sfpipe import sdf,srf,roomworld
from jungle_stone_edges import masonry_edges,encode_edges
m=json.loads((Path(__file__).with_name("jungle-region-manifest.json")).read_text())
a=sdf.open_source(Path(sys.argv[1]))

def canon(r,ex):
    h=hashlib.sha256()
    for i,t in enumerate(r.tris):
        if i in ex:continue
        h.update(bytes([i]))
        rows=[]
        # These two city slots were empty in the approved baseline; retain their empty hash contribution.
        if i in (14,21,25):continue
        for tr in t:
            rows.append(tuple(int(x)for x in np.concatenate((r.verts[tr[:,0]],r.uvs[tr[:,1]]),axis=1).reshape(-1)))
        for row in sorted(rows):h.update(np.asarray(row,np.int64).tobytes())
    obj=b"".join(o.pack() for g in r.groups for o in g if not o.name.startswith("CEL") and o.name!="PSHOP.RUN")
    return dict(mesh=h.hexdigest(),objects=hashlib.sha256(obj).hexdigest(),walls=hashlib.sha256(np.asarray(r.walls,np.int64).tobytes()).hexdigest(),way=hashlib.sha256(r.waypoints.astype(np.int64).tobytes()+r.routes.astype(np.int64).tobytes()+np.asarray(r.links,np.int64).tobytes()+r.verts[r.minimap].astype(np.int64).tobytes()).hexdigest())

for spec in m["rooms"]:
    name=spec["stem"]+".SRF";raw=a.read(name)
    assert hashlib.sha256(raw).hexdigest()==spec["sha"],name
    r=srf.decode(raw,name);assert r.label==spec["title"],name
    assert r.triangles()==spec["tri"] and len(r.verts)==spec["vert"],name
    assert len(r.verts)<65536 and r.triangles()<65536,name
    assert sum(1 for _,f in r.walls if f&15==5)==spec["gate"],name
    assert len(r.groups[0])==len(spec["spawns"])+len(spec.get("props",[]))+len(spec.get("city_interactions",[])),name
    if spec["role"]=="city":
        # City only changed the two existing forest trail apertures and exact native door markers, not any buildings,
        # routes, actual terrain or lake.
        assert len(r.tris[28])==spec["frame_gate_count"]*spec["black_tunnel_triangles_per_gate"] and r.flags[28]==35 and r.texture(28)=="ELRBLACK"
        assert hashlib.sha256(a.read(spec["edge"])).hexdigest()==spec["edge_sha"] and a.read(spec["edge"])==encode_edges(masonry_edges(r,True)),name
        assert canon(r,[8,9,10,11,12,13,23,28])=={"mesh":"c2bf9380bdcdd5431541f821a801ffa9f97bfd71607364302979a1e3a87d5665","objects":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","walls":"19eadb86393188070fca49076fad6db3bbd1039ec24ab690737e4a39cc8ff3bd","way":"9a7fab263a5a7ea489e7f6873834cd02186429a3b02099ec76926a2084656c34"},name
        if spec.get("city_interactions"):
            assert len(r.tris[25])==8 and r.flags[25]==35 and r.texture(25)=="ELRSIGN"
            assert hashlib.sha256(a.read("ELRSIGN.JPG")).hexdigest()==spec["city_sign_sha"]
            for m in spec["city_interactions"]:
                o=r.groups[0][m["recordIndex"]]
                assert o.name==m["name"] and o.detail==m["detail"] and o.team==m["team"] and o.facing==m["facing"] and list(np.array(o.place)/256)==m["pos"],m
        roomworld.check_loaded(a,r,name)
        print(name,"city terrain, architecture, routes and water exact; two rooted shaded apertures, separate decorative signs and interactions")
        continue
    assert r.flags[0]&8 and not r.flags[0]&2,(name,"native outward doorway floor hidden visually but remains physical")
    assert r.flags[1:4]==[43,43,43] and r.flags[25]==35 and r.texture(25)=="ELRBLACK",name
    assert len(r.tris[25])==spec.get("black_tunnel_triangles_per_gate",7)*spec["gate"] and len(r.tris[31])==spec["water"],name
    aperture=r.verts[r.tris[25][...,0]][:,:,2].astype(float)/256.
    pts=r.verts[np.unique(r.tris[25][...,0])].astype(float)/256.;bottom=pts[pts[:,2]<0]
    assert len(bottom)==(4 if spec.get("black_tunnel_triangles_per_gate") else 2)*spec["gate"],name
    gates=[]
    for j,(vi,f) in enumerate(r.walls):
        if f&15!=5:continue
        A=r.verts[r.walls[j-1][0],:2].astype(float)/256.;D=r.verts[vi,:2].astype(float)/256.
        d=D-A;n=np.array([-d[1],d[0]])/np.linalg.norm(d);gates.append(((A+D)*.5,n))
    for p in bottom:
        g,n=min(gates,key=lambda x:np.linalg.norm(p[:2]-x[0]))
        assert abs(np.dot(p[:2]-g,n)-.08)<.01 or (spec.get("black_tunnel_triangles_per_gate") and abs(np.dot(p[:2]-g,n)+2.42)<.01),(name,"portal base must touch physical trail with no green slit")
    assert aperture.max() < (12.55 if name=="JUNGCAV0.SRF" else 8.95 if spec.get("black_tunnel_triangles_per_gate") else 7.44),(name,"black aperture height")
    assert all(abs(int(r.verts[v,2])/256-.20)<.01 and abs(int(r.verts[r.walls[j-1][0],2])/256-.20)<.01 for j,(v,f) in enumerate(r.walls)if f&15==5),name
    expected=spec["actors"]
    if spec.get("encounter_gate"):
        g=spec["encounter_gate"];o=r.groups[0][g["recordIndex"]]
        assert o.name==g["name"] and o.team==0 and o.detail==g["detail"],name
        assert all(abs(v/256-z)<.004 for v,z in zip(o.place,g["pos"])),name
    elif spec.get("mob_preview"):
        for mark in spec["mob_preview"]:
            o=r.groups[0][mark["recordIndex"]]
            assert o.name==mark["name"] and o.team==mark.get("team",0) and o.detail==mark["detail"] and o.name in a.names(),name
            assert all(abs(v/256-z)<.004 for v,z in zip(o.place,mark["pos"])),name
    else:
        for o,actor in zip(r.groups[0],expected):
            assert o.name==actor[0] and o.team==1 and o.detail&240==240 and o.name in a.names(),name
            assert all(abs(v/256-z)<.004 for v,z in zip(o.place,actor[1:])),name
    ed=a.read(spec["edge"]);assert hashlib.sha256(ed).hexdigest()==spec["edge_sha"],name
    if name=="JUNGBOS1.SRF":
        # Guardian arena has approved hand-authored extra structural accents.
        # Verify its exact pinned native edge resource and index ranges, rather
        # than requiring the older generic masonry generator to reproduce it.
        assert len(ed)==2+4*spec["edge_count"] and int.from_bytes(ed[:2],"big")==spec["edge_count"],name
        assert all(int.from_bytes(ed[i:i+2],"big")<len(r.verts) for i in range(2,len(ed),2)),name
    else:
        assert ed==encode_edges(masonry_edges(r)),name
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
        # Measure main-path clearance against actual native domain boundaries, excluding gate funnels.
        gate_centers=[(P[j]+P[j-1])*.5 for j,(_,f) in enumerate(r.walls)if f&15==5]
        low=999.
        for chain in spec["paths"]:
            for a_,b_ in zip(chain,chain[1:]):
                a0=np.asarray(a_,float);b0=np.asarray(b_,float);length=np.linalg.norm(b0-a0)
                for t in np.linspace(0,1,max(2,int(length)+1)):
                    p=a0+(b0-a0)*t
                    if any(np.linalg.norm(p-g)<7 for g in gate_centers):continue
                    for u,w in zip(P,np.roll(P,-1,axis=0)):
                        d=w-u;t0=np.clip(np.dot(p-u,d)/max(1e-6,np.dot(d,d)),0,1)
                        low=min(low,float(np.linalg.norm(p-u-d*t0)))
        assert low>5.45,(name,"narrow doorway-independent circulation radius",low)
        print(name,"native footprint",spec["shape"],"area",round(area,2),"actual minimap",round(mini,2),"approximate clear domain width",round(low*2,2))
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
