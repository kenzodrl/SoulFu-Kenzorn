from sfpipe import native
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import numpy as np
root=Path('../stage/source-tree').resolve();out=Path('proof').resolve();out.mkdir(exist_ok=True)
base=['byte 240 8','setup CZOMBI']
new=base+['slot 2 KZ3BODY KZ3BODY KZ3BODY KZ3BODY KZ3BODY 16777215','slot 6 KZ4HEAD KZ4FACE KZ3PAL KZ3PAL KZ3PAL 16777215']
def neutral(stem):
 a=stem.with_suffix('.png')
 if a.exists():return Image.open(a).convert('RGB')
 p=native.picture(stem).convert('RGBA');b=Image.new('RGBA',p.size,(116,111,104,255));p=Image.alpha_composite(b,p).convert('RGB');p.save(a);return p
cmd=[]
for name,setup in [('old',base),('new',new)]:
 for yaw in [0,32,90,180,328]:
  cmd+=['clear',*setup,'frames 1 0 0 0 0','measure',f'bounds {out}/{name}-{yaw}.txt','forget','point -2.2 -2.2 -.12','point 2.2 2.2 6.4',f'aim {yaw} 12 .95',f'shot {out}/{name}-{yaw}']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(780,780),timeout=240)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',27);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
def sheet(cases,title,filename):
 ims=[neutral(out/f'{n}-{a}') for n,a,label in cases];bb=[]
 for im in ims:
  pix=np.asarray(im,dtype=np.int16);y,x=np.where(np.max(abs(pix-np.array([116,111,104])),axis=2)>12);bb.append((x.min(),y.min(),x.max(),y.max()))
 W,H=ims[0].size;l=max(0,min(b[0] for b in bb)-12);t=max(0,min(b[1] for b in bb)-12);r=min(W,max(b[2] for b in bb)+13);b=min(H,max(b[3] for b in bb)+13)
 w=330;h=465;c=Image.new('RGB',(w*len(ims),h),(35,31,26));d=ImageDraw.Draw(c);d.text((16,13),title,font=font,fill='#ffe2af')
 for i,(a,(_,_,label)) in enumerate(zip(ims,cases)):
  a=a.crop((l,t,r,b));a.thumbnail((w-10,h-90));c.paste(a,(i*w+(w-a.width)//2,50));d.text((i*w+10,h-30),label,font=small,fill='#ffe2af')
 c.save(out/filename)
sheet([('old',32,'Original'),('new',32,'Kenzorn'),('old',328,'Original'),('new',328,'Remaster')],'Zumbi Kenzorn: redesign com rig original','comparison.png')
sheet([('new',0,'Frente'),('new',32,'3/4'),('new',90,'Lateral'),('new',180,'Costas')],'Zumbi Kenzorn | 4 vistas nativas','views.png')
# Use exactly ZOMBANIM.DDD frames 2..53, no retimed or regenerated motion.
cmd=[]
for name,setup in [('old',base),('new',new)]:
 cmd+=['clear',*setup,'point -2.5 -2.9 -.2','point 2.5 2.9 6.6','aim 90 10 .92']
 for i in range(2,54,2):cmd += [f'frames {i} 0 0 0 0',f'shot {out}/walk-{name}-{i:02d}']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(460,460),timeout=240)
ims=[]
for i in range(2,54,2):
 a=neutral(out/f'walk-old-{i:02d}');b=neutral(out/f'walk-new-{i:02d}');w,h=a.size
 c=Image.new('RGB',(w*2,h+55),(35,31,26));c.paste(a,(0,45));c.paste(b,(w,45));d=ImageDraw.Draw(c)
 d.text((12,10),'Original',font=small,fill='#ffe2af');d.text((w+12,10),'Kenzorn - mesma animacao',font=small,fill='#ffe2af')
 ims.append(c)
ims[0].save(out/'walk-comparison.gif',save_all=True,append_images=ims[1:],duration=34,loop=0)

# Sculpt close-up: preserve identical body bone frame; hide the chest so the native head can fill the image.
cmd=[]
for name,head_model,face in [('flat','KZ3HEAD','KZ3FACE'),('sculpt','KZ4HEAD','KZ4FACE')]:
 for yaw in [0,32,90,328]:
  cmd+=['clear','slot 0 ZOMBANIM WHITE WHITE WHITE WHITE 16777215',f'slot 6 {head_model} {face} KZ3PAL KZ3PAL KZ3PAL 16777215','frames 1 0 0 0 0','measure',f'aim {yaw} 10 .83',f'shot {out}/head-{name}-{yaw}']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(500,500),timeout=240)
im=Image.new('RGB',(1440,830),(35,31,26));d=ImageDraw.Draw(im)
d.text((20,12),'Zumbi Kenzorn | rosto anterior e rosto esculpido',font=font,fill='#ffe2af')
for row,name in enumerate(['flat','sculpt']):
 for col,yaw in enumerate([0,32,90,328]):
  a=neutral(out/f'head-{name}-{yaw}');a.thumbnail((345,345));im.paste(a,(col*360+7,65+row*382))
  d.text((col*360+9,43+row*382),('Anterior' if row==0 else 'Esculpido')+f' | {yaw}°',font=small,fill='#ffe2af')
im.save(out/'face-compare.png')
