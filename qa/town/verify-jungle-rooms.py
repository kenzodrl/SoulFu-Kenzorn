from pathlib import Path
import sys,hashlib
from sfpipe import srf,sdf,roomworld
a=sdf.open_source(Path(sys.argv[1]))
assert hashlib.sha256(a.read("ELFTWN0.SRF")).hexdigest()=="1d938e5496b407b6f6cbeb7abc38cefcb1a9c671618ad2c5fce2325bc922862f", "approved city binary changed"
specs=[{"n":"JUNGLE00.SRF","sha":"bc03f82142514ac7d857ab7bc1cf0943d0466f981ad854f87cad1d7911f41dab","tri":6486,"vert":4649,"gate":3,"spawns":5},{"n":"JUNGLE01.SRF","sha":"7c86b7b0311a5a0fc08c58292f7d4fe058c4a70b9b0f119fc643500fe585568c","tri":6152,"vert":4365,"gate":3,"spawns":5},{"n":"JUNGLE02.SRF","sha":"a4c67695099cb377329e442dbeebce9cf62156122eabcbb2aef1bbbd8df70ce0","tri":5984,"vert":4175,"gate":2,"spawns":4},{"n":"JUNGLE03.SRF","sha":"882b0e47d908335be80ffa7258adc6771e13d26e27860d6dc58eb29fb0629a0e","tri":3454,"vert":2437,"gate":3,"spawns":5}]
for spec in specs:
    name=spec["n"];raw=a.read(name)
    assert hashlib.sha256(raw).hexdigest()==spec["sha"]
    r=srf.decode(raw,name)
    assert r.triangles()==spec["tri"] and len(r.verts)==spec["vert"]
    assert sum(1 for _,f in r.walls if f&15==5)==spec["gate"] and len(r.groups[0])==spec["spawns"]
    assert all(o.name in {"CSNAKE.RUN","CGRUBBUG.RUN","CTRANCH.RUN","CBAT.RUN","CROACHIE.RUN"} and o.team==1 for o in r.groups[0])
    assert all(o.name in a.names() for o in r.groups[0])
    for i,n in enumerate(r.names):
        if r.texture(i) and i<30:assert r.texture(i)+".JPG" in a.names()
    roomworld.check_loaded(a,r,name)
    pieces,missing=roomworld.assemble(a,r,name)
    print(name, r.label, roomworld.loaded_counts(r,pieces), spec["gate"],"native doorable boundary segments",spec["spawns"],"existing monster placements")
print("approved city exact")
