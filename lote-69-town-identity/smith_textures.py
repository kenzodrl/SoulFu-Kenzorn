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
 # Use SoulFu's actual painted timber plank instead of a stretched crop
 # across dark plaster. Darker than interactive crates, but warm and drawn.
 orig=Image.fromarray(textures.decode(source.read('MPBR05A.JPG'),'MPBR05A.JPG').rgb)
 wood=orig.crop((4,0,26,16)).rotate(90,expand=True).resize((128,128),Image.Resampling.BICUBIC)
 arr=np.array(wood,float);l=arr.mean(axis=2,keepdims=True)
 arr=np.uint8(np.clip((arr*.66+l*.34)*.78+8,0,255));wood=Image.fromarray(arr)
 d=ImageDraw.Draw(wood)
 # Strong hand-painted grain lines, curved knots, bright rounded edge.
 for k,x in enumerate((14,27,41,59,79,97,111)):
  pts=[(x+int(4.0*math.sin(y*.045+k*.9)+1.5*math.sin(y*.09+k)),y) for y in range(3,126,2)]
  d.line(pts,fill=(80,53,31),width=2)
  if k%2==0:d.line([(u+2,v) for u,v in pts],fill=(157,119,74),width=1)
 for x,y in [(35,32),(86,88)]:
  d.ellipse((x-5,y-11,x+5,y+11),outline=(79,51,31),width=2)
  d.ellipse((x-2,y-5,x+2,y+5),fill=(92,61,39))
 d.line((5,1,5,126),fill=(182,145,91),width=3)
 d.line((124,1,124,126),fill=(56,37,24),width=4)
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
 # Hand-painted sign: oversized light steel icon, hammer and two rivets.
 # Draw at 4x then resample into a dedicated atlas cell, not geometry.
 si=Image.new('RGB',(256,128),(102,65,37));d=ImageDraw.Draw(si)
 d.rounded_rectangle((2,2,253,125),radius=14,fill=(55,33,22),outline=(28,19,15),width=7)
 d.rounded_rectangle((10,10,245,117),radius=10,fill=(159,105,52),outline=(231,180,91),width=4)
 for y in (32,63,94):
  d.line([(13,y),(63,y+2),(121,y-1),(181,y+2),(241,y)],fill=(119,71,36),width=3)
 # bold, slightly irregular, unmistakable horn and pedestal.
 anvil=[(35,57),(139,57),(152,51),(211,47),(224,53),(204,65),(156,76),(149,85),(151,98),(171,100),(175,111),(82,111),(86,100),(104,97),(105,84),(96,76),(57,72),(34,67)]
 d.polygon(anvil,fill=(36,27,23));inner=[(39,61),(139,61),(153,55),(213,51),(216,54),(202,62),(154,72),(145,82),(147,101),(169,104),(170,107),(88,107),(91,104),(108,100),(110,82),(99,72),(58,68),(39,65)]
 d.polygon(inner,fill=(177,188,186));d.polygon([(40,60),(145,60),(163,55),(213,51),(202,59),(154,70),(59,68)],fill=(239,239,217))
 d.polygon([(110,82),(145,82),(147,101),(169,104),(170,107),(88,107),(91,104),(108,100)],fill=(101,119,125))
 # forged hammer: diagonal wood handle and heavy light head, in ink.
 d.line([(125,53),(166,15)],fill=(36,23,17),width=13);d.line([(125,53),(166,15)],fill=(228,158,72),width=7)
 hp=[(137,15),(150,4),(182,28),(169,41),(158,37),(140,22)]
 d.polygon(hp,fill=(32,26,23));d.polygon([(143,15),(150,9),(176,28),(168,35),(160,32)],fill=(216,225,219))
 d.line([(145,15),(150,11),(173,28)],fill=(255,244,212),width=3)
 for x in (21,235):
  d.ellipse((x-5,54,x+5,64),fill=(51,32,20),outline=(242,184,91),width=2)
 # Native FIRE2 and FIRE1 genuinely reused; coal bed has hot crevices.
 fire=Image.fromarray(textures.decode(source.read('FIRE2.JPG'),'FIRE2.JPG').rgb).resize((64,64),Image.Resampling.BICUBIC)
 hot=Image.fromarray(textures.decode(source.read('FIRE1.JPG'),'FIRE1.JPG').rgb).resize((32,32),Image.Resampling.LANCZOS)
 coal=Image.new('RGB',(32,32),(47,30,24));cd=ImageDraw.Draw(coal)
 for points in [[(0,11),(11,0),(19,2),(22,9),(14,16),(4,16)],[(19,17),(27,11),(32,16),(31,29),(25,32),(14,26)],[(0,21),(7,19),(12,24),(8,32),(0,31)]]:
  cd.polygon(points,fill=(67,47,39),outline=(24,17,15))
 cd.line([(2,17),(14,17),(18,9),(25,9),(30,4)],fill=(117,53,27),width=2)
 # Two light blue stained panes with contrasting pale reflected light.
 glass=Image.new('RGB',(64,32),(75,139,161));gd=ImageDraw.Draw(glass)
 for y in range(32):
  f=y/31;gd.line((0,y,63,y),fill=(int(127-52*f),int(193-54*f),int(207-46*f)))
 gd.polygon([(4,2),(16,2),(4,18)],fill=(192,226,222))
 gd.polygon([(25,2),(29,2),(5,29),(1,29)],fill=(160,204,209))
 im=Image.new('RGB',(N,N));im.paste(wood,(0,0));im.paste(floor,(128,0));im.paste(tab,(0,128));im.paste(metal.resize((64,64),Image.Resampling.LANCZOS),(128,128))
 im.paste(si.resize((64,64),Image.Resampling.LANCZOS),(192,128));im.paste(fire,(128,192));im.paste(hot,(192,192));im.paste(coal,(224,192));im.paste(glass,(192,224))
 ImageDraw.Draw(im).rectangle((0,0,8,8),fill=(7,9,9))
 im.save(P/'KZSMWOOD.JPG',quality=98,subsampling=0)
