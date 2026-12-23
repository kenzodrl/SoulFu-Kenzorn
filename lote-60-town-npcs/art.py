from pathlib import Path
from dataclasses import replace
import numpy as np
from PIL import Image
from sfpipe import ddd,textures
p=Path(__file__).parent;stage=p/'variant';out=p/'art';out.mkdir(exist_ok=True)
# Rework the classic brimmed hat into a squat straw farm hat; the original remains untouched.
m=ddd.decode((stage/'PLRHAT1.DDD').read_bytes());s=m.shapes[0];v=s.verts.astype(float)*m.unit
x,y,z=v.T;v[:,0]=x*1.18;v[:,1]=(y+.38)*1.16-.38;v[:,2]=np.where(z>6.72,6.72+(z-6.72)*.40,z)
s.verts=np.rint(v/m.unit).astype(np.int16)
s.layers[3]=ddd.Layer()
ddd.check(m,'KZSTRAWH.DDD');(out/'KZSTRAWH.DDD').write_bytes(ddd.encode(m))
orig=textures.decode((stage/'YELLOW.PCX').read_bytes(),'YELLOW.PCX')
lum=orig.rgb.astype(float).mean(2);t=(lum-lum.min())/max(1.,lum.max()-lum.min())
shadow=np.array([100,72,35]);light=np.array([236,205,139])
rgb=np.rint(shadow*(1-t[:,:,None])+light*t[:,:,None]).astype(np.uint8)
im=Image.fromarray(rgb).quantize(colors=64,dither=Image.Dither.NONE)
pal=np.array((im.getpalette()+[0]*768)[:768],np.uint8).reshape(256,3)
(out/'KZSTRAW.PCX').write_bytes(textures.encode_pcx(np.array(im),pal))
# A separate leather apron weighted to the torso. Explicit UV swatches, not environment mapped.
m=ddd.decode((stage/'PLRTUNI0.DDD').read_bytes());s=m.shapes[0]
vertices=[(-.19,.30,2.66),(.19,.30,2.66),(.30,.305,2.25),(-.30,.305,2.25),
          (-.43,.32,1.58),(.43,.32,1.58),(.36,.34,2.13),(-.36,.34,2.13),
          (-.17,.35,1.91),(.14,.35,1.91),(.14,.35,2.10),(-.17,.35,2.10)]
# Define front towards +Y. Double-sided to prevent backface loss during inspection.
tris=[(0,3,1,0),(1,3,2,0),(3,7,2,2),(2,7,6,2),(7,4,6,1),(6,4,5,1),(8,11,9,2),(9,11,10,2)]
t=np.array([[(a,c),(b,c),(d,c)] for a,b,d,c in tris],np.uint16)
points=np.array(vertices);points[:,1]+=.12;points[[4,5],2]-=.18
s.verts=np.rint(points/m.unit).astype(np.int16);s.binds=np.zeros((len(vertices),2),np.uint8);s.weights=np.full(len(vertices),127,np.uint8)
s.uvs=np.array([(42,128),(128,128),(212,128)],np.int16);s.layers=[ddd.Layer(1,52,255,t),ddd.Layer(),ddd.Layer(),ddd.Layer()]
ddd.check(m,'KZAPRON.DDD');(out/'KZAPRON.DDD').write_bytes(ddd.encode(m))
pal=np.zeros((256,3),np.uint8);pal[:3]=[(116,78,43),(145,100,52),(194,144,77)]
idx=np.zeros((64,64),np.uint8);idx[:,21:43]=1;idx[:,43:]=2
(out/'KZAPRON.PCX').write_bytes(textures.encode_pcx(idx,pal))
print([(a.name,a.stat().st_size) for a in out.iterdir()])
