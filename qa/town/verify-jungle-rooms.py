from pathlib import Path
import sys,hashlib,io
import numpy as np
from PIL import Image
from sfpipe import srf,sdf,roomworld
a=sdf.open_source(Path(sys.argv[1]))
def hs(x):return hashlib.sha256(x.astype(np.int64).tobytes()).hexdigest()
city=srf.decode(a.read("ELFTWN0.SRF"),"ELFTWN0.SRF")
assert hashlib.sha256(a.read("ELFTWN0.SRF")).hexdigest()=="488245976cd7d3bf26fe8b0bfe95be9cd6ab34afd950c2c2837e2cdc772d8221"
assert city.triangles()==59133 and len(city.verts)==44764 and not any(city.groups)
assert hs(city.verts[:41796])=="5548bdaf2df0e0caa574d8784767db48c8afa1c2a31776470638344640c8e828" and hs(city.uvs[:7082])=="1b8154723b88c68bcbd18450190a610021db5e942d6cb59d4c25cd4bd330bc9f"
assert [hs(t[:n]) for t,n in zip(city.tris,[506,82,92,1436,3141,1787,2273,194,8484,3932,6078,8778,4044,7798,0,146,1178,216,112,100,324,0,246,3488,36,0,0,0,0,0,0,224])]==["733979c402eddcd648b17182156dc6b1b0896c1ceac2fb1484042846378f4951","218b341c3e061d800e98ab500a1e5e197c746deb2e222126fd4ab3b74b9e1944","4e52364719838ee61478f6d087d91d9b7afc7805afb952bfb50b37c1c782c283","61ab605c59e2ddadf2785d37fbc4844838e62afc66bea69e91c8384d8f4f38f9","956c782d39f93e3bae167cba9b0b22ed73f427d3114a4fb1a0881769cb542c9e","ce699a5f74b29232342afadb985a41f209939dfcea627304846dfcf9d7c8383b","d65a37b8fa8e51d06d8720e6e21f09bdeaae85eb3f7df8c7ccecb7f1e7c1caf9","1fd80fcd3162d484a76346948750a21b3a642dd77738af9b3a9f93b1440e6fbb","fce154732c8ceec67371604c361c184e41b81b15215a0fda9459dda8b921169d","73351fde5b398017c9e15260ed6baf30fabe4f0f8de41a7c58c2a016c49a56f5","fd7bf1616afb3e1f21be426d3f28e3d59fa964036866629d8854dbe03da4dda4","05adc5e6bd2b244052987da0e12fbdccc7df545294020562eba73315437685fe","3cf439192a9f620fd785d8f85bd54fa8e0b63d5ad63a4656e998559a6796c578","35c2cf155911d533f686d872616f0522f65dcdd22e6154c2ca9d19b44f82f701","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","21725f8ba4f6b034499c2d1fb003eac5834a4b699b62867203e2c5973f51800c","d19c56e15fadaf5d8e165865523bf46b34e7d419c36449be0c9190c75c2d067f","f43992581b7096fad818556ba01b2d96445605a33999f5d00ca60358921cff71","146c3def016a4033625da4ce53204c31988c34cc5beb111b0395564b7a25344c","cf5fa32af0d0a7f7a594cdf63ebf4fe6b70e534d44eb50379af37bbf38c612a7","2ef720e692601a7c7baf0108c4e043d9d0f2d0e2a33520594c1d17b3c5988709","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","b296f0399850425a582e99a02a25eb6e12d717c82baf87c6dd716d06f151d8d6","4fe6f43eda1381969305090b00ce454c5a670098112a33241448a80724944172","223cc9834d397e537f31c85bfffd4103746f24040fdd79d7a65f4e33f5934173","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","d7f3ae1d9eeb35bc7cd2045a1b5701037f95ff523352a0dce625d9b6dd3534f9"]
assert len(city.walls)==90 and len(city.waypoints)==15 and city.flags[28]==35 and city.texture(28)=="ELRBLACK"
specs=[{"n":"JUNGLE00.SRF","sha":"e3248c29baef6cf89aa14559995af8b714a94b783b7273a3841de64c3a4fc338","tri":28180,"vert":19772,"gate":3,"spawns":5},{"n":"JUNGLE01.SRF","sha":"cb13e7508e3eeb63e479101422faaf0fa69139da5e7891737a5056bab35a0dd0","tri":26059,"vert":18173,"gate":3,"spawns":5},{"n":"JUNGLE02.SRF","sha":"52383d9f294f034057b9431f91e6505d8464620242693f5aed8db5c3ed0dd5fe","tri":22946,"vert":15904,"gate":2,"spawns":4},{"n":"JUNGLE03.SRF","sha":"2a912349683fe5eba9137386e2e6e128dca0c80353624d2034aa1be899785611","tri":21613,"vert":14942,"gate":3,"spawns":5}]
for spec in specs:
    name=spec["n"];raw=a.read(name);assert hashlib.sha256(raw).hexdigest()==spec["sha"]
    r=srf.decode(raw,name);assert r.triangles()==spec["tri"] and len(r.verts)==spec["vert"]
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
