"""Validate final exact six-point Jaguar micro-fix and actual native combat."""
from pathlib import Path
import sys,json,hashlib,subprocess
from sfpipe import ddd,native,sdf,patch,room_preview
import numpy as np
from PIL import Image,ImageDraw
from sovereign_joint_polish import build
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(exist_ok=True,parents=True)
src=sdf.open_source(root/'datafile.sdf')
old=subprocess.check_output(['git','show','1442bf9b0b6df69e47ad5034095b60395fe48e6d:datadir/JSOVJAG.DDD'])
new=src.read('JSOVJAG.DDD');generated,report=build(old)
assert generated==new and hashlib.sha256(new).hexdigest()=='5c02ef336e3a6b84e41096f06f9fb29d556d3a588cb8929b975446a843d871f1'
m=ddd.decode(old,'approved');n=ddd.decode(new,'polish');a,b=m.shapes[0],n.shapes[0]
expected=[352,366,475,478,479,480]
assert np.flatnonzero(np.any(a.verts!=b.verts,axis=1)).tolist()==expected
assert set(np.flatnonzero(a.weights!=b.weights)).issubset(expected)
assert np.array_equal(a.binds,b.binds) and np.array_equal(a.uvs,b.uvs) and np.array_equal(a.bone_joints,b.bone_joints)
assert all(x.mode==y.mode and x.flags==y.flags and x.alpha==y.alpha and np.array_equal(x.tris,y.tris) for x,y in zip(a.layers,b.layers))
assert len(m.frames)==len(n.frames)==330 and m.runs()==n.runs()
assert all(x.action==y.action and x.events==y.events and x.base==y.base and np.array_equal(x.joints,y.joints) and np.array_equal(x.fronts,y.fronts) and np.array_equal(x.offset,y.offset) for x,y in zip(m.frames,n.frames))
for path in ['JSOVJAT.PCX','CSOVJAG.SRC','CJAGGAT.SRC','CELTRAP.SRC']:
 assert Path('datadir',path).read_bytes()==subprocess.check_output(['git','show','1442bf9b0b6df69e47ad5034095b60395fe48e6d:datadir/'+path]),path
(out/'joint-report.json').write_text(json.dumps(dict(report,sha256=hashlib.sha256(new).hexdigest(),changed_vertices=expected,exact_frames=330),indent=2))
oldarc=out/'before.sdf';sdf.write_archive(patch.Overlay(src,{'JSOVJAG.DDD':old}),oldarc)
paths={'before':oldarc,'after':src.path}
def setup(f):return native.scene_of_pieces([{'part':'base','model':'JSOVJAG.DDD','textures':['JSOVJAT','JSOVJAT','-','-'],'colour':0xffffff}],(f,0,0,0,0))
for k,arc in paths.items():
 orders=[];stems=[]
 for f in [1,18,30,70,257,315,319,325]:
  for view,yaw,pitch in [('side',90,12),('arenaangle',100,25)]:
   stem=out/f'{k}-{f}-{view}';stems.append(stem)
   orders+=setup(f)+['measure',f'aim {yaw} {pitch} 1.0',f'shot {stem}']
 native.run(root/'sfpreview',arc,orders,(620,620))
 for stem in stems:
  im=native.picture(stem);bg=Image.new('RGB',im.size,(60,66,72));bg.paste(im,(0,0),im);bg.save(str(stem)+'.png')
first=room_preview.orders(src,'JUNGBOS0.SRF',out/'room',{},ticks=0)[0]
for k,arc in paths.items():
 orders=[first,f'jagscene 0 {out}/{k}-arena-0','tick 14',f'jagscene 2 {out}/{k}-arena-14','tick 4',f'jagscene 2 {out}/{k}-arena-18','tick 6',f'jagscene 2 {out}/{k}-arena-24']
 native.run(root/'sfpreview',arc,orders,(960,720))
 for t in (0,14,18,24):
  stem=out/f'{k}-arena-{t}';native.picture(stem).convert('RGB').save(str(stem)+'.png')
# Unmodified native preview fixture validates production DEX, hit timing and damage.
native.run(root/'sfpreview',src.path,[first,f'jagtest {out}/combat-report.txt'],(800,600))
print((out/'combat-report.txt').read_text(),flush=True)
# Native frames, same exact crop, side-by-side for inspection.
def board(name,paths,crop=None,size=(620,620)):
 im=Image.new('RGB',(size[0]*2,size[1]+30),(60,66,72));draw=ImageDraw.Draw(im)
 for j,p in enumerate(paths):
  part=Image.open(out/p)
  if crop:part=part.crop(crop)
  part=part.resize(size,Image.Resampling.LANCZOS);im.paste(part,(j*size[0],30))
  draw.text((j*size[0]+10,8),('Before' if j==0 else 'After'),fill='white')
 im.save(out/name)
board('neck-before-after-close.png',['before-arena-18.png','after-arena-18.png'],(475,240,660,345),(555,315))
board('paws-before-after.png',['before-1-side.png','after-1-side.png'],None,(500,500))
board('walk-before-after.png',['before-18-arenaangle.png','after-18-arenaangle.png'],None,(500,500))
