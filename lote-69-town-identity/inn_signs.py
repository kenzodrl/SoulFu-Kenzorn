"""Actual standalone SoulFu-style board art; all strokes scale to native 256x128."""
from pathlib import Path
from PIL import Image, ImageDraw
import math, random, sys
out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent
out.mkdir(parents=True,exist_ok=True)
S=4; W,H=256,128
INK=(33,20,16); WOOD=(150,102,57); BLACK=(30,22,22)
def design(kind):
 im=Image.new('RGBA',(W*S,H*S),(0,0,0,0));d=ImageDraw.Draw(im)
 def coords(pts):return [(round(x*S),round(y*S)) for x,y in pts]
 def poly(pts,fill,outline=INK,width=4):
  xy=coords(pts);d.polygon(xy,fill=fill)
  if outline:d.line(xy+[xy[0]],fill=outline,width=round(width*S),joint='curve')
 def line(pts,fill,width=2):d.line(coords(pts),fill=fill,width=round(width*S),joint='curve')
 def ellipse(box,fill,outline=INK,width=3):
  d.ellipse(tuple(round(v*S) for v in box),fill=fill,outline=outline,width=round(width*S))
 # Thick curved plank margins with slightly staggered cuts, bolts only at end.
 outline=[(9,12),(28,5),(111,8),(143,4),(228,8),(247,16),(244,43),(250,61),(245,92),(248,109),(229,121),(159,119),(127,124),(26,119),(8,111),(13,91),(6,68),(11,40)]
 poly(outline,(93,57,31),INK,6)
 inner=[(18,18),(32,13),(110,15),(144,11),(225,16),(239,22),(236,45),(242,64),(237,92),(239,105),(225,112),(158,111),(127,116),(30,111),(17,105),(21,90),(14,68),(20,40)]
 poly(inner,WOOD,(68,40,24),2)
 for y in (34,66,95):
  pts=[(18,y),(54,y-2),(90,y+2),(136,y-1),(183,y+1),(237,y)]
  line(pts,(82,48,26),2.8);line([(x,z+2.4) for x,z in pts],(188,136,75),1.5)
 for i in range(14):
  r=random.Random(40+i);x=r.uniform(20,202);y=r.choice([23,49,80,105])+r.uniform(-3,3)
  pts=[(x,y),(x+8,y-1.5),(x+19,y+1),(x+29,y)]
  line(pts,(118,76,40),1.15)
 # Draw raised edge highlights, corner rivets.
 line([(19,20),(33,14),(109,16),(143,12),(225,17)],(222,168,95),2)
 line([(239,69),(237,93),(239,105),(226,112),(159,111)],(61,35,21),2.3)
 for x in (26,230):
  for y in (26,102):
   ellipse((x-3.7,y-3.7,x+3.7,y+3.7),(77,70,59),INK,1.6)
   line([(x-1.5,y-2),(x+1,y-2)],(199,189,146),1.2)
 if kind=='recruit':
  # Cream steel shield and short sword: simple silhouette clear at small scale.
  poly([(38,41),(66,28),(94,38),(92,69),(83,88),(67,101),(48,85),(40,67)],(104,133,145),INK,5)
  poly([(47,45),(66,37),(85,44),(84,65),(77,82),(67,91),(54,79),(48,64)],(53,97,132),INK,2.7)
  poly([(48,45),(66,37),(66,60),(49,61)],(107,169,195),None)
  poly([(67,91),(84,65),(85,44),(67,51)],(35,73,105),None)
  poly([(61,50),(69,46),(77,50),(75,69),(68,73),(61,69)],(233,191,82),INK,3)
  # Robust blade pointing diagonally upward, handle with golden crossguard.
  poly([(79,78),(121,29),(138,24),(137,42),(95,88)],(197,207,205),INK,4.5)
  poly([(86,78),(124,34),(133,30),(130,40),(92,82)],(244,243,218),None)
  poly([(79,80),(95,93),(102,83),(86,70)],(205,145,63),INK,3.5)
  poly([(81,85),(65,99),(71,106),(88,92)],(116,69,37),INK,3.5)
  ellipse((62,96,73,108),(205,145,64),INK,2.5)
  # Wizard hat, iconic round bent crown silhouette and exaggerated brim.
  poly([(145,80),(155,72),(163,40),(182,22),(199,27),(191,37),(187,48),(205,73),(219,81),(215,89),(194,94),(161,91),(145,87)],(64,112,173),INK,5)
  poly([(163,40),(182,22),(198,27),(187,35),(178,50),(174,73),(156,78)],(109,174,214),None)
  poly([(181,38),(189,38),(187,48),(205,73),(201,78),(186,75)],(43,70,130),None)
  poly([(159,67),(195,68),(201,77),(157,77)],(202,153,60),INK,2.7)
  poly([(176,66),(184,67),(183,77),(175,77)],(245,220,128),INK,2)
  line([(148,84),(169,88),(192,87),(216,82)],(28,52,100),3)
  poly([(182,45),(185,50),(191,51),(186,55),(187,61),(182,58),(177,61),(178,55),(173,51),(179,50)],(246,218,91),INK,1.6)
 else:
  # Kitten: large triangular ears, cream muzzle, visible whiskers in thick ink.
  poly([(43,66),(36,30),(49,24),(67,42),(83,39),(101,23),(109,29),(107,58),(118,70),(113,92),(95,105),(69,107),(50,97),(41,84)],(231,157,73),INK,5)
  poly([(43,33),(49,30),(61,46),(48,51)],(220,126,120),INK,2.8)
  poly([(89,44),(100,29),(102,53),(94,51)],(220,126,120),INK,2.8)
  poly([(47,67),(59,47),(74,46),(70,70),(55,84),(45,82)],(254,196,105),None)
  poly([(74,42),(79,53),(85,42),(88,52),(91,44)],(133,77,42),None)
  ellipse((53,69,78,94),(255,225,164),None)
  ellipse((76,69,101,94),(255,225,164),None)
  ellipse((54,59,66,73),(37,28,26),None)
  ellipse((88,59,100,73),(37,28,26),None)
  ellipse((57,60,61,64),(255,239,194),None)
  ellipse((91,60,95,64),(255,239,194),None)
  poly([(70,75),(84,75),(77,82)],(102,56,51),INK,2.3)
  line([(77,82),(77,87),(72,91),(68,89)],INK,2.4);line([(77,87),(82,91),(87,89)],INK,2.4)
  for pts in [[(61,80),(43,76)],[(60,85),(43,86)],[(94,80),(111,76)],[(94,85),(111,86)]]:line(pts,INK,2.2)
  # Puppy: floppy ears, brown patch, round nose and cream muzzle.
  poly([(143,46),(155,32),(177,31),(199,36),(213,52),(220,76),(211,96),(194,106),(168,106),(150,96),(139,81)],(230,188,130),INK,5)
  poly([(154,35),(140,30),(129,40),(125,62),(129,87),(140,92),(150,76),(155,52)],(117,70,40),INK,4.5)
  poly([(199,37),(211,30),(223,38),(230,59),(228,84),(217,92),(207,79),(202,56)],(130,80,44),INK,4.5)
  poly([(192,34),(205,45),(207,62),(194,75),(182,70),(176,56),(181,40)],(159,99,52),None)
  ellipse((152,70,184,98),(255,223,165),None);ellipse((177,70,208,98),(255,223,165),None)
  ellipse((154,57,167,71),BLACK,None);ellipse((192,57,205,71),BLACK,None)
  ellipse((157,58,161,62),(250,239,202),None);ellipse((195,58,199,62),(250,239,202),None)
  poly([(172,73),(188,73),(192,79),(182,86),(177,84),(170,79)],(55,37,33),INK,2.8)
  ellipse((173,75,180,78),(157,124,104),None)
  line([(181,85),(181,91),(175,94),(169,91)],INK,2.3);line([(181,91),(188,94),(194,91)],INK,2.3)
 # Separate output for review, with transparent silhouette. A dedicated texture
 # can be flattened against wood for the inset board, without altering stock art.
 high=im.resize((512,256),Image.Resampling.LANCZOS)
 high.save(out/('Plaquinha-'+('Recrutamento' if kind=='recruit' else 'Pets')+'.png'))
 texture=Image.new('RGB',(W,H),(70,43,25));sm=im.resize((W,H),Image.Resampling.LANCZOS);texture.paste(sm,(0,0),sm);texture.save(out/('KZRECRUT.JPG' if kind=='recruit' else 'KZPETSGN.JPG'),quality=97,subsampling=0)
