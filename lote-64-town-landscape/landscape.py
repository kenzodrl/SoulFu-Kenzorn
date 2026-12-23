"""Create an original, continuous fantasy valley cubemap and masonry tiles."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
import math
P=Path(__file__).parent/'art';P.mkdir(exist_ok=True)
rng=np.random.default_rng(642)
N=256
# All six faces use the same world direction and periodic terrain functions.
# The vertex/UV order follows SoulFu source/skybox.c and PR16 room_export._sky.
bounds=[(-200,200),(-200,200),(-100,100)]
verts=np.array([(bounds[0][i>>2],bounds[1][(i>>1)&1],bounds[2][i&1 ^ (i>>1)&1]) for i in range(8)],float)
faces=[(1,2,6,5),(5,4,0,1),(3,0,4,7),(6,7,4,5),(1,0,3,2),(2,3,7,6)]
order=[4,3,5,2,0,1]
u,v=np.meshgrid(np.linspace(0,1,N),np.linspace(0,1,N))
def mix(a,b,t):return np.array(a)*(1-t[...,None])+np.array(b)*t[...,None]
def smooth(edge0,edge1,x):
 t=np.clip((x-edge0)/(edge1-edge0),0,1);return t*t*(3-2*t)
def ridge(a,h,terms):
 return h+sum(amp*np.sin(n*a+phase) for n,amp,phase in terms)
def paint(c,mask,col):
 if np.ndim(col)==1:col=np.broadcast_to(col,c.shape)
 c[:]=c*(1-mask[...,None])+col*mask[...,None]
# periodic jagged angular foothills. Spherical cloud bands remain seam continuous.
for face,idx in zip(faces,order):
 pts=verts[list(face)];xyz=(1-u[...,None])*(1-v[...,None])*pts[0]+(1-u[...,None])*v[...,None]*pts[1]+u[...,None]*v[...,None]*pts[2]+u[...,None]*(1-v[...,None])*pts[3]
 direction=xyz/np.linalg.norm(xyz,axis=2)[...,None];x,y,z=np.moveaxis(direction,-1,0)
 a=np.arctan2(y,x);el=np.arctan2(z,np.hypot(x,y))
 sky=mix((199,216,200),(79,143,183),smooth(-.06,.72,el))
 cloud=np.sin(x*9+y*3+z*12)+.62*np.sin(x*17-y*14+z*9)+.32*np.sin(x*29+y*24-z*13)+.2*np.sin(x*43-y*29+z*23)
 cloudmask=smooth(.50,1.15,cloud)*smooth(.04,.28,el)*.85
 paint(sky,cloudmask,mix((190,204,204),(249,240,217),smooth(.85,1.55,cloud)))
 # layered stylized slopes from hazy mountains down into forested rolling terrain
 layers=[(.24,[(3,.055,.2),(5,.04,1.4),(9,.03,.5),(17,.016,2.0),(31,.009,1.0)],(126,154,159),(166,185,173)),
         (.145,[(3,.045,2),(5,.033,1.1),(8,.027,.8),(13,.012,1),(21,.008,2)],(89,125,132),(125,153,151)),
         (.065,[(2,.037,.8),(4,.025,2.3),(7,.020,1.4),(14,.014,2.2)],(75,119,89),(117,150,107)),
         (-.035,[(3,.047,1.7),(6,.029,.3),(9,.012,1.0)],(59,105,68),(93,135,84))]
 for j,(h,terms,base,highlight) in enumerate(layers):
  rr=ridge(a,h,terms)
  if j==3:
   trees=np.maximum(0,1-np.abs(((a*88/(2*np.pi)+.5)%1)*2-1))*.035
   rr+=trees*(.65+.35*np.sin(a*19+2))
  side=smooth(-.7,.9,np.sin(a*(5+j*2)+el*7)+.35*np.sin(a*17+el*14))
  color=mix(base,highlight,side*.8)
  mask=1-smooth(rr-.005,rr+.005,el)
  paint(sky,mask,color)
 # foreground visible at a downward camera pitch: natural grass and fields, not grey void
 ground=mix((58,91,55),(125,145,82),smooth(-1.25,-.17,el))
 field=np.sin(a*11+el*22)+.5*np.sin(a*23-el*19)+.25*np.sin(a*43+el*37)
 paint(ground,smooth(.15,.85,field)*.32,(147,155,94))
 paint(sky,1-smooth(-.16,-.065,el),ground)
 sky=np.uint8(np.clip(sky,0,255))
 Image.fromarray(sky,'RGB').save(P/f'SKYBOX1{idx+1}.png')
# Masonry with large irregular staggered blocks and restrained moss. Outer texture
# uses magenta key and cap stones at palisade's original height.
def wall(w,h,keyed=False):
 im=Image.new('RGB',(w,h),(255,0,255) if keyed else (73,70,61));d=ImageDraw.Draw(im)
 base=int(h*.22) if keyed else 0
 rows=5 if keyed else 2; rh=(h-base)//rows
 for row in range(rows):
  y0=base+row*rh;y1=h-1 if row==rows-1 else y0+rh-1
  bw=w//4 if keyed else w//3
  for k in range(-1,6):
   x0=k*bw+((row%2)*bw//2);x1=x0+bw-1
   if x1<0 or x0>=w:continue
   hue=int(rng.integers(-13,15));color=(143+hue,140+hue,122+hue)
   if row==0:color=tuple(min(255,x+16) for x in color)
   d.rectangle((x0,y0,x1,y1), fill=(68,67,59))
   d.rounded_rectangle((x0+2,y0+2,x1-2,y1-2),radius=max(1,min(4,h//16)),fill=color)
   d.line((x0+4,y0+3,x1-4,y0+3),fill=tuple(min(255,c+28) for c in color),width=max(1,h//128))
   d.line((x0+4,y1-3,x1-4,y1-3),fill=tuple(max(0,c-28) for c in color),width=max(1,h//128))
   if row==rows-1 and k%3==0:
    d.line((x0+3,y1-4,x1-4,y1-4),fill=(91,113,68),width=max(1,h//85))
 if keyed:
  # a clean, irregular dark coping silhouette, stone not a pointed wooden picket
  d.rectangle((0,base-4,w-1,base-1),fill=(68,68,60))
  for k in range(4):
   x0=k*(w//4);d.rectangle((x0+1,base-10,x0+w//4-2,base-3),fill=(157,153,133))
 return im
wall(256,256,True).save(P/'=KZSTONE.png')
wall(64,32).save(P/'KZLOWWL.png')
print('six continuous sky faces and two masonry textures')
