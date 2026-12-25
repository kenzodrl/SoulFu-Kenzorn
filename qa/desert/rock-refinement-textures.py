
"""Original painted angular sandstone; seamless tile designs with fractured bedding."""
import numpy as np, math,random,io,base64,hashlib,json
from PIL import Image,ImageDraw
N=256;Y,X=np.mgrid[0:N,0:N];A=X*math.tau/N;B=Y*math.tau/N
def noise(seed):
 rng=random.Random(seed);z=np.zeros((N,N))
 for f,amp in [(1,.4),(2,.27),(3,.16),(5,.12),(8,.055),(13,.027),(21,.012)]:
    z+=amp*np.sin(A*f+B*(f%4+1)+rng.random()*math.tau)*np.cos(B*f-A*(f%3+1)+rng.random()*math.tau)
 return z
def linewrap(d,pts,col,w):
 for ox in [-N,0,N]:
  for oy in [-N,0,N]:
    d.line([(x+ox,y+oy)for x,y in pts],fill=col,width=w,joint='curve')
def strata(seed,palette,levels):
 rng=random.Random(seed);xs=np.array([0,31,64,101,137,171,208,237,256]);profile=[]
 for j,base in enumerate(levels):
   if j==0:offs=np.array([0,0,0,0,0,0,0,0,0])
   elif j==len(levels)-1:offs=np.zeros(9)
   else:
     off0=rng.randint(-8,8);offs=np.array([off0]+[rng.randint(-15,15)for _ in range(7)]+[off0])
   profile.append(base+np.interp(np.arange(N),xs,offs))
 boundaries=np.array(profile);z=noise(seed+10);img=np.zeros((N,N,3),float)
 for y in range(N):
  for x in range(N):
    k=min(len(palette)-1,max(0,int(np.searchsorted(boundaries[:,x],y,side='right')-1)))
    top=boundaries[k,x];bottom=boundaries[k+1,x];d0=y-top;d1=bottom-y
    # broad clay shades and chipped raised lips, seam not broad artificial wave
    base=np.array(palette[k],float)+z[y,x]*np.array([27,22,16])
    seam=max(0,1-min(d0,d1)/2.9);base-=seam*np.array([56,37,23])
    lip=max(0,1-abs(d0-5)/4.5);base+=lip*np.array([24,17,8])
    shade=max(0,1-d1/14.)*.8;base-=shade*np.array([22,16,10])
    img[y,x]=base
 im=Image.fromarray(np.clip(img,0,255).astype('uint8'),'RGB');d=ImageDraw.Draw(im)
 # Asymmetrical fractured joints, long but sparse, in several different beds.
 fissures=[[(36,11),(40,41),(33,67),(44,92)],[(132,62),(123,104),(132,124),(124,151)],
           [(211,139),(205,164),(219,188),(210,218)],[(72,198),(64,226),(70,254)]]
 for j,p in enumerate(fissures):
   if seed%2:p=[((x+27*j+19)%N,y)for x,y in p]
   if max(x for x,y in p)-min(x for x,y in p)>100:continue
   linewrap(d,p,(109,58,33) if seed%2 else (121,64,36),2)
   linewrap(d,[(x+2,y+1)for x,y in p],(202,124,72),1)
 return im
def cap():
 z=noise(871);img=np.array([194,137,78])[None,None,:]+z[:,:,None]*np.array([39,31,22])
 im=Image.fromarray(np.clip(img,0,255).astype('uint8'),'RGB');d=ImageDraw.Draw(im)
 veins=[[(-5,68),(36,82),(66,57),(101,74),(119,112),(169,127),(207,103),(260,116)],
 [(119,112),(100,150),(119,190),(110,224),(127,255)],
 [(207,103),(211,50),(193,24),(201,-10)],
 [(-10,209),(36,195),(64,211),(110,224)],[(169,127),(183,177),(220,196),(268,209)]]
 for p in veins:
  linewrap(d,p,(115,69,39),3);linewrap(d,[(x+2,y+2)for x,y in p],(222,163,95),2)
 return im
def textures():
 return {'DSCLIF':strata(1221,[(179,100,59),(195,117,68),(161,82,47),(184,102,54)],[0,53,122,201,256]),
         'DSRCK2':strata(2172,[(163,84,49),(186,106,59),(171,95,53),(200,121,66)],[0,72,131,209,256]),
         'DSRCK3':cap()}
def jpg(im):
 b=io.BytesIO();im.save(b,'JPEG',quality=94,subsampling=0,optimize=True);return b.getvalue()
if __name__=='__main__':
 from pathlib import Path
 import sys
 dst=Path(sys.argv[1]);dst.mkdir(parents=True,exist_ok=True)
 for n,im in textures().items():(dst/(n+'.JPG')).write_bytes(jpg(im))
