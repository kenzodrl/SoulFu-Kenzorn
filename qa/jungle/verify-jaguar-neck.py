"""Focused visual-only removal of the protruding neck ornament."""
from pathlib import Path
from collections import Counter
import json,hashlib,itertools,sys
import numpy as np
from PIL import Image,ImageDraw
from sfpipe import native,ddd,sdf,patch
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
source0=sdf.open_source(root/'datafile.sdf');oldarc=Path('old-neck-overlay.sdf').resolve();sdf.write_archive(patch.Overlay(source0,{'JSOVJAG.DDD':Path('original-jaguar.DDD').read_bytes()}),oldarc);oldsrc=sdf.open_source(oldarc)
newarc=root/'datafile.sdf';newsrc=source0
a=ddd.decode(oldsrc.read('JSOVJAG.DDD'),'old');b=ddd.decode(newsrc.read('JSOVJAG.DDD'),'new');ddd.check(b,'new')
s0,s1=a.shapes[0],b.shapes[0]
assert oldsrc.read('JSOVJAT.PCX')==newsrc.read('JSOVJAT.PCX'),'texture changed'
assert np.array_equal(s0.bone_ids,s1.bone_ids) and len(a.frames)==len(b.frames)==8
for u,v in zip(a.frames,b.frames):
 assert np.array_equal(u.joints,v.joints) and np.array_equal(u.fronts,v.fronts)
for i in range(2,8):
 assert np.array_equal(s0.verts[s0.binds[:,0]==i],s1.verts[s1.binds[:,0]==i]),('nondecorative bone changed',i)
old_head=s0.verts[s0.binds[:,0]==1];new_head=s1.verts[s1.binds[:,0]==1];assert old_head.shape==new_head.shape
changed=np.any(old_head!=new_head,axis=1);assert 0<sum(changed)<=26
changed_old=old_head[changed]*b.unit;changed_new=new_head[changed]*b.unit
assert np.all(changed_old[:,1]>2.90) and np.all(changed_old[:,1]<3.35) and np.all(changed_old[:,2]<3.3) and np.all(changed_new[:,2]>=changed_old[:,2]),(changed_old,changed_new)
print("PASS only local rear underside head vertices raised:",sum(changed))
def tris(s):
 C=Counter()
 for layer in s.layers:
  for t in layer.tris:
   key=tuple((tuple(s.verts[i]),tuple(s.binds[i]),int(s.weights[i]),tuple(s.uvs[j])) for i,j in t)
   if any(v[1]==(1,1) for v in key):continue
   C[key]+=1
 return C
A,B=tris(s0),tris(s1)
assert not (B-A),'unapproved geometry additions or changes'
removed=A-B
assert sum(removed.values())>0 and all(all(v[1]==(0,0) for v in k)for k in removed),'nonornament removed'
# Isolate all removed coordinates to a modest collar around the neck,
# preserving head, face and body triangles/UVs byte-exact semantically.
points_removed=np.array([v[0]for k in removed for v in k])*b.unit
lo,hi=points_removed.min(0),points_removed.max(0)
assert lo[1]>2.5 and hi[1]<3.65 and lo[2]>1.4 and hi[2]<4.55 and max(abs(lo[0]),abs(hi[0]))<1.3,(lo,hi)
print('PASS exact geometry and UV subset, 8 animation frames identical; removed collar only',sum(removed.values()),lo,hi)
def setup(src):
 m=ddd.decode(src.read('JSOVJAG.DDD'),'jaguar');st,n=next((st,n)for act,st,n in m.runs()if act==1)
 return native.scene_of_pieces([{'part':'base','model':'JSOVJAG.DDD','textures':['JSOVJAT','JSOVJAT','-','-'],'colour':0xffffff}],(st+min(3,n-1),0,0,0,0))
def pts(bounds):
 lo,hi=bounds
 return [f'point {x:.4f} {y:.4f} {z:.4f}'for x,y,z in itertools.product((lo[0],hi[0]),(lo[1],hi[1]),(lo[2],hi[2]))]
# Both screenshots exact same native camera at head and neck.
for key,arc,src in [('before',oldarc,oldsrc),('after',newarc,newsrc)]:
 orders=setup(src)+pts(([-1.6,2.40,1.30],[1.6,4.95,4.55]))
 for v,yaw in [('side',90),('threequarter',35)]:
  orders += [f'aim {yaw} 10 1',f'shot {out}/neck-{key}-{v}']
 orders += setup(src)+['measure','aim 90 10 1',f'shot {out}/full-{key}-side','aim 35 18 1',f'shot {out}/full-{key}-threequarter']
 native.run(root/'sfpreview',arc,orders,(600,600))
board=Image.new('RGB',(1200,1250),(57,64,70));d=ImageDraw.Draw(board)
for i,key in enumerate(('before','after')):
 for j,v in enumerate(('side','threequarter')):
  path=out/f'neck-{key}-{v}';im=native.picture(path);assert im.getchannel('A').getbbox()
  im.save(str(path)+'.png');board.paste(im,(j*600,i*625+24),im);d.text((j*600+8,i*625+6),key+' | '+v,fill='white')
  full=out/f'full-{key}-{v}';native.picture(full).save(str(full)+'.png')
board.save(out/'native-neck-before-after.png')
(out/'neck-proof.json').write_text(json.dumps(dict(removed_triangles=sum(removed.values()),removed_bounds=[lo.tolist(),hi.tolist()],before_triangles=s0.triangles,after_triangles=s1.triangles,vertices=len(s1.verts),sha256=hashlib.sha256(newsrc.read('JSOVJAG.DDD')).hexdigest(),texture=hashlib.sha256(newsrc.read('JSOVJAT.PCX')).hexdigest(),unchanged_bones=True,unchanged_texture=True,local_neck_vertices=int(sum(changed))),indent=2))
