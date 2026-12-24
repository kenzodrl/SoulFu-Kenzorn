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
specs=[{"n":"JUNGLE00.SRF","sha":"7742c3a17db537f67762bb1f5b6fdfd2448378dc2a8a6670de109b94ce64401b","tri":34183,"vert":23014,"gate":3,"spawns":5,"edge":"ELREDGE1.DAT","edge_sha":"3acf4844bb174bba92654f6450e9da6b587d3436b5e9bffaea3f78a8214156c6","water":0},{"n":"JUNGLE01.SRF","sha":"0acae8096cf278cd3efaad43c82bbe902929dfb1efd09d16198f3062477c7395","tri":34924,"vert":23371,"gate":3,"spawns":5,"edge":"ELREDGE2.DAT","edge_sha":"af9000fc3bb24c293da50e9aa177b256cd6ddb98569e3becebc68b310d278346","water":0},{"n":"JUNGLE02.SRF","sha":"9c8616fe1a5877d5ce593647530defd9f3b3d805016b1a6f3bf4f225ad2beb78","tri":28589,"vert":19071,"gate":2,"spawns":4,"edge":"ELREDGE3.DAT","edge_sha":"a19462c734a1348f43e144f54aadc8645a63364fe663f702703ad75fe1960a31","water":96},{"n":"JUNGLE03.SRF","sha":"8bd9c26ec7bbb3306cca930a4a2f72a9e41fa9f053bcfcfb6421c4d6667539a3","tri":28157,"vert":18705,"gate":3,"spawns":5,"edge":"ELREDGE4.DAT","edge_sha":"100a7b9256da4619ae896bb6f6d9560555d2cb2311c2ce06bbcfbcded041d3df","water":60}]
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
    roomworld.check_loaded(a,r,name);pieces,missing=roomworld.assemble(a,r,name)
    print(name,r.label,roomworld.loaded_counts(r,pieces),spec["gate"],"native passage walls, black decorative thresholds")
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
