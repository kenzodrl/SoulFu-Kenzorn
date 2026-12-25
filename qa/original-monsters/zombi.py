from pathlib import Path
from sfpipe import native,ddd
from PIL import Image
import hashlib
root=Path('../stage/source-tree').resolve();out=Path('proof').resolve();out.mkdir(exist_ok=True)
cmd=[]
cases=[('headed',8,'KZZOMBD','KZZOMHD'),('headless',0,'KZZOMBD','ZOMBDCAP'),('ghoul',72,'ZOMBBODY','ZOMBHEAD'),('mummy',128,'MUMMY',None),('pharaoh',192,'MUMMY',None)]
for name,variant,body,head in cases:
 cmd+=['clear',f'byte 240 {variant}','setup CZOMBI','frames 1 0 0 0 0','measure','aim 32 12 .82',f'dump {out}/{name}.txt',f'shot {out}/{name}']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(500,500),timeout=240)
for name,variant,body,head in cases:
 lines=(out/(name+'.txt')).read_text().splitlines()
 slots={int(x.split()[1]):x.split()[2] for x in lines if x.startswith('part ')}
 assert slots.get(0)=='ZOMBANIM',slots
 assert slots.get(2)==body,slots
 if head: assert slots.get(6)==head,slots
 a=native.picture(out/name).convert('RGBA');bg=Image.new('RGBA',a.size,(116,111,104,255));Image.alpha_composite(bg,a).convert('RGB').save(out/(name+'.png'))
print('PASS normal Zombi headed/headless, original Ghoul/Mummy/Pharaoh and original ZOMBANIM')
cmd=['clear','byte 240 8','setup CZOMBI','point -2.5 -2.9 -.2','point 2.5 2.9 6.6','aim 90 10 .92']
for i in range(2,54,2):
 cmd += [f'frames {i} 0 0 0 0',f'shot {out}/walk-{i:02d}']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(420,420),timeout=240)
a=[]
for f in sorted(out.glob('walk-*.raw')):
 img=native.picture(f.with_suffix('')).convert('RGBA')
 a.append(Image.alpha_composite(Image.new('RGBA',img.size,(116,111,104,255)),img).convert('RGB'))
assert len(a)==26
a[0].save(out/'walk.gif',save_all=True,append_images=a[1:],duration=34,loop=0)
