from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from sfpipe import native
import json,math
root=Path('../forest-build/source-tree').resolve();out=Path('forest-review').resolve()
items=json.loads(Path('qa/forest-gear/catalog.json').read_text())[3:11]
origtex=[
'STEEL =SWORD LITESWIP SHADDAGR',
'STEEL =SWORD LITESWIP SHADSWRD',
'STEEL =PICK LITESWIP RED',
'DSTEEL =MACE LITESWIP SHADSWRD',
'STEEL WHITE WHITE WHITE',
'WOODSHIN =PICK =HAMMER =ARROW',
'STEEL =PICK LITESWIP ORANGE',
'STEEL DWHITE DSTEEL =SHIELD0'
]
cmd=[]
for i,(new,old,name) in enumerate(items):
 for k in range(2):
  n=old if k==0 else new;tex=origtex[i] if k==0 else ' '.join([new]*4)
  stem=out/f'model-{i}-{k}';cmd+=['clear',f'slot 0 {n} {tex} 16777215','frames 0 0 0 0 0','measure',f'bounds {stem}.txt','aim 180 8 0.80',f'shot {stem}']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(340,340),timeout=240)
frames={}
for i in range(8):
 for k in range(2):
  stem=out/f'model-{i}-{k}'
  img=native.picture(stem);box=img.getbbox();assert box is not None,stem
  crop=img.crop(box); bounds=[[float(x) for x in line.split()] for line in stem.with_suffix('.txt').read_text().splitlines()]; size=max(bounds[1][0]-bounds[0][0],bounds[1][2]-bounds[0][2]);frames[i,k]=(crop,size)
  img.save(stem.with_suffix('.png'));stem.with_suffix('.txt').unlink()
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',18)
for r in range(2):
 sheet=Image.new('RGB',(4*300,2*330),'#eae4cf');d=ImageDraw.Draw(sheet)
 for a in range(4):
  i=r*4+a;mx=max(frames[i,0][1],frames[i,1][1])
  for k in range(2):
   crop,size=frames[i,k];factor=250*size/mx/max(crop.size);crop=crop.resize(tuple(max(1,round(v*factor)) for v in crop.size),Image.Resampling.LANCZOS)
   x=(a%2)*600+k*300;y=(a//2)*330
   sheet.paste(crop,(x+(300-crop.width)//2,y+12+(260-crop.height)//2),crop)
   d.text((x+12,y+289),'Original' if k==0 else items[i][2],font=font,fill='#17372c')
 sheet.save(out/f'0{r+4}-Model-geometry-comparison.jpg',quality=95)
sheet=Image.new('RGB',(4*224,2*152),'#eae4cf');d=ImageDraw.Draw(sheet)
for i,(_,_,name) in enumerate(items):
 src=Image.open(f'datadir/=FG{i+3:02d}.PCX').convert('RGBA')
 src.putdata([(r,g,b,0 if (r,g,b)==(255,0,255) else 255) for r,g,b,a in src.getdata()])
 src=src.resize((104,104),Image.Resampling.NEAREST);x=(i%4)*224;y=(i//4)*152;sheet.paste(src,(x+60,y+5),src);d.text((x+8,y+120),name,font=font,fill='#17372c')
sheet.save(out/'06-New-weapon-icons.png')
