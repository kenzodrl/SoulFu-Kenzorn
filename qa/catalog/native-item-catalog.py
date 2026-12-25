"""Native registry metadata, real icons and equipment screenshots."""
from pathlib import Path
import sys,json,io,re
from PIL import Image
from sfpipe import sdf,native
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(root/'datafile.sdf')
native.run(root/'sfpreview',src.path,[f'catalogregistry {out}/registry.tsv'],(64,48),timeout=180)
records={}
for line in (out/'registry.tsv').read_text().splitlines():
 p=line.split('\t');assert len(p)==20,(len(p),line)
 i,family,script,icon,overlay,price,flags,strength,dex,intel,mana,ammo,name,*defense=p
 records[int(i)]={'id':int(i),'family':int(family),'script':script,'icon':icon,'overlay':overlay,'price':int(price),'flags':int(flags),'str':int(strength),'dex':int(dex),'int':int(intel),'mana':int(mana),'ammo':int(ammo),'name':name,'defense':list(map(int,defense))}
raw=src.read('RANDITEM.DAT');rows=[[raw[i]+256*raw[i+192] for i in range(32*t,32*(t+1))]for t in range(6)];ids=sorted(set(sum(rows,[])))
assert len(ids)==75 and all(i in records for i in ids)
# All independently registered legacy base families, plus special abilities/equipment from Kenzorn.
extra=[i for i,r in records.items() if i not in ids and i not in range(11,20) and i not in range(21,30) and i!=0 and r['family']==i and not(48<=i<=123 and i%4) and not(136<=i<=231 and i%8)]
selected=sorted(set(ids+extra))
print('REGISTERED',len(records),'TIER',len(ids),'EXTRA',extra,flush=True)
(out/'catalog.json').write_text(json.dumps({'records':records,'tiers':rows,'selected':selected,'extra':extra},indent=2))
# Original indexed sprites and overlay; composited on the inventory cell, no fabricated art.
def picture(name):
 if name=='-':return None
 for ext in ('.PCX','.JPG'):
  if name+ext in src:
   im=Image.open(io.BytesIO(src.read(name+ext))).convert('RGBA')
   pix=im.load()
   for y in range(im.height):
    for x in range(im.width):
     rr,g,b,a=pix[x,y]
     if rr>225 and g<35 and b>225:pix[x,y]=(rr,g,b,0)
   return im
 return None
for i in selected:
 r=records[i];im=picture(r['icon'])
 if im:
  im=im.resize((96,96),Image.Resampling.NEAREST)
  over=picture(r['overlay'])
  if over:im.alpha_composite(over.resize((96,96),Image.Resampling.NEAREST))
  im.save(out/f'icon-{i:04d}.png')
 else:print('ICON MISSING',i,r['icon'],flush=True)
# Render actual actor in the game's room draw path; no separated skeletal parts.
orders=['room CELLR003 WALLSET0 0 0 17 0 1 1 all']
for i in selected:
 r=records[i]
 if r['flags']&(1|2|8|16|32|128):
  orders.append(f'catalogmodel {i} {out}/model-{i:04d}')
native.run(root/'sfpreview',src.path,orders,(420,420),timeout=420)
for p in out.glob('model-*.raw'):
 im=native.picture(p.with_suffix(''));im.save(p.with_suffix('.png'))
print('ICONS',len(list(out.glob('icon-*.png'))),'MODELS',len(list(out.glob('model-*.png'))),flush=True)
