from sfpipe import native
from PIL import Image
from pathlib import Path
root=Path('../stage/source-tree').resolve();out=Path('proof').resolve();out.mkdir(exist_ok=True)
cmd=[]
clips=[('idle',1,30,2,45,.84),('run',31,28,2,31,.80),('bite',140,36,2,48,.76),('dodge',176,32,2,42,.76),('hurt',59,10,1,55,.8),('death',89,30,2,65,.70)]
for name,start,count,step,dur,zoom in clips:
 cmd+=['clear','slot 0 DFENNEC DFENNEC DFENNEC DFENNEC DFENNEC 16777215',f'frames {start} 0 0 0 0','measure',f'aim 65 16 {zoom}']
 for k in range(0,count,step):cmd += [f'frames {start+k} 0 0 0 0',f'shot {out}/{name}-{k:03d}']
for yaw in [0,42,90,180]:
 cmd+=['clear','slot 0 DFENNEC DFENNEC DFENNEC DFENNEC DFENNEC 16777215','frames 1 0 0 0 0','measure',f'aim {yaw} 17 .84',f'shot {out}/refined-{yaw}']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(500,500),timeout=450)
for yaw in [0,42,90,180]:native.picture(out/f'refined-{yaw}').save(out/f'refined-{yaw}.png')
for name,start,count,step,dur,z in clips:
 fs=[native.picture(q.with_suffix('')).convert('RGB')for q in sorted(out.glob(f'{name}-*.raw'))]
 if name in ['bite','dodge','hurt','death']:fs=fs+[fs[-1]]*5
 fs[0].save(out/(name+'.gif'),save_all=True,append_images=fs[1:],duration=dur,loop=0)
 fs[len(fs)//2].save(out/(name+'-middle.png'))
native.run(root/'sfpreview',root/'datafile.sdf',[f'room DESBOSS1 WALLSET0 0 0 17 128 0 0 all',f'fennecstage {out}/scene'],(530,350),timeout=450)
fs=[native.picture(q.with_suffix('')).convert('RGB')for q in sorted(out.glob('scene-*.raw'))];assert len(fs)==78
fs[38].save(out/'scene-bite.png');fs[55].save(out/'scene-dodge.png')
fs=[f.quantize(colors=96,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)for f in fs]
fs[0].save(out/'scene.gif',save_all=True,append_images=fs[1:],duration=33,loop=0,optimize=True)
