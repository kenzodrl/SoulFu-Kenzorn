from sfpipe import native
from PIL import Image
from pathlib import Path
import json
root=Path('../stage/source-tree').resolve();out=Path('proof').resolve();out.mkdir(exist_ok=True)
motion=json.loads(Path('qa/desert-antlion/motion.json').read_text())
sets=[('walk','walk',55),('bite','bash_right',35),('dig','special_0',50),('death','ko_begin',50)]
def shot(stem):
 a=native.picture(stem).convert('RGBA');bg=Image.new('RGBA',a.size,(116,111,104,255));return Image.alpha_composite(bg,a).convert('RGB')
cmd=[]
for label,act,yaw in sets:
 st=motion[act]['start'];n=motion[act]['frames']
 cmd+=['clear','slot 0 DANTLION DANTLION DANTLION DANTLION DANTLION 16777215']
 for i in range(0,n,4):cmd += [f'frames {st+i} 0 0 0 0','measure']
 cmd += [f'aim {yaw} 22 .84']
 for i in range(0,n,2):cmd +=[f'frames {st+i} 0 0 0 0',f'shot {out}/{label}-{i:03}']
 if label=='death':cmd += [f"frames {motion['ko']['start']} 0 0 0 0",f'shot {out}/{label}-999']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(500,500),timeout=300)
for label,act,yaw in sets:
 a=[shot(f.with_suffix(''))for f in sorted(out.glob(label+'-*.raw'))];durations=[38]*len(a)
 if label in ('bite','death'):durations[-1]=500
 a[0].save(out/(label+'.gif'),save_all=True,append_images=a[1:],duration=durations,loop=0)
native.run(root/'sfpreview',root/'datafile.sdf',['room DESBOSS1 WALLSET0 0 0 86 0 8 4 all',f'antlionstage {out}/stage'],(720,540),timeout=300)
a=[native.picture(f.with_suffix('')).convert('RGB')for f in sorted(out.glob('stage-*.raw'))]
a[0].save(out/'battle.gif',save_all=True,append_images=a[1:],duration=34,loop=0)
for i in [12,28,45,55,66,73,100]:
 if i<len(a):a[i].save(out/f'stage-{i:03}.png')
