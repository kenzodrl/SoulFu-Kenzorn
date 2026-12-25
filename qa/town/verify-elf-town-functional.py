"""Focused native Elf city proof. Real graph, shop UI and resident simulation."""
from pathlib import Path
import sys,subprocess,json,hashlib,io
import numpy as np
from PIL import Image,ImageDraw
from sfpipe import sdf,srf,native
sys.path.insert(0,str(Path("qa/town").resolve()))
from jungle_stone_edges import masonry_edges,encode_edges
base="16866a768422efc87b4d0b90848355ebbdc72107"
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(root/"datafile.sdf")
def git(path):return subprocess.check_output(["git","show",base+":"+path])
a=srf.decode(git("datadir/ELFTWN0.SRF"));raw=src.read("ELFTWN0.SRF");b=srf.decode(raw)
manifest=json.loads(Path("qa/town/jungle-region-manifest.json").read_text());spec=next(x for x in manifest["rooms"]if x["stem"]=="ELFTWN0")
assert hashlib.sha256(raw).hexdigest()==spec["sha"]
assert np.array_equal(a.verts,b.verts[:-16])and np.array_equal(a.uvs,b.uvs[:-16])
assert len(b.tris[25])==8 and len(a.tris[25])==0 and b.texture(25)=="ELRSIGN"and b.flags[25]==35
for i in range(32):
    if i!=25:assert np.array_equal(a.tris[i],b.tris[i]) and a.flags[i]==b.flags[i] and a.names[i]==b.names[i]
assert a.walls==b.walls and a.links==b.links and a.bridges==b.bridges and np.array_equal(a.waypoints,b.waypoints) and np.array_equal(a.routes,b.routes) and np.array_equal(a.minimap,b.minimap)
assert [o.pack()for o in a.groups[0]]==[o.pack()for o in b.groups[0][:4]]
assert len(b.groups[0])==19
for m in spec["city_interactions"]:
    o=b.groups[0][m["recordIndex"]];assert (o.name,o.detail,o.team,o.facing)==(m["name"],m["detail"],m["team"],m["facing"]);assert list(np.array(o.place)/256)==m["pos"]
assert sum((f&15)==5 for _,f in b.walls)==2
assert src.read("ELREDGE0.DAT")==git("datadir/ELREDGE0.DAT")==encode_edges(masonry_edges(b,True))
old=git("datadir/JNGOCC00.DAT");new=src.read("JNGOCC00.DAT")
assert new[:4]==old[:4] and int.from_bytes(new[4:6],"big")==len(b.verts) and new[6:-16]==old[6:] and new[-16:]==bytes(16)
assert hashlib.sha256(src.read("ELRSIGN.JPG")).hexdigest()==spec["city_sign_sha"]
for r in manifest["rooms"]:
    if r["stem"] not in ("ELFTWN0","JUNGSHRN"):assert src.read(r["stem"]+".SRF")==git("datadir/"+r["stem"]+".SRF")
for i in range(1,18):assert src.read("JNGOCC%02d.DAT"%i)==git("datadir/JNGOCC%02d.DAT"%i)
print("PASS 4 props, 2 native portal wall records, all original terrain/triangles/vertices/routes/edges, 17 other SRFs and ownership tables; only 16 new unowned sign vertices and 15 native records.",flush=True)
errors=[]
for p in (1,2,4):
    stem=out/f"city-{p}"
    try:native.run(root/"sfpreview",src.path,[f"citytrial {p} {int(p==1)} {stem}"],(1000,750)if p==1 else (640,480),timeout=900)
    except Exception as e:errors.append([p,str(e)]);print(errors[-1],flush=True)
    report=out/f"city-{p}-report.txt"
    if report.exists():print(report.read_text(),flush=True)
try:native.run(root/"sfpreview",src.path,[f"cityold {out}/old-shops"],(640,480),timeout=300)
except Exception as e:errors.append(["old-shops",str(e)]);print(errors[-1],flush=True)
if (out/"old-shops-report.txt").exists():print((out/"old-shops-report.txt").read_text(),flush=True)
for p in out.glob("*.raw"):
    im=native.picture(p.with_suffix("")).convert("RGB")
    im.save(p.with_suffix(".png"))
names=["SUPPLIES","ARCHERY","ARMOR","SANCTUARY"]
paths=[out/f"city-1-shop{i}-door.png"for i in range(4)]
if all(p.exists()for p in paths):
    board=Image.new("RGB",(1000,794),(36,47,40));d=ImageDraw.Draw(board)
    for i,p in enumerate(paths):
        x=(i%2)*500;y=(i//2)*397
        im=Image.open(p);im.thumbnail((500,375));board.paste(im,(x,y+21));d.text((x+8,y+4),names[i],fill=(232,245,217))
    board.save(out/"native-four-shop-doors.png")
(out/"city-errors.json").write_text(json.dumps(errors,indent=2))
assert not errors,errors
