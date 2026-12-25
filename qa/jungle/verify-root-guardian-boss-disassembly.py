"""Native visual proof: 43 stone/root debris groups, foot stomp; exact
previous non-death poses and room assets. No persistent gameplay actors."""
from pathlib import Path
import sys,hashlib,subprocess,json,itertools
import numpy as np
from PIL import Image
from sfpipe import ddd,native,sdf,room_preview
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True);src=sdf.open_source(root/'datafile.sdf')
base='38c9ef057be9e40524169e2907726767a325ce77'
oldraw=subprocess.check_output(['git','show',base+':datadir/JROOTBOS.DDD']);raw=src.read('JROOTBOS.DDD');old=ddd.decode(oldraw,'approved boss motion');new=ddd.decode(raw,'disassembly and stomp');ddd.check(new,'native boss disassembly')
a,b=old.shapes[0],new.shapes[0];assert len(b.verts)==3751 and b.triangles==6290 and len(b.bone_ids)==89 and len(new.frames)==456
assert np.array_equal(a.verts,b.verts)and np.array_equal(a.uvs,b.uvs)and np.array_equal(a.weights,b.weights)
assert all(x.mode==y.mode and x.flags==y.flags and x.alpha==y.alpha and np.array_equal(x.tris,y.tris)for x,y in zip(a.layers,b.layers))
# Verify duplicate bones are exact copies on every previously approved non-KO frame.
parts=json.loads(Path('qa/jungle/root-guardian-boss-parts.json').read_text());groups=json.loads(Path('qa/jungle/root-guardian-boss-debris-groups.json').read_text());owner=np.full(len(b.verts),16,np.int32)
for g,ps in enumerate(groups):
 for p in ps:owner[parts[p]['ids']]=g
dup={}
for i in range(len(b.verts)):
 for k in (0,1):
  key=int(b.binds[i,k]);value=(int(owner[i]),int(a.binds[i,k]))
  if key in dup:assert dup[key]==value
  else:dup[key]=value
assert len(dup)==72 and len(groups)==43
for k in list(range(215))+list(range(280,376)):
 f=old.frames[k];g=new.frames[k if k<215 else k+26]
 assert f.action==g.action and f.events==g.events and np.array_equal(f.offset,g.offset)
 assert np.array_equal(f.fronts,g.fronts[:17]) and np.array_equal(f.joints,g.joints[:34])
 for db,(_,ob)in dup.items():
  assert np.array_equal(g.fronts[db],f.fronts[ob]) and np.array_equal(g.joints[db*2:db*2+2],f.joints[ob*2:ob*2+2])
assert all(f.events==0 for f in new.frames)
for stem in ['ELFTWN0']+['JUNGLE%02d'%i for i in range(13)]+['JUNGBOS0','JUNGBOS1','JUNGSHRN','JUNGCAV0']:
 assert src.read(stem+'.SRF')==subprocess.check_output(['git','show',base+':datadir/'+stem+'.SRF'])
assert src.read('JROOTCOL.PCX')==subprocess.check_output(['git','show',base+':datadir/JROOTCOL.PCX'])
def setup(f,name='JROOTBOS'):
 return native.scene_of_pieces([{'part':'base','model':name+'.DDD','textures':['JROOTCOL','JROOTCOL','JROOTCOL','JROOTCOL'],'colour':0xffffff}],(f,0,0,0,0))
orders=[]
pairs=[1,48,101,116,168,200,280,340,375]
for f in pairs:orders+=setup(f,'JROOTOLD')+['measure',f'dump {out}/old-{f}.txt']+setup(f if f<215 else f+26)+['measure',f'dump {out}/new-{f}.txt']
for f in list(range(215,306))+list(range(402,456)):
 orders+=setup(f)+['measure',f'bounds {out}/b-{f}.txt']
for f in (215,230,240,255,275,305,402,426,437,455):orders+=setup(f)+[f'dump {out}/v-{f}.txt']
native.run(root/'sfpreview',src.path,orders,(320,320),timeout=900)
errors=[]
for f in pairs:
 v=native.read_dump(out/f'old-{f}.txt')[0]['vertices'];w=native.read_dump(out/f'new-{f}.txt')[0]['vertices'];errors.append(float(np.max(np.linalg.norm(v-w,axis=1))))
