"""Real native viewer proofs for the exact approved dragonfly model with new motions."""
from pathlib import Path
import sys,hashlib,subprocess,json,itertools
import numpy as np
from PIL import Image,ImageDraw
from sfpipe import ddd,native,sdf,room_preview
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(exist_ok=True,parents=True)
src=sdf.open_source(root/'datafile.sdf')
oldraw=subprocess.check_output(['git','show','150d3090c4390b194a9d0e1819425725e3e66301:datadir/JGDRAGON.DDD'])
raw=src.read('JGDRAGON.DDD');assert hashlib.sha256(raw).hexdigest()=='cc4fe3664a68b39e8c36503255846c75cfca202ded507197721ed2182570e395'
old=ddd.decode(oldraw,'approved');new=ddd.decode(raw,'native motion');a,b=old.shapes[0],new.shapes[0]
for x,y in [(a.verts,b.verts),(a.uvs,b.uvs),(a.binds,b.binds),(a.weights,b.weights),(a.bone_ids,b.bone_ids),(a.bone_joints,b.bone_joints),(a.joint_sizes,b.joint_sizes)]:assert np.array_equal(x,y)
assert all(x.mode==y.mode and x.flags==y.flags and x.alpha==y.alpha and np.array_equal(x.tris,y.tris) for x,y in zip(a.layers,b.layers))
assert np.array_equal(old.frames[0].joints,new.frames[0].joints) and np.array_equal(old.frames[0].fronts,new.frames[0].fronts)
assert src.read('JGDRAGT.JPG')==subprocess.check_output(['git','show','150d3090c4390b194a9d0e1819425725e3e66301:datadir/JGDRAGT.JPG'])
assert all(f.events==0 for f in new.frames)
runs={ddd.action_name(a):(st,n)for a,st,n in new.runs()}
assert runs=={'boning':(0,1),'stand':(1,32),'walk':(33,16),'slash_right':(49,38),'stun_begin':(87,25),'ko_begin':(112,40),'ko':(152,1)}
def setup(f):
 return native.scene_of_pieces([{'part':'base','model':'JGDRAGON.DDD','textures':['JGDRAGT','JGDRAGT','JGDRAGT','-'],'colour':0xffffff}],(f,0,0,0,0))
def bounds(f):
 return np.loadtxt(out/f'b-{f}.txt').reshape(2,3)
orders=[]
for f in range(len(new.frames)):orders+=setup(f)+['measure',f'bounds {out}/b-{f}.txt']
orders+=setup(152)+[f'dump {out}/ko-native-vertices.txt']
native.run(root/'sfpreview',src.path,orders,(320,320),timeout=900)
B=[bounds(f)for f in range(len(new.frames))]
assert all(np.isfinite(b).all() for b in B)
assert min(b[0,2]for b in B)>-.05
assert abs(B[152][0,2])<.08,B[152]
posed=native.read_dump(out/'ko-native-vertices.txt')[0]['vertices']
body_min=float(posed[b.binds[:,0]==0,2].min());assert body_min<.35,body_min
report=dict(vertices=len(b.verts),triangles=b.triangles,bones=len(b.bone_ids),frames=len(new.frames),native_bounds=[x.tolist()for x in B],final_ko_floor_min=float(B[152][0,2]),final_ko_body_min=body_min,all_frames_event_free=True,unchanged_model=True,sha256=hashlib.sha256(raw).hexdigest())
(out/'native-dragonfly-report.json').write_text(json.dumps(report,indent=2))
clips=[('idle',list(range(1,33)),35,20,20),('flight',list(range(33,49)),35,27,20),('attack',list(range(49,87,2)),35,15,33),('damage',list(range(87,112,2)),70,15,33),('ko',list(range(112,152,2))+[152],35,14,33)]
for name,frames,yaw,pitch,ms in clips:
 lo=np.min([B[f][0]for f in frames],axis=0);hi=np.max([B[f][1]for f in frames],axis=0)
 lo[2]=min(lo[2],0.);pts=[f'point {x:.5f} {y:.5f} {z:.5f}'for x,y,z in itertools.product((lo[0],hi[0]),(lo[1],hi[1]),(lo[2],hi[2]))]
 orders=[]
 for f in frames:orders+=setup(f)+['measure']+pts+[f'aim {yaw} {pitch} 1.12',f'shot {out}/{name}-{f}']
 native.run(root/'sfpreview',src.path,orders,(480,480))
 images=[]
 for f in frames:
  im=native.picture(out/f'{name}-{f}');bg=Image.new('RGB',im.size,(60,66,72));bg.paste(im,(0,0),im);images.append(bg)
 duration=[ms]*len(images)
 if name=='ko':duration[-1]=600
 images[0].save(out/f'{name}-native.gif',save_all=True,append_images=images[1:],duration=duration,loop=0)
 ids=sorted(set([0,len(images)//4,len(images)//2,3*len(images)//4,len(images)-1]))
 sheet=Image.new('RGB',(480*len(ids),510),(60,66,72));draw=ImageDraw.Draw(sheet)
 for j,k in enumerate(ids):
  sheet.paste(images[k],(j*480,28));draw.text((j*480+10,7),f'Native {name} frame {frames[k]}',fill='white')
 sheet.save(out/f'{name}-native-poses.png')
# Native, passive visual staging over an original room floor only (no new map/actor).
first=room_preview.orders(src,'CAVES000.SRF',out/'room',{},ticks=0)[0]
orders=[first,'flyroom']
for t in range(24):orders.append(f'flypose {33+t%16} {-2.5+5*t/23:.3f} 1.05 {out}/flight-room-{t:02d}')
native.run(root/'sfpreview',src.path,orders,(800,600))
pics=[]
for t in range(24):
 stem=out/f'flight-room-{t:02d}';im=native.picture(stem).convert('RGB');pics.append(im)
pics[0].save(out/'flight-room-native.gif',save_all=True,append_images=pics[1:],duration=40,loop=0)
orders=[first,'flyroom']
ko_frames=list(range(112,152,2))+[152]
for t,f in enumerate(ko_frames):orders.append(f'flypose {f} 0 {max(0,1.15*(1-t/(len(ko_frames)-1))):.3f} {out}/ko-room-{t:02d}')
native.run(root/'sfpreview',src.path,orders,(800,600))
pics=[]
for t,f in enumerate(ko_frames):
 stem=out/f'ko-room-{t:02d}';im=native.picture(stem).convert('RGB');pics.append(im)
 if t in (0,8,len(ko_frames)-1):im.save(str(stem)+'.png')
pics[0].save(out/'ko-room-native.gif',save_all=True,append_images=pics[1:],duration=[33]*(len(pics)-1)+[600],loop=0)
print('Native exact approved model, six actions, original room staging, final KO floor',report['final_ko_floor_min'],body_min)
