"""Keep native environment-mapped bodies unchanged: use separate UV-mapped bone-bound accessories.
Run after ornaments.py against the approved body tree and its proposed accessory mesh tree.
"""
from sfpipe import ddd,textures
from pathlib import Path
from dataclasses import replace
import sys
import numpy as np
old,new,dst=map(Path,sys.argv[1:4]);dst.mkdir(exist_ok=True)
names={'KZDWFBOD.DDD':'KZWLJWL.DDD','KZDSPID.DDD':'KZSPJWL.DDD','KZDBTBOD.DDD':'KZBTJWL.DDD','KZDDRACO.DDD':'KZDRJWL.DDD'}
palette=np.zeros((256,3),np.uint8);palette[:6]=[(76,54,33),(148,105,55),(234,192,108),(35,94,65),(75,173,108),(177,225,137)]
idx=np.zeros((64,64),np.uint8)
for i in range(6):
 y,x=divmod(i,3);idx[y*32:(y+1)*32,x*21: (x+1)*21 if x<2 else 64]=i
(dst/'KZJEWEL.PCX').write_bytes(textures.encode_pcx(idx,palette))
for name,target in names.items():
 a=ddd.decode((old/name).read_bytes());b=ddd.decode((new/name).read_bytes());s=a.shapes[0];t=b.shapes[0];n=len(s.verts);m=len(s.layers[0].tris)
 tri=t.layers[0].tris[m:].copy();tri[:,:,0]-=n;tri[:,:,1]-=len(t.uvs)-6
 assert tri[:,:,0].max()==len(t.verts)-n-1 and tri[:,:,1].max()==5
 uvs=np.array([(42+84*(i%3),64+128*(i//3)) for i in range(6)],np.int16)
 sh=replace(t,verts=t.verts[n:].copy(),binds=t.binds[n:].copy(),weights=t.weights[n:].copy(),uvs=uvs,layers=[ddd.Layer(1,20,255,tri),ddd.Layer(),ddd.Layer(),ddd.Layer()])
 model=replace(a,shapes=[sh],frames=[a.frames[0]],trailing=b'')
 ddd.check(model,target)
 (dst/target).write_bytes(ddd.encode(model))
