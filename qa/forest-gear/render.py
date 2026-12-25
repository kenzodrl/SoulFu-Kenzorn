from pathlib import Path
import json,sys
from PIL import Image,ImageDraw,ImageFont
from sfpipe import native
root=Path('../forest-build/source-tree').resolve(); out=Path('forest-review').resolve();out.mkdir(exist_ok=True)
items=json.loads(Path('qa/forest-gear/catalog.json').read_text())
names=['Complete armor - front','Complete armor - back']+[x[2] for x in items[3:14]]+['Original SoulFu control']
cmd=['room CELLR003 WALLSET0 0 0 17 0 1 1 all']
for i in range(len(names)):cmd.append(f'fgear {i} {out}/pose-{i:02d}')
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(500,500),timeout=300)
thumbs=[]
for i,n in enumerate(names):
 p=out/f'pose-{i:02d}';img=native.picture(p).convert('RGB');img.save(p.with_suffix('.png'))
 tile=Image.new('RGB',(380,425),'#eae4cf');tile.paste(img.resize((380,380)),(0,0));d=ImageDraw.Draw(tile);d.text((12,391),n,font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',17),fill='#22372b');thumbs.append(tile)
for fname,ix in [('01-Armor-and-reference',[0,1,13]),('02-Forest-weapons',[2,3,4,5]),('03-Forest-weapons-and-shield',[6,7,8,9]),('04-Forest-magic',[10,11,12])]:
 cols=3 if len(ix)==3 else 2;sheet=Image.new('RGB',(380*cols,425*((len(ix)+cols-1)//cols)),'#eae4cf')
 for j,i in enumerate(ix):sheet.paste(thumbs[i],((j%cols)*380,(j//cols)*425))
 sheet.save(out/(fname+'.jpg'),quality=93)
sheet=Image.new('RGB',(4*205,4*137),'#eae4cf');d=ImageDraw.Draw(sheet)
for i,(_,_,name) in enumerate(items[:14]):
 pic=Image.open(f'datadir/=FG{i:02d}.PCX').convert('RGBA');pic.putdata([(r,g,b,0 if (r,g,b)==(255,0,255) else 255) for r,g,b,a in pic.getdata()]);pic=pic.resize((96,96),Image.Resampling.NEAREST);x=205*(i%4);y=137*(i//4);sheet.paste(pic,(x+52,y+4),pic);d.text((x+12,y+106),name,font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',15),fill='#203a2d')
sheet.save(out/'05-Inventory-icons.png')
for p in out.glob('pose-*'):
 if p.suffix!='.png':p.unlink()
