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
assert hashlib.sha256(a.read("ELFTWN0.SRF")).hexdigest()=="a4321776d28669d75b2174da921f8534c5a395ad29528aed28b6ee8a78d0f7d1"
assert city.triangles()==58263 and len(city.verts)==43843 and not any(city.groups)
assert mesh_proof(city,[8,9,10,11,12,13,23])=={"nonveg":"cf05b321d2fa9303ca5b081ca3714dd0a39724e955e2e214648600226ea28ffa","objects":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","walls":"d78fbfac18857dad997a07e2ea632338b4af8ba7ee1a11db2cb54db7f6f68f9c","way":"bb112b6855847d2d985c0755259cf6b0f2848abb918d7b45722b2d45a184daec"}, "city architecture, terrain, UVs, doors and route data changed"
assert len(city.walls)==90 and len(city.waypoints)==15 and city.flags[28]==35 and city.texture(28)=="ELRBLACK"
edge=a.read("ELREDGE0.DAT");assert hashlib.sha256(edge).hexdigest()=="df5bd4dc96267545d5199d15dfc1ecb48382334db1329b2ef7eb3aad9164495b" and edge==encode_edges(masonry_edges(city,True))
print("city exact non-vegetative mesh, original route/wall data; ",len(masonry_edges(city,True)),"real authored structural creases")
specs=[{"n":"JUNGLE00.SRF","sha":"1913bcf64bff57e131901ce5de6c4ee31e05b33678ca092e2c39f5929bd4655c","tri":38032,"vert":26352,"gate":3,"spawns":5,"proof":{"nonveg":"3e398132aa944a6b990b87f84f3e5fc9a6f8e3eabbc0f40c7089752164be7e24","objects":"1cfdb46f07ab5d7f857c71aac64db08a21d7e9d560a1eff9ee614a4a92873292","walls":"df775980bc949e81ba36c475902d6a07e7d5457fd6100d69e7219ce1e58dfab8","way":"50b18c7a79da2783b13b3eeac3e0f8cf84b5052188fef27bedc49ac914cc1ddb"},"edge":"ELREDGE1.DAT","edge_sha":"f3ac7a2968d7628dc4c97389157e4ffbb0d3381e454aeac8a785dc1984f997a7"},{"n":"JUNGLE01.SRF","sha":"5164df558749c96d6c5ecdc3c07f9c9ab2a085ec8bd5c2c83d282611abc7e034","tri":36063,"vert":24874,"gate":3,"spawns":5,"proof":{"nonveg":"7afca6b80c0ce75fd04cfd0f22659e4e94b30142e683091966683ae6110d894a","objects":"3d586448ed6a49887f3530aacedd095744a0273c42b4ac6e91f460bb11994bfb","walls":"5cea2e15a334e43dfb08ace3b3e8b11c7bb77f44b90c77737604713e2fe06daf","way":"d944169053917c19586d1e27d9ee028fdab091c8590261904e5b0c64c432ee86"},"edge":"ELREDGE2.DAT","edge_sha":"03a1e92f05c531edaba70c64fb7e10def83aac898c8db098ee85e254fb04b124"},{"n":"JUNGLE02.SRF","sha":"3c5d85ad75831451a7d9e3f4cd4a26fb7482f3fdb7e18e11dd2f66d9e6ed4a5b","tri":32487,"vert":22246,"gate":2,"spawns":4,"proof":{"nonveg":"1d7294583bb3e66750737ba0b3f10e3888a0ccd1b616b666e2aa4cb97c0b5765","objects":"944d9255ba352af7c5ed993653d16cfebfe3886772f59d73e2e6ef0dfe8b3b66","walls":"f2a8be728b24d9ddbff059f9f8d5f5539e629e1111499a3f3b439573c9277efe","way":"62b28d3aeecb647bcd3c5d811d807720a0aef9753e675be0816112a6df10f9a8"},"edge":"ELREDGE3.DAT","edge_sha":"223a48b60d06da99a15f79b22c8610783732917fd4fb277ec4d58ae350ca21f8"},{"n":"JUNGLE03.SRF","sha":"5591e79dba3c857d820fbf94a8f30ba28af314300bf064465def263ba8b14cae","tri":31374,"vert":21396,"gate":3,"spawns":5,"proof":{"nonveg":"b62722dcbcab529d4901bc3dea70613aec41de0eddce6a67af397a50e0e5cab3","objects":"83901ebfac225edba954b4278abe040a2c93dfe916cf4983dea6e894bbc27412","walls":"42adb4e31d7331a06d9c5fe62178f951c209e6b50633455cd4425f61663294d9","way":"b016aec5fd94da30988b9cabe61258475df71679f6092464833c33ff09bc1fa2"},"edge":"ELREDGE4.DAT","edge_sha":"7bc3299d8475042e240eab5b20c9bb20a4655c280975f4dde85b5014e7bfe54b"}]
for spec in specs:
    name=spec["n"];raw=a.read(name);assert hashlib.sha256(raw).hexdigest()==spec["sha"]
    r=srf.decode(raw,name);assert r.triangles()==spec["tri"] and len(r.verts)==spec["vert"]
    assert mesh_proof(r,[11,12,13,14,15,16,17])==spec["proof"],"nonvegetative geometry, objects or route changed"
    ed=a.read(spec["edge"]);assert hashlib.sha256(ed).hexdigest()==spec["edge_sha"] and ed==encode_edges(masonry_edges(r))
    assert sum(1 for _,f in r.walls if f&15==5)==spec["gate"] and len(r.groups[0])==spec["spawns"]
    assert r.flags[1:4]==[43,43,43] and r.flags[25]==35 and r.texture(25)=="ELRBLACK"
    assert len(r.tris[25])==spec["gate"]*7
    assert all(o.name in {"CSNAKE.RUN","CGRUBBUG.RUN","CTRANCH.RUN","CBAT.RUN","CROACHIE.RUN"} and o.team==1 and o.detail&240==240 and o.name in a.names() for o in r.groups[0])
    for i,n in enumerate(r.names):
        if r.texture(i) and i<30:assert r.texture(i)+".JPG" in a.names()
    assert r.texture(22)=="ELRWOOD" and len(r.tris[22])>70, "native exposed timber ends"
    land=np.concatenate([r.verts[r.tris[s][...,0]].reshape(-1,3) for s in (7,8,9,19,20) if len(r.tris[s])])/256.0
    assert np.ptp(land[:,2])>1.7, "actual nonflat surface"
    roomworld.check_loaded(a,r,name);pieces,missing=roomworld.assemble(a,r,name)
    print(name,r.label,roomworld.loaded_counts(r,pieces),spec["gate"],"native passage walls, black decorative thresholds")
# All six PCXs share the original native cubemap vertex ordering, one palette and exactly matching 12 edge pairs.
sky={"SKYBOX21.PCX":"6d2932abc616258dcc95deae5131233c577670fa7f5e3a78a788545ec0f837e1","SKYBOX22.PCX":"13b9e835df6c2402a0079e580f3123d99bd553354ad34e6057bb0979b10f805a","SKYBOX23.PCX":"661f5f865ae9727992481aae542fbef658ad197bd7b61c65d58bfacd6fa279f5","SKYBOX24.PCX":"6ab7253603c4eeaa221f6594e92a764faf8a2ebd3c4469b196cdb0d9fe21554a","SKYBOX25.PCX":"a9647592e5c39cbada5fe34de3d5aed645a489b00228be15f6736530e0ac26b4","SKYBOX26.PCX":"9564866adc20853b64deb5fcbf693346cda9954719e91b6eb7b4458ccbf85c65"}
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