masonry('KZSMBASE',(105,109,100),201)
masonry('KZSMFORG',(91,75,64),218,True)
roof();timber()

# General store only: native adjacent hand-painted canvas, sacks and
# a readable supply-bag/fruit shop sign. Do not change the smith's atlas.
def general():
 im=Image.new('RGB',(256,256),(43,32,22))
 sign=Image.new('RGB',(256,104),(74,44,24));d=ImageDraw.Draw(sign)
 d.rounded_rectangle((2,2,253,101),radius=12,fill=(104,66,34),outline=(26,16,11),width=6)
 d.rounded_rectangle((8,8,247,95),radius=8,fill=(150,99,49),outline=(228,182,101),width=3)
 for y in (30,57,83):
  d.line([(10,y),(66,y+2),(138,y-1),(220,y+2),(246,y)],fill=(115,72,34),width=3)
 # Directly reuse the true SoulFu icon art from the actual item registry.
 # The magenta transparency of each PCX is removed; no icon file is edited.
 for i,name in enumerate(('=IHEAL.PCX','=IMANA.PCX','=IFISH.PCX')):
  pic=Image.fromarray(textures.decode(source.read(name),name).rgb).convert('RGB').crop((2,2,62,62)).resize((68,68),Image.Resampling.NEAREST)
  import numpy as np
  rgb=np.asarray(pic);mask=Image.fromarray(np.uint8(~((rgb[:,:,0]>200)&(rgb[:,:,1]<70)&(rgb[:,:,2]>180)))*255)
  sign.paste(pic,(19+i*76,18),mask)
 im.paste(sign.resize((128,128),Image.Resampling.LANCZOS),(0,0))
 def fabric(c):
  tex=Image.new('RGB',(64,64));dr=ImageDraw.Draw(tex)
  for y in range(64):
   d=int(12*math.sin(math.pi*y/63)-6*(y/63))
   dr.line((0,y,63,y),fill=color(c,d))
  dr.line((2,2,61,2),fill=color(c,22),width=2);dr.line((1,61,61,61),fill=color(c,-30),width=3)
  return tex
 im.paste(fabric((64,112,72)),(128,0));im.paste(fabric((219,201,141)),(192,0))
 # Item hues from the six verified original PCX inventory images.
 im.paste(fabric((196,39,40)),(128,64));im.paste(fabric((42,129,206)),(192,64))
 im.paste(fabric((222,109,125)),(0,128));im.paste(fabric((208,171,112)),(64,128))
 im.paste(fabric((231,177,38)),(128,128));im.paste(fabric((203,207,208)),(192,128))
 im.save(P/'KZGENART.JPG',quality=97,subsampling=0)