for kind in ('recruit','pets'):design(kind)
atlas=Image.new('RGB',(512,512),(74,41,25))
for i,name in enumerate(('KZRECRUT.JPG','KZPETSGN.JPG')):
 atlas.paste(Image.open(out/name).convert('RGB'),(0,i*128))
# Separate arena plaque: warm red field, chunky cream/gold hand-lettered
# readable name, dark outline and crossed sword emblem.
p=Image.new('RGB',(256,128),(60,27,25));d=ImageDraw.Draw(p)
d.rounded_rectangle((1,1,254,126),radius=12,fill=(41,24,23),outline=(20,14,12),width=6)
d.rounded_rectangle((8,8,247,119),radius=10,fill=(124,45,43),outline=(218,157,65),width=4)
for X in (24,232):
 for a,b in [((X-11,85),(X+12,49)),((X+11,85),(X-12,49))]:
  d.line([a,b],fill=(26,21,25),width=10);d.line([a,b],fill=(224,220,183),width=5)
  d.line([(a[0]-4,a[1]-2),(a[0]+4,a[1]+2)],fill=(215,154,61),width=4)
glyphs={'A':['01110','11011','11011','11111','11011','11011','11011'],'R':['11110','11011','11011','11110','11100','11010','11011'],'E':['11111','11000','11000','11110','11000','11000','11111'],'N':['11001','11101','11101','11011','11011','11011','11001']}
for i,ch in enumerate('ARENA'):
 x=57+i*29;y=43
 for j,row in enumerate(glyphs[ch]):
  for k,c in enumerate(row):
   if c=='1':d.rectangle((x+k*5-1,y+j*6-1,x+k*5+5,y+j*6+6),fill=(32,20,17))
 for j,row in enumerate(glyphs[ch]):
  for k,c in enumerate(row):
   if c=='1':d.rectangle((x+k*5,y+j*6,x+k*5+4,y+j*6+5),fill=(246,222,159))
