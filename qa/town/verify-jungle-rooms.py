from pathlib import Path
import sys,hashlib
from sfpipe import srf,sdf,roomworld
a=sdf.open_source(Path(sys.argv[1]))
assert hashlib.sha256(a.read("ELFTWN0.SRF")).hexdigest()=="1d938e5496b407b6f6cbeb7abc38cefcb1a9c671618ad2c5fce2325bc922862f", "approved city binary changed"
specs=[{"n":"JUNGLE00.SRF","sha":"c675bd3e76cd5220be7a288156723adf94790abafafb7e46e256e9faa5715c30","tri":7704,"vert":5399,"gate":3,"spawns":5},{"n":"JUNGLE01.SRF","sha":"309afbc48a5c6e50231255fefd4ac38322ccd335916153124704654a0a523fde","tri":7335,"vert":5093,"gate":3,"spawns":5},{"n":"JUNGLE02.SRF","sha":"3006038caf958a390fd5e4f4b64ef5f6f0a0651e7755ef7be3c8b0ef6447b4b5","tri":6901,"vert":4741,"gate":2,"spawns":4},{"n":"JUNGLE03.SRF","sha":"72bf5d9d75f493c8e26af0d3087fb69858dff62ce57bc9131e357a586f5268f8","tri":4567,"vert":3121,"gate":3,"spawns":5}]
for spec in specs:
    name=spec["n"];raw=a.read(name)
    assert hashlib.sha256(raw).hexdigest()==spec["sha"]
    r=srf.decode(raw,name)
    assert r.triangles()==spec["tri"] and len(r.verts)==spec["vert"]
    assert sum(1 for _,f in r.walls if f&15==5)==spec["gate"] and len(r.groups[0])==spec["spawns"]
    assert all(o.name in {"CSNAKE.RUN","CGRUBBUG.RUN","CTRANCH.RUN","CBAT.RUN","CROACHIE.RUN"} and o.team==1 for o in r.groups[0])
    assert all(o.name in a.names() and o.detail&240==240 for o in r.groups[0])
    assert r.flags[1:4]==[35,35,35], 'native gate layers must not become collision surface'
    for i,n in enumerate(r.names):
        if r.texture(i) and i<30:assert r.texture(i)+".JPG" in a.names()
    roomworld.check_loaded(a,r,name)
    pieces,missing=roomworld.assemble(a,r,name)
    print(name, r.label, roomworld.loaded_counts(r,pieces), spec["gate"],"native doorable boundary segments",spec["spawns"],"existing monster placements")
print("approved city exact")
