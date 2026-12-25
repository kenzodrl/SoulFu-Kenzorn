"""Native comparison of the exact old bite and newly appended 28-frame bite."""
from pathlib import Path
import sys,hashlib,subprocess,itertools
from sfpipe import ddd,native,sdf,room_preview
import numpy as np
from PIL import Image,ImageDraw
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(exist_ok=True,parents=True)
src=sdf.open_source(root/'datafile.sdf')
raw=src.read('JSOVJAG.DDD')
base=subprocess.check_output(['git','show','6b3c146ddb318130bdf0d32ce5db1fe4e6eb2c5a:datadir/JSOVJAG.DDD'])
assert hashlib.sha256(raw).hexdigest()=='dbd8b657b7646fe4772d183bf320cb8084f0e9f52d092675034c669e6b695fd7'
old=ddd.decode(base,'approved');new=ddd.decode(raw,'new bite')
a,b=old.shapes[0],new.shapes[0]
assert np.array_equal(a.verts,b.verts) and np.array_equal(a.uvs,b.uvs) and np.array_equal(a.binds,b.binds) and np.array_equal(a.weights,b.weights)
assert all(np.array_equal(x.tris,y.tris) and x.flags==y.flags for x,y in zip(a.layers,b.layers))
assert len(old.frames)==302 and len(new.frames)==330 and new.runs()[-1]==(14,302,28)
assert all(x.action==y.action and x.events==y.events and np.array_equal(x.joints,y.joints) and np.array_equal(x.fronts,y.fronts) and np.array_equal(x.offset,y.offset) for x,y in zip(old.frames,new.frames))
assert src.read('JSOVJAT.PCX')==subprocess.check_output(['git','show','6b3c146ddb318130bdf0d32ce5db1fe4e6eb2c5a:datadir/JSOVJAT.PCX'])
def setup(f):
 return native.scene_of_pieces([{'part':'base','model':'JSOVJAG.DDD','textures':['JSOVJAT','JSOVJAT','-','-'],'colour':0xffffff}],(f,0,0,0,0))
times=list(range(0,36,2))
seq={'before':[101+t if t<7 else 1 for t in times],'after':[302+t if t<28 else 1 for t in times]}
frames=sorted(set(sum(seq.values(),[])))
orders=[]
for f in frames:orders+=setup(f)+['measure',f'bounds {out}/b-{f}.txt']
native.run(root/'sfpreview',src.path,orders,(300,300))
bb=[np.loadtxt(out/f'b-{f}.txt').reshape(2,3)for f in frames]
lo=np.min([x[0]for x in bb],axis=0);hi=np.max([x[1]for x in bb],axis=0)
pts=[f'point {x:.5f} {y:.5f} {z:.5f}'for x,y,z in itertools.product((lo[0],hi[0]),(lo[1],hi[1]),(lo[2],hi[2]))]
for name,yaw in [('threequarter',35),('side',90)]:
 orders=[]
 for f in frames:orders+=setup(f)+['measure']+pts+[f'aim {yaw} 12 1.20',f'shot {out}/{name}-{f}']
 native.run(root/'sfpreview',src.path,orders,(420,420))
 original={}
 for f in frames:original[f]=native.picture(out/f'{name}-{f}')
 pictures=[]
 for k,t in enumerate(times):
  board=Image.new('RGB',(840,462),(60,66,72));d=ImageDraw.Draw(board)
  for j,key in enumerate(('before','after')):
   im=original[seq[key][k]];board.paste(im,(j*420,24),im)
  d.text((8,6),'Previous 7-tick bite',fill='white');d.text((428,6),'New 28-tick bite',fill='white')
  d.text((8,446),f'Native tick {t:02d} | new contact 14',fill='white')
  pictures.append(board)
 pictures[0].save(out/f'bite-before-after-{name}.gif',save_all=True,append_images=pictures[1:],duration=33,loop=0)
 for t in (0,4,10,14,18,26):
  pictures[t//2].save(out/f'bite-{name}-tick-{t:02d}.png')
first=room_preview.orders(src,'JUNGBOS0.SRF',out/'room',{},ticks=0)[0]
native.run(root/'sfpreview',src.path,[first,f'jagtest {out}/combat-report.txt'],(800,600))
print((out/'combat-report.txt').read_text(),flush=True)
# Real arena actor uses the appended action and actual script contact timing.
orders=[first,f'jagscene 0 {out}/arena-bite-000']
for i in range(1,25):orders.extend(['tick 2',f'jagscene 2 {out}/arena-bite-{i:03d}'])
native.run(root/'sfpreview',src.path,orders,(960,720))
pics=[]
for i in range(25):
 stem=out/f'arena-bite-{i:03d}';im=native.picture(stem).convert('RGB');pics.append(im)
 if i in (1,5,7,9,12):im.save(str(stem)+'.png')
pics[0].save(out/'arena-bite.gif',save_all=True,append_images=pics[1:],duration=33,loop=0)
