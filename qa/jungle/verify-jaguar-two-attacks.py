from pathlib import Path
import hashlib,sys,json
from sfpipe import native,sdf,room_preview
from PIL import Image
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(exist_ok=True,parents=True)
src=sdf.open_source(root/'datafile.sdf')
assert hashlib.sha256(src.read('JSOVJAG.DDD')).hexdigest()=='960c373c57f7a72f2cef14ecd15afd3e936c483317b6726fd20b3a8d8843fbc5'
# Neck proof: compare only the exact approved old actor mesh with repaired seam, same pose/camera.
import subprocess
from sfpipe import patch
old=subprocess.check_output(['git','show','c085c07c7047b281f8c3e5b68f42d926e3366407:datadir/JSOVJAG.DDD'])
arc=out/'neck-old.sdf'
sdf.write_archive(patch.Overlay(src,{'JSOVJAG.DDD':old}),arc)
from sfpipe import ddd
import numpy as np
# The defect remains exactly black on white texture, proving contour geometry.
# Probe a local neckline contour isolation without changing skin positions, frames, or UVs.
m=ddd.decode(old,'approved');s=m.shapes[0];p=s.verts*m.unit
layer=s.layers[0];l1=s.layers[1]
sel=[]
for i,t in enumerate(layer.tris):
 v=p[t[:,0]];c=v.mean(0)
 if 600<=i<946 and abs(c[0])<1.30 and 1.4<c[1]<3.4 and 2.2<c[2]<3.75:
  sel.append(i)
assert len(sel)>20
selected=layer.tris[sel].copy();mask=np.ones(len(layer.tris),bool);mask[sel]=False
layer.tris=layer.tris[mask]
l1.tris=np.concatenate((l1.tris,selected)) if len(l1.tris) else selected
l1.flags=layer.flags|ddd.NO_LINE|ddd.NOCULL;l1.mode=layer.mode if hasattr(layer,'mode') else 1
fixed=ddd.encode(m);(out/'neck-candidate.DDD').write_bytes(fixed)
cand=out/'neck-candidate.sdf';sdf.write_archive(patch.Overlay(src,{'JSOVJAG.DDD':fixed}),cand)
print('Contour faces',len(sel),hashlib.sha256(fixed).hexdigest(),flush=True)
# Control with no silhouette pass to identify a backface issue.
m2=ddd.decode(old,'approved');m2.shapes[0].layers[0].flags|=ddd.NO_LINE
nol=out/'neck-nolines.sdf';sdf.write_archive(patch.Overlay(src,{'JSOVJAG.DDD':ddd.encode(m2)}),nol)
for tag,source,texture in [('before',arc,'JSOVJAT'),('after',cand,'JSOVJAT'),('nolines',nol,'JSOVJAT')]:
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
native.run(root/'sfpreview',src.path,[first,f'jagintrotest {out}/intro-report.txt'],(800,600))
print((out/'intro-report.txt').read_text(),flush=True)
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

# Actual trigger to native harmless introduction, no permanent room actor records.
orders=[first,f'jagintro 0 {out}/intro-000',f'jagintro 1 {out}/intro-001']
for i in range(2,37):orders.extend(['tick 4',f'jagintro 2 {out}/intro-{i:03d}'])
native.run(root/'sfpreview',src.path,orders,(960,720))
frames=[]
for i in range(37):
 stem=out/f'intro-{i:03d}';im=native.picture(stem).convert('RGB');frames.append(im);im.save(str(stem)+'.png')
frames[0].save(out/'intro.gif',save_all=True,append_images=frames[1:],duration=67,loop=0)
