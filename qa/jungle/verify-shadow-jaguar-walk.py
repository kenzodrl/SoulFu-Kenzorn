"""Exact native proof of corrected four-paw walk; no combat simulation."""
from pathlib import Path
import sys,hashlib,subprocess,json,itertools
import numpy as np
from PIL import Image,ImageDraw
from sfpipe import ddd,native,sdf,room_preview
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(exist_ok=True,parents=True);src=sdf.open_source(root/'datafile.sdf')
ref='0a60ed9c41fdf3c40191fe896a2f9a9a0ca2536f'
old=ddd.decode(subprocess.check_output(['git','show',ref+':datadir/JGJAGUAR.DDD']),'prior')
raw=src.read('JGJAGUAR.DDD');assert hashlib.sha256(raw).hexdigest()=='6811117903d44b2cbb804d337f05ff70ada296459bd7273271264bb9a67a9f5d'
new=ddd.decode(raw,'corrected');a,b=old.shapes[0],new.shapes[0]
for x,y in [(a.verts,b.verts),(a.uvs,b.uvs),(a.binds,b.binds),(a.weights,b.weights),(a.bone_ids,b.bone_ids),(a.bone_joints,b.bone_joints),(a.joint_sizes,b.joint_sizes)]:assert np.array_equal(x,y)
assert all(x.mode==y.mode and x.flags==y.flags and x.alpha==y.alpha and np.array_equal(x.tris,y.tris)for x,y in zip(a.layers,b.layers))
assert src.read('JGJAGUT.JPG')==subprocess.check_output(['git','show',ref+':datadir/JGJAGUT.JPG'])
assert len(old.frames)==len(new.frames)==136
for i,(x,y)in enumerate(zip(old.frames,new.frames)):
 assert x.action==y.action and x.events==y.events and np.array_equal(x.offset,y.offset)
 if not 21<=i<=56:assert np.array_equal(x.fronts,y.fronts) and np.array_equal(x.joints,y.joints)
def setup(f):return native.scene_of_pieces([{'part':'base','model':'JGJAGUAR.DDD','textures':['JGJAGUT','JGJAGUT','JGJAGUT','-'],'colour':0xffffff}],(f,0,0,0,0))
frames=list(range(21,57));orders=[]
for f in frames:orders+=setup(f)+['measure',f'bounds {out}/bounds-{f}.txt',f'dump {out}/vertices-{f}.txt']
native.run(root/'sfpreview',src.path,orders,(320,320),timeout=900)
B=[np.loadtxt(out/f'bounds-{f}.txt').reshape(2,3)for f in frames]
V=b.verts*new.unit;paws=[np.flatnonzero((b.binds[:,0]==7+i)&(b.binds[:,1]==7+i)&(V[:,2]<.4))for i in range(4)]
phases=[0,.5,.75,.25];stance=24/36;stride=.72;dist=stride/stance;report=[]
for t,f in enumerate(frames):
 x=native.read_dump(out/f'vertices-{f}.txt')[0]['vertices'];row=[]
 for p,ids in enumerate(paws):
  q=(t/36+phases[p])%1;z=float(x[ids,2].min());y=float(x[ids,1].mean()+dist*t/36);row.append(dict(paw=p,phase=q,stance=q<stance,sole_z=z,world_y=y))
 report.append(row)
assert min(r['sole_z']for row in report for r in row)>-.06
for p in range(4):
 contact=[row[p]for row in report if row[p]['stance']]
 air=[row[p]for row in report if not row[p]['stance']]
 assert max(abs(r['sole_z']-.012)for r in contact)<.06,(p,contact)
 assert max(r['sole_z']for r in air)>.12,(p,air)
 # no skate during contiguous stance: adjacent phase samples only
 ds=[abs(report[t+1][p]['world_y']-report[t][p]['world_y'])for t in range(35)if report[t][p]['stance'] and report[t+1][p]['stance'] and report[t][p]['phase']<report[t+1][p]['phase']]
 assert max(ds)<.04,(p,max(ds))
summary=dict(sha256=hashlib.sha256(raw).hexdigest(),unchanged_frames=100,walk_frames=36,unchanged_geometry_weights_texture=True,native_paws=report,all_four_stance_verified=True)
(out/'native-jaguar-walk-report.json').write_text(json.dumps(summary,indent=2))
lo=np.min([x[0]for x in B],axis=0);hi=np.max([x[1]for x in B],axis=0);lo[2]=0.
pts=[f'point {x:.5f} {y:.5f} {z:.5f}'for x,y,z in itertools.product((lo[0],hi[0]),(lo[1],hi[1]),(lo[2],hi[2]))]
for name,yaw,pitch in [('front',35,12),('side',90,5),('rear',145,12),('opposite-side',270,5)]:
 orders=[]
 for f in frames:orders+=setup(f)+['measure']+pts+[f'aim {yaw} {pitch} 1.12',f'shot {out}/{name}-{f}']
 native.run(root/'sfpreview',src.path,orders,(480,480))
 pics=[]
 for f in frames:
  im=native.picture(out/f'{name}-{f}');bg=Image.new('RGB',im.size,(70,76,82));bg.paste(im,(0,0),im);pics.append(bg)
 pics[0].save(out/f'walk-{name}-native.gif',save_all=True,append_images=pics[1:],duration=33,loop=0)
 ids=[0,6,12,18,24,30];sheet=Image.new('RGB',(480*len(ids),508),(70,76,82));draw=ImageDraw.Draw(sheet)
 for j,i in enumerate(ids):sheet.paste(pics[i],(j*480,28));draw.text((j*480+10,7),f'{name} frame {frames[i]}',fill='white')
 sheet.save(out/f'walk-{name}-poses.png')
first=room_preview.orders(src,'CAVES000.SRF',out/'room',{},ticks=0)[0]
orders=[first,'flyroom']
for t in range(72):orders.append(f'flypose {21+t%36} {-1.08+dist*t/36:.4f} 0 {out}/room-{t:02d}')
native.run(root/'sfpreview',src.path,orders,(800,600))
pics=[]
for t in range(72):
 im=native.picture(out/f'room-{t:02d}').convert('RGB');pics.append(im)
 if t in (0,18,36,54,71):im.save(out/f'walk-room-{t:02d}.png')
pics[0].save(out/'walk-room-native.gif',save_all=True,append_images=pics[1:],duration=33,loop=0)
print('All four paws native stance/sole/slide verified; exact other 100 action frames')
