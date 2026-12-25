from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from sfpipe import native
root=Path('../forest-build/source-tree').resolve();out=Path('forest-review').resolve()
old=Path('previous-review')
native.run(root/'sfpreview',root/'datafile.sdf',['room CELLR003 WALLSET0 0 0 17 0 1 1 all',f'fgear 39 {out}/shield-a-equipped',f'fgear 49 {out}/shield-b-equipped'],(500,500),timeout=160)
cmd=[]
for name,model in [('a','FHSHLD'),('b','FHSALT')]:
 p=out/f'shield-{name}-model'
 cmd+=['clear',f'slot 0 {model} '+(' '.join([model]*4))+' 16777215','frames 0 0 0 0 0','measure','aim 180 8 0.8',f'shot {p}']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(430,430),timeout=160)
for n in ['shield-a-equipped','shield-b-equipped','shield-a-model','shield-b-model']:
 p=out/n;native.picture(p).save(p.with_suffix('.png'))
sheet=Image.new('RGB',(1200,795),'#eae4cf');d=ImageDraw.Draw(sheet);bold=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',22);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
for i,(title,model,equip,icon) in enumerate([
 ('Before',old/'model-7-1.png',old/'weapon-39.png',None),
 ('A - Carved bark leaf',out/'shield-a-model.png',out/'shield-a-equipped.png','datadir/=FG10.PCX'),
 ('B - Ancient stone & roots',out/'shield-b-model.png',out/'shield-b-equipped.png','datadir/=FGALT.PCX')]):
 x=i*400;d.text((x+12,10),title,font=bold,fill='#17372c')
 im=Image.open(model).convert('RGBA');im=im.crop(im.getbbox());im.thumbnail((285,325));sheet.paste(im,(x+(400-im.width)//2,50+(325-im.height)//2),im)
 eq=Image.open(equip).convert('RGB');eq.thumbnail((400,400));sheet.paste(eq,(x,380))
 if icon:
  pic=Image.open(icon).convert('RGBA');pic.putdata([(r,g,b,0 if (r,g,b)==(255,0,255) else 255) for r,g,b,a in pic.getdata()]);pic=pic.resize((76,76),Image.Resampling.NEAREST);sheet.paste(pic,(x+318,281),pic)
sheet.save(out/'Guardian-Shield-options.jpg',quality=96)
