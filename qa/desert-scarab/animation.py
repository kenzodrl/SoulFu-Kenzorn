from sfpipe import native
from PIL import Image
from pathlib import Path
root=Path('../stage/source-tree').resolve();out=Path('proof').resolve();out.mkdir(exist_ok=True)
cmd=[]
clips=[('idle',1,24,2,45),('walk',25,32,2,34),('charge',138,56,2,44),('bite',194,28,2,46),('hurt',57,10,1,55),('death',87,30,2,60)]
for name,start,count,step,dur in clips:
 cmd+=['clear','slot 0 DSCARAB DSCARAB DSCARAB DSCARAB DSCARAB 16777215','frames 1 0 0 0 0','measure','aim 45 18 .74']
 for k in range(0,count,step):
  cmd += [f'frames {start+k} 0 0 0 0',f'shot {out}/{name}-{k:03d}']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(480,480),timeout=400)
for name,start,count,step,dur in clips:
 fs=[native.picture(q.with_suffix('')).convert('RGB') for q in sorted(out.glob(f'{name}-*.raw'))]
 if name in ['charge','bite','hurt','death']:fs=fs+[fs[-1]]*5
 fs[0].save(out/(name+'.gif'),save_all=True,append_images=fs[1:],duration=dur,loop=0)
 fs[0].save(out/(name+'-start.png'));fs[len(fs)//2].save(out/(name+'-middle.png'))
native.run(root/'sfpreview',root/'datafile.sdf',[f'room DESBOSS1 WALLSET0 0 0 17 128 0 0 all',f'scarabstage {out}/scene'],(510,340),timeout=400)
fs=[native.picture(q.with_suffix('')).convert('RGB') for q in sorted(out.glob('scene-*.raw'))]
assert len(fs)==60
fs[25].save(out/'scene-windup.png');fs[36].save(out/'scene-impact.png')
fs=[f.quantize(colors=96,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE) for f in fs]
fs[0].save(out/'scene.gif',save_all=True,append_images=fs[1:],duration=50,loop=0,optimize=True)
