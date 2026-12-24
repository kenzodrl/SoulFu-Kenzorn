"""Static integrity of exact rendered dwarf fortress assets; no gameplay test."""
from pathlib import Path
import sys, hashlib, json, numpy as np
from sfpipe import sdf,srf

s=sdf.open_source(sys.argv[1])
raw=s.read("MINESTN0.SRF")
assert hashlib.sha256(raw).hexdigest()=="1fe8c1c87f1d585bb85a42f6157a311456b6181127c62713783f3cf9a8cd0155"
r=srf.decode(raw,"MINESTN0.SRF")
assert r.triangles()==7153 and len(r.verts)==4573
assert r.walls==[(14,0),(15,5),(2,0),(6,0),(11,0),(10,0),(7,0),(3,0),(13,0),(12,5),(0,0),(4,0),(8,0),(9,0),(5,0),(1,0)]
assert r.head==bytes.fromhex("ff01530002040b0c")
assert len(r.groups)==1 and len(r.groups[0])==36
slots={0:"480814194f6d4a79558a07faba92590c479ee0bcba9d38e184ad7fa03875f775",4:"403ae20c095b600b0decd0220f9905c6efd998cb0c365b330682383e89966d11",5:"55579840310b3b2488a5f133a80e7d38ec846f794fc1e22c2386a4b4898e8866",14:"d9ead9e31a96a480a3470cbe21990593f9ad1e4f29c49bd8b889c699ad983d80",15:"04c520ff8dbc57dcb4586187fabcc133bba2adfea10833b5660277a706346d0c",28:"7d85542b3e203cf4cfd8228a2f11ab2143e292be761072f18e4f6d54445b381d",31:"e72fd242eb481c5d98bb916ea0eabae23108b71dbbbf9b177b6b6c2cbb6ec973"}
for k,v in slots.items():assert hashlib.sha256(r.tris[k].astype(">u2").tobytes()).hexdigest()==v,k
records={0:"5053484f502e52554e004e0000f9026024ab1cf7fb09",1:"5053484f502e52554e004e0000fb02e0e7f2dee3fb09",2:"5053484f502e52554e004e0000fa0220250bdf1bfb09",3:"5053484f502e52554e004e0000f802a0e7921bcefb09",12:"4343484553542e52554e000000f7004afbf7ffcef179",13:"4343484553542e52554e000000f7008eff5bfc87f179",14:"5354414c414730322e4444440023457207f731a8ec00",15:"5354414c414730322e444444002345dc03fcd11eec00",16:"5354414c414730322e444444002345fe0c23d576ec00",17:"5354414c414730322e444444002345eb03aed5b0ec00",18:"5354414c414730322e444444002345700ad6d051ec00",19:"5354414c414730322e444444002345ba0779d40cec00",20:"5354414c414730322e444444002345ba01f130b6ec00",21:"5354414c414730322e444444002345b008192b2eec00",22:"5354414c414730322e4444440023452802852b2cec00",23:"5354414c414730322e444444002345f5048d2e2bec00",24:"4343484553542e52554e000000f700f5ff0a03b8f179",25:"4343484553542e52554e000000f700cb02e9005af179"}
for i,h in records.items():assert r.groups[0][i].pack().hex()==h,i
assert [o.name for o in r.groups[0][26:]]==["CDWFTOWN.RUN"]*10
assert len(s.read("CDWFTOWN.RUN"))>0
textures={"DWFSTON.JPG":"5c4ff0a4a04c916e103320170e0cf820e9f78174f6c482aee52356cfc10ca160","DWFCAP.JPG":"3220f13832b21191c33b143213dc824c6bb4df91864a6dbdf59492df0173c3ad","DWFDARK.JPG":"401e6c308ea2227c396e22b99cc0a1e77b7221f5da026f0663ed2902541c841a","DWFTRIM.JPG":"c788bbc69389db4f1d43aae5ab23c7b426a195c3c81a2164536423a0950071c1","DWFFLOR.JPG":"02474d775a1465487879f2d5ed1748e5346718fade06c98e520a04730b85f69e","DWFBRNZ.JPG":"a14e3bf96d75fa717af4a301f8fed5362e531b65298c8ed5f20ae24eb1933666","DWFIRON.JPG":"614835a6f2b7a5760c2f4033cde7098fb1d9cc84edafbc719746aa183945c9e2","DWFBLCK.JPG":"86a4d9a076f5b27754d2b8b208c750b5431e3d3b699456d1e31aec3c570e9535","DWFLAMP.JPG":"80ac4f509a45b450377ed738ccbbb1ac2131ecd7c2a4f663b9ad66cb27d8bb16","DWFSIGN.JPG":"1c25336af9c52ca0dfa29747bdb5f5d407b679327f829a9bf8c4fef895086222"}
textures['DWFWOOD.JPG']='fdde2f56ec19b64872aa8d742fd13d1510231c7c1c9c9c88d88bb98f5e0985f5'
for name,h in textures.items():assert hashlib.sha256(s.read(name)).hexdigest()==h,name
print(json.dumps(dict(room="MINESTN0",triangles=r.triangles(),vertices=len(r.verts),original_interactives=8,original_stalagmites=10,original_native_floor_rail_bridge_moat_slots="exact",residents=10,visual_only=True,no_gameplay_or_siege_mission=True),indent=2))
