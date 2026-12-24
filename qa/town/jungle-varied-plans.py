"""Actual native SRF footprint comparisons using authorized classic boundary samples."""
from pathlib import Path
import json,sys,math
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from sfpipe import sdf,srf
a=sdf.open_source(Path(sys.argv[1]));batch=sys.argv[2];out=Path(sys.argv[3]);out.mkdir(parents=True,exist_ok=True)
m=json.loads(Path(__file__).with_name("jungle-region-manifest.json").read_text())
refs={s["stem"]:s for s in json.loads(Path(__file__).with_name("jungle-varied-references.json").read_text())}
rooms=[r for r in m["rooms"]if r["batch"]==batch]
try:
 font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",16);bold=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",18)
except:font=bold=ImageFont.load_default()
W=1260;rh=232
im=Image.new("RGB",(W,64+rh*len(rooms)),(21,30,26));d=ImageDraw.Draw(im)
d.text((18,10),"S O U L F U   •   native jungle room footprints",fill=(230,232,215),font=bold)
for j,h in enumerate(("ORIGINAL SOULFU reference","PREVIOUS JUNGLE","NEW NATIVE ROOM")):d.text((j*420+18,39),h,fill=(172,209,163),font=bold)
def dims(p):
 return max(v[0]for v in p)-min(v[0]for v in p),max(v[1]for v in p)-min(v[1]for v in p)
def ar(p):return abs(sum(a[0]*b[1]-a[1]*b[0]for a,b in zip(p,p[1:]+p[:1])))/2
def drawpoly(p,gates,x,y,sc,fill,label):
 cx=(max(v[0]for v in p)+min(v[0]for v in p))/2
 cy=(max(v[1]for v in p)+min(v[1]for v in p))/2
 def pt(v):return (x+210+(v[0]-cx)*sc,y+110-(v[1]-cy)*sc)
 d.polygon([pt(v)for v in p],fill=fill,outline=(209,229,182),width=2)
 for v in gates:
  X,Y=pt(v);d.ellipse((X-4,Y-4,X+4,Y+4),fill=(251,204,111),outline=(33,32,21))
 w,h=dims(p);d.text((x+18,y+195),f"{label} · {w:.0f} × {h:.0f} · area {ar(p):.0f}",fill=(229,230,213),font=font)
for i,s in enumerate(rooms):
 ref=refs[s["stem"]];r=srf.decode(a.read(s["stem"]+".SRF"),s["stem"]+".SRF")
 p=[[float(c)/256 for c in r.verts[v,:2]]for v,f in r.walls]
 gates=[[float(c)/256 for c in ((r.verts[v,:2]+r.verts[r.walls[j-1][0],:2])/2)]for j,(v,f)in enumerate(r.walls)if f&15==5]
 allp=[ref["classic"]["poly"],ref["previous"]["poly"],p]
 scale=min(375/max(dims(q)[0]for q in allp),174/max(dims(q)[1]for q in allp))
 y=64+i*rh;d.line((12,y,W-12,y),fill=(59,78,62),width=1)
 drawpoly(allp[0],[],0,y,scale,(75,112,81),ref["ref"])
 drawpoly(allp[1],ref["previous"]["gates"],420,y,scale,(107,111,75),s["stem"]+" OLD")
 drawpoly(p,gates,840,y,scale,(68,146,92),s["shape"].upper())
im.save(out/(batch+"-plan-comparison.png"))
# Companion sheet: common-scale native playable silhouettes and exact passage axes.
cols=4;rows=math.ceil(len(rooms)/cols);cell=300;im=Image.new("RGB",(cols*cell,rows*cell),(21,30,26));d=ImageDraw.Draw(im)
great=0;P=[]
for s in rooms:
 r=srf.decode(a.read(s["stem"]+".SRF"),s["stem"]+".SRF");p=[[float(c)/256 for c in r.verts[v,:2]]for v,f in r.walls];great=max(great,*dims(p));P.append((r,p))
sc=255/great
for i,(r,p)in enumerate(P):
 x=(i%cols)*cell;y=(i//cols)*cell;cx=(max(v[0]for v in p)+min(v[0]for v in p))/2;cy=(max(v[1]for v in p)+min(v[1]for v in p))/2
 def pt(v):return (x+cell/2+(v[0]-cx)*sc,y+136-(v[1]-cy)*sc)
 d.polygon([pt(v)for v in p],fill=(68,146,92),outline=(214,230,185),width=2)
 for j,(v,f)in enumerate(r.walls):
  if f&15==5:
   a0=r.verts[r.walls[j-1][0],:2]/256.;b0=r.verts[v,:2]/256.;d.line((*pt(a0),*pt(b0)),fill=(246,198,92),width=5)
 d.text((x+12,y+264),rooms[i]["stem"]+" · "+rooms[i]["shape"],fill=(225,232,211),font=font)
im.save(out/(batch+"-actual-silhouettes.png"))
