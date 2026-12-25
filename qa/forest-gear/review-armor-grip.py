from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from sfpipe import native
import subprocess,io,json
base='4570d2086344a8ad38877b4974610ee434859754'
root=Path('../forest-build/source-tree').resolve();out=Path('forest-review').resolve();out.mkdir(exist_ok=True)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',18)
def icon(i,kind):
 n=['=IHELM2','=IBODY2','=ILEGS2'][i] if kind==0 else '=FG%02d'%i
 raw=subprocess.check_output(['git','show',base+':datadir/'+n+'.PCX']) if kind==1 else Path('datadir',n+'.PCX').read_bytes()
 im=Image.open(io.BytesIO(raw)).convert('RGBA');im.putdata([(r,g,b,0 if r>200 and b>200 and g<50 else 255) for r,g,b,a in im.getdata()]);return im
sheet=Image.new('RGB',(990,760),'#eae4cf');d=ImageDraw.Draw(sheet)
names=['Canopy Helm','Barkscale Cuirass','Trailguard Greaves']
for i in range(3):
 x=330*i;d.text((x+14,12),names[i],font=font,fill='#183a2d')
 for k,lab in enumerate(['Original','Before','Revised']):
  y=55+k*230;im=icon(i,k);large=im.resize((180,180),Image.Resampling.NEAREST);sheet.paste(large,(x+12,y),large);sheet.paste(im,(x+225,y+52),im);d.text((x+12,y+182),lab,font=font,fill='#183a2d');d.text((x+225,y+119),'64px',font=font,fill='#183a2d')
sheet.save(out/'Armor-icons-comparison.png')
# Original, previous 6.3 Vinebow, corrected Vinebow, exactly same CPLAYER pose/camera.
for name,archive,forest in [('original',root/'datafile.sdf',0),('before',root/'before.sdf',1),('revised',root/'datafile.sdf',1)]:
 cmd=['room CELLR003 WALLSET0 0 0 17 0 1 1 all']
 for ready in [0,1]:
  for angle in [0,1]:
   cmd.append(f'bowgrip {forest} {ready} {angle} {out}/{name}-bow-{ready}-{angle}')
 native.run(root/'sfpreview',archive,cmd,(440,440),timeout=200)
 for ready in [0,1]:
  for angle in [0,1]:
   p=out/f'{name}-bow-{ready}-{angle}';native.picture(p).save(p.with_suffix('.png'))
for ready,lab in [(0,'Rest / carried'),(1,'Native bow attack / string drawn')]:
 sheet=Image.new('RGB',(1200,842),'#eae4cf');d=ImageDraw.Draw(sheet)
 for k,name in enumerate(['original','before','revised']):
  x=400*k;d.text((x+12,7),name.title()+' - '+lab,font=font,fill='#183a2d')
  for angle in [0,1]:
   im=Image.open(out/f'{name}-bow-{ready}-{angle}.png').convert('RGB');im=im.resize((400,400));sheet.paste(im,(x,35+400*angle))
 sheet.save(out/('Vinebow-rest-comparison.jpg' if ready==0 else 'Vinebow-draw-comparison.jpg'),quality=95)
for kind,archive in [('original',root/'datafile.sdf'),('before',root/'before.sdf'),('revised',root/'datafile.sdf')]:
 p=out/f'armor-inventory-{kind}'
 native.run(root/'sfpreview',archive,['room CELLR003 WALLSET0 0 0 17 0 1 1 all',f'foresticons {0 if kind=="original" else 1} {p}'],(900,640),timeout=150)
 native.picture(p).save(p.with_suffix('.png'))
