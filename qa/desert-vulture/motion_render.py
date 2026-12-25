from sfpipe import native
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json
root=Path('../stage/source-tree').resolve();out=Path('proof').resolve();out.mkdir(exist_ok=True)
motion=json.loads(Path('qa/desert-vulture/motion.json').read_text())
sets=[('flight','walk',42),('dive','bash_right',55),('bite','thrust_right',55),('death','ko_begin',55)]
def shot(stem):
 a=native.picture(stem).convert('RGBA');bg=Image.new('RGBA',a.size,(116,111,104,255));return Image.alpha_composite(bg,a).convert('RGB')
cmd=[]
for label,act,yaw in sets:
 st=motion[act]['start'];n=motion[act]['frames']
 cmd+=['clear','slot 0 DVULTUR DVULTUR DVULTUR DVULTUR DVULTUR 16777215']
 for i in range(0,n,4):cmd += [f'frames {st+i} 0 0 0 0','measure']
 cmd += [f'aim {yaw} 17 .80']
 for i in range(0,n,2):cmd +=[f'frames {st+i} 0 0 0 0',f'shot {out}/{label}-{i:03}']
 if label=='death':
  cmd += ['frames 217 0 0 0 0',f'shot {out}/{label}-999']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(500,500),timeout=300)
for label,act,yaw in sets:
 a=[shot(f.with_suffix(''))for f in sorted(out.glob(label+'-*.raw'))]
 durations=[45]*len(a)
 if label=='death':durations[-1]=900
 if label in ('dive','bite'):durations[-1]=350
 a[0].save(out/(label+'.gif'),save_all=True,append_images=a[1:],duration=durations,loop=0)
# native room character demonstration, not AI/damage.
native.run(root/'sfpreview',root/'datafile.sdf',['room DESBOSS1 WALLSET0 0 0 86 0 8 4 all',f'vulturestage {out}/stage'],(720,540),timeout=300)
files=sorted(out.glob('stage-*.raw'))
a=[native.picture(f.with_suffix('')).convert('RGB')for f in files]
a[0].save(out/'battle.gif',save_all=True,append_images=a[1:],duration=45,loop=0)
for i in [34,46,54,64,100]:
 if i<len(a):a[i].save(out/f'stage-{i:03}.png')
