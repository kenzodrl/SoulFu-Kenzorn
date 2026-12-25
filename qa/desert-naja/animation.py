from sfpipe import native
from PIL import Image
from pathlib import Path
root=Path('../stage/source-tree').resolve();out=Path('proof').resolve();out.mkdir(exist_ok=True)
cmd=[]
clips=[('idle',1,30,2,45,.82),('walk',31,36,2,36,.72),('bite',150,36,2,54,.72),('spit',186,44,2,44,.79),('hurt',67,10,1,55,.80),('death',97,32,2,65,.63)]
for name,start,count,step,dur,zoom in clips:
 cmd+=['clear','slot 0 DNAJA DNAJA DNAJA DNAJA DNAJA 16777215',f'frames {start} 0 0 0 0','measure',f'aim 46 13 {zoom}']
 for k in range(0,count,step):cmd += [f'frames {start+k} 0 0 0 0',f'shot {out}/{name}-{k:03d}']
cmd+=['clear','slot 0 DNAJA DNAJA DNAJA DNAJA DNAJA 16777215','frames 1 0 0 0 0','measure','aim 0 15 .90',f'shot {out}/chin-front','aim 42 15 .90',f'shot {out}/chin-angle']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(480,480),timeout=450)
for a in ['chin-front','chin-angle']:native.picture(out/a).save(out/(a+'.png'))
for name,start,count,step,dur,z in clips:
 fs=[native.picture(q.with_suffix('')).convert('RGB')for q in sorted(out.glob(f'{name}-*.raw'))]
 if name in ['bite','spit','hurt','death']:fs=fs+[fs[-1]]*5
 fs[0].save(out/(name+'.gif'),save_all=True,append_images=fs[1:],duration=dur,loop=0)
 fs[len(fs)//2].save(out/(name+'-middle.png'))
native.run(root/'sfpreview',root/'datafile.sdf',[f'room DESBOSS1 WALLSET0 0 0 17 128 0 0 all',f'najastage {out}/scene'],(530,350),timeout=450)
fs=[native.picture(q.with_suffix('')).convert('RGB') for q in sorted(out.glob('scene-*.raw'))];assert len(fs)==62
fs[27].save(out/'scene-spit.png');fs[48].save(out/'scene-bite.png')
fs=[f.quantize(colors=96,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE) for f in fs]
fs[0].save(out/'scene.gif',save_all=True,append_images=fs[1:],duration=50,loop=0,optimize=True)
