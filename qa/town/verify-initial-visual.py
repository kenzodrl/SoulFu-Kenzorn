"""Focused native asset checks only. No gameplay, package, or common code test."""
from sfpipe import sdf,srf
from collections import Counter
import hashlib,sys
a=sdf.open_source(sys.argv[1])
raw=a.read("TOWN000.SRF")
assert hashlib.sha256(raw).hexdigest()=="7845387fc6db7f37ff2d015d71c1e3fbb743245443f07c0838d5ad399f71c4b4"
r=srf.decode(raw,"TOWN000.SRF")
assert r.triangles()==64502 and len(r.verts)==45584
assert len(r.tris[6])==28 and len(r.tris[13])==156 and len(r.tris[25])==1902 and len(r.tris[26])==16 and len(r.tris[28])==1813
assert r.texture(6)=="KZTSIGN" and r.texture(27)=="KZTPLAZ"
assert not r.blocks(6) and not r.blocks(13) and not r.blocks(25)
assert r.water["type"]==0 and abs(r.water["level"]+.980392)<.01
assert [i for i,(_,f) in enumerate(r.walls) if f&15>=3]==[3,7]
count=Counter(o.name for g in r.groups for o in g)
assert sum(count.values())==38
for name,n in {"PSHOP.RUN":6,"CCRATE.RUN":6,"CBARREL.RUN":4,"CCHEST.RUN":1,"CNKMANL.RUN":1,"CNKMANC.RUN":1,"CROWBOAT.RUN":1,"PFLUFF.RUN":7}.items():assert count[name]==n,(name,count[name])
assert hashlib.sha256(a.read("KZTSIGN.JPG")).hexdigest()=="a50b660b92ab0f622f8916a8ddee0f68cded1b5bad977e175782a96412ee5981"
assert hashlib.sha256(a.read("KZTPLAZ.JPG")).hexdigest()=="4112fab3688f1b5b06478b153f9a6a0ede5e3de1c4485374bebc57a4b40a5bdd"
print("PASS exact visual room resources, original interaction/loot/residents, two portals, native mesh bound and native water")