general()

# Third merchant's independent hand-painted art: burgundy roof tiles,
# brown leather grain, steel mail, blue cloth, gold trim and exact native helm icons.
def armour():
 im=Image.new('RGB',(256,256),(28,22,23))
 roof=Image.new('RGB',(128,128),(46,24,30));d=ImageDraw.Draw(roof);rng=random.Random(840)
 for j in range(-1,5):
  y=j*32
  for i in range(-1,5):
   x=i*32+(16 if j%2 else 0);c=color((121,43,54),rng.randint(-14,12))
   poly=[(x+1,y+1),(x+31,y+1),(x+30,y+25),(x+26,y+31),(x+6,y+31),(x+2,y+26)]
   d.polygon(poly,fill=c);d.line([(x+2,y+3),(x+29,y+3)],fill=color(c,27),width=2)
   d.line(poly[2:]+[poly[0]],fill=(48,21,27),width=3)
 im.paste(roof,(0,0))
 def tile(c):
  p=Image.new('RGB',(64,64));g=ImageDraw.Draw(p)
  for y in range(64):
   v=int(16*math.sin(y/63*math.pi)-9*y/63);g.line((0,y,63,y),fill=color(c,v))
  return p
 # Source textures used by CPLAYER.ModelSetup for these exact DDD
 # pieces. Keep native lighting/material appearance, no invented skin.
 def native(name,size=(64,64)):
  return Image.fromarray(textures.decode(source.read(name),name).rgb).convert('RGB').resize(size,Image.Resampling.LANCZOS)
 im.paste(native('DYELLOW.PCX'),(128,0))
 im.paste(native('NYELLOW.JPG'),(192,0))
 # Keep a native steel material available in both mail/metal regions.
 im.paste(native('STEEL.JPG'),(128,64));im.paste(native('STEEL.JPG'),(192,64))
 # Actual native armour atlas, with its magenta color-key composited against
 # a neutral steel substrate for the opaque static shop window representation.
 import numpy as np
 ar=np.array(native('=ARMOR.PCX'),dtype=np.uint8);key=(ar[:,:,0]>190)&(ar[:,:,1]<75)&(ar[:,:,2]>145)
 ar[key]=[96,107,114]
 im.paste(Image.fromarray(ar),(0,128))
 window=tile((58,103,131));g=ImageDraw.Draw(window);g.polygon([(3,4),(12,4),(3,24)],fill=(155,202,209));g.line((4,12,57,47),fill=(115,165,183),width=2);im.paste(window,(64,128))
 im.paste(native('DBLUE.PCX'),(128,128));im.paste(native('GOLD.JPG'),(192,128))
 im.paste(native('DBLACK.JPG'),(128,192))
 im.paste(Image.new('RGB',(64,64),(175,212,221)),(192,192))
 im.save(P/'KZARMART.JPG',quality=97,subsampling=0)