assert max(errors)<.001,errors
def pose(f):return native.read_dump(out/f'v-{f}.txt')[0]['vertices']
final=pose(305);contacts=[];groupsz=[]
for g in range(43):
 ix=np.flatnonzero(owner==g);p=final[ix];low=float(p[:,2].min());groupsz.append([low,float(p[:,2].max())]);assert abs(low-.024)<.07,(g,low)
 for j in np.argsort(p[:,2])[:min(5,len(p))]:contacts.append(p[j,:2].tolist())
assert float(final[:,2].max())<5.1
feet=[np.flatnonzero(owner==g)for g in (3,4)];raised=pose(426);impact=pose(437)
assert float(raised[feet[1],2].min())>1.45 and abs(float(raised[feet[0],2].min()))<.10
assert max(abs(float(impact[j,2].min()))for j in feet)<.15
report=dict(sha256=hashlib.sha256(raw).hexdigest(),vertices=len(b.verts),triangles=b.triangles,bones=len(b.bone_ids),frames=len(new.frames),rigid_debris_groups=43,nondeath_frames_exact=311,native_non_death_max_vertex_error=max(errors),native_final_debris_bounds=[final.min(0).tolist(),final.max(0).tolist()],native_groups_final_z=groupsz,stomp_lift=float(raised[feet[1],2].min()),stomp_contact=[float(impact[j,2].min())for j in feet],all_visual_only=True)
# Find a supported area for all final rubble contact samples in the exact arena.
first=room_preview.orders(src,'JUNGBOS1.SRF',out/'room',{},ticks=0)[0];points=out/'debris-contacts.txt';np.savetxt(points,contacts)
native.run(root/'sfpreview',src.path,[first,f'guardianrubblefit {points} {out}/rubble-fit.txt'],(320,320))
bx,by,error,count=np.loadtxt(out/'rubble-fit.txt');report.update(rubble_support_error=float(error),support_contact_samples=int(count),staged_center=[float(bx),float(by)])
assert error<.3,(bx,by,error)
(out/'native-guardian-death-stomp-report.json').write_text(json.dumps(report,indent=2))
def clip(name,frames,orders,w=768,h=576,ms=66):
 native.run(root/'sfpreview',src.path,orders,(w,h),timeout=900)
 pics=[]
 for i,f in enumerate(frames):
  im=native.picture(out/f'{name}-{i:02d}').convert('RGB');im.thumbnail((480,360));pics.append(im.quantize(colors=112))
  if i in (0,len(frames)//4,len(frames)//2,3*len(frames)//4,len(frames)-1):im.save(out/f'{name}-{i:02d}.png')
 pics[0].save(out/f'{name}-native.gif',save_all=True,append_images=pics[1:],duration=[ms]*(len(pics)-1)+[800],loop=0,optimize=True)
for name,frames in [('disassembly',list(range(215,306,3))),('stomp',list(range(402,456,2))+[455])]:
 if name=='disassembly':
  frames=frames if frames[-1]==305 else frames+[305]
  X,Y=bx,by
  eye=f'eye {X-20} {Y-33} 27 {X} {Y} 4.7'
 else:X,Y=0,5;eye='eye -16 -24 18 0 4 5.5'
 orders=[first,f'guardianvisual {X:.3f} {Y:.3f} -8 -7 43022 {out}/guardian-placement.txt',eye]
 for i,f in enumerate(frames):orders +=[f'guardianpose {f} {X:.3f} {Y:.3f}',f'view {out}/{name}-{i:02d}']
 clip(name,frames,orders,ms=99 if name=='disassembly'else 66)
for name,frames in [('disassembly-side',list(range(215,306,3))),('stomp-side',list(range(402,456,2))+[455])]:
 # fixed model-only angle, no background, authentic native contours.
 lo=[-11,-14,0] if name.startswith('disassembly')else[-7,-4,0]
 hi=[11,7,14] if name.startswith('disassembly')else[7,5,14]
 pts=[f'point {x:.3f} {y:.3f} {z:.3f}'for x,y,z in itertools.product((lo[0],hi[0]),(lo[1],hi[1]),(lo[2],hi[2]))]
 orders=[]
 for i,f in enumerate(frames):orders+=setup(f)+['measure']+pts+['aim 35 17 1.12',f'shot {out}/{name}-{i:02d}']
 clip(name,frames,orders,480,480,ms=99 if name.startswith('disassembly')else 66)
print(json.dumps(report))
