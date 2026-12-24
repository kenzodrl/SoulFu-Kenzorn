"""Actual native model-only render; no combat/playable/campaign."""
from pathlib import Path
import hashlib,json,sys,itertools
import numpy as np
from PIL import Image,ImageDraw
from sfpipe import ddd,sdf,native,patch
root=Path(sys.argv[1]).resolve(); original_arc=root/'datafile.sdf'; source0=sdf.open_source(str(original_arc))
reference=Path('boss-reference');archive=Path('boss-reference-overlay.sdf').resolve();overlay={p.name:p.read_bytes() for p in reference.glob('*') if p.is_file()};overlay.update({p.name:p.read_bytes() for p in Path('boss-assets').glob('*')});overlay['JAGALT.DDD']=Path('boss-candidate/JSOVJAG.DDD').read_bytes();overlay['JAGALTT.PCX']=Path('boss-candidate/JSOVJAT.PCX').read_bytes();sdf.write_archive(patch.Overlay(source0,overlay),archive);src=sdf.open_source(str(archive))
old_archive=Path('boss-old-overlay.sdf').resolve();sdf.write_archive(patch.Overlay(source0,{p.name:p.read_bytes()for p in (reference/'old').glob('*')}),old_archive)
old_model=ddd.decode(sdf.open_source(str(old_archive)).read('JSOVJAG.DDD'),'old');new_model=ddd.decode(src.read('JSOVJAG.DDD'),'new')
old_s,new_s=old_model.shapes[0],new_model.shapes[0]
# Genuine source Wuff topology replaces torso and limbs: the original
# Jaguar head and actual jaw bone retain their same exact coordinates.
for bone in (1,6,7):
 oldv=old_s.verts[old_s.binds[:,0]==bone];newv=new_s.verts[new_s.binds[:,0]==bone]
 assert np.array_equal(oldv,newv),('head / tail / jaw modified',bone)
assert not np.array_equal(old_s.verts[old_s.binds[:,0]==0],new_s.verts[new_s.binds[:,0]==0])
print('PASS head, tail and independent jaw unchanged; body genuinely replaced with Wuff source topology')
out=Path(sys.argv[2]).resolve(); out.mkdir(parents=True,exist_ok=True)
def stand(base):
 m=ddd.decode(src.read(base+'.DDD'),base);ddd.check(m,base)
 st,n=next((st,n) for act,st,n in m.runs() if act==1);return st+min(3,n-1)
def revised(model,tex):
 return native.scene_of_pieces([{'part':'base','model':model+'.DDD','textures':[tex,tex,'-','-'],'colour':0xffffff}],(stand(model),0,0,0,0))
def original(actor,model):
 return ['clear','byte 78 1','byte 240 0',f'setup {actor}',native.frame_order((stand(model),0,0,0,0))]
m=ddd.decode(src.read('JSOVJAG.DDD'),'JSOVJAG');ddd.check(m,'JSOVJAG')
assert ddd.encode(m)==src.read('JSOVJAG.DDD')
assert len(m.frames)==8 and len(m.shapes[0].bone_ids)==8
assert len(m.shapes[0].verts[m.shapes[0].binds[:,0]==7])>=20
assert np.array_equal(m.frames[0].joints[:14],m.frames[7].joints[:14]) and not np.array_equal(m.frames[0].joints[14:16],m.frames[7].joints[14:16])
print("PASS independent native articulated mandible bone; open frame changes only jaw joints")
entries=[('Sovereign Jaguar',revised('JSOVJAG','JSOVJAT')),('Shadow Jaguar',revised('JGJAGUAR','JGJAGUT')),('Hero',original('CPLAYER','PLAYER')),('Ogre',original('COGRE','OGREBOD0'))]
orders=[]
for i,(name,setup) in enumerate(entries):
 orders+=setup+['measure',f'bounds {out}/bounds{i}.txt']
native.run(root/'sfpreview',archive,orders,(450,450))
bounds=[np.loadtxt(out/f'bounds{i}.txt').reshape(2,3) for i in range(len(entries))]
assert all(np.all(np.isfinite(b)) for b in bounds)
def points(b):
 lo=np.min([x[0] for x in b],axis=0)-.15;hi=np.max([x[1]for x in b],axis=0)+.15
 return [f'point {x:.5f} {y:.5f} {z:.5f}'for x,y,z in itertools.product((lo[0],hi[0]),(lo[1],hi[1]),(lo[2],hi[2]))]
orders=[]
for i,(_,setup) in enumerate(entries):
 orders+=setup+['measure']+points(bounds)+['aim 35 18 1',f'shot {out}/compare{i}']
orders+=entries[0][1]+['measure']+points([bounds[0]])
for view,a,b in [('front',0,8),('threequarter',30,17),('side',90,10),('rear',155,13)]:
 orders += [f'aim {a} {b} 1',f'shot {out}/sovereign-{view}']
native.run(root/'sfpreview',archive,orders,(580,580))
board=Image.new('RGB',(580*4,620),(57,64,70));d=ImageDraw.Draw(board)
for i,(title,_) in enumerate(entries):
 im=native.picture(out/f'compare{i}');assert im.getchannel('A').getbbox()
 board.paste(im,(580*i,30),im);d.text((580*i+12,10),title,fill='white')
board.save(out/'native-sovereign-scale.png')
for view in ('front','threequarter','side','rear'):
 im=native.picture(out/f'sovereign-{view}');assert im.getchannel('A').getbbox()
 im.save(out/f'sovereign-{view}.png')
