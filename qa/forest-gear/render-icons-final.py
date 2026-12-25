from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from sfpipe import native
import json
root=Path('../forest-build/source-tree').resolve();out=Path('forest-review').resolve()
# Direct RGB/PCX art: the original inventory sprite contains the gold frame.
# WSTATUS uses the sprite itself and does not draw an extra gold frame.
items=json.loads(Path('qa/forest-gear/catalog.json').read_text())[3:11]
orig=['=IDAGGER','=ISWORD','=IBAXE','=IMACE','=KISPEAR','=IBOW','=IHATCHT','=ISHIELD']
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',17)
def pic(path):
 im=Image.open(path).convert('RGBA')
 im.putdata([(r,g,b,0 if r>200 and b>200 and g<50 else 255) for r,g,b,a in im.getdata()])
 return im
sheet=Image.new('RGB',(1100,740),'#eae4cf');d=ImageDraw.Draw(sheet)
for i,(_,_,name) in enumerate(items):
 x=(i%4)*275;y=(i//4)*370
 d.text((x+10,y+9),name,font=font,fill='#17372c')
 a=pic('datadir/'+orig[i]+'.PCX');b=pic('datadir/=FG%02d.PCX'%(i+3))
 for j,im in enumerate([a,b]):
  xx=x+6+j*134
  p=im.resize((128,128),Image.Resampling.NEAREST)
  sheet.paste(p,(xx,y+44),p)
  sheet.paste(im,(xx+32,y+190),im)
  d.text((xx+14,y+267),'Original' if j==0 else 'Forest',font=font,fill='#23412d')
sheet.save(out/'Forest-weapon-icon-comparison.png')
native.run(root/'sfpreview',root/'datafile.sdf',['room CELLR003 WALLSET0 0 0 17 0 1 1 all',f'fgear 39 {out}/shield-final-equipped'],(500,500),timeout=160)
p=out/'shield-final-model'
native.run(root/'sfpreview',root/'datafile.sdf',['clear','slot 0 FHSHLD FHSHLD FHSHLD FHSHLD FHSHLD 16777215','frames 0 0 0 0 0','measure','aim 180 8 0.8',f'shot {p}'],(430,430),timeout=160)
for n in ['shield-final-equipped','shield-final-model']:
 p=out/n;native.picture(p).save(p.with_suffix('.png'))
old=Path('previous-review')
sheet=Image.new('RGB',(900,870),'#eae4cf');d=ImageDraw.Draw(sheet)
for i,(lab,model,eq) in enumerate([('Selected B - before',old/'shield-b-model.png',old/'shield-b-equipped.png'),('Selected B - simpler',out/'shield-final-model.png',out/'shield-final-equipped.png')]):
 x=i*450;d.text((x+14,10),lab,font=font,fill='#17372c')
 im=Image.open(model).convert('RGBA');im=im.crop(im.getbbox());im.thumbnail((305,345));sheet.paste(im,(x+(450-im.width)//2,50+(345-im.height)//2),im)
 eq=Image.open(eq).convert('RGB').resize((450,450));sheet.paste(eq,(x,420))
 if i==1:
  ic=pic('datadir/=FG10.PCX');ic=ic.resize((94,94),Image.Resampling.NEAREST);sheet.paste(ic,(x+345,305),ic)
sheet.save(out/'Final-guardian-shield.jpg',quality=95)
native.run(root/'sfpreview',root/'datafile.sdf',['room CELLR003 WALLSET0 0 0 17 0 1 1 all',f'foresticons 0 {out}/inventory-original',f'foresticons 1 {out}/inventory-forest'],(900,640),timeout=180)
for n in ['inventory-original','inventory-forest']:
 p=out/n;native.picture(p).save(p.with_suffix('.png'))
