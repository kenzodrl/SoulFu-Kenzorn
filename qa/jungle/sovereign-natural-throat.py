"""Refine the physical ventral throat (native Wuff reference, actual model bytes)."""
from pathlib import Path
import sys,hashlib,json,subprocess
from sfpipe import ddd,native,sdf,patch
import numpy as np,itertools
from PIL import Image,ImageDraw
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(exist_ok=True,parents=True)
src=sdf.open_source(root/'datafile.sdf')
orig=subprocess.check_output(['git','show','c085c07c7047b281f8c3e5b68f42d926e3366407:datadir/JSOVJAG.DDD'])
def sculpt(amount):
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
 # Keep the previously verified local visibility fix; the actual shape is
 # now sculpted too. Strong full-body outlines stay unchanged.
 old=ddd.decode(orig,'ref').shapes[0].verts*m.unit
 sel=[i for i,t in enumerate(layer.tris) if 600<=i<946 and abs(old[t[:,0]].mean(0)[0])<1.30 and 1.4<old[t[:,0]].mean(0)[1]<3.4 and 2.2<old[t[:,0]].mean(0)[2]<3.75]
 assert len(sel)==42
 mask=np.ones(len(layer.tris),bool);mask[sel]=False
 s.layers[1]=ddd.Layer(layer.mode,layer.flags|ddd.NOCULL|ddd.NO_LINE,layer.alpha,layer.tris[sel].copy())
 layer.tris=layer.tris[mask]
 ddd.check(m,'natural-throat')
 return ddd.encode(m),changed
paths={'before':src.path,'wuff':src.path};report={}
for name,amount in [('A',.62),('B',.94)]:
 raw,ids=sculpt(amount);f=out/f'JSOVJAG-{name}.DDD';f.write_bytes(raw)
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
