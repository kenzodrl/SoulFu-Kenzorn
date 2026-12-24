"""Targeted actual native lake and original reservoir comparison (visual only)."""
from pathlib import Path
import json,sys,hashlib,subprocess,math
from collections import Counter
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from sfpipe import sdf,srf
archive=sdf.open_source(Path(sys.argv[1]))
root=Path(sys.argv[2])
spec=next(s for s in json.loads(Path(__file__).with_name("jungle-region-manifest.json").read_text())["rooms"] if s["stem"]=="JUNGLE05")
room=srf.decode(archive.read("JUNGLE05.SRF"),"JUNGLE05")
before=srf.decode(subprocess.check_output(["git","show","003aac0235c8efb27b593ae6e32e7fc865ae2c62:datadir/JUNGLE05.SRF"]),"old lake")
assert room.water==before.water
assert room.head==before.head
assert room.title==before.title
assert [o.pack() for o in room.groups[0]]==[o.pack() for o in before.groups[0]]
assert np.array_equal(room.waypoints,before.waypoints)
assert np.array_equal(room.routes,before.routes)
assert room.links==before.links
assert len(room.walls)==len(before.walls)
assert [(tuple(room.verts[v][:2]),f) for v,f in room.walls]==[(tuple(before.verts[v][:2]),f) for v,f in before.walls]
assert np.array_equal(room.verts[room.minimap][:,:,:2],before.verts[before.minimap][:,:,:2])
lines=(root/"JUNGLE05"/"JUNGLE05-game.state").read_text().splitlines()
assert "skybox 2" in lines
chars=[l.split() for l in lines if l.startswith("character ")]
doors=[l for l in chars if l[1]=="CDOOR"]
actors=[l for l in chars if l[1] in ("CSNAKE","CGRUBBUG","CTRANCH","CBAT","CROACHIE")]
assert len(doors)==3 and all(abs(float(l[5])-.20)<1 for l in doors)
assert len(actors)==len(spec["actors"])
for l in actors:
 a=spec["actors"][int(l[-1])]
 assert l[1]+".RUN"==a[0] and abs(float(l[3])-a[1])<.15 and abs(float(l[4])-a[2])<.15 and abs(float(l[5])-a[3])<1
print("Native state: 3 grounded doors, 5 retained actors. Routes/footprint and water type/level exact.")
def boundary(r):
 edges=Counter()
 tris=np.concatenate(r.tris[30:32],axis=0)
 for t in tris:
  p=[tuple(map(int,r.verts[v,:2])) for v,u in t]
  for a,b in zip(p,p[1:]+p[:1]):
   if a!=b:edges[tuple(sorted([a,b]))]+=1
 return tris,[e for e,n in edges.items() if n==1]
def panels():
 panels=[("Original UPPER000",srf.decode(archive.read("UPPER000.SRF"),"UPPER000")),("Original TOWN002",srf.decode(archive.read("TOWN002.SRF"),"TOWN002")),("Forest BEFORE",before),("Forest AFTER",room)]
 canvas=Image.new("RGB",(1000,850),"#182924");d=ImageDraw.Draw(canvas)
 for i,(label,r) in enumerate(panels):
  x,y=(i%2)*500,(i//2)*425;tri,edges=boundary(r)
  pts=np.asarray([r.verts[v,:2] for t in tri for v,u in t],dtype=float)/256.
  lo,hi=pts.min(0),pts.max(0);center=(lo+hi)*.5;scale=min(445/max(1,hi[0]-lo[0]),335/max(1,hi[1]-lo[1]))
  def p(q):
   a=np.asarray(q,dtype=float)/256.-center
   return (x+250+int(a[0]*scale),y+235-int(a[1]*scale))
  for t in tri:d.polygon([p(r.verts[v,:2]) for v,u in t],fill="#63bfb6")
  for a,b in edges:d.line([p(a),p(b)],fill="#dbf3e2",width=2)
  d.text((x+16,y+15),label,fill="white",font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",22))
  lengths=[math.dist(a,b) for a,b in edges];near=[l for (a,b),l in zip(edges,lengths) if min(abs(a[0]-b[0]),abs(a[1]-b[1]))<=.4*max(abs(a[0]-b[0]),abs(a[1]-b[1]))]
  ratio=sum(near)/sum(lengths)
  d.text((x+16,y+393),f"{len(tri)} native water triangles | orthogonal-like edge {ratio:.0%}",fill="#def1dd",font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",14))
  print(label,"water triangles",len(tri),"edge orthogonal-like fraction",ratio)
 canvas.save(root/"native-water-boundaries.png")
panels()
