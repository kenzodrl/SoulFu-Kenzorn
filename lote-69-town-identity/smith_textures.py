"""Four new unique texture tiles for the smith residence; originals untouched."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
import random, math, sys
P=Path(sys.argv[1]);P.mkdir(exist_ok=True);N=256
def clamp(a):return max(0,min(255,int(a)))
def color(rgb,d=0):return tuple(clamp(c+d) for c in rgb)
def grain(im,amount,seed):
 rng=random.Random(seed);pix=im.load()
 for y in range(N):
  for x in range(N):
   a=pix[x,y];d=rng.randint(-amount,amount)+int(1.6*math.sin(.10*x+.17*y));pix[x,y]=color(a,d)
def masonry(name,base,seed,forge=False):
 rng=random.Random(seed)
 im=Image.new('RGB',(N,N),(45,43,40) if not forge else (37,32,31));d=ImageDraw.Draw(im)
 # Hand-laid, broad stones, staggered non-repeating silhouette and bevels.
 y=-13
 while y<N+15:
  h=rng.randint(24,38) if not forge else rng.randint(17,27)
  x=-rng.randint(10,45)
  while x<N+8:
   w=rng.randint(36,69) if not forge else rng.randint(26,52)
   lx=x+2;rx=x+w-2;ty=y+2;by=y+h-2;cut=rng.randint(3,6)
   poly=[(lx+cut,ty),(rx-cut,ty+rng.randint(0,3)),(rx,ty+cut),(rx-1,by-cut),(rx-cut,by),(lx+cut,by-1),(lx,by-cut),(lx,ty+cut)]
   tone=color(base,rng.randint(-19,19));d.polygon(poly,fill=tone)
   d.line(poly[:3],fill=color(tone,22),width=2);d.line(poly[2:6],fill=color(tone,-37),width=3)
   if rng.random()<.48:
    tx=lx+int(w*.30);yy=ty+int(h*.43);d.line([(tx,yy),(tx+8,yy-3),(tx+15,yy+2)],fill=color(tone,-9),width=1)
   if forge and rng.random()<.6:
    d.line([(lx+3,ty+5),(rx-5,ty+7)],fill=color(tone,-14),width=2)
   x+=w
  y+=h
 grain(im,4,seed+1);im.save(P/(name+'.JPG'),quality=96,subsampling=0)
def roof():
 rng=random.Random(350)
 im=Image.new('RGB',(N,N),(30,42,49));d=ImageDraw.Draw(im)
 for j in range(-1,10):
  y=j*29
  for i in range(-1,8):
   x=i*38+(19 if j%2 else 0);t=(53,79,94);c=color(t,rng.randint(-14,15))
   pts=[(x+1,y+1),(x+37,y+1),(x+36,y+23),(x+31,y+28),(x+7,y+28),(x+2,y+24)]
   d.polygon(pts,fill=c);d.line([(x+2,y+2),(x+36,y+2)],fill=color(c,20),width=2)
   d.line(pts[2:]+[pts[0]],fill=color(c,-31),width=3)
   d.line([(x+6,y+20),(x+31,y+20)],fill=color(c,5),width=1)
 grain(im,3,351);im.save(P/'KZSMROOF.JPG',quality=96,subsampling=0)
def timber():
 # One continuous oak beam texture, not a collection of small planks.
 rng=random.Random(473);im=Image.new('RGB',(N,N),(79,58,43));d=ImageDraw.Draw(im)
 for x in range(N):
  c=color((80,59,43),int(6*math.sin(x*.042)+3*math.sin(x*.15)))
  d.line([(x,0),(x,255)],fill=c)
 for k in range(30):
  x=rng.randint(3,253);phase=rng.random()*6.28
  c=color((80,59,43),rng.randint(-13,12));w=1 if k%4 else 2
  d.line([(x+int(2.2*math.sin(y*.022+phase)+1.2*math.sin(y*.05+phase)),y) for y in range(0,N,3)],fill=c,width=w)
 # One subtle knot and its broad longitudinal grain, no plank joints.
 for r in (5,9,12):
  d.ellipse((176-r//2,128-r,176+r//2,128+r),outline=(66,47,35),width=1)
 grain(im,2,474);ImageDraw.Draw(im).rectangle((0,0,8,8),fill=(7,9,9))
 im.save(P/'KZSMWOOD.JPG',quality=98,subsampling=0)
masonry('KZSMBASE',(105,109,100),201)
masonry('KZSMFORG',(91,75,64),218,True)
roof();timber()
