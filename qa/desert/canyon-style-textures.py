"""Original hand-painted-style, seamless desert material authoring; no external bitmap sources."""
import io,math,random
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
N=256
Y,X=np.mgrid[0:N,0:N];a=X*math.tau/N;b=Y*math.tau/N
def noise(seed):
    r=random.Random(seed);z=np.zeros((N,N))
    for f,amp in [(1,.43),(2,.22),(3,.15),(5,.08),(8,.055),(13,.035),(21,.020)]:
       z+=amp*np.sin(a*f+b*(f%4+1)+r.random()*math.tau)*np.cos(b*f-a*(f%3+1)+r.random()*math.tau)
    return z
def color(base,variation):
    arr=np.array(base)[None,None,:]+variation[:,:,None]*np.array([1,.82,.67])[None,None,:]
    return Image.fromarray(np.clip(arr,0,255).astype('uint8'),'RGB')
def wrap_line(d,pts,fill,width):
    for dx in (-N,0,N):
      for dy in (-N,0,N):
        d.line([(x+dx,y+dy) for x,y in pts],fill=fill,width=width,joint='curve')
def rocks(im,seed,count,palette,radius):
    d=ImageDraw.Draw(im);rng=random.Random(seed)
    for i in range(count):
      x,y=rng.uniform(0,N),rng.uniform(0,N);rx=rng.uniform(*radius);ry=rx*rng.uniform(.45,.8);theta=rng.random()*math.tau
      poly=[(x+math.cos(theta+j*math.tau/6)*rx*rng.uniform(.83,1.12),y+math.sin(theta+j*math.tau/6)*ry*rng.uniform(.83,1.12))for j in range(6)]
      for dx in (-N,0,N):
        for dy in (-N,0,N):
          d.polygon([(u+dx,v+dy)for u,v in poly],fill=palette[1],outline=palette[0],width=1)
          d.line([(poly[j][0]+dx,poly[j][1]+dy)for j in (3,4,5)],fill=palette[2],width=1)
    return im
def sandstone():
    z=Y+8*np.sin(a)+3*np.sin(3*a+.7)+2*np.cos(2*a+1.2)
    layers=(z/N*5.0)%1.0
    base=color((185,108,65),19*noise(217)+12*np.sin(z*math.tau/N*2)+11*np.cos(z*math.tau/N*5))
    arr=np.array(base).astype(float)
    # Four broad sandstone beds, thin dark compressed seams and sunlit lips.
    seam=np.exp(-((np.minimum(layers,1-layers))/.018)**2)
    lip=np.exp(-((layers-.045)/.024)**2)
    arr-=seam[:,:,None]*np.array([46,30,20])
    arr+=lip[:,:,None]*np.array([26,19,11])
    shadow=np.clip((layers-.78)/.22,0,1)
    arr-=shadow[:,:,None]*np.array([22,14,9])
    im=Image.fromarray(np.clip(arr,0,255).astype('uint8'),'RGB')
    d=ImageDraw.Draw(im)
    for x,y in [(25,48),(118,96),(198,157),(75,204)]:
      wrap_line(d,[(x,y),(x+11,y-2),(x+24,y),(x+43,y-2)],(137,73,43),1)
    return im
def sand():
    im=color((227,184,115),14*noise(56)+5*np.sin(a*2+b)+3*np.sin(a+2*b))
    d=ImageDraw.Draw(im);rng=random.Random(1105)
    for i in range(28):
      x,y=rng.randrange(N),rng.randrange(N);ln=rng.randrange(3,13)
      wrap_line(d,[(x,y),(x+ln,y+1),(x+ln+3,y+2)],(212,163,91),1)
      if i%3==0:wrap_line(d,[(x,y+2),(x+ln,y+3)],(240,200,132),1)
    return im
def cap():
    im=color((211,151,87),20*noise(199)+7*np.sin(a+b));d=ImageDraw.Draw(im)
    for p in [[(-10,66),(48,78),(89,62),(117,96),(156,91)],[(125,-10),(143,28),(131,64),(156,91),(177,123)],[(156,91),(200,78),(233,93),(267,83)],[(40,267),(52,222),(39,190),(63,153)]]:
      wrap_line(d,p,(147,91,52),2);wrap_line(d,[(x+1,y+2)for x,y in p],(229,174,107),1)
    return im
def grit():
    return rocks(color((214,161,101),16*noise(490)),242,32,((150,94,55),(193,132,75),(232,181,115)),(3,7))
def ruin():
    im=color((187,133,78),14*noise(29));d=ImageDraw.Draw(im)
    for y in [0,128]:
      wrap_line(d,[(0,y),(63,y+1),(131,y-3),(190,y+2),(256,y)],(125,81,49),3)
      wrap_line(d,[(0,y+4),(63,y+5),(131,y+1),(190,y+6),(256,y+4)],(224,170,111),2)
    for x,y in [(75,0),(190,128)]:
      wrap_line(d,[(x,y),(x-3,y+35),(x+3,y+87),(x,y+128)],(133,86,49),2)
      wrap_line(d,[(x+3,y),(x,y+35),(x+6,y+87),(x+3,y+128)],(222,166,106),1)
    return im
def dry():
    im=color((116,83,44),12*noise(38));d=ImageDraw.Draw(im)
    for x in [16,54,101,153,211]:wrap_line(d,[(x,0),(x+5,90),(x-3,170),(x,256)],(161,119,65),3)
    return im
def leaf():
    im=color((157,147,73),18*noise(113));d=ImageDraw.Draw(im)
    for p in [(64,48),(185,138),(90,212)]:d.line([(p[0]-21,p[1]+11),p,(p[0]+24,p[1]-12)],fill=(102,103,44),width=3)
    return im
def all_textures():
    return {'DSSAND':sand(),'DSROCK':sandstone(),'DSCAP':cap(),'DSGRIT':grit(),'DSRUIN':ruin(),'DSDRY':dry(),'DSLEAF':leaf()}
def jpeg(im):
    b=io.BytesIO();im.save(b,format='JPEG',quality=94,subsampling=0,optimize=True);return b.getvalue()

if __name__=='__main__':
 from pathlib import Path
 import sys
 dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
 for n,im in all_textures().items():(dest/(n+'.JPG')).write_bytes(jpeg(im))

# Matte native ink, matching exact committed JPEG.
if __name__=='__main__':Image.new('RGB',(64,64),(0,0,0)).save(dest/'DSINK.JPG','JPEG',quality=94,subsampling=0)
