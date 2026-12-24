"""Model-only chest visual proof with the actual original 204-frame base rig."""
from pathlib import Path
from PIL import Image,ImageDraw
from sfpipe import ddd,sdf,native
import hashlib,sys,numpy as np,subprocess,io
root=Path(sys.argv[1]);archive=root/'datafile.sdf';source=sdf.open_source(str(archive))
out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
sourcehashes={'ELCHEST.DDD':'eb355aa7a84b7f719ed294cdd07c91cb5dc9cd15','MPSHADCH.JPG':'2c75490f0911d7ec94084ca9030eb5261da3c152','=MPLOCK.PCX':'a92796b7e9cb35b16f5ca4488b11ff4d456543af','=MPHINGE.PCX':'91b185fb063bf4525fe5806bb1ba981b4c1147d4','CHEST.DDD':'79fa57bf2e0145dbda1d5c2d5afbe3f632e89eff','CHESTNRM.DDD':'4678567861b2c3fa7f63c433d23b4f1fa7d58c31','CHESTSPC.DDD':'e09069a898f673d3ff7be363875b2eab225db3bd','ELBRKCOL.PCX':'e153eb35096ed0a875594ceb79c750b894ca15c4'}
for name,sha in sourcehashes.items():
    raw=source.read(name)
    assert hashlib.sha1(('blob '+str(len(raw))).encode()+bytes([0])+raw).hexdigest()==sha,name
old=np.array(Image.open(io.BytesIO(subprocess.check_output(['git','show','4b4b465e1947ef935dc9678a397512392f1fb173:datadir/ELCHMAT.JPG']))).convert('RGB'))
current=np.array(Image.open(io.BytesIO(source.read('ELCHMAT.JPG'))).convert('RGB'))
assert np.array_equal(old[:,8:32],current[:,8:32])
assert np.array_equal(old[:,40:64],current[:,40:64])
assert np.mean(np.abs(old[:,0:7].astype(int)-current[:,0:7].astype(int)))>25
print('PASS original wood and interior pixel-exact; material-only change to band strips')
base=ddd.decode(source.read('CHEST.DDD'),'CHEST.DDD')
orig=ddd.decode(source.read('CHESTNRM.DDD'),'CHESTNRM.DDD')
new=ddd.decode(source.read('ELCHEST.DDD'),'ELCHEST.DDD')
ddd.check(new,'ELCHEST.DDD')
assert len(base.frames)==204 and base.frames[1].action==1 and base.frames[192].action==46
assert new.runs()==orig.runs() and new.scale==orig.scale
assert np.array_equal(orig.shapes[0].bone_joints,new.shapes[0].bone_joints)
assert np.array_equal(orig.shapes[0].bone_ids,new.shapes[0].bone_ids)
assert np.array_equal(orig.shapes[0].joint_sizes,new.shapes[0].joint_sizes)
for a,b in zip(new.frames,orig.frames):
    assert (a.action,a.events,a.base)==(b.action,b.events,b.base)
    assert np.array_equal(a.joints,b.joints) and np.array_equal(a.fronts,b.fronts)
assert set(new.shapes[0].binds[:,0])=={0,1}
assert np.array_equal(new.shapes[0].binds[:,0],new.shapes[0].binds[:,1])
assert np.array_equal(new.shapes[0].verts,orig.shapes[0].verts)
assert np.array_equal(new.shapes[0].uvs,orig.shapes[0].uvs)
assert new.shapes[0].triangles==orig.shapes[0].triangles
for a,b in zip(new.shapes[0].layers[1:],orig.shapes[0].layers[1:]):
    assert (a.mode,a.flags,a.alpha)==(b.mode,b.flags,b.alpha) and np.array_equal(a.tris,b.tris)
