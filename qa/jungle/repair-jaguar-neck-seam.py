"""Final natural Jaguar throat sculpt reproducible from approved original motion."""
from pathlib import Path
import sys,hashlib
import numpy as np
from sfpipe import ddd
orig=Path(sys.argv[1]).read_bytes()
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
 sel=set(i for i,t in enumerate(faces) if 600<=i<946 and abs(old[t[:,0]].mean(0)[0])<1.30 and 1.4<old[t[:,0]].mean(0)[1]<3.5 and 2.2<old[t[:,0]].mean(0)[2]<4.5)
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

raw,ids=sculpt(.94,True)
assert len(ids)==20
assert hashlib.sha256(raw).hexdigest()=='fc5d8ceed04341934a9e29fb8a91c22a830a19ba1114ac55509539f6e42f41b5'
Path(sys.argv[2]).write_bytes(raw)
