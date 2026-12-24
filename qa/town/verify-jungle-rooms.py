from pathlib import Path
import sys,hashlib,io
import numpy as np
from PIL import Image
from sfpipe import srf,sdf,roomworld
a=sdf.open_source(Path(sys.argv[1]))
from jungle_stone_edges import masonry_edges,encode_edges
def hs(x):return hashlib.sha256(x.astype(np.int64).tobytes()).hexdigest()
def mesh_proof(r,excluded):
    h=hashlib.sha256()
    for i,t in enumerate(r.tris):
        if i in excluded:continue
        h.update(bytes([i]));h.update(np.asarray([len(t)],np.int64).tobytes())
        if len(t):h.update(np.concatenate((r.verts[t[:,:,0]],r.uvs[t[:,:,1]]),axis=2).astype(np.int64).tobytes())
    obj=b"".join(o.pack() for g in r.groups for o in g)
    return dict(nonveg=h.hexdigest(),objects=hashlib.sha256(obj).hexdigest(),walls=hashlib.sha256(np.asarray(r.walls,np.int64).tobytes()).hexdigest(),way=hashlib.sha256(r.waypoints.astype(np.int64).tobytes()+r.routes.astype(np.int64).tobytes()+np.asarray(r.links,np.int64).tobytes()+r.minimap.astype(np.int64).tobytes()).hexdigest())
city=srf.decode(a.read("ELFTWN0.SRF"),"ELFTWN0.SRF")
assert hashlib.sha256(a.read("ELFTWN0.SRF")).hexdigest()=="bb403e0ba2e80302db3117f24e2f1faac38de781cb16876149ce2ac9b802e490"
assert city.triangles()==57095 and len(city.verts)==42105 and not any(city.groups)
assert mesh_proof(city,[8,9,10,11,12,13,23])=={"nonveg":"cf05b321d2fa9303ca5b081ca3714dd0a39724e955e2e214648600226ea28ffa","objects":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","walls":"d78fbfac18857dad997a07e2ea632338b4af8ba7ee1a11db2cb54db7f6f68f9c","way":"bb112b6855847d2d985c0755259cf6b0f2848abb918d7b45722b2d45a184daec"}, "city architecture, terrain, UVs, doors and route data changed"
assert len(city.walls)==90 and len(city.waypoints)==15 and city.flags[28]==35 and city.texture(28)=="ELRBLACK"
edge=a.read("ELREDGE0.DAT");assert hashlib.sha256(edge).hexdigest()=="5003142e402cdb2c341ea7b83f92b56400c4f637cf4449d2e93206c951b8146e" and edge==encode_edges(masonry_edges(city,True))
print("city exact non-vegetative mesh, original route/wall data; ",len(masonry_edges(city,True)),"real authored structural creases")
specs=[{"n":"JUNGLE00.SRF","sha":"59f1f672a6b9d4fec298fe0746201fdc79b40a24db20cb9d385a94b23445a624","tri":34359,"vert":23068,"gate":3,"spawns":5,"edge":"ELREDGE1.DAT","edge_sha":"96a296d224f285c67bee93c30f8a309157f0daa35dc5b87e410b78630a09cfc7","water":0},{"n":"JUNGLE01.SRF","sha":"9c421ed90ce24b2a89afd17dc39a2d5380ad7a24d6a9bd0a5b7d1c8362075680","tri":34924,"vert":23371,"gate":3,"spawns":5,"edge":"ELREDGE2.DAT","edge_sha":"39e71ade32bd0186f2ce54cfeae5950feb72150d661a9ccc5919025cbfa64f02","water":0},{"n":"JUNGLE02.SRF","sha":"d9f39d50a00c9047dcb289f96a0a4610b970b5972e9f4a448f77a70b847a89e0","tri":28589,"vert":19071,"gate":2,"spawns":4,"edge":"ELREDGE3.DAT","edge_sha":"96a296d224f285c67bee93c30f8a309157f0daa35dc5b87e410b78630a09cfc7","water":96},{"n":"JUNGLE03.SRF","sha":"8329f907846bc67af616373f0aa68730a6eda889723ade5f3b9a456b4d11cbe1","tri":28157,"vert":18705,"gate":3,"spawns":5,"edge":"ELREDGE4.DAT","edge_sha":"28a499c01dc3442118976f3e83e254f0763299475825ba9fa619c3a29c21355a","water":60}]
for spec in specs:
    name=spec["n"];raw=a.read(name);assert hashlib.sha256(raw).hexdigest()==spec["sha"]
    r=srf.decode(raw,name);assert r.triangles()==spec["tri"] and len(r.verts)==spec["vert"]
    assert all(abs(int(r.verts[v,2])/256-.20)<.01 and abs(int(r.verts[r.walls[j-1][0],2])/256-.20)<.01 for j,(v,f) in enumerate(r.walls) if f&15==5), "native doors must stay dry and level"
    ed=a.read(spec["edge"]);assert hashlib.sha256(ed).hexdigest()==spec["edge_sha"] and ed==encode_edges(masonry_edges(r))
    assert sum(1 for _,f in r.walls if f&15==5)==spec["gate"] and len(r.groups[0])==spec["spawns"]
    assert r.flags[1:4]==[43,43,43] and r.flags[25]==35 and r.texture(25)=="ELRBLACK"
    assert len(r.tris[25])==spec["gate"]*7
    assert all(o.name in {"CSNAKE.RUN","CGRUBBUG.RUN","CTRANCH.RUN","CBAT.RUN","CROACHIE.RUN"} and o.team==1 and o.detail&240==240 and o.name in a.names() for o in r.groups[0])
    for i,n in enumerate(r.names):
        if r.texture(i) and i<30:assert r.texture(i)+".JPG" in a.names()
    assert r.texture(22)=="ELRWOOD" and len(r.tris[22])>24, "native exposed timber ends"
    land=np.concatenate([r.verts[r.tris[s][...,0]].reshape(-1,3) for s in (6,7,8,9,19,20) if len(r.tris[s])])/256.0
    assert np.ptp(land[:,2])>8.0 and len(r.tris[31])==spec["water"], "rugged terrain and real native water"
    assert r.texture(6)=="ELRNAT", "exclusive natural bedrock material, never masonry"
    if name=="JUNGLE00.SRF":
        ts=r.verts[r.tris[10][...,0]]/256.
        assert len(ts)==28 and all(np.ptp(t[:,1])>4.08 and np.ptp(t[:,2])<.0001 for t in ts),"all 14 full-width real stair treads"
        def clip(poly,axis,cut,sg):
            out=[]
            for a,b in zip(poly,np.roll(poly,-1,axis=0)):
                ia=sg*(a[axis]-cut)>=0;ib=sg*(b[axis]-cut)>=0
                if ia:out.append(a)
                if ia!=ib:out.append(a+(b-a)*(cut-a[axis])/(b[axis]-a[axis]))
            return out
        def area(poly):
            return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,np.roll(poly,-1,axis=0))))*.5 if len(poly)>=3 else 0
        for slot in (6,7,8,9,19,20):
            for t in r.verts[r.tris[slot][...,0]][:,:,:2]/256.:
                poly=list(t)
                for axis,c,sg in [(0,-22.19,1),(0,-10.51,-1),(1,-22.54,1),(1,-18.46,-1)]:
                    if len(poly)<3:break
                    poly=clip(poly,axis,c,sg)
                assert area(poly)<.0001,(slot,area(poly))
        print("14 full width native treads, no remaining ground polygons inside their cut footprint")
    roomworld.check_loaded(a,r,name);pieces,missing=roomworld.assemble(a,r,name)
    print(name,r.label,roomworld.loaded_counts(r,pieces),spec["gate"],"native passage walls, black decorative thresholds")
