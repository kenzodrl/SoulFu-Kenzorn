from pathlib import Path
import sys,hashlib,io,math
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
def check_duplicates(r,slots):
    seen=set()
    for s in slots:
        if len(r.tris[s]):assert r.flags[s]&1,(r.label,s,"no extruded native shell on masonry")
        for t in r.tris[s]:
            key=tuple(sorted(tuple(r.verts[v]) for v,u in t))
            assert key not in seen,(r.label,s,"duplicate coincident architecture triangle")
            seen.add(key)
city=srf.decode(a.read("ELFTWN0.SRF"),"ELFTWN0.SRF")
assert hashlib.sha256(a.read("ELFTWN0.SRF")).hexdigest()=="3c2bae8e6d76ad622dff3335a7d5b550863fbe2bae30841ab37ba763af73d077"
assert city.triangles()==50624 and len(city.verts)==38084 and not any(city.groups)
assert mesh_proof(city,[2,3,4,6,7,22,25,26,27,29])=={"nonveg":"0e4e66dc0a90da4cf6a1273b4ddac8cdc8da0d6a406a38df9c3ed59898afd411","objects":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","walls":"d78fbfac18857dad997a07e2ea632338b4af8ba7ee1a11db2cb54db7f6f68f9c","way":"bb112b6855847d2d985c0755259cf6b0f2848abb918d7b45722b2d45a184daec"}, "exact retained vegetation, non-architectural terrain, objects, doors and routes"
check_duplicates(city,[22,6,2,3,4,7,25,26,27,29])
assert len(city.walls)==90 and len(city.waypoints)==15 and city.flags[28]==35 and city.texture(28)=="ELRBLACK"
edge=a.read("ELREDGE0.DAT");assert hashlib.sha256(edge).hexdigest()=="d7526e340f0279d97c185f6eef88433a4350fcec9e2daf69785a3e8ea8e2f846" and edge==encode_edges(masonry_edges(city,True))
print("city exact retained non-architectural mesh, original route/wall data; ",len(masonry_edges(city,True)),"real authored structural creases")
specs=[{"n":"JUNGLE00.SRF","sha":"f17348ae1ab8013a630f21bde22523a6e3e305350a54a5786a218426792892d8","tri":34198,"vert":23025,"gate":3,"spawns":5,"edge":"ELREDGE1.DAT","edge_sha":"460e3dad255d05cd24ce5af5151a9522eee3c5faa128bbc00eb69e91f898b988","water":0,"proof":{"nonveg":"8871ec9a227ba2808e7d68fdf43dd6ffa67133c1ca0623624cc527c27e4c065a","objects":"21a10fe89771e46fa87c92e0f2cfbe1764b472489da3b94bf646efd6c2bcad55","walls":"df775980bc949e81ba36c475902d6a07e7d5457fd6100d69e7219ce1e58dfab8","way":"52f5a84ad22449ef82a2ca6ad1161014e86a4229b182073a3e1fad4bea52d022"}},{"n":"JUNGLE01.SRF","sha":"8f8f2bd9deb434d0487a79f1b4fb9694cb2c827fce64cd629dbd6b18bf06fad6","tri":34056,"vert":23058,"gate":3,"spawns":5,"edge":"ELREDGE2.DAT","edge_sha":"2f2ed7e47b7e78b78fecedff4c1d20714e1218852258d7f00d69b9fbd678584a","water":0,"proof":{"nonveg":"2bb9ec2277418d6808cf2b27bc0cb58a9231571dd1451b24ada33017c144f118","objects":"dc258a4413de90a1ac89b7e1e0318c4556dcabb645c0715ff5f0b638cd3aa02a","walls":"5cea2e15a334e43dfb08ace3b3e8b11c7bb77f44b90c77737604713e2fe06daf","way":"d944169053917c19586d1e27d9ee028fdab091c8590261904e5b0c64c432ee86"}},{"n":"JUNGLE02.SRF","sha":"d2d7c1335932a4852aeb68606646e4e9ab819426aa00c64ad589421477f2bbf1","tri":25854,"vert":17206,"gate":2,"spawns":4,"edge":"ELREDGE3.DAT","edge_sha":"36d630c8372179820f1be8582bd67dddce581a8616bbd3338605b65651a1e880","water":96,"proof":{"nonveg":"6b116beee920f04a804eb4cdc09c9d794b1bf7d18677a3afa653b82f761539e5","objects":"9bcb76d5badf23a90e7375d2760d79c6905eb4b436a9844af1015f2732b9a230","walls":"f2a8be728b24d9ddbff059f9f8d5f5539e629e1111499a3f3b439573c9277efe","way":"62b28d3aeecb647bcd3c5d811d807720a0aef9753e675be0816112a6df10f9a8"}},{"n":"JUNGLE03.SRF","sha":"3e4511247f41f76193febc1ff47bdc428adf45cc9f90a3bd63cc19ac521acb48","tri":27194,"vert":18226,"gate":3,"spawns":5,"edge":"ELREDGE4.DAT","edge_sha":"76acf83a61e26d99bdd6e777fbfa5e8d67841f5b03d0d5f520539fd0501e299d","water":56,"proof":{"nonveg":"1d30ef71061ea639e69dd13789ffa4ff6e502d96a836290191816b64fd5d936b","objects":"e0649c1b355b542a26197a79ffee21c186a0d142415003be2b6a9a5ecd609f6d","walls":"42adb4e31d7331a06d9c5fe62178f951c209e6b50633455cd4425f61663294d9","way":"1311c2bbbf3d7c8832d1cb9213131541b0f3ebaaf39187f5c7b188bfe7d2aae1"}}]
# Sample the real native upward-facing world geometry, not a painted route.
def walk_surface(r,x,y,slots=(6,7,8,9,19,20,26,27,29,10,1,2,3)):
    best=None
    for s in slots:
        for t in r.verts[r.tris[s][...,0]]/256.:
            a,b,c=t;u=b-a;v=c-a;d=u[0]*v[1]-u[1]*v[0]
            if d<=.00001:continue
            ab=(x-a[0],y-a[1]);p=(ab[0]*v[1]-ab[1]*v[0])/d;q=(u[0]*ab[1]-u[1]*ab[0])/d
            if p>=-1e-7 and q>=-1e-7 and p+q<=1.0000001:
                z=a[2]+p*u[2]+q*v[2]
                if best is None or z>best[0]:best=(z,s)
    assert best is not None,(r.label,x,y)
    return best
for spec in specs:
    name=spec["n"];raw=a.read(name);assert hashlib.sha256(raw).hexdigest()==spec["sha"]
    r=srf.decode(raw,name);assert r.triangles()==spec["tri"] and len(r.verts)==spec["vert"]
    assert all(abs(int(r.verts[v,2])/256-.20)<.01 and abs(int(r.verts[r.walls[j-1][0],2])/256-.20)<.01 for j,(v,f) in enumerate(r.walls) if f&15==5), "native doors must stay dry and level"
    assert mesh_proof(r,[4,6,9,10,26,27,28,29])==spec["proof"],"exact retained paths, vegetation, water, objects and wall metadata"
    check_duplicates(r,[10,27,9,29,26,4,6])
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
    # Main circulation cross-sections: clear stone/dirt support, unchanged native gates.
    if name=="JUNGLE00.SRF":
        for y in (-24,-12,0,12,24):
            t=(y+34)/68;c=-3.082+6.164*t-3.4*math.sin(math.tau*t)
            assert all(walk_surface(r,c+i,y)[1]==8 for i in (-3.6,0,3.6))
        print("canopy: 7.2-unit sampled path inside 9.2-unit authored soft trail")
    if name=="JUNGLE01.SRF":
        for x in (-31,-25,-19,-15,-10,-4):
            zs=[walk_surface(r,x,y)[0] for y in (-.9,2.67,6.2)]
            assert max(zs)-min(zs)<1.2 and max(zs)<3.0,(x,zs)
        print("west court: 7.1-unit open low crossing through widened wall gap")
    if name=="JUNGLE02.SRF":
        for x in (-8,-4,0,4,7):
            zs=[walk_surface(r,x,-2.8+i)for i in (-3.5,0,3.5)]
            assert all(s==10 for z,s in zs) and max(z for z,s in zs)-min(z for z,s in zs)<.05
        print("river: 7.0 clear sampled bridge width inside 8.0 authored width")
    if name=="JUNGLE03.SRF":
        for y in (8,11,14,17,20,23):
            zs=[walk_surface(r,x,y)[0] for x in range(3,14)]
            assert max(zs)-min(zs)<.8 and max(zs)<1.15,(y,zs)
        print("temple: 10-unit broad graded bypass, free of former side stairs")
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
