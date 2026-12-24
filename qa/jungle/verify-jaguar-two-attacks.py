from pathlib import Path
import hashlib,sys,json
from sfpipe import native,sdf,room_preview
from PIL import Image
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(exist_ok=True,parents=True)
src=sdf.open_source(root/'datafile.sdf')
assert hashlib.sha256(src.read('JSOVJAG.DDD')).hexdigest()=='fc5d8ceed04341934a9e29fb8a91c22a830a19ba1114ac55509539f6e42f41b5'
# Neck proof: compare only the exact approved old actor mesh with repaired seam, same pose/camera.
import subprocess
from sfpipe import patch
old=subprocess.check_output(['git','show','c085c07c7047b281f8c3e5b68f42d926e3366407:datadir/JSOVJAG.DDD'])
arc=out/'neck-old.sdf'
sdf.write_archive(patch.Overlay(src,{'JSOVJAG.DDD':old}),arc)
from sfpipe import ddd
import numpy as np
m=ddd.decode(old,'approved');new=ddd.decode(src.read('JSOVJAG.DDD'),'repaired')
s=m.shapes[0];n=new.shapes[0]
assert np.flatnonzero(np.any(s.verts!=n.verts,axis=1)).tolist()==[373,376,406,407,408,410,411,412,443,444,465,466,467,468,469,470,471,472,473,474]
assert np.array_equal(s.uvs,n.uvs[:len(s.uvs)]) and np.array_equal(s.binds,n.binds) and np.array_equal(s.weights,n.weights)
assert m.runs()==new.runs() and all(np.array_equal(a.joints,b.joints) and np.array_equal(a.fronts,b.fronts) and a.events==b.events and np.array_equal(a.offset,b.offset) for a,b in zip(m.frames,new.frames))
assert n.layers[1].flags & ddd.NO_LINE and n.layers[1].flags & ddd.NOCULL and len(n.layers[1].tris)==129 and n.triangles==1613
for tag,source,texture in [('before',arc,'JSOVJAT'),('after',src.path,'JSOVJAT')]:
 orders=[];stems=[]
 for frame in (1,257,272):
  for name,yaw in [('profile',90),('threequarter',35)]:
   stem=out/f'neck-{tag}-{frame}-{name}';stems.append(stem)
   orders+=native.scene_of_pieces([{'part':'base','model':'JSOVJAG.DDD','textures':[texture,texture,'-','-'],'colour':0xffffff}],(frame,0,0,0,0))
   orders+=['measure',f'aim {yaw} 12 1.0',f'shot {stem}']
   if frame==257 and name=='threequarter':orders+=[f'dump {stem}.txt']
 native.run(root/'sfpreview',source,orders,(640,640))
 for stem in stems:
  im=native.picture(stem);bg=Image.new('RGB',im.size,(60,66,72));bg.paste(im,(0,0),im);bg.save(str(stem)+'.png')

first=room_preview.orders(src,'JUNGBOS0.SRF',out/'room',{},ticks=0)[0]
native.run(root/'sfpreview',src.path,[first,f'jagtest {out}/combat-report.txt'],(800,600))
print((out/'combat-report.txt').read_text(),flush=True)
for name,mode,interval,count in [('bite',0,2,20),('pounce',1,4,33)]:
 orders=[first,f'jagscene {mode} {out}/{name}-000']
 for i in range(1,count):
  orders.extend([f'tick {interval}',f'jagscene 2 {out}/{name}-{i:03d}'])
 native.run(root/'sfpreview',src.path,orders,(960,720))
 frames=[]
 for i in range(count):
  stem=out/f'{name}-{i:03d}'
  im=native.picture(stem).convert('RGB');frames.append(im);im.save(str(stem)+'.png')
 frames[0].save(out/f'{name}.gif',save_all=True,append_images=frames[1:],duration=round(interval*1000/60),loop=0)

native.run(root/'sfpreview',src.path,[first,f'jagintrotest {out}/intro-report.txt'],(800,600))
print((out/'intro-report.txt').read_text(),flush=True)

# Actual trigger to native harmless introduction, no permanent room actor records.
orders=[first,f'jagintro 0 {out}/intro-000',f'jagintro 1 {out}/intro-001']
for i in range(2,37):
 orders.extend(['tick 4',f'jagintro 2 {out}/intro-{i:03d}'])
 if i in (8,23,29):orders.append(f'jagintroclose {out}/intro-close-{i:03d}')
native.run(root/'sfpreview',src.path,orders,(960,720))
frames=[]
for i in range(37):
 stem=out/f'intro-{i:03d}';im=native.picture(stem).convert('RGB');frames.append(im);im.save(str(stem)+'.png')
frames[0].save(out/'intro.gif',save_all=True,append_images=frames[1:],duration=67,loop=0)
for i in (8,23,29):
 stem=out/f'intro-close-{i:03d}';native.picture(stem).convert('RGB').save(str(stem)+'.png')
