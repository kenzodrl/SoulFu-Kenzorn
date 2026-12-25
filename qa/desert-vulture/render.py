from sfpipe import native
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
root=Path('../stage/source-tree').resolve();out=Path('proof').resolve();out.mkdir(exist_ok=True)
def neutral(stem):
 a=native.picture(stem).convert('RGBA')
 bg=Image.new('RGBA',a.size,(116,111,104,255))
 return Image.alpha_composite(bg,a).convert('RGB')
cmd=[]
for name,setup in [('vulture','slot 0 DVULTUR DVULTUR DVULTUR DVULTUR DVULTUR 16777215'),('bat','setup CBAT'),('wuff','setup CWUFF'),('dragon','setup CDRAGON')]:
 for a in ([0,42,90,180] if name=='vulture' else [42]):
  cmd += ['clear',setup,'frames 1 0 0 0 0','measure',f'aim {a} 17 .84',f'bounds {out}/{name}-{a}.txt',f'shot {out}/{name}-{a}']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(500,500),timeout=240)
for f in out.glob('*.raw'):neutral(f.with_suffix('')).save(f.with_suffix('.png'))
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',22);font2=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',17)
im=Image.new('RGB',(1200,420),(28,25,21));d=ImageDraw.Draw(im)
d.text((25,18),'SOULFU: KENZORN  |  DESERT VULTURE',font=font,fill='#f6e0ac')
d.text((25,52),'Native engine • original creatures compared at individually fitted camera zoom',font=font2,fill='#d8c9ad')
for i,(p,label) in enumerate([('vulture-42','NEW: Desert Vulture'),('bat-42','Original: Bat'),('wuff-42','Original: Wuff'),('dragon-42','Original: Dragon')]):
 img=Image.open(out/(p+'.png')).convert('RGB');img.thumbnail((290,290));x=i*300+(300-img.width)//2
 im.paste(img,(x,120));d.text((i*300+13,92),label,font=font2,fill='#fff0bd')
im.save(out/'comparison.png')
cmd=[]
for i,a in enumerate(range(0,360,15)):
 cmd+=['clear','slot 0 DVULTUR DVULTUR DVULTUR DVULTUR DVULTUR 16777215','frames 1 0 0 0 0','measure',f'aim {a} 17 .84',f'shot {out}/turn-{i:02d}']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(500,500),timeout=240)
frames=[neutral(f.with_suffix('')) for f in sorted(out.glob('turn-*.raw'))]
frames[0].save(out/'rotation.gif',save_all=True,append_images=frames[1:],duration=100,loop=0)
