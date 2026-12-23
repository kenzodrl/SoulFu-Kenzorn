"""Turn sculpted roofs into closed thin wooden-backed shells, without collision edits."""
from pathlib import Path
from collections import Counter
import sys, hashlib
import numpy as np
from sfpipe import sdf,srf,patch
base, prior, out = sys.argv[1:]
base=sdf.open_source(base); prior=sdf.open_source(prior); name='TOWN000.SRF'
old=srf.decode(prior.read(name),name); r=srf.decode(prior.read(name),name)
verts=list(map(tuple,r.verts.astype(int)))
bottom={}
shell=[]
def lower(i):
 i=int(i)
 if i not in bottom:
  x,y,z=verts[i];bottom[i]=len(verts);verts.append((x,y,z-46))
 return bottom[i]
def add(tri):
 if len({v for v,u in tri})==3:shell.append(tri)
# The roof slots use original tile textures; the closed soffit uses existing timber.
assert r.flags[29] & srf.FLAGS['NOHEIGHT']
for slot in (19,20):
 assert r.flags[slot] & srf.FLAGS['NOHEIGHT']
 edges=Counter()
 for tri in r.tris[slot].astype(int):
  seq=[tuple(i) for i in tri]
  # Reverse winding on the underside. Its dark timber faces make roof/roof trim physically solid.
  add([(lower(v),u) for v,u in reversed(seq)])
  for a,b in zip(seq,seq[1:]+seq[:1]):edges[tuple(sorted((a[0],b[0])))]+=1
 # Seal all exterior edges, place both side directions only when necessary.
 for tri in r.tris[slot].astype(int):
  seq=[tuple(i) for i in tri]
  for a,b in zip(seq,seq[1:]+seq[:1]):
   if edges[tuple(sorted((a[0],b[0])))]!=1:continue
   av,au=a;bv,bu=b;al,bl=lower(av),lower(bv)
   add([(bv,bu),(av,au),(al,au)])
   add([(bv,bu),(al,au),(bl,bu)])
r.verts=np.array(verts,np.int16)
r.tris[29]=np.concatenate([r.tris[29],np.array(shell,np.uint16)],axis=0)
srf.check(r,name,old)
assert srf.same_collision_faces(old,r)
assert [[x.pack() for x in g] for g in r.groups]==[[x.pack() for x in g] for g in old.groups]
new=srf.encode(r)
assert srf.encode(srf.decode(new,name))==new
overlay=patch.Overlay(prior,{name:new})
p=patch.make(prior,overlay,[name],'Solid curved-roof soffits, visual only')
assert p['needs']==[],p['needs']
patch.check(p,prior);patch.check(p,overlay,True)
Path(out,'soffit.patch.json').write_text(patch.to_text(p))
overall=patch.make(base,overlay,[name,'KZPLAST.JPG','KZROOF1.JPG','KZROOF2.JPG','KZTRUNK.JPG'],'Whimsical town with sealed curved roofs')
assert overall['needs']==['collision'];patch.check(overall,base,allow=overall['needs']);patch.check(overall,overlay,True)
Path(out,'final-town.patch.json').write_text(patch.to_text(overall))
print('PASS solid roof soffits',len(shell),'faces; collision unchanged; final patch',overall['sha256'],'map',hashlib.sha256(new).hexdigest())
