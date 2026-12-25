from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from sfpipe import native
import json
root=Path('../forest-build/source-tree').resolve();out=Path('forest-review').resolve()
names=[n[2] for n in json.loads(Path('qa/forest-gear/catalog.json').read_text())[3:11]]
cmd=['room CELLR003 WALLSET0 0 0 17 0 1 1 all']
ids=list(range(2,10))+list(range(22,30))+[37,39]
for x in ids:cmd.append(f'fgear {x} {out}/weapon-{x}')
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(500,500),timeout=300)
frames={}
for x in ids:
 p=out/f'weapon-{x}';frames[x]=native.picture(p).convert('RGB');frames[x].save(p.with_suffix('.png'))
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',17)
for n,start,end in [('01-Weapon-comparison',2,6),('02-Weapon-comparison',6,10)]:
 sheet=Image.new('RGB',(4*260,2*297),'#eae4cf');d=ImageDraw.Draw(sheet)
 for i,x in enumerate(range(start,end)):
  for j,s in enumerate([x+20,x]):
   xx=(i%2)*520+j*260;yy=(i//2)*297
   sheet.paste(frames[s].resize((260,260)),(xx,yy))
   d.text((xx+6,yy+268),'Original' if j==0 else names[x-2],font=font,fill='#22372b')
 sheet.save(out/(n+'.jpg'),quality=95)
sheet=Image.new('RGB',(820,447),'#eae4cf');d=ImageDraw.Draw(sheet)
for i,(x,lab) in enumerate([(37,'Vinebow - native alternate pose'),(39,'Guardian Shield - alternate view')]):
 sheet.paste(frames[x].resize((410,410)),(410*i,0));d.text((410*i+12,421),lab,font=font,fill='#22372b')
sheet.save(out/'03-Bow-and-Shield-detail.jpg',quality=95)
