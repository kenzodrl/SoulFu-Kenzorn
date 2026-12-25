
"""Original broad painted sandstone block for the new 14-riser stair."""
import numpy as np, math,random,io,base64,hashlib,json
from PIL import Image,ImageDraw
N=256;Y,X=np.mgrid[0:N,0:N]
rng=random.Random(9831)
def coarse():
 z=np.zeros((N,N))
 for f,amp in [(1,.35),(2,.28),(3,.16),(5,.12),(8,.055),(13,.03),(21,.015)]:
    z+=amp*np.sin((X*f+Y*(f+1))*math.tau/N+rng.random()*math.tau)*np.cos((Y*f-X*(f%3+1))*math.tau/N+rng.random()*math.tau)
 return z
# Warm ochre stone with original-cartoon broad light/dark brush marks.
d=np.minimum.reduce([X+4*np.sin(Y*.052)+2*np.sin(Y*.14),N-1-X+5*np.sin(Y*.05+1),Y+3*np.sin(X*.049+2)+2*np.cos(X*.13),N-1-Y+4*np.sin(X*.044+1.4)])
z=coarse();base=np.empty((N,N,3),float);base[:]=[196,142,83]
base+=z[:,:,None]*np.array([47,39,29])
edge=np.clip((9-d)/9,0,1);base-=edge[:,:,None]*np.array([118,93,60])
lip=np.exp(-((d-11)/6)**2);base+=lip[:,:,None]*np.array([30,21,12])
shadow=np.exp(-((d-23)/12)**2);base-=shadow[:,:,None]*np.array([14,10,6])
layers=np.sin((Y+7*np.sin(X*.035)+2*np.sin(X*.09))*math.tau/148)
base+=layers[:,:,None]*np.array([8,6,3])
im=Image.fromarray(np.clip(base,0,255).astype('uint8'),'RGB');draw=ImageDraw.Draw(im)
# Scarce purposeful hand-painted cracks and chips rather than tiny grit.
for pts in [[(5,87),(27,90),(43,99),(58,96)],[(251,157),(227,154),(213,164),(197,162)],[(121,246),(128,226),(141,218)],[(183,3),(177,23),(182,44)]]:
 draw.line(pts,fill=(119,78,42),width=3,joint='curve')
 draw.line([(x+1,y+2)for x,y in pts],fill=(221,169,103),width=1,joint='curve')
b=io.BytesIO();im.save(b,format='JPEG',quality=94,subsampling=0,optimize=True);raw=b.getvalue()
if __name__=='__main__':
 import sys
 from pathlib import Path
 Path(sys.argv[1]).write_bytes(raw)
 print(hashlib.sha256(raw).hexdigest())
