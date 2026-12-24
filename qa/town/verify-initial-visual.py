"""Focused native asset checks only. No gameplay, package, or common code test."""
from sfpipe import sdf,srf
from collections import Counter
import hashlib,sys
a=sdf.open_source(sys.argv[1])
assert len([n for n in a.names() if n.startswith("KZ") and n.endswith(".JPG")])==47
raw=a.read("TOWN000.SRF")
assert hashlib.sha256(raw).hexdigest()=="9ce04d5f0e5bfde9f71c68b1494c321747c0146fafb5fc258092cb71b172146d"
r=srf.decode(raw,"TOWN000.SRF")
assert r.triangles()==64809 and len(r.verts)==46507
assert len(r.tris[6])==28 and len(r.tris[13])==64 and len(r.tris[25])==1980 and len(r.tris[26])==28 and len(r.tris[28])==1813
assert r.texture(6)=="KZTSIGN" and r.texture(27)=="KZTPLAZ"
assert not r.blocks(6) and not r.blocks(13) and not r.blocks(25)
assert r.water["type"]==0 and abs(r.water["level"]+.980392)<.01
assert [i for i,(_,f) in enumerate(r.walls) if f&15>=3]==[3,7]
count=Counter(o.name for g in r.groups for o in g)
assert sum(count.values())==38
for name,n in {"PSHOP.RUN":6,"CCRATE.RUN":6,"CBARREL.RUN":4,"CCHEST.RUN":1,"CNKMANL.RUN":1,"CNKMANC.RUN":1,"CROWBOAT.RUN":1,"PFLUFF.RUN":7}.items():assert count[name]==n,(name,count[name])
assert hashlib.sha256(a.read("KZTSIGN.JPG")).hexdigest()=="a50b660b92ab0f622f8916a8ddee0f68cded1b5bad977e175782a96412ee5981"
assert hashlib.sha256(a.read("KZTPLAZ.JPG")).hexdigest()=="4112fab3688f1b5b06478b153f9a6a0ede5e3de1c4485374bebc57a4b40a5bdd"
assert len(r.tris[11])==784
assert len(r.tris[18])==93 and len(r.tris[21])==94 and r.texture(18)=="KZSHAPRV" and r.texture(21)=="KZSHBORD"
assert r.blocks(18) and r.blocks(21)
assert hashlib.sha256(b"".join(o.pack() for g in r.groups for o in g)).hexdigest()=="9e8c608a683de40b7ea88814e9b8a7c648f25fcd72c13c2a15b4a8625dfc6b6f"
immutable={6:'a09d37bdd9da1f5261b2dbff1bd9ae3bc19aa6db223cdfbfc301410594cf4c34',12:'7ac2f661a9e21c88c5f56767e4106e002028a6a5a1d55432787274c647b42168',16:'aa419d4430e68eea50e9a947ea84092976eb490a7d372071d462ce2433bc57ce',27:'fe72510ee0232ecaa356cef3e58e45c0aad06c65e5d5f7851b5e2936ca2c1636',28:'e4ed2bae34d85eca121418d3be90f5a06cc6cba64028c9617c24ba7b37242ecd',29:'6368f0588346629cdc136e67e113c19e8381a3430c91bc2b48992bf62ded5916',31:'a40d79592b70c4f3b26ddaafc66e31106eb008eab476ecfc974da832a6cdc81b'}
for i,h in immutable.items():assert hashlib.sha256(r.tris[i].astype(">u2").tobytes()).hexdigest()==h,i
for name,h in {"KZSHAPRV.JPG":"acf6379d883357e30a3338347f85fdf262c13d1a67933644628e8ee0d65ea0c9","KZSHBORD.JPG":"25bc5e6ffba499f1ad6c392eef643e934e23ca429fe03da78b3481697d8422ba"}.items():assert hashlib.sha256(a.read(name)).hexdigest()==h,name

# Real mesh triangles (not merely design masks) partition the local
# surfaces once, including the old road intersection and curved path.
import numpy as np
def pointin(p,poly):
    x,y=p;inside=False
    for a,b in zip(poly,poly[1:]+poly[:1]):
        if ((a[1]>y)!=(b[1]>y)) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:inside=not inside
    return inside
def cross2(a,b):return a[0]*b[1]-a[1]*b[0]
patches={"supplies":([-18,-43],[0,-37]),"magic":([-44.94140625,4.75],[-33,25.25]),"weapons":([-59,-13.35],[-28,-5.8]),"armor":([17,-30],[44.5,-21]),"pier":([-53.4,31.26953125],[-32.26953125,43.75])}
total=0
for name,(mn,mx) in patches.items():
    p=np.asarray([(x,y) for x in np.arange(mn[0]+.193,mx[0],.47) for y in np.arange(mn[1]+.217,mx[1],.47)])
    if name=="pier":p=np.asarray([v for v in p if pointin(v,[(-36.73046875,31.26953125),(-32.26953125,35.73046875),(-38.5,43.75),(-53.4,43.75),(-53.4,34.3)])])
    cnt=np.zeros(len(p),int)
    for slot in (7,8,10,14,18,21):
        for t in r.verts[r.tris[slot][:,:,0]]/256.:
            if t[:,2].max()>2.2:continue
            a0,b,c=t[:,:2];u=b-a0;vv=c-a0;d=cross2(u,vv)
            if abs(d)<1e-10:continue
            w=p-a0;m=(w[:,0]*vv[1]-w[:,1]*vv[0])/d;n=(u[0]*w[:,1]-u[1]*w[:,0])/d
            cnt+=(m>1e-5)&(n>1e-5)&(m+n<1-1e-5)
    assert np.all(cnt==1),(name,p[cnt!=1],cnt[cnt!=1])
    total+=len(p)
assert total==4707,total
print("PASS 4707 real mesh coverage samples; exact one floor face each. Native visual-only, original 38 object records and water/shore/foliage preserved.")

