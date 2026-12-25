from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import subprocess,io,hashlib
from sfpipe import native
ROOT=Path('../forest-build/source-tree').resolve();OUT=Path('forest-review').resolve();OUT.mkdir(exist_ok=True)
base='19fb1dbcbc9f498ec07d8140086f684947354588';font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',18)
sheet=Image.new('RGB',(1000,750),'#eae4cf');d=ImageDraw.Draw(sheet)
for i,name in enumerate(['Canopy Helm','Barkscale Cuirass','Trailguard Greaves']):
 p=f'datadir/=FG{i:02d}.PCX'
 originals=['=IHELM2.PCX','=IBODY2.PCX','=ILEGS2.PCX']
 old=subprocess.check_output(['git','show',base+':'+p])
 imgs=[Image.open(Path('datadir')/originals[i]),Image.open(io.BytesIO(old)),Image.open(p)]
 x=333*i;d.text((x+12,12),name,font=font,fill='#17372a')
 for j,(lab,img) in enumerate(zip(['Original','Before','Painted model'],imgs)):
  assert img.size==(64,64)
  img=img.convert('RGBA');img.putdata([(r,g,b,0 if r>200 and b>200 and g<60 else 255) for r,g,b,a in img.getdata()])
  y=45+j*229;large=img.resize((185,185),Image.Resampling.NEAREST);sheet.paste(large,(x+12,y),large);sheet.paste(img,(x+235,y+58),img);d.text((x+12,y+190),lab,font=font,fill='#17372a');d.text((x+235,y+128),'64px',font=font,fill='#17372a')
sheet.save(OUT/'Armor-icons-painted-comparison.png')
p=OUT/'armor-inventory-painted'
native.run(ROOT/'sfpreview',ROOT/'datafile.sdf',['room CELLR003 WALLSET0 0 0 17 0 1 1 all',f'foresticons 1 {p}'],(900,640),timeout=180)
native.picture(p).save(p.with_suffix('.png'))
for i in range(3):
 p=Path(f'datadir/=FG{i:02d}.PCX')
 (OUT/p.name).write_bytes(p.read_bytes())
(OUT/'icon-sha256.txt').write_text(''.join(f'{hashlib.sha256((OUT/f"=FG{i:02d}.PCX").read_bytes()).hexdigest()}  =FG{i:02d}.PCX\n' for i in range(3)))