armour()
# Three independent quadrants of an opaque room-exclusive 512x512 atlas.
# Native textures untouched; each former merchant image retains every texel.
left=Image.open(P/'KZSMWOOD.JPG').convert('RGB');right=Image.open(P/'KZGENART.JPG').convert('RGB');arm=Image.open(P/'KZARMART.JPG').convert('RGB')
both=Image.new('RGB',(512,512));both.paste(left,(0,0));both.paste(right,(256,0));both.paste(arm,(0,256))
# Arcane merchant has its own fourth quadrant, preserving the other art.
def magic():
 im=Image.new('RGB',(256,256),(27,22,39))
 roof=Image.new('RGB',(128,128),(28,26,54));d=ImageDraw.Draw(roof);rng=random.Random(598)
 for j in range(-1,5):
  y=j*32
  for i in range(-1,5):
   x=i*32+(16 if j%2 else 0);c=color((77,61,130),rng.randint(-13,13))
   pts=[(x+1,y+1),(x+31,y+1),(x+30,y+25),(x+25,y+31),(x+7,y+31),(x+2,y+26)]
   d.polygon(pts,fill=c);d.line([(x+3,y+3),(x+29,y+3)],fill=color(c,34),width=2);d.line(pts[2:]+[pts[0]],fill=(30,25,52),width=3)
 im.paste(roof,(0,0))
 def tile(col,hi=20):
  t=Image.new('RGB',(64,64));a=ImageDraw.Draw(t)
  for y in range(64):
   c=color(col,int(hi*math.sin(math.pi*y/63)-12*y/63));a.line((0,y,63,y),fill=c)
  return t
 # Arcane tower masonry, lavender-grey irregular blocks with SoulFu-like
 # dark hand-drawn joints and broad beveled highlights, not a blank fill.
 pl=Image.new('RGB',(64,64),(77,67,102));d=ImageDraw.Draw(pl);rng=random.Random(627)
 for j in range(-1,4):
  yy=j*18
  xx=-11 if j%2 else -4
  while xx<64:
   ww=rng.randint(16,27);shade=rng.randint(-10,10);c=color((150,139,170),shade)
   p=[(xx+2,yy+1),(xx+ww-3,yy+1),(xx+ww-1,yy+4),(xx+ww-1,yy+15),(xx+ww-4,yy+17),(xx+3,yy+17),(xx+1,yy+14),(xx+1,yy+4)]
   d.polygon(p,fill=c);d.line(p[:3],fill=color(c,18),width=2);d.line(p[3:6],fill=color(c,-25),width=2)
   if ww>20:d.line([(xx+6,yy+8),(xx+10,yy+6),(xx+14,yy+7)],fill=color(c,-9),width=1)
   xx+=ww
 im.paste(pl,(128,0))
 stone=Image.fromarray(textures.decode(source.read('MPWL03A.JPG'),'MPWL03A.JPG').rgb).resize((64,64),Image.Resampling.LANCZOS);im.paste(stone,(192,0))
 g=tile((47,101,140),21);d=ImageDraw.Draw(g);d.polygon([(4,5),(16,5),(4,23)],fill=(171,207,221));d.line((5,12,54,45),fill=(102,159,182),width=2);im.paste(g,(128,64))
 gold=Image.fromarray(textures.decode(source.read('GOLD.JPG'),'GOLD.JPG').rgb).resize((64,64),Image.Resampling.LANCZOS);im.paste(gold,(192,64))
 im.paste(Image.new('RGB',(64,64),(3,4,6)),(0,128))
 pap=tile((207,186,133),9);d=ImageDraw.Draw(pap)
 for y in (14,23,31,41,49):d.line((5,y,60,y),fill=(118,91,60),width=2)
 im.paste(pap,(64,128))
 for off,col,light in [((128,128),(115,63,168),(213,165,247)),((192,128),(45,122,173),(122,215,238)),((0,192),(51,128,141),(193,240,219))]:
  g=tile(col,25);d=ImageDraw.Draw(g);d.polygon([(6,7),(24,7),(6,26)],fill=light);d.line((3,2,61,2),fill=light,width=2);im.paste(g,off)
 # Sign-sized orb: smooth stylized violet/blue sphere texture with
 # hand-painted curved cyan currents and a distinct white reflection.
 # Longitudes wrap seamlessly. Native JPG/atlas, no other tile changes.
 orb=Image.new('RGB',(64,64));d=ImageDraw.Draw(orb)
 for y in range(64):
  for x in range(64):
   a=math.tau*x/63;z=y/63
   wave=.5+.5*math.sin(2*a+4.7*z+.45*math.sin(a*3-8*z))
   glow=max(0.,math.sin(math.pi*z))**.72
   col=(int(35+42*glow+34*wave),int(32+56*glow+37*(1-wave)),int(80+91*glow+40*wave))
   orb.putpixel((x,y),col)
 for k in range(3):
  pts=[(x,int(27+k*11+5*math.sin(x*math.tau/63+k*.9))) for x in range(64)]
  d.line(pts,fill=(122,202,238) if k==0 else (109,139,221),width=2)
 # Broad comic highlight and a tiny secondary highlight on the street face.
 d.ellipse((10,12,22,19),fill=(220,245,251))
 d.ellipse((24,20,28,23),fill=(161,221,245))
 im.paste(orb,(64,192))
 # White wall paint derived from the actual original house wall atlas;
 # add softened handpainted cracks and weathering only in this new tile.
 import numpy as np
 native=Image.fromarray(textures.decode(source.read('MPHSMD00.JPG'),'MPHSMD00.JPG').rgb)
 W,H=native.size;n=native.crop((int(W*.113),int(H*.704),int(W*.387),int(H*.98))).resize((64,64),Image.Resampling.LANCZOS).convert('RGB')
 ar=np.array(n,float);lum=ar.mean(axis=2,keepdims=True);ar=np.uint8(np.clip(ar*.64+lum*.22+np.array([29,25,24]),0,255));n=Image.fromarray(ar)
 d=ImageDraw.Draw(n);d.line([(5,43),(8,40),(7,35),(11,32)],fill=(150,143,136),width=1);d.line([(52,10),(49,14),(51,17),(47,22)],fill=(164,152,145),width=1)
 for y in (18,51):d.line([(3,y),(17,y+2),(32,y-1),(48,y+1),(60,y)],fill=(193,182,171),width=1)
 im.paste(n,(128,192))
 # Purple tablecloth with contrasting gold woven border, teal diamond
 # ornaments and painted soft folds. One tile, mapped continuously.
 c=Image.new('RGB',(64,64),(53,31,94));draw=ImageDraw.Draw(c)
 for x in range(64):
  shade=int(12*math.sin(x*.32)+5*math.sin(x*.69))
  draw.line((x,0,x,63),fill=color((79,43,132),shade))
 for y in (4,7,56,59):
  draw.line((1,y,62,y),fill=(230,175,76),width=2)
 draw.line((3,0,3,63),fill=(219,165,75),width=2);draw.line((60,0,60,63),fill=(219,165,75),width=2)
 for x in (12,32,52):
  pts=[(x,27),(x+5,32),(x,37),(x-5,32)]
  draw.polygon(pts,fill=(47,125,141),outline=(238,184,91));draw.point((x,32),fill=(244,225,150))
 im.paste(c,(192,192))
 return im