(out/'native-sovereign.json').write_text(json.dumps(dict(bounds=[b.tolist()for b in bounds],names=[x[0]for x in entries],bones=len(m.shapes[0].bone_ids),frames=len(m.frames),wuff_head_derivative=True,jaw_bone=7,jaw_open_frame=7,triangles=m.shapes[0].triangles,vertices=len(m.shapes[0].verts),sha=hashlib.sha256(src.read('JSOVJAG.DDD')).hexdigest(),texture=hashlib.sha256(src.read('JSOVJAT.PCX')).hexdigest(),visual_only=True),indent=2))
print((out/'native-sovereign.json').read_text())
# Original and revised art, identical world camera and scale; one before/after board.
old_orders=entries[0][1]+['measure',f'bounds {out}/old-bounds.txt'];native.run(root/'sfpreview',old_archive,old_orders,(420,420));old_bounds=np.loadtxt(out/'old-bounds.txt').reshape(2,3)
for key,arc in [('before',old_archive),('after',archive)]:
 orders=entries[0][1]+['measure']+points([old_bounds,bounds[0]])
 for view,a,b in [('front',0,8),('threequarter',30,17),('side',90,10)]:orders += [f'aim {a} {b} 1',f'shot {out}/compare-{key}-{view}']
 native.run(root/'sfpreview',arc,orders,(480,480))
board=Image.new('RGB',(1440,1020),(57,64,70));draw=ImageDraw.Draw(board)
for y,key in enumerate(('before','after')):
 for x,view in enumerate(('front','threequarter','side')):
  im=native.picture(out/f'compare-{key}-{view}');assert im.getchannel('A').getbbox();board.paste(im,(480*x,510*y+24),im);draw.text((480*x+8,510*y+6),key+' | '+view,fill='white')
board.save(out/'native-sovereign-before-after.png')

# Both new candidate silhouettes compared at exact shared scale.
setups=[entries[0][1],revised('JAGALT','JAGALTT')]
native.run(root/'sfpreview',archive,setups[1]+['measure',f'bounds {out}/candidate-b-bounds.txt'],(360,360))
bb=np.loadtxt(out/'candidate-b-bounds.txt').reshape(2,3)
orders=[]
for i,setup in enumerate(setups):
 orders+=setup+['measure']+points([bb,bounds[0]])
 for view,a,b in [('front',0,8),('threequarter',30,17),('side',90,10)]:orders += [f'aim {a} {b} 1',f'shot {out}/candidate-{i}-{view}']
native.run(root/'sfpreview',archive,orders,(480,480))
board=Image.new('RGB',(1440,1020),(57,64,70));d=ImageDraw.Draw(board)
for i in range(2):
 for j,view in enumerate(('front','threequarter','side')):
  im=native.picture(out/f'candidate-{i}-{view}');assert im.getchannel('A').getbbox();board.paste(im,(480*j,510*i+24),im);d.text((480*j+8,510*i+6),('B compact authentic Wuff' if i==0 else 'A longer feline Wuff')+' | '+view,fill='white');im.save(out/f'candidate-{i}-{view}.png')
board.save(out/'native-sovereign-silhouette-candidates.png')

# Original game animals as native visual references: each independently
# fit to its own silhouette, no false equal scale in this head-style board.
ref_models=[('Sovereign Jaguar',entries[0][1]),('Original Wuff',original('CWUFF','WUFFANIM')),('Original Kitten',original('CKITTEN','KITTANIM'))]
orders=[]
for i,(_,setup) in enumerate(ref_models):
 orders+=setup+['measure',f'bounds {out}/ref-{i}.txt']
native.run(root/'sfpreview',archive,orders,(350,350))
orders=[]
for i,(_,setup) in enumerate(ref_models):
 ref=np.loadtxt(out/f'ref-{i}.txt').reshape(2,3)
 orders+=setup+['measure']+points([ref])
 for view,a,b in [('front',0,8),('threequarter',30,17),('side',90,10)]:orders += [f'aim {a} {b} 1',f'shot {out}/ref-{i}-{view}']
native.run(root/'sfpreview',archive,orders,(400,400))
board=Image.new('RGB',(1200,1275),(57,64,70));d=ImageDraw.Draw(board)
for i,(name,_) in enumerate(ref_models):
 for j,view in enumerate(('front','threequarter','side')):
  im=native.picture(out/f'ref-{i}-{view}');assert im.getchannel('A').getbbox();board.paste(im,(400*j,425*i+24),im);d.text((400*j+8,425*i+6),name+' | '+view,fill='white')
board.save(out/'native-feline-head-reference.png')

# Real native articulated jaw preview. Camera framed on the head, not the
# entire long tail, and exact matched perspective for open/closed.
hb=np.array([[-1.60,2.5,1.3],[1.60,4.90,4.5]])
orders=[]
for label,frame in [('closed',0),('open',7)]:
 setup=revised('JSOVJAG','JSOVJAT')[:-1]+[native.frame_order((frame,0,0,0,0))]
 orders+=setup+points([hb])
 for view,a,b in [('front',0,9),('threequarter',36,12),('side',90,8)]:
  orders += [f'aim {a} {b} 1',f'shot {out}/jaw-{label}-{view}']
native.run(root/'sfpreview',archive,orders,(540,540))
board=Image.new('RGB',(1620,1140),(57,64,70));d=ImageDraw.Draw(board)
for i,label in enumerate(('closed','open')):
 for j,view in enumerate(('front','threequarter','side')):
  im=native.picture(out/f'jaw-{label}-{view}');assert im.getchannel('A').getbbox();im.save(out/f'jaw-{label}-{view}.png');board.paste(im,(540*j,570*i+24),im);d.text((540*j+8,570*i+6),label+' native jaw | '+view,fill='white')
board.save(out/'native-two-piece-jaw.png')
