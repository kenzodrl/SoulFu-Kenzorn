"""Focused native asset checks only. No gameplay, package, or common code test."""
from sfpipe import sdf,srf
from collections import Counter
import hashlib,sys
a=sdf.open_source(sys.argv[1])
assert len([n for n in a.names() if n.startswith("KZ") and n.endswith(".JPG")])==47
raw=a.read("TOWN000.SRF")
assert hashlib.sha256(raw).hexdigest()=="fed60ce27c1d011470d136f7b739ca78f407ed3dcac9b7b9ce916fa66ba51bd9"
r=srf.decode(raw,"TOWN000.SRF")
assert r.triangles()==64784 and len(r.verts)==46080
assert len(r.tris[6])==28 and len(r.tris[13])==64 and len(r.tris[25])==2002 and len(r.tris[26])==28 and len(r.tris[28])==1813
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
assert len(r.tris[18])==54 and len(r.tris[21])==112 and r.texture(18)=="KZSHAPRV" and r.texture(21)=="KZSHBORD"
assert r.blocks(18) and r.blocks(21)
assert hashlib.sha256(b"".join(o.pack() for g in r.groups for o in g)).hexdigest()=="9e8c608a683de40b7ea88814e9b8a7c648f25fcd72c13c2a15b4a8625dfc6b6f"
immutable={6:'a09d37bdd9da1f5261b2dbff1bd9ae3bc19aa6db223cdfbfc301410594cf4c34',10:'0ffb28d389025f58ee0d761d2f121c665871ff48818ec1b8982e778606bf6bac',12:'7ac2f661a9e21c88c5f56767e4106e002028a6a5a1d55432787274c647b42168',16:'aa419d4430e68eea50e9a947ea84092976eb490a7d372071d462ce2433bc57ce',27:'fe72510ee0232ecaa356cef3e58e45c0aad06c65e5d5f7851b5e2936ca2c1636',28:'e4ed2bae34d85eca121418d3be90f5a06cc6cba64028c9617c24ba7b37242ecd',29:'6368f0588346629cdc136e67e113c19e8381a3430c91bc2b48992bf62ded5916',31:'a40d79592b70c4f3b26ddaafc66e31106eb008eab476ecfc974da832a6cdc81b'}
for i,h in immutable.items():assert hashlib.sha256(r.tris[i].astype(">u2").tobytes()).hexdigest()==h,i
for name,h in {"KZSHAPRV.JPG":"acf6379d883357e30a3338347f85fdf262c13d1a67933644628e8ee0d65ea0c9","KZSHBORD.JPG":"25bc5e6ffba499f1ad6c392eef643e934e23ca429fe03da78b3481697d8422ba"}.items():assert hashlib.sha256(a.read(name)).hexdigest()==h,name
print("PASS shaped native forecourts and supported T wood deck, exact 38 records, unchanged plaza/water/shore/roads/foliage, no gameplay verification")
