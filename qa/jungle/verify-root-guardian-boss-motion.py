"""Native Ancient Root Guardian animation proof in the exact approved arena."""
from pathlib import Path
import sys,hashlib,subprocess,json,itertools,math
import numpy as np
from PIL import Image,ImageDraw
from sfpipe import ddd,native,sdf,room_preview
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True);src=sdf.open_source(root/'datafile.sdf')
base='4a730cf2460ba760f67b3bc1468504d0dac3d0f7'
oldraw=subprocess.check_output(['git','show',base+':datadir/JROOTBOS.DDD']);raw=src.read('JROOTBOS.DDD');a=ddd.decode(oldraw,'approved exact');m=ddd.decode(raw,'articulated guardian');ddd.check(m,'native boss motion')
s=a.shapes[0];b=m.shapes[0]
assert np.array_equal(s.verts,b.verts) and np.array_equal(s.uvs,b.uvs)
assert all(x.mode==y.mode and x.flags==y.flags and x.alpha==y.alpha and np.array_equal(x.tris,y.tris) for x,y in zip(s.layers,b.layers))
assert len(b.verts)==3751 and b.triangles==6290 and len(b.bone_ids)==17 and len(m.frames)==376
assert all(f.events==0 and np.all(f.offset==0) for f in m.frames)
for stem in ['ELFTWN0']+['JUNGLE%02d'%i for i in range(13)]+['JUNGBOS0','JUNGBOS1','JUNGSHRN','JUNGCAV0']:
 assert src.read(stem+'.SRF')==subprocess.check_output(['git','show',base+':datadir/'+stem+'.SRF'])
assert src.read('JROOTCOL.PCX')==subprocess.check_output(['git','show',base+':datadir/JROOTCOL.PCX'])
def setup(f,name='JROOTBOS'):
 return native.scene_of_pieces([{'part':'base','model':name+'.DDD','textures':['JROOTCOL','JROOTCOL','JROOTCOL','JROOTCOL'],'colour':0xffffff}],(f,0,0,0,0))
orders=[]
for f in range(len(m.frames)):orders+=setup(f)+['measure',f'bounds {out}/b-{f}.txt']
orders+=setup(0,'JROOTOLD')+['measure',f'dump {out}/old-rest.txt']+setup(1)+['measure',f'dump {out}/new-rest.txt']
for f in (280,300,340,375,73,101,116,120,137,168,215,250,279):orders+=setup(f)+[f'dump {out}/verts-{f}.txt']
native.run(root/'sfpreview',src.path,orders,(320,320),timeout=900)
B=[np.loadtxt(out/f'b-{f}.txt').reshape(2,3)for f in range(len(m.frames))]
assert all(np.isfinite(x).all()for x in B)
assert min(x[0,2]for x in B)>-.10
old=native.read_dump(out/'old-rest.txt')[0]['vertices'];new=native.read_dump(out/'new-rest.txt')[0]['vertices'];err=float(np.max(np.linalg.norm(old-new,axis=1)));assert err<.03,err
foot=[np.flatnonzero((b.binds[:,0]==i)&(b.binds[:,1]==i))for i in (11,14)]
hands=[np.flatnonzero((b.binds[:,0]==i)&(b.binds[:,1]==i))for i in(5,8)]
def posed(f):return native.read_dump(out/f'verts-{f}.txt')[0]['vertices']
slam=posed(116);assert min(float(slam[j,2].min())for j in hands)<.16
assert max(float(slam[j,2].min()) for j in foot)<.15
assert B[101][1,2]>15 and B[280][1,2]<11 and B[279][1,2]<9
report=dict(sha256=hashlib.sha256(raw).hexdigest(),vertices=len(b.verts),triangles=b.triangles,bones=len(b.bone_ids),frames=len(m.frames),native_rest_max_error=err,native_min_z=min(x[0,2]for x in B),native_max_height=max(x[1,2]for x in B),slam_fist_z=[float(slam[j,2].min())for j in hands],slam_foot_z=[float(slam[j,2].min())for j in foot],slumber_height=float(B[280][1,2]),final_ko_height=float(B[279][1,2]),mesh_texture_room_bytes_exact=True,all_actions_visual_only=True)
(out/'native-guardian-motion-report.json').write_text(json.dumps(report,indent=2))
# fixed-camera native room captures with actual player actor. Hero is passive
# and all boss frames are set on a test host, never applying AI or damage.
first=room_preview.orders(src,'JUNGBOS1.SRF',out/'room',{},ticks=0)[0]
clips=[('awaken',280,96,3),('walk',25,48,2),('slam',73,64,2),('sweep',137,54,2),('hurt',191,24,2),('collapse',215,65,2),('idle',1,24,3)]
def makegif(name,frames,orders,w=768,h=576,ms=66):
 native.run(root/'sfpreview',src.path,orders,(w,h),timeout=900)
 pics=[]
 for i,f in enumerate(frames):
  im=native.picture(out/f'{name}-{i:02d}').convert('RGB');im.thumbnail((480,360));pics.append(im.quantize(colors=112))
  if i in (0,len(frames)//3,len(frames)//2,2*len(frames)//3,len(frames)-1):im.save(out/f'{name}-{i:02d}.png')
 pics[0].save(out/f'{name}-native.gif',save_all=True,append_images=pics[1:],duration=[ms]*(len(pics)-1)+[500],loop=0,optimize=True)
for name,start,n,step in clips:
 frames=list(range(start,start+n,step));frames+=[]if frames[-1]==start+n-1 else[start+n-1]
 orders=[first,f'guardianvisual 0 5 -8 -7 43022 {out}/guardian-placement.txt','eye -19 -30 23 0 3 6.5']
 for i,f in enumerate(frames):
  bx=-1.5*i/max(1,len(frames)-1) if name=='walk'else 0
  by=5-1.4*i/max(1,len(frames)-1) if name=='walk'else 5
  orders += [f'guardianpose {f} {bx:.3f} {by:.3f}',f'view {out}/{name}-{i:02d}']
 makegif(name,frames,orders,ms=33*step)
# model close in profile, static unit/skin retained: see exact action silhouette.
for name,start,n in [('slam-side',73,64),('sweep-side',137,54),('awaken-side',280,96)]:
 frames=list(range(start,start+n,3));frames+=[]if frames[-1]==start+n-1 else[start+n-1]
 lo=np.min([B[f][0]for f in frames],axis=0);hi=np.max([B[f][1]for f in frames],axis=0);pts=[f'point {x:.4f} {y:.4f} {z:.4f}'for x,y,z in itertools.product((lo[0],hi[0]),(lo[1],hi[1]),(lo[2],hi[2]))]
 orders=[]
 for i,f in enumerate(frames):orders+=setup(f)+['measure']+pts+['aim 35 15 1.14',f'shot {out}/{name}-{i:02d}']
 makegif(name,frames,orders,w=480,h=480,ms=99)
print(json.dumps(report))
