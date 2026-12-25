from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from sfpipe import native
import json
root=Path('../stage/source-tree').resolve()
out=Path('proof').resolve();out.mkdir(exist_ok=True)
cases=[('mummy','slot 0 DMUMMY DMUMMY DMUMMY DMUMMY DMUMMY 16777215'),('zombi','byte 240 8\nsetup CZOMBI'),('oldmummy','byte 240 128\nsetup CZOMBI'),('player','setup CPLAYER')]
cmd=[]
for name,setup in cases:
 cmd+=['clear',*setup.splitlines(),'frames 1 0 0 0 0','measure',f'bounds {out}/{name}.txt']
 # Fixed camera calibration box (same zoom and target for all models).
 cmd+=['forget','point -3 -3 0','point 3 3 7','aim 32 7 .82',f'shot {out}/{name}']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(1000,1000),timeout=240)
heights={}
for name,_ in cases:
 low,high=[list(map(float,l.split())) for l in (out/(name+'.txt')).read_text().splitlines()]
 heights[name]={'low':low,'high':high,'height':high[2]-low[2]}
assert abs(heights['mummy']['height']-heights['zombi']['height']) < .015, heights
(out/'scale.json').write_text(json.dumps(heights,indent=2))
(out/'scale.txt').write_text(json.dumps(heights,indent=2))
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',25)
small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',19)
im=Image.new('RGB',(1320,535),(35,31,26));d=ImageDraw.Draw(im);d.text((22,12),'KENZORN | Comparativo na mesma escala',font=font,fill='#f6e0ac')
for i,(name,label) in enumerate(zip([x[0] for x in cases],['Mumia do deserto','Zumbi original','Mumia original','Jogador'])):
 a=native.picture(out/name).convert('RGBA'); bg=Image.new('RGBA',a.size,(116,111,104,255)); a=Image.alpha_composite(bg,a).convert('RGB')
 w,h=a.size; a=a.crop((int(.20*w),int(.16*h),int(.80*w),int(.87*h)));a.thumbnail((330,390));im.paste(a,(i*330+(330-a.width)//2,65));d.text((i*330+12,465),label,font=small,fill='#fff0bd');d.text((i*330+12,492),f"Altura: {heights[name]['height']:.2f}",font=small,fill='#fff0bd')
im.save(out/'scale.png')
