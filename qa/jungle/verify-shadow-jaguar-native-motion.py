"""Real native viewer proofs for the exact approved shadow-jaguar model with new motions."""
from pathlib import Path
import sys,hashlib,subprocess,json,itertools
import numpy as np
from PIL import Image,ImageDraw
from sfpipe import ddd,native,sdf,room_preview
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(exist_ok=True,parents=True)
src=sdf.open_source(root/'datafile.sdf')
oldraw=subprocess.check_output(['git','show','d4d6b2e7a0591bd14362ce6af56cc3beb8c8a666:datadir/JGJAGUAR.DDD'])
raw=src.read('JGJAGUAR.DDD');assert hashlib.sha256(raw).hexdigest()=='aeb1af946ea9971c667b3730154c9f5644d6ca3b3645ded8fb288865bfd6c2b8'
old=ddd.decode(oldraw,'approved');new=ddd.decode(raw,'native motion');a,b=old.shapes[0],new.shapes[0]
for x,y in [(a.verts,b.verts),(a.uvs,b.uvs)]:assert np.array_equal(x,y)
assert all(x.mode==y.mode and x.flags==y.flags and x.alpha==y.alpha and np.array_equal(x.tris,y.tris) for x,y in zip(a.layers,b.layers))
assert len(b.bone_ids)==11 and len(a.bone_ids)==7
assert src.read('JGJAGUT.JPG')==subprocess.check_output(['git','show','d4d6b2e7a0591bd14362ce6af56cc3beb8c8a666:datadir/JGJAGUT.JPG'])
assert all(f.events==0 for f in new.frames)
runs={ddd.action_name(a):(st,n)for a,st,n in new.runs()}
assert runs=={'boning':(0,1),'stand':(1,20),'walk':(21,36),'bash_right':(57,18),'stun_begin':(75,20),'ko_begin':(95,40),'ko':(135,1)}
def setup(f):
 return native.scene_of_pieces([{'part':'base','model':'JGJAGUAR.DDD','textures':['JGJAGUT','JGJAGUT','JGJAGUT','-'],'colour':0xffffff}],(f,0,0,0,0))
def bounds(f):
 return np.loadtxt(out/f'b-{f}.txt').reshape(2,3)
orders=[]
for f in range(len(new.frames)):orders+=setup(f)+['measure',f'bounds {out}/b-{f}.txt']
orders+=setup(135)+[f'dump {out}/ko-native-vertices.txt']
native.run(root/'sfpreview',src.path,orders,(320,320),timeout=900)
B=[bounds(f)for f in range(len(new.frames))]
assert all(np.isfinite(b).all() for b in B)
assert min(b[0,2]for b in B)>-.13
assert abs(B[135][0,2])<.15,B[135]
posed=native.read_dump(out/'ko-native-vertices.txt')[0]['vertices']
body_min=float(posed[b.binds[:,0]==0,2].min());assert body_min<.45,body_min
report=dict(vertices=len(b.verts),triangles=b.triangles,bones=len(b.bone_ids),frames=len(new.frames),native_bounds=[x.tolist()for x in B],final_ko_floor_min=float(B[135][0,2]),final_ko_body_min=body_min,all_frames_event_free=True,unchanged_model=True,sha256=hashlib.sha256(raw).hexdigest())
(out/'native-shadow-jaguar-report.json').write_text(json.dumps(report,indent=2))
clips=[('idle',list(range(1,21)),145,15,40),('walk',list(range(21,57)),145,15,33),('attack',list(range(57,75)),145,15,40),('damage',list(range(75,95)),145,15,33),('ko',list(range(95,135,2))+[135],145,14,33)]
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

# Exact native approved/animated bind appearance, not only file coordinates.
def setupold(f):return native.scene_of_pieces([{'part':'base','model':'JGJAGOLD.DDD','textures':['JGJAGUT','JGJAGUT','JGJAGUT','-'],'colour':0xffffff}],(f,0,0,0,0))
native.run(root/'sfpreview',src.path,setupold(0)+['measure',f'dump {out}/original-vertices.txt']+setup(1)+['measure',f'dump {out}/rest-vertices.txt'],(320,320))
orig=native.read_dump(out/'original-vertices.txt')[0]['vertices'];rest=native.read_dump(out/'rest-vertices.txt')[0]['vertices']
err=float(np.max(np.linalg.norm(orig-rest,axis=1)));assert err<.025,err
report['maximum_native_bind_error']=err
(out/'native-shadow-jaguar-report.json').write_text(json.dumps(report,indent=2))
first=room_preview.orders(src,'CAVES000.SRF',out/'room',{},ticks=0)[0]
for name,frames in [('walk',list(range(21,57))),('attack',list(range(57,75))),('ko',list(range(95,135,2))+[135])]:
 orders=[first,'flyroom']
 for t,f in enumerate(frames):
  y=(-2.5+5*t/(len(frames)-1))if name=='walk' else 0
  orders.append(f'flypose {f} {y:.3f} 0 {out}/{name}-room-{t:02d}')
 native.run(root/'sfpreview',src.path,orders,(800,600))
 pics=[]
 for t,f in enumerate(frames):
  stem=out/f'{name}-room-{t:02d}';im=native.picture(stem).convert('RGB');pics.append(im)
  if t in (0,len(frames)//2,len(frames)-1):im.save(str(stem)+'.png')
 pics[0].save(out/f'{name}-room-native.gif',save_all=True,append_images=pics[1:],duration=40,loop=0)
print('Common Jaguar native proofs, exact mesh and texture, rest error',err,'KO native floor',report['final_ko_floor_min'])
