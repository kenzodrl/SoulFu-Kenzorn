"""Four new unique texture tiles for the smith residence; originals untouched."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
from sfpipe import sdf,textures
import random, math, sys
P=Path(sys.argv[1]);P.mkdir(exist_ok=True);N=256
source=sdf.open_source(sys.argv[2])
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
 # Smith-exclusive 2x2 material atlas; directly reuse native source paint,
 # then add deliberately hand-drawn tonal accents. No original texture edits.
 import numpy as np
 orig=Image.fromarray(textures.decode(source.read('MPHSMD00.JPG'),'MPHSMD00.JPG').rgb)
 wood=orig.crop((76,46,91,138)).resize((128,128),Image.Resampling.BICUBIC)
 arr=np.array(wood,float);l=arr.mean(axis=2,keepdims=True);arr=np.uint8(np.clip((arr*.91+l*.09)*1.03,0,255));wood=Image.fromarray(arr)
 d=ImageDraw.Draw(wood)
 for k,x in enumerate((17,32,49,73,97,111)):
  pts=[(x+int(2.8*math.sin(y*.034+k*.9)+1.2*math.sin(y*.10+k)),y) for y in range(5,125,2)]
  d.line(pts,fill=(73,46,27),width=1 if k%3 else 2)
 for y in (13,113):
  d.ellipse((7,y-2,13,y+4),fill=(76,48,31),outline=(55,35,24),width=1)
  d.ellipse((8,y-1,10,y+1),fill=(155,118,74))
 # Exact original wooden floor visible in TOWNST0 castle stair hall (MPFL05A).
 floor=Image.fromarray(textures.decode(source.read('MPFL05A.JPG'),'MPFL05A.JPG').rgb).resize((128,128),Image.Resampling.LANCZOS)
 # Original furniture wood from MPTABLE0, cropped to the painted boards;
 # slightly less vivid than the destructible yellow crates for visual distinction.
 tab=Image.fromarray(textures.decode(source.read('MPTABLE0.JPG'),'MPTABLE0.JPG').rgb)
 tab=tab.crop((1,1,45,45)).resize((128,128),Image.Resampling.BICUBIC)
 ar=np.array(tab,float);L=ar.mean(axis=2,keepdims=True);tab=Image.fromarray(np.uint8(np.clip((ar*.68+L*.32)*.83,0,255)))
 # The native steel defines the original gray value range. Create an opaque,
 # non-reflective hand-painted anvil tile rather than using the sphere highlight.
 native=np.asarray(textures.decode(source.read('STEEL.JPG'),'STEEL.JPG').rgb,float)
 gray=round(float(np.percentile(native,45)));metal=Image.new('RGB',(128,128),(gray-12,gray-8,gray-3));md=ImageDraw.Draw(metal)
 for y in range(128):
  g=round(gray*.80+23*math.sin(math.pi*y/128));md.line((0,y,127,y),fill=(clamp(g-4),clamp(g),clamp(g+6)))
 for x in range(8,120,20):md.line((x,5,x+10,121),fill=(clamp(gray+3),clamp(gray+7),clamp(gray+12)),width=1)
 im=Image.new('RGB',(N,N));im.paste(wood,(0,0));im.paste(floor,(128,0));im.paste(tab,(0,128));im.paste(metal,(128,128))
 ImageDraw.Draw(im).rectangle((0,0,8,8),fill=(7,9,9))
 im.save(P/'KZSMWOOD.JPG',quality=98,subsampling=0)
masonry('KZSMBASE',(105,109,100),201)
masonry('KZSMFORG',(91,75,64),218,True)
roof();timber()
