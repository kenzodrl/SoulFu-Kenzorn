from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from sfpipe import native
root=Path('../forest-build/source-tree').resolve();out=Path('forest-review').resolve();out.mkdir(exist_ok=True)
names=['Thorn-Volley','Briar-Ring','Seed-Burst','Original-Ice-Sprite-Scale']
labels=['Thorn Volley','Briar Ring','Seed Burst','Original ice sprite - scale only']
cmd=['room CELLR003 WALLSET0 0 0 17 0 1 1 all']
for k in range(4):
 for t in range(24):cmd.append(f'forestmagic {k} {t} {out}/fx-{k}-{t:02d}')
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(520,420),timeout=480)
sheet=Image.new('RGB',(1040,4*225),'#eae4cf');d=ImageDraw.Draw(sheet);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',17)
for k,name in enumerate(names):
 frames=[native.picture(out/f'fx-{k}-{t:02d}').convert('RGB') for t in range(24)]
 frames[0].save(out/(name+'.gif'),save_all=True,append_images=frames[1:],duration=65,loop=0,disposal=2)
 for j,t in enumerate(([5,9,14,19] if k!=2 else [5,10,15,19])):
  im=frames[t].resize((260,210));sheet.paste(im,(260*j,225*k))
 d.text((9,225*k+207),labels[k],font=font,fill='#22372b')
sheet.save(out/'Magic-effects.jpg',quality=94)