assert hashlib.sha256(a.read("ELRNAT.JPG")).hexdigest()=="fec55f559b0631c8636b7650ec65ce64b58f5c1cc90aa57756f29454961b5d35"
# All six PCXs share the original native cubemap vertex ordering, one palette and exactly matching 12 edge pairs.
sky={"SKYBOX21.PCX":"83fae96508ff7c289e99be7e2ed5e712df50e677d4b675ee3acce51e604212af","SKYBOX22.PCX":"8f9d0a69cb703bff86b8385a577a607b15fff771e376301d08eee3445d542cb6","SKYBOX23.PCX":"51da91dc10b65f84708868bbe22dacb4732725f116815301fc12fde0372a2be1","SKYBOX24.PCX":"5215ec79edc4483c7b2ffd988b44514d499134d2a6399b0fa5c20a9f80ef7cf6","SKYBOX25.PCX":"9b85f3a297829f7806913b92f5ac5be9097c8ef54abfa6e1423d39b7f3cc8ca3","SKYBOX26.PCX":"f22741902c85c3a3c4243f0c1d266e7face91e6b2c69400c9073552913a990c2"}
F=[[1,2,6,5],[5,4,0,1],[3,0,4,7],[6,7,4,5],[1,0,3,2],[2,3,7,6]]
ASSETS=[5,4,6,3,1,2];edges={};paired=0;palette=None
for i,(aa,bb,cc,dd) in enumerate(F):
    name="SKYBOX2"+str(ASSETS[i])+".PCX";raw=a.read(name);assert hashlib.sha256(raw).hexdigest()==sky[name]
    im=Image.open(io.BytesIO(raw));assert im.size==(512,512) and im.mode=="P"
    if palette is None:palette=im.getpalette()
    else:assert im.getpalette()==palette
    p=np.asarray(im)
    for v,w,pix in [(aa,dd,p[0,:]),(bb,cc,p[-1,:]),(aa,bb,p[:,0]),(dd,cc,p[:,-1])]:
        key=tuple(sorted((v,w)));q=pix if v<w else pix[::-1]
        if key in edges:assert np.array_equal(edges[key],q);paired+=1
        else:edges[key]=q.copy()
assert paired==12
print("six 512x512 native skybox PCXs; common palette; all 12 shared edge pixel sequences exact; city older mesh prefixes preserved")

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