both.paste(magic(),(256,256))
both.save(P/'KZSMWOOD.JPG',quality=98,subsampling=0)

# Native light texture: the engine converts brightness to alpha, and
# normalizes RGB. Cool blue glass, pale highlights deliberately subtle.
glass=Image.new('RGB',(64,64),(17,40,61));d=ImageDraw.Draw(glass)
for y in range(64):
 f=1-y/63;d.line((0,y,63,y),fill=(int(12+7*f),int(34+10*f),int(52+16*f)))
d.polygon([(5,7),(9,7),(27,26),(23,26)],fill=(30,64,85))
d.polygon([(7,14),(10,14),(19,24),(16,24)],fill=(34,68,92))
glass.save(P/'LITEKZGL.JPG',quality=98,subsampling=0)

# Room-exclusive civic stonework, drawn in the same broad ink-and-bevel
# language as SoulFu's crates and house timbers. No stock asset is modified.
rng=random.Random(203)
im=Image.new("RGB",(256,256),(64,59,54));d=ImageDraw.Draw(im)
for j in range(-1,5):
 for i in range(-1,5):
  x=i*64+(32 if j%2 else 0);y=j*64
  u=rng.randint(3,7);v=rng.randint(3,7)
  pts=[(x+u,y+3),(x+57,y+3),(x+61,y+v),(x+61,y+56),(x+55,y+61),(x+7,y+60),(x+3,y+54),(x+3,y+8)]
  tone=color((135,131,122),rng.randint(-16,19))
  d.polygon(pts,fill=tone);d.line(pts[:3],fill=color(tone,31),width=3);d.line(pts[2:6],fill=color(tone,-34),width=3)
  if rng.random()<.6:d.line([(x+16,y+25),(x+24,y+22),(x+31,y+24)],fill=color(tone,-21),width=2)
