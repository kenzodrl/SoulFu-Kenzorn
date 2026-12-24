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
city=srf.decode(a.read("ELFTWN0.SRF"),"ELFTWN0.SRF")
assert hashlib.sha256(a.read("ELFTWN0.SRF")).hexdigest()=="5ee942725595696be62a1e4f97a2edc896236733374edcd4fe7e3c99c3eb0dc6"
assert city.triangles()==50785 and len(city.verts)==37538 and not any(city.groups)
assert mesh_proof(city,[8,9,10,11,12,13,23])=={"nonveg":"cf05b321d2fa9303ca5b081ca3714dd0a39724e955e2e214648600226ea28ffa","objects":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","walls":"d78fbfac18857dad997a07e2ea632338b4af8ba7ee1a11db2cb54db7f6f68f9c","way":"bb112b6855847d2d985c0755259cf6b0f2848abb918d7b45722b2d45a184daec"}, "city architecture, terrain, UVs, doors and route data changed"
assert len(city.walls)==90 and len(city.waypoints)==15 and city.flags[28]==35 and city.texture(28)=="ELRBLACK"
edge=a.read("ELREDGE0.DAT");assert hashlib.sha256(edge).hexdigest()=="5003142e402cdb2c341ea7b83f92b56400c4f637cf4449d2e93206c951b8146e" and edge==encode_edges(masonry_edges(city,True))
print("city exact non-vegetative mesh, original route/wall data; ",len(masonry_edges(city,True)),"real authored structural creases")
specs=[{"n":"JUNGLE00.SRF","sha":"bdde401ddecf21ccc07dadd28be1c844f8a2b84543dcac7de08c03fe789c39f2","tri":34305,"vert":23020,"gate":3,"spawns":5,"edge":"ELREDGE1.DAT","edge_sha":"96a296d224f285c67bee93c30f8a309157f0daa35dc5b87e410b78630a09cfc7","water":0},{"n":"JUNGLE01.SRF","sha":"4c79b40811410b8a4d95b0422ef7682b502645edf2c71b6832f9a66ef5f48c81","tri":34326,"vert":22997,"gate":3,"spawns":5,"edge":"ELREDGE2.DAT","edge_sha":"6d9d811b7b3337c4c2ee574d0aea3fc28c7fbfa8d82991987d24bcb633d90111","water":0},{"n":"JUNGLE02.SRF","sha":"6dbafd2d8117a770ff3d7fd36904ce66417449f4d5d51bee426e51b8168c0050","tri":25910,"vert":17206,"gate":2,"spawns":4,"edge":"ELREDGE3.DAT","edge_sha":"96a296d224f285c67bee93c30f8a309157f0daa35dc5b87e410b78630a09cfc7","water":96},{"n":"JUNGLE03.SRF","sha":"feb35dc16e075b07cf3a35c443b0d3d1cb44b2bd2d51f1f7cde84cb99a08e0b8","tri":27472,"vert":18210,"gate":3,"spawns":5,"edge":"ELREDGE4.DAT","edge_sha":"026e27f7d91678a220fa28625019ae945245fd93842688924aecb102d759efda","water":56}]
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
