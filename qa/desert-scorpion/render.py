from sfpipe import native
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import math
root=Path('../stage/source-tree').resolve()
out=Path('proof').resolve()
out.mkdir(exist_ok=True)
cmd=[]
for name,setup in [('scorpion','slot 0 DSCORP DSCORP DSCORP DSCORP DSCORP 16777215'),('tranch','setup CTRANCH'),('grubbug','setup CGRUBBUG'),('snake','setup CSNAKE')]:
    for a in ([0,42,90,180,270] if name=='scorpion' else [42]):
        cmd += ['clear',setup,'frames 1 0 0 0 0','measure',f'aim {a} 17 .81',f'bounds {out}/{name}-{a}.txt',f'shot {out}/{name}-{a}']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(500,500),timeout=240)
for f in out.glob('*.raw'):
    native.picture(f.with_suffix('')).save(f.with_suffix('.png'))
# A visual comparison based only on native screenshots, not concept art.
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',22)
font2=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',17)
im=Image.new('RGB',(1200,684),(32,28,23));d=ImageDraw.Draw(im)
d.text((25,19),'SOULFU: KENZORN  |  DESERT SCORPION',font=font,fill='#f6e0ac')
d.text((25,53),'Native engine • original creatures compared at individually fitted camera zoom',font=font2,fill='#d8c9ad')
for i,(p,label) in enumerate([('scorpion-42','NEW: Desert Scorpion'),('tranch-42','Original: Tranch'),('grubbug-42','Original: Grub Bug'),('snake-42','Original: Snake')]):
    img=Image.open(out/(p+'.png')).convert('RGB')
    img.thumbnail((290,500));x=i*300+(300-img.width)//2
    im.paste(img,(x,130));d.text((i*300+13,103),label,font=font2,fill='#fff0bd')
im.save(out/'comparison.png')
# Turntable rendered frame-by-frame using game renderer (visual, not movement animation).
cmd=[]
for i,a in enumerate(range(0,360,15)):
    cmd+=['clear','slot 0 DSCORP DSCORP DSCORP DSCORP DSCORP 16777215','frames 1 0 0 0 0','measure',f'aim {a} 17 .81',f'shot {out}/turn-{i:02d}']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(500,500),timeout=240)
frames=[native.picture(f.with_suffix('')).convert('RGB') for f in sorted(out.glob('turn-*.raw'))]
frames[0].save(out/'rotation.gif',save_all=True,append_images=frames[1:],duration=100,loop=0)
