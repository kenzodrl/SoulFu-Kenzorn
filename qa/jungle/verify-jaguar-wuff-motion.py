"""Native pose proofs and synchronized visual Wuff-boss reference animations.
No simulation, scripts, AI or gameplay: exact frame selection in sfpreview.
"""
from pathlib import Path
import hashlib,itertools,json,sys
import numpy as np
from PIL import Image,ImageDraw
from sfpipe import ddd,sdf,native,patch
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
base_arc=root/'datafile.sdf';base=sdf.open_source(base_arc);new_arc=Path('wuff-motion-overlay.sdf').resolve();assets=Path('motion-assets')
sdf.write_archive(patch.Overlay(base,{'JSOVJAG.DDD':(assets/'JSOVJAG.DDD').read_bytes()}),new_arc)
src=sdf.open_source(new_arc)
old=ddd.decode(base.read('JSOVJAG.DDD'),'approved');m=ddd.decode(src.read('JSOVJAG.DDD'),'retargeted');w=ddd.decode(base.read('WUFFANIM.DDD'),'original Wuff')
assert np.array_equal(old.shapes[0].verts,m.shapes[0].verts) and np.array_equal(old.shapes[0].uvs,m.shapes[0].uvs)
assert all(np.array_equal(a.tris,b.tris) and a.flags==b.flags for a,b in zip(old.shapes[0].layers,m.shapes[0].layers))
assert m.runs()==w.runs() and all(a.events==b.events and np.array_equal(a.offset,b.offset)for a,b in zip(m.frames,w.frames))
assert src.read('JSOVJAT.PCX')==base.read('JSOVJAT.PCX')
def jaguar(f):
 return native.scene_of_pieces([{'part':'base','model':'JSOVJAG.DDD','textures':['JSOVJAT','JSOVJAT','-','-'],'colour':0xffffff}],(f,0,0,0,0))
def wuff(f,subtype=200):
 # Hot Dog (subtype3 + two-head bit) and Dire Wuff (subtype1) share
 # original WUFFANIM, but use their true ModelSetup including skin and eyes.
 return ['clear','byte 78 3',f'byte 240 {subtype}','setup CWUFF',native.frame_order((f,0,0,0,0))]
native.run(root/'sfpreview',base_arc,jaguar(0)+[f'dump {out}/approved-bind.txt'],(320,320))
native.run(root/'sfpreview',new_arc,jaguar(1)+[f'dump {out}/new-stand.txt'],(320,320))
a=native.read_dump(out/'approved-bind.txt')[0]['vertices'];b=native.read_dump(out/'new-stand.txt')[0]['vertices']
assert a.shape==b.shape
err=np.linalg.norm(a-b,axis=1);print('Native rest vertex error',float(err.max()),float(err.mean()))
assert float(err.max())<.045 and float(err.mean())<.008,'retarget changed approved native rest'
# Each native sequence uses the very same source frames, no invented attacks.
# Frames sampled at 2-3 ticks; GIF duration carries actual sample interval.
clips=[
 ('walk',list(range(2,38,2)),90,10,200,'Hot Dog | native walk'),
 ('pounce',list(range(38,57,2))+[57]+list(range(66,101,2)),35,12,200,'Hot Dog | crouch and leap'),
 ('breath-pose',list(range(101,116)),35,12,200,'Hot Dog | breath animation (no effects)'),
 ('howl',list(range(242,302,3)),35,12,64,'Dire Wuff | native howl'),
 ('damage',list(range(116,144,2)),35,12,200,'Hot Dog | native stun'),
 ('knockout',list(range(144,242,3)),90,9,200,'Hot Dog | native KO sequence')]
def bounds_file(path):
 b=np.loadtxt(path).reshape(2,3);assert np.all(np.isfinite(b));return b
def points(bounds):
 lo=np.min([x[0]for x in bounds],axis=0)-.15;hi=np.max([x[1]for x in bounds],axis=0)+.15
 return [f'point {x:.5f} {y:.5f} {z:.5f}'for x,y,z in itertools.product((lo[0],hi[0]),(lo[1],hi[1]),(lo[2],hi[2]))]
report={'max_native_rest_error':float(err.max()),'mean_rest_error':float(err.mean()),'actions':[]}
# Bound and render independently fit at identical yaw/pitch and identical
# exact native frame number. No relative enlargement within a clip.
for name,frames,yaw,pitch,subtype,label in clips:
 print(name,len(frames),flush=True);path=out/name;path.mkdir(exist_ok=True)
 entries=[('jaguar',jaguar),('reference',lambda f:wuff(f,subtype))]
 all_bounds={}
 for key,setup in entries:
  orders=[]
  for f in frames:
   orders+=setup(f)+['measure',f'bounds {path}/{key}-{f}.txt']
  native.run(root/'sfpreview',new_arc,orders,(300,300),timeout=600)
  all_bounds[key]=[bounds_file(path/f'{key}-{f}.txt')for f in frames]
 for key,bounds in all_bounds.items():
  for f,b in zip(frames,bounds):
   assert np.ptp(b,axis=0).max()<(23 if key=='jaguar' else 15),(name,key,f,b)
 orders=[]
 for key,setup in entries:
  pts=points(all_bounds[key])
  for f in frames:orders+=setup(f)+['measure']+pts+[f'aim {yaw} {pitch} 1',f'shot {path}/{key}-{f}']
 native.run(root/'sfpreview',new_arc,orders,(340,340),timeout=900)
 pics=[]
 for i,f in enumerate(frames):
  board=Image.new('RGB',(680,382),(60,66,72));d=ImageDraw.Draw(board)
  for k,key in enumerate(('jaguar','reference')):
   im=native.picture(path/f'{key}-{f}');assert im.getchannel('A').getbbox(),(name,key,f)
   board.paste(im,(340*k,26),im)
  d.text((8,8),'Sovereign Jaguar | retargeted Wuff rig',fill='white')
  d.text((348,8),label,fill='white')
  d.text((8,366),'Original WUFFANIM frame '+str(f)+' | synchronized independently framed poses',fill='white')
  pics.append(board)
 # Preserve sampling cadence within each native action; pounce skip of block
 # release is intentional authored sequence transition and not a time delay.
 duration=[max(30,min(60,round((frames[i+1]-f)*1000/60/10)*10)) if i<len(frames)-1 else 35 for i,f in enumerate(frames)]
 pics[0].save(out/f'{name}-native.gif',save_all=True,append_images=pics[1:],duration=duration,loop=0,disposal=2,optimize=False)
 # Contact sheets facilitate direct inspection without relying on GIF.
 idx=sorted(set([0,len(pics)//4,len(pics)//2,len(pics)*3//4,len(pics)-1]))
 sheet=Image.new('RGB',(680,382*len(idx)),(60,66,72))
 for j,k in enumerate(idx):sheet.paste(pics[k],(0,j*382))
 sheet.save(out/f'{name}-native-poses.png')
 for p in path.glob('*.txt'):p.unlink()
 path.rmdir()
 report['actions'].append(dict(name=name,frames=frames,reference=label,pose_bounds={k:[b.tolist()for b in v]for k,v in all_bounds.items()}))
(out/'motion-native-report.json').write_text(json.dumps(report,indent=2))
print('PASS real native rest pose + six synchronized sampled action sets, exact Wuff frame selection.')
