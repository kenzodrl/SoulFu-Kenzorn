from sfpipe import native
from PIL import Image, ImageDraw,ImageFont
from pathlib import Path
root=Path('../stage/source-tree').resolve();out=Path('proof').resolve();out.mkdir(exist_ok=True)
setup='slot 0 DSPIRIT DSPIRIT DSPIRIT DSPIRIT DSPIRIT 16777215'
def neutral(stem):
 a=native.picture(stem).convert('RGBA'); bg=Image.new('RGBA',a.size,(116,111,104,255))
 return Image.alpha_composite(bg,a).convert('RGB')
cmd=[]
for name,init in [('spirit',setup),('bat','setup CBAT'),('slime','setup CSLIME'),('zombi','byte 240 8\nsetup CZOMBI')]:
 for yaw in ([0,32,90,180] if name=='spirit' else [32]):
  cmd+=['clear',*init.splitlines(),'frames 1 0 0 0 0','measure',f'aim {yaw} 14 .82',f'bounds {out}/{name}-{yaw}.txt',f'shot {out}/{name}-{yaw}']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(500,500),timeout=240)
for f in out.glob('*.raw'):neutral(f.with_suffix('')).save(f.with_suffix('.png'))
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',25);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
im=Image.new('RGB',(1280,440),(35,31,26));d=ImageDraw.Draw(im)
d.text((20,14),'SOULFU: KENZORN | Sand Spirit',font=font,fill='#f5dcaf')
d.text((20,49),'Comparativo nativo de silhueta e arte (zoom individual)',font=small,fill='#e7d3b3')
for i,(p,name) in enumerate([('spirit-32','Sand Spirit'),('bat-32','Bat original'),('slime-32','Slime original'),('zombi-32','Zombi original')]):
 a=Image.open(out/(p+'.png'));a.thumbnail((310,310));im.paste(a,(i*320+5,105));d.text((i*320+12,82),name,font=small,fill='#fff0bd')
im.save(out/'comparison.png')
im=Image.new('RGB',(1280,376),(35,31,26));d=ImageDraw.Draw(im)
d.text((20,12),'Sand Spirit | Vistas nativas',font=font,fill='#ffe2af')
for i,(yaw,label) in enumerate(zip([0,32,90,180],['Frente','3/4','Lateral','Costas'])):
 a=Image.open(out/f'spirit-{yaw}.png');a.thumbnail((310,310));im.paste(a,(i*320+5,64));d.text((i*320+8,42),label,font=small,fill='#fff0bd')
im.save(out/'views.png')
cmd=[]
for i,yaw in enumerate(range(0,360,15)):
 cmd+=['clear',setup,'frames 1 0 0 0 0','measure',f'aim {yaw} 14 .82',f'shot {out}/turn-{i:02d}']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(400,400),timeout=240)
a=[neutral(f.with_suffix('')) for f in sorted(out.glob('turn-*.raw'))]
a[0].save(out/'rotation.gif',save_all=True,append_images=a[1:],duration=100,loop=0)
