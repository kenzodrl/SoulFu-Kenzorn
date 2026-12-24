"""Verify the final passage authoring against every exact approved source SRF."""
from pathlib import Path
import hashlib,json,subprocess,tempfile
import numpy as np
from sfpipe import srf
m=json.loads(Path("qa/town/jungle-region-manifest.json").read_text())
native=reserved=0
for s in m["rooms"]:
    stem=s["stem"];path="datadir/"+stem+".SRF"
    raw=subprocess.check_output(["git","show",s["frame_base_ref"]+":"+path])
    final=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==s["frame_base_sha"],stem
    assert hashlib.sha256(final).hexdigest()==s["sha"],stem
    a=srf.decode(raw,stem);b=srf.decode(final,stem)
    assert np.array_equal(a.verts,b.verts[:len(a.verts)]) and np.array_equal(a.uvs,b.uvs[:len(a.uvs)]),stem
    assert a.title==b.title and a.head==b.head and a.walls==b.walls and a.links==b.links and a.bridges==b.bridges,stem
    assert np.array_equal(a.waypoints,b.waypoints) and np.array_equal(a.routes,b.routes) and np.array_equal(a.minimap,b.minimap),stem
    assert [[o.pack() for o in g]for g in a.groups]==[[o.pack() for o in g]for g in b.groups],stem
    assert np.array_equal(a.tris[30],b.tris[30]) and np.array_equal(a.tris[31],b.tris[31]),stem
    black=28 if s["role"]=="city" else 25
    for i in range(32):
        if i==black:continue
        if i in s["frame_slots"]:
            assert len(a.tris[i])==s["frame_slot_triangle_base"][str(i)] and np.array_equal(a.tris[i],b.tris[i][:len(a.tris[i])]),(stem,i)
            assert b.flags[i]&2,(stem,i,"frame is nonheight and therefore cannot change real door collision")
        else:
            assert np.array_equal(a.tris[i],b.tris[i]) and a.flags[i]==b.flags[i] and a.names[i]==b.names[i],(stem,i)
    assert len(b.tris[black])==27*s["frame_gate_count"] and b.flags[black]==35,stem
    assert len(b.verts)==s["vert"] and b.triangles()==s["tri"],stem
    # The final generated map can be reproduced byte-for-byte from its authored source.
    with tempfile.TemporaryDirectory() as td:
        inp=Path(td)/"input.SRF";out=Path(td)/"output.SRF";inp.write_bytes(raw)
        subprocess.run(["node","qa/town/jungle-portal-frame-author.mjs",str(inp),str(out),stem],check=True,stdout=subprocess.DEVNULL)
        assert out.read_bytes()==final,stem
    native+=s["gate"];reserved+=s["frame_gate_count"]-s["gate"]
    print(stem,"exact existing terrain, walls, water, routes and objects",s["frame_gate_count"],"closed detailed passages",s["tri"],"tris")
assert native==47 and reserved==2,(native,reserved)
print("18 deterministic native rooms; 47 actual native doors and 2 reserved city trails. No other geometry or objects altered.")
