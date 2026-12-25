from sfpipe import native
from pathlib import Path
from PIL import Image
import sys
b=int(sys.argv[1]);m=['DWEAVER','DTOMB'][b]
root=Path('../stage/source-tree').resolve();out=Path('proof').resolve()
def run(cmd,size):
 native.run(root/'sfpreview',root/'datafile.sdf',cmd,size,timeout=500)
def get(p):return native.picture(p)
cmd=[]
for i,y in enumerate([0,90,180,32]):
 p=out/f'view{i}';cmd+=['clear','slot 0 '+' '.join([m]*5)+' 16777215','frames 4 0 0 0 0','measure',f'aim {y} 11 .83',f'shot {p}']
run(cmd,(400,400))
for i in range(4):get(out/f'view{i}').save(out/f'view{i}.png')
for n in [1,2,4]:
 p=out/f'test{n}'
 run([f'room DESBOSS{b} WALLSET0 0 0 17 128 0 0 all',f'dunes {b} {n} {p}'],(420,328))
 get(str(p)+'-scale').save(out/f'scale{n}.png')
 if n!=1:
  for k in range(n):get(str(p)+f"-p{k}").save(out/f"camera{n}-{k}.png")
  continue
 for s,lab in enumerate(['Reveal','Scale','Move','Turn','Sweep','Circle','Vortex','Burst','Hurt','Stun','Combat','Death']):
  if s==1:continue
  if b and 4<=s<=7:lab=['Charge','Slam','Grasp','Relics'][s-4]
  frames=[get(q.with_suffix('')).convert('RGB') for q in sorted(out.glob(f'test1-{s}-*.raw'))]
  if s==10:frames[0].save(out/"Idle.gif",save_all=True,append_images=frames[1:6],duration=150,loop=0)
  frames[len(frames)//2].save(out/(lab+'.png'))
  frames[0].save(out/(lab+'.gif'),save_all=True,append_images=frames[1:],duration=150 if s==10 else 100,loop=0)
