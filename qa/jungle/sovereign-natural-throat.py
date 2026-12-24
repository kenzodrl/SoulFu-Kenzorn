"""Refine the physical ventral throat (native Wuff reference, actual model bytes)."""
from pathlib import Path
import sys,hashlib,json,subprocess
from sfpipe import ddd,native,sdf,patch
import numpy as np,itertools
from PIL import Image,ImageDraw
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(exist_ok=True,parents=True)
src=sdf.open_source(root/'datafile.sdf')
orig=subprocess.check_output(['git','show','c085c07c7047b281f8c3e5b68f42d926e3366407:datadir/JSOVJAG.DDD'])
def sculpt(amount,join=False):
 m=ddd.decode(orig,'approved-native-motion');s=m.shapes[0];p=s.verts.astype(float)*m.unit
 # The source-Wuff torso is a clipped skin. Only its ventral *neck* vertices
 # are changed, not the separate feline head, jaws, eyes, nose or body/legs.
 layer=s.layers[0];body=set(int(x) for x in layer.tris[600:946,:,0].flat)
 changed=[]
 for i in sorted(body):
  x,y,z=p[i]
  if z<2.15 or abs(x)>1.25:continue
  wy=np.clip((y-1.30)/.75,0,1);wz=np.clip((3.58-z)/1.1,0,1)
  w=wy*wz*np.clip((z-2.15)/.32,0,1)*np.clip((1.25-abs(x))/.25,0,1)
  if w<=.025:continue
  p[i,2]+=amount*w
  p[i,1]-=.10*w
  # A rounded ventral neck cross section, not a rectangular plate.
  p[i,0]*=1-.12*w
  changed.append(i)
 s.verts=np.rint(p/m.unit).astype(np.int16)
 # Broaden only to the immediate sculpted topology (one ring); the old
 # narrow mask left a few backfaces at the flexing junction. True geometry
 # now has a rounded contour, so don't paint a black extrusion over it.
 old=ddd.decode(orig,'ref').shapes[0].verts*m.unit
 faces=layer.tris.copy();changed=set(changed)
 sel=set(i for i,t in enumerate(faces) if 600<=i<946 and abs(old[t[:,0]].mean(0)[0])<1.30 and 1.4<old[t[:,0]].mean(0)[1]<3.4 and 2.2<old[t[:,0]].mean(0)[2]<3.75)
 sel.update(i for i,t in enumerate(faces) if 600<=i<946 and any(int(v)in changed for v in t[:,0]))
 sel.update(i for i,t in enumerate(faces) if i<96 and old[t[:,0]].mean(0)[2]<3.13 and old[t[:,0]].mean(0)[1]<3.5)
 discard=set()
 bridges=[]
 if join:
  # Real connecting surface between exact lower-neck cut boundary and rear
  # skull ring; no duplicate cap polygons or isolated rectangular panel.
  import math
  A=sorted(set(int(x) for x in faces[:22,:,0].flat));B=sorted(set(int(x) for x in faces[932:946,:,0].flat))
  assert len(A)==24 and len(B)==16
  def ring(ids):
   center=p[ids].mean(0)
   a=sorted([(math.atan2(p[i,0]-center[0],p[i,2]-center[2])%(2*math.pi),i) for i in ids])
   return a+[(a[0][0]+2*math.pi,a[0][1])]
  a=ring(A);b=ring(B);i=j=0
  uv=s.uvs.tolist();tan=[8,184]
  if tan not in uv:uv.append(tan)
  ui=uv.index(tan);s.uvs=np.array(uv,np.int16)
  def triangle(v):
   bridges.append([[k,ui] for k in v])
  while i<len(a)-1 or j<len(b)-1:
   if j==len(b)-1 or (i<len(a)-1 and a[i+1][0]<b[j+1][0]):
    triangle([a[i][1],b[j][1],a[i+1][1]]);i+=1
   else:
    triangle([a[i][1],b[j][1],b[j+1][1]]);j+=1
  discard=set(range(22))|set(range(932,946))
 sel=sorted(sel-discard)
 mask=np.ones(len(faces),bool);mask[list(set(sel)|discard)]=False
 modified=faces[sel].copy()
 if bridges:modified=np.concatenate((modified,np.array(bridges,np.uint16)))
 s.layers[1]=ddd.Layer(layer.mode,layer.flags|ddd.NOCULL|ddd.NO_LINE,layer.alpha,modified)
 layer.tris=faces[mask]
 ddd.check(m,'natural-throat')
 return ddd.encode(m),sorted(changed)
paths={'before':src.path,'wuff':src.path};report={}
for name,join in [('C',False),('D',True)]:
 raw,ids=sculpt(.94,join);f=out/f'JSOVJAG-{name}.DDD';f.write_bytes(raw)
 arc=out/f'{name}.sdf';sdf.write_archive(patch.Overlay(src,{'JSOVJAG.DDD':raw}),arc);paths[name]=arc
 report[name]={'vertices':ids,'sha256':hashlib.sha256(raw).hexdigest()}
def setup(kind,f):
 if kind=='wuff':return ['clear','byte 78 3','byte 240 64','setup CWUFF',native.frame_order((f,0,0,0,0))]
 return native.scene_of_pieces([{'part':'base','model':'JSOVJAG.DDD','textures':['JSOVJAT','JSOVJAT','-','-'],'colour':0xffffff}],(f,0,0,0,0))
frames=list(range(242,302,3));special=[1,257,272,287]
for kind,archive in paths.items():
 orders=[]; stems=[]
 for f in special:
  for name,yaw in [('side',90),('threequarter',35)]:
   stem=out/f'{kind}-{f}-{name}';stems.append(stem)
   orders+=setup(kind,f)+['measure',f'aim {yaw} 12 1',f'shot {stem}']
 native.run(root/'sfpreview',archive,orders,(620,620))
 for stem in stems:
  m=native.picture(stem);bg=Image.new('RGB',m.size,(60,66,72));bg.paste(m,(0,0),m);bg.save(str(stem)+'.png')
# One comparative synchronized clip from the exact original Wuff howl frames.
for kind,archive in paths.items():
 orders=[]
 for f in frames:orders+=setup(kind,f)+['measure',f'aim 35 12 1',f'shot {out}/{kind}-{f}-motion']
 native.run(root/'sfpreview',archive,orders,(300,300))
pictures=[]
for f in frames:
 board=Image.new('RGB',(1200,330),(60,66,72));d=ImageDraw.Draw(board)
 for j,kind in enumerate(paths):
  m=native.picture(out/f'{kind}-{f}-motion');board.paste(m,(j*300,22),m);d.text((j*300+8,5),kind,fill='white')
 d.text((8,315),f'Original Wuff howl frame {f}',fill='white');pictures.append(board)
pictures[0].save(out/'native-howl-comparison.gif',save_all=True,append_images=pictures[1:],duration=50,loop=0)
(out/'natural-throat-report.json').write_text(json.dumps(report,indent=2))