grain(im,2,204);im.save(P/"KZPAVING.JPG",quality=96,subsampling=0)
# Civic stone carpet: darker outer frame, sandstone interior and a subtle
# diamond inlay composed entirely of individual inked paving stones.
M=768;im=Image.new("RGB",(M,M),(63,59,54));d=ImageDraw.Draw(im);rng=random.Random(321)
for j in range(16):
 for i in range(16):
  x=i*48;y=j*48
  edge=min(i,j,15-i,15-j)
  dist=abs(i-7.5)+abs(j-7.5)
  # Warm limestone, alternating slate and ochre inlay rings; never a
  # painted emblem over the stone joints. The spawn remains level.
  if edge==0:base=(94,96,94)
  elif edge==1:base=(169,148,111)
  elif dist in (4.,7.):base=(105,110,108)
  elif dist<4:base=(160,143,111)
  elif (i in (3,12) and j in (3,12)):base=(166,130,94)
  else:base=(149,142,128)
  tone=color(base,rng.randint(-13,15))
  pts=[(x+6,y+2),(x+42,y+2),(x+46,y+6),(x+46,y+42),(x+42,y+46),(x+6,y+45),(x+2,y+42),(x+2,y+6)]
  d.polygon(pts,fill=tone);d.line(pts[:3],fill=color(tone,26),width=3);d.line(pts[2:6],fill=color(tone,-31),width=3)
  if rng.random()<.4:d.line([(x+14,y+21),(x+21,y+18),(x+27,y+21)],fill=color(tone,-14),width=2)
im.resize((512,512),Image.Resampling.LANCZOS).save(P/"KZPLAZA0.JPG",quality=96,subsampling=0)
# Warm fine sand, irregular hand-painted grains. Its pale dry margin is
# intentionally distinct from both cobblestone and the grass.
im=Image.new("RGB",(256,256),(174,151,104));d=ImageDraw.Draw(im);rng=random.Random(109)
for k in range(900):
 x=rng.randrange(256);y=rng.randrange(256);r=rng.choice((1,1,2,3))
 shade=rng.choice((-19,-10,8,13,20));d.ellipse((x-r,y-r*.65,x+r,y+r*.65),fill=color((174,151,104),shade))
grain(im,3,110)
# First half of atlas is dry sand. Second is a dithered organic transition
# to the original LAWN texture, sampled only by the explicit shoreline ring.
native_name=next((n for n in ("LAWN.JPG","LAWN.PCX") if n in source),None)
if native_name:
 lawn=Image.fromarray(textures.decode(source.read(native_name),native_name).rgb).resize((256,256),Image.Resampling.BILINEAR).convert("RGB")
else:
 # LAWN is a built-in generated engine material; match its green palette
 # with irregular inked blades in the exclusive shoreline transition.
 lawn=Image.new("RGB",(256,256),(128,166,61));d=ImageDraw.Draw(lawn)
 for k in range(740):
  X=rng.randrange(256);Y=rng.randrange(256);c=color((116,151,52),rng.randint(-8,20))
  d.line([(X-2,Y-2),(X,Y+2),(X+2,Y-3)],fill=c,width=1)

out=Image.new("RGB",(256,256));out.paste(im.resize((256,128)),(0,0))
for y in range(128):
 for x in range(256):
  mix=max(0.,min(1.,(y/127-.16)*1.38+.09*math.sin(x*.11+y*.18)+rng.uniform(-.13,.13)))
  sand=im.getpixel((x,y));grass=lawn.getpixel((x,y))
  out.putpixel((x,128+y),tuple(round(a*(1-mix)+b*mix) for a,b in zip(sand,grass)))
