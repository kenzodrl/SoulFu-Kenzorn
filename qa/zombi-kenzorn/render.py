from sfpipe import native
from pathlib import Path
from PIL import Image, ImageDraw,ImageFont
root=Path('../stage/source-tree').resolve();out=Path('proof').resolve();out.mkdir(exist_ok=True)
new='slot 0 KZZOMBI KZZOMBI KZZOMBI KZZOMBI KZZOMBI 16777215'
old='byte 240 8\nsetup CZOMBI'
mummy='slot 0 DMUMMY DMUMMY DMUMMY DMUMMY DMUMMY 16777215'
def neutral(stem):
 saved=stem.with_suffix('.png')
 if saved.exists(): return Image.open(saved).convert('RGB')
 a=native.picture(stem).convert('RGBA');bg=Image.new('RGBA',a.size,(116,111,104,255));a=Image.alpha_composite(bg,a).convert('RGB');a.save(saved);return a
cmd=[]
for name,setup in [('new',new),('old',old),('mummy',mummy)]:
 for yaw in [0,32,90,180]:
  cmd+=['clear',*setup.splitlines(),'frames 1 0 0 0 0','measure',f'bounds {out}/{name}-{yaw}.txt','forget','point -2 -2 -.1','point 2 2 6.2',f'aim {yaw} 12 .98',f'shot {out}/{name}-{yaw}']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(800,800),timeout=240)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',25);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
def panel(name,yaw,w=350,h=390):
 a=neutral(out/f'{name}-{yaw}');W,H=a.size;a=a.crop((int(.20*W),int(.12*H),int(.80*W),int(.86*H)));a.thumbnail((w,h));return a
im=Image.new('RGB',(1140,490),(35,31,26));d=ImageDraw.Draw(im)
d.text((22,14),'SOULFU: KENZORN | Zombi original revisitado',font=font,fill='#ffe2af')
d.text((22,53),'Captura do motor nativo • mesma câmera e escala',font=small,fill='#f3ddb5')
for i,(p,name) in enumerate([('old','Original de 2007'),('new','Proposta Kenzorn'),('mummy','Múmia do deserto')]):
 a=panel(p,32,365,390);x=i*380+(380-a.width)//2;im.paste(a,(x,91));d.text((i*380+18,465),name,font=small,fill='#fff0bd')
im.save(out/'comparison.png')
im=Image.new('RGB',(1360,455),(35,31,26));d=ImageDraw.Draw(im);d.text((20,12),'Zombi Kenzorn | Vistas nativas',font=font,fill='#ffe2af')
for i,(ang,label) in enumerate(zip([0,32,90,180],['Frente','3/4','Lateral','Costas'])):
 a=panel('new',ang,320,390);im.paste(a,(i*340+(340-a.width)//2,60));d.text((i*340+12,42),label,font=small,fill='#fff0bd')
im.save(out/'views.png')
cmd=[]
for i,a in enumerate(range(0,360,15)):
 cmd+=['clear',new,'frames 1 0 0 0 0','measure',f'aim {a} 12 .83',f'shot {out}/turn-{i:02d}']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(400,400),timeout=240)
a=[neutral(f.with_suffix('')) for f in sorted(out.glob('turn-*.raw'))]
a[0].save(out/'rotation.gif',save_all=True,append_images=a[1:],duration=100,loop=0)
