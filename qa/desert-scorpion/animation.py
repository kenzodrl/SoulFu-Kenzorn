from sfpipe import native
from PIL import Image
from pathlib import Path
root=Path('../stage/source-tree').resolve()
out=Path('proof').resolve();out.mkdir(exist_ok=True)
cmd=[]
clips=[('idle',1,24,2,45),('walk',25,32,2,40),('pinch',138,34,2,50),('sting',172,40,2,50),('hurt',57,10,1,60),('death',87,30,2,65)]
for name,start,count,step,dur in clips:
 cmd+=['clear','slot 0 DSCORP DSCORP DSCORP DSCORP DSCORP 16777215','frames 1 0 0 0 0','measure','aim 60 20 .76']
 for k in range(0,count,step):
  cmd += [f'frames {start+k} 0 0 0 0',f'shot {out}/{name}-{k:03d}']
native.run(root/'sfpreview',root/'datafile.sdf',cmd,(460,460),timeout=400)
for name,start,count,step,dur in clips:
 fs=[native.picture(q.with_suffix('')).convert('RGB') for q in sorted(out.glob(f'{name}-*.raw'))]
 if name in ['pinch','sting','hurt','death']:fs=fs+[fs[-1]]*5
 fs[0].save(out/(name+'.gif'),save_all=True,append_images=fs[1:],duration=dur,loop=0)
 fs[0].save(out/(name+'-start.png'))
 fs[len(fs)//3].save(out/(name+'-middle.png'))
# Preview in the existing open desert arena, with native player scaled alongside.
native.run(root/'sfpreview',root/'datafile.sdf',[f'room DESBOSS1 WALLSET0 0 0 17 128 0 0 all',f'scorpstage {out}/scene'],(650,430),timeout=400)
fs=[native.picture(q.with_suffix('')).convert('RGB') for q in sorted(out.glob('scene-*.raw'))]
fs[0].save(out/'scene.gif',save_all=True,append_images=fs[1:],duration=68,loop=0)
fs[37].save(out/'scene-pinch.png')
fs[53].save(out/'scene-sting.png')