atlas.paste(p,(256,0))
# Hand-laid radial stones and a colored compass in the central square.
m=Image.new('RGB',(256,256),(87,78,65));d=ImageDraw.Draw(m)
rng=random.Random(744)
radii=[0,22,41,60,81,101,121,128]
palette=[(157,141,119),(136,132,122),(169,151,126),(143,137,120),(168,153,132),(135,126,112),(103,112,114)]
for j,(r0,r1) in enumerate(zip(radii,radii[1:])):
 N=max(8,int(2*math.pi*(r0+r1)/2/15))
 for k in range(N):
  t0=(k+.15*(j%2))*math.tau/N;t1=(k+1+.15*(j%2))*math.tau/N
  pts=[(128+r0*math.cos(t0),128+r0*math.sin(t0)),(128+r1*math.cos(t0),128+r1*math.sin(t0)),(128+r1*math.cos(t1),128+r1*math.sin(t1)),(128+r0*math.cos(t1),128+r0*math.sin(t1))]
  c=tuple(max(0,min(255,v+rng.randint(-8,8))) for v in palette[j])
  d.polygon(pts,fill=c,outline=(81,69,54))
  d.line(pts[:3],fill=tuple(min(255,v+15) for v in c),width=1)
for rr,w,c in [(120,4,(52,58,61)),(115,3,(204,181,133)),(80,4,(61,74,84)),(75,2,(211,186,134)),(41,4,(60,75,86)),(36,2,(216,191,142))]:
 d.ellipse((128-rr,128-rr,128+rr,128+rr),outline=c,width=w)
for k in range(8):
 a=k*math.tau/8;v=(math.cos(a),math.sin(a));n=(-v[1],v[0])
 pts=[(128+v[0]*r+n[0]*side,128+v[1]*r+n[1]*side) for r,side in [(10,-6),(69 if k%2==0 else 50,0),(10,6),(3,0)]]
 d.polygon(pts,fill=(216,179,93) if k%2==0 else (102,128,147),outline=(57,59,54))
 d.line(pts[:2],fill=(247,224,163),width=2)
d.ellipse((115,115,141,141),fill=(82,98,111),outline=(44,47,45),width=3)
d.ellipse((120,120,136,136),fill=(225,187,103),outline=(122,91,52),width=2)
atlas.paste(m,(256,256))
atlas.save(out/'KZINNSGN.JPG',quality=97,subsampling=0)