assert np.array_equal(new.shapes[0].layers[0].tris[:,:,0],orig.shapes[0].layers[0].tris[:,:,0])
ref=ddd.decode(source.read('ELCHREF.DDD'),'ELCHREF.DDD');ddd.check(ref,'ELCHREF.DDD')
assert np.array_equal(ref.shapes[0].verts,orig.shapes[0].verts) and np.array_equal(ref.shapes[0].uvs,orig.shapes[0].uvs)
print('Native chest skin',len(new.shapes[0].verts),new.shapes[0].triangles,'vertices/tris, original bone indices and frame data identical')
cases=[('original','CHESTNRM',['CYELLOW','MPSHADCH','=MPLOCK','=MPHINGE'],0xffffff),('forest','ELCHEST',['ELCHMAT','MPSHADCH','=MPLOCK','=MPHINGE'],0xffffff)]
orders=[]
for name,model,tex,col in cases:
    orders+=native.scene_of_pieces([{'part':'base','model':'CHEST','textures':['WHITE','WHITE','WHITE','WHITE'],'colour':0xffffff},
                                  {'part':'chest','model':model,'textures':tex,'colour':col}],(1,0,0,0,0))
    for label,frame in [('closed',1),('opening',178),('open',192)]:
        orders += [native.frame_order((frame,0,0,0,0)),'forget',f'dump {out/name}-{label}.txt']
        # Exact same camera enclosure within a pose for original and concept.
        if label=='closed': low,high=(-1.7,-1.7,0),(1.7,1.7,2.9)
        else: low,high=(-1.75,-4.25,0),(1.75,1.7,3.9)
        orders += [f'point {x} {y} {z}' for x in [low[0],high[0]] for y in [low[1],high[1]] for z in [low[2],high[2]]]
        for view,yaw,pitch in [('threequarter',35,22),('front',0,14),('inside',15,55),('side',90,18)]:
            orders += [f'aim {yaw} {pitch} 1',f'shot {out/name}-{label}-{view}']
# One more native closed-size comparison: original and jungle breakable crates.
for name,model,tex in [('crate-original','CRATE',['YELLOW','DBLACK','WHITE','MPSHADCR']),('crate-forest','ELCRATE',['ELBRKCOL','-','-','-'])]:
    orders+=native.scene_of_pieces([{'part':'base','model':model,'textures':tex,'colour':0xffffff}],(1,0,0,0,0))
    orders += ['forget']+[f'point {x} {y} {z}' for x in [-1.7,1.7] for y in [-1.7,1.7] for z in [0,2.9]]
    orders += ['aim 35 22 1',f'shot {out/name}']
native.run(root/'sfpreview',archive,orders,(550,550))
for p in out.glob('*.raw'):
    stem=p.with_suffix('');im=native.picture(stem).convert('RGBA')
    assert im.getchannel('A').getbbox(),p.name
    if stem.name.startswith('forest-'):
        pixels=np.array(im).astype(int);rgb=pixels[pixels[:,:,3]>220,:3]
        assert len(rgb)>1000 and np.mean(np.ptp(rgb,axis=1)>14)>.19,p.name
    im.save(str(stem)+'.png')
def posed(name,label):
    parts=native.read_dump(out/f'{name}-{label}.txt')
    return next(p['vertices'] for p in parts if p['part']=='chest')
for name,mesh in [('original',orig),('forest',new)]:
    closed=posed(name,'closed');opening=posed(name,'opening');opened=posed(name,'open')
    bind=mesh.shapes[0].binds[:,0]
    assert len(closed)==len(bind)==len(opened)==len(opening),(name,len(closed),len(bind))
    body=bind==0;lid=bind==1
    body_shift=float(np.max(np.linalg.norm((closed-opened)[body],axis=1)))
    lid_shift=float(np.max(np.linalg.norm((closed-opened)[lid],axis=1)))
    assert body_shift<.20 and lid_shift>1.0,(name,body_shift,lid_shift)
    assert np.max(np.linalg.norm((closed-opening)[lid],axis=1))>.18
    print(name,'real body movement',body_shift,'lid movement',lid_shift,'open bounds',opened.min(0),opened.max(0))
def board(items,title,columns):
    w=h=550;rows=(len(items)+columns-1)//columns
    a=Image.new('RGB',(columns*w,rows*(h+30)),(55,63,72));draw=ImageDraw.Draw(a)
    for i,(fn,caption) in enumerate(items):
        x=i%columns*w;y=i//columns*(h+30);p=Image.open(out/f'{fn}.png').convert('RGBA')
        a.paste(p,(x,y+30),p);draw.text((x+10,y+10),caption,fill='white')
    a.save(out/title)
board([('original-closed-threequarter','Original: closed'),('forest-closed-threequarter','Forest chest: closed'),
       ('original-open-inside','Original: open'),('forest-open-inside','Forest chest: open')],
       'native-chest-original-comparison.png',2)
board([('forest-closed-threequarter','Forest chest'),('crate-forest','Approved forest crate')],
      'native-forest-chest-crate-scale.png',2)
print('PASS original model and rig unchanged, only woven material strips revised')
