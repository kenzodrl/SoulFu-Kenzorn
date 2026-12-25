from sfpipe import native
from PIL import Image
from pathlib import Path
import json
root=Path('../stage/source-tree').resolve();out=Path('proof').resolve();out.mkdir(exist_ok=True)
meta=json.loads(Path('qa/desert-sand-spirit/motion.json').read_text())
sets=[('idle','stand',25),('glide','walk',48),('sand-gust','magic',25),('evade','special_0',32),('death','ko_begin',38)]
setup='slot 0 DSPIRIT DSPIRIT DSPIRIT DSPIRIT DSPIRIT 16777215'
cmd=[]
for label,act,yaw in sets:
 st=meta[act]['start'];n=meta[act]['frames'];cmd+=['clear',setup]
 for i in range(0,n,4):cmd += [f'frames {st+i} 0 0 0 0','measure']
 cmd += [f'aim {yaw} 13 .82']
 for i in range(0,n,2):cmd +=[f'frames {st+i} 0 0 0 0',f'shot {out}/{label}-{i:03}']
 if label=='death':cmd += [f"frames {meta['ko']['start']} 0 0 0 0",f'shot {out}/{label}-999']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(500,500),timeout=300)
def shot(stem):
 a=native.picture(stem).convert('RGBA');bg=Image.new('RGBA',a.size,(116,111,104,255));return Image.alpha_composite(bg,a).convert('RGB')
for label,act,yaw in sets:
 a=[shot(f.with_suffix('')) for f in sorted(out.glob(label+'-*.raw'))];dt=[34]*len(a)
 if label not in ('idle','glide'):dt[-1]=300
 a[0].save(out/(label+'.gif'),save_all=True,append_images=a[1:],duration=dt,loop=0)
native.run(root/'sfpreview',root/'datafile.sdf',['room DESBOSS1 WALLSET0 0 0 86 0 8 4 all',f'spiritstage {out}/stage'],(720,540),timeout=300)
a=[native.picture(f.with_suffix('')).convert('RGB') for f in sorted(out.glob('stage-*.raw'))]
a[0].save(out/'battle.gif',save_all=True,append_images=a[1:],duration=34,loop=0)
for i in [12,42,70,78,96,122,140]:
 if i<len(a):a[i].save(out/f'stage-{i:03}.png')
