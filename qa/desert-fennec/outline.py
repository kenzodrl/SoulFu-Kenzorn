from pathlib import Path
from sfpipe import native
from PIL import Image
root=Path('../stage/source-tree').resolve();out=Path('proof').resolve();out.mkdir(exist_ok=True)
cmd=[]
for a in [0,42,90,180]:
 cmd += ['clear','slot 0 DFENNEC DFENNEC DFENNEC DFENNEC DFENNEC 16777215','frames 1 0 0 0 0','measure',f'aim {a} 17 .84',f'shot {out}/refined-{a}']
for f in [35,42,156,189]:
 cmd += ['clear','slot 0 DFENNEC DFENNEC DFENNEC DFENNEC DFENNEC 16777215','frames 1 0 0 0 0','measure','aim 65 16 .80',f'frames {f} 0 0 0 0',f'shot {out}/pose-{f}']
# Original native Wuff retains its unmodified outline thickness.
cmd+=['clear','setup CWUFF','frames 1 0 0 0 0','measure','aim 42 17 .84',f'shot {out}/wuff']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(550,550),timeout=240)
for q in out.glob('*.raw'):native.picture(q.with_suffix('')).save(q.with_suffix('.png'))
native.run(root/'sfpreview',root/'datafile.sdf',[f'room DESBOSS1 WALLSET0 0 0 17 128 0 0 all',f'fennecstage {out}/scene'],(530,350),timeout=450)
fs=[native.picture(q.with_suffix('')).convert('RGB')for q in sorted(out.glob('scene-*.raw'))];assert len(fs)==78
fs[38].save(out/'scene-bite.png')
fs=[f.quantize(colors=96,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)for f in fs]
fs[0].save(out/'scene.gif',save_all=True,append_images=fs[1:],duration=33,loop=0,optimize=True)