# The original sand/shoreline stays unchanged in the left tile.
# A second painted tile depicts dark fertile soil with hand-drawn ridges
# and small clumps, exclusively sampled on the raised kitchen garden beds.
soil=Image.new('RGB',(256,256),(99,66,43));sd=ImageDraw.Draw(soil);rr=random.Random(120)
for j in range(8):
 x=16+j*32
 pts=[(x+int(3.8*math.sin(y*.045+j*.7)),y) for y in range(0,256,3)]
 sd.line(pts,fill=(64,43,30),width=6)
 sd.line([(X+7,Y) for X,Y in pts],fill=(131,91,57),width=9)
 sd.line([(X+10,Y) for X,Y in pts],fill=(151,108,71),width=2)
for k in range(350):
 x=rr.randrange(256);y=rr.randrange(256);r=rr.choice((1,2,3))
 sd.ellipse((x-r,y-r*.65,x+r,y+r*.65),fill=color((109,77,49),rr.randint(-25,20)))
atlas=Image.new('RGB',(512,256));atlas.paste(out,(0,0));atlas.paste(soil,(256,0))
atlas.save(P/"KZSAND00.JPG",quality=96,subsampling=0)

# Cartoony wooded surfaces, unique to new city trees and shrubs.
# Strong dark ink, warm highlights and different conifer/deciduous detail.
def foliage_texture(name,base,seed,needle):
 rng=random.Random(seed);im=Image.new("RGB",(256,256),color(base,-20));d=ImageDraw.Draw(im)
 for j in range(-1,8):
  for i in range(-1,8):
   x=i*40+(20 if j%2 else 0);y=j*37
   c=color(base,rng.randint(-15,22));w=rng.randint(15,20)
   if needle:
    pts=[(x-w,y+7),(x-11,y-8),(x,y-17),(x+11,y-9),(x+w,y+7),(x+7,y+5),(x,y+14),(x-7,y+5)]
   else:
    pts=[(x-w,y),(x-10,y-13),(x+2,y-17),(x+14,y-11),(x+w,y+1),(x+12,y+11),(x,y+15),(x-12,y+9)]
   d.polygon(pts,fill=c,outline=color(base,-55),width=2)
   d.line(pts[:3],fill=color(c,27),width=2)
   d.line([(x-6,y+1),(x,y-6),(x+6,y+1)],fill=color(c,10),width=1)
 grain(im,2,seed+1);im.save(P/(name+".JPG"),quality=97,subsampling=0)
foliage_texture("KZTREE2",(70,110,53),830,True)
foliage_texture("KZLEAF2",(99,142,60),831,False)
im=Image.new("RGB",(256,256),(114,78,44));d=ImageDraw.Draw(im);rng=random.Random(401)
for x in range(-12,270,19):
 pts=[(x+int(4*math.sin(y*.035+x*.1)),y) for y in range(0,257,8)]
 d.line(pts,fill=(53,38,27),width=4);d.line([(a+5,b) for a,b in pts],fill=(161,119,71),width=3)
for x,y in ((57,114),(148,45),(209,188)):
 d.ellipse((x-7,y-12,x+7,y+12),fill=(77,51,32),outline=(41,28,22),width=2)
 d.arc((x-4,y-7,x+4,y+7),0,290,fill=(159,113,62),width=2)
grain(im,3,402);im.save(P/"KZBARK2.JPG",quality=96,subsampling=0)

# Preserve original stone-brick drawing, but use warm slate/limestone
# tones exclusive to the starting city; no global texture is replaced.
raw=textures.decode(source.read("MPWL03A.JPG"),"MPWL03A.JPG").rgb
import numpy as np
lum=raw.astype(float)@np.array([.274,.562,.164])
lo,hi=np.percentile(lum,[3,97]);v=np.clip((lum-lo)/max(1,hi-lo),0,1)**.94
dark=np.array([55,51,46]);light=np.array([177,166,145])
stone=np.uint8(np.clip(dark[None,None,:]*(1-v[:,:,None])+light[None,None,:]*v[:,:,None],0,255))
Image.fromarray(stone).save(P/"KZWALL02.JPG",quality=97,subsampling=0)
