"""Native proof of common and special jungle chests in actual closed/open poses."""
from pathlib import Path
from PIL import Image,ImageDraw
from sfpipe import ddd,sdf,native
import hashlib,sys,numpy as np
root=Path(sys.argv[1]);archive=root/'datafile.sdf';source=sdf.open_source(str(archive))
out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
hashes={'CHEST.DDD':'79fa57bf2e0145dbda1d5c2d5afbe3f632e89eff','CHESTNRM.DDD':'4678567861b2c3fa7f63c433d23b4f1fa7d58c31','CHESTSPC.DDD':'e09069a898f673d3ff7be363875b2eab225db3bd','MPSHADCH.JPG':'2c75490f0911d7ec94084ca9030eb5261da3c152','MPSHADBX.JPG':'c483b3433870f0e7034478f2ed7fbb12ee30f652','=MPLOCK.PCX':'a92796b7e9cb35b16f5ca4488b11ff4d456543af','=MPLOCK2.PCX':'fd8baa8184dec55496587af1d794ed79cced8297','ELCHEST.DDD':'eb355aa7a84b7f719ed294cdd07c91cb5dc9cd15','ELCHMAT.JPG':'ac05d2e75203589fe9907d9b846bd2fbc7774e75'}
for name,digest in hashes.items():
    raw=source.read(name)
    assert hashlib.sha1(('blob '+str(len(raw))).encode()+bytes([0])+raw).hexdigest()==digest,name
base=ddd.decode(source.read('CHEST.DDD'),'CHEST.DDD')
assert len(base.frames)==204 and base.frames[1].action==1 and base.frames[192].action==46
cases=[('original-common','CHESTNRM',['CYELLOW','MPSHADCH','=MPLOCK','=MPHINGE']),
       ('forest-common','ELCHEST',['ELCHMAT','MPSHADCH','=MPLOCK','=MPHINGE']),
       ('original-special','CHESTSPC',['STEEL','MPSHADBX','=MPLOCK2','WHITE']),
       ('forest-special','ELCHSPC',['ELSPMAT','MPSHADBX','=MPLOCK2','WHITE'])]
models={name:ddd.decode(source.read(model+'.DDD'),model) for name,model,tex in cases}
for a,b in [('original-common','forest-common'),('original-special','forest-special')]:
    orig,new=models[a],models[b]
    ddd.check(new,b)
    assert np.array_equal(orig.shapes[0].verts,new.shapes[0].verts)
    assert np.array_equal(orig.shapes[0].binds,new.shapes[0].binds)
    assert np.array_equal(orig.shapes[0].uvs,new.shapes[0].uvs)
    assert np.array_equal(orig.shapes[0].bone_joints,new.shapes[0].bone_joints)
    assert orig.runs()==new.runs() and orig.scale==new.scale
    for f,g in zip(orig.frames,new.frames):
        assert np.array_equal(f.joints,g.joints) and np.array_equal(f.fronts,g.fronts)
    for f,g in zip(orig.shapes[0].layers[1:],new.shapes[0].layers[1:]):
        assert (f.mode,f.flags,f.alpha)==(g.mode,g.flags,g.alpha) and np.array_equal(f.tris,g.tris)
    assert np.array_equal(orig.shapes[0].layers[0].tris[:,:,0],new.shapes[0].layers[0].tris[:,:,0])
    print(b,len(new.shapes[0].verts),new.shapes[0].triangles,'original exact geometry, painted overlays and rigs')
orders=[]
for name,model,tex in cases:
    orders+=native.scene_of_pieces([{'part':'base','model':'CHEST','textures':['WHITE']*4,'colour':0xffffff},
                                   {'part':'chest','model':model,'textures':tex,'colour':0xffffff}],(1,0,0,0,0))
    for state,frame in [('closed',1),('opening',178),('open',192)]:
        orders += [native.frame_order((frame,0,0,0,0)),'forget',f'dump {out/name}-{state}.txt']
        low,high=((-1.7,-1.7,0),(1.7,1.7,2.9)) if state=='closed' else ((-1.75,-4.25,0),(1.75,1.7,3.9))
        orders += [f'point {x} {y} {z}' for x in [low[0],high[0]] for y in [low[1],high[1]] for z in [low[2],high[2]]]
        for view,yaw,pitch in [('threequarter',35,22),('inside',15,55),('front',0,14)]:
            orders += [f'aim {yaw} {pitch} 1',f'shot {out/name}-{state}-{view}']
native.run(root/'sfpreview',archive,orders,(510,510))
for p in out.glob('*.raw'):
    stem=p.with_suffix('');im=native.picture(stem).convert('RGBA')
    assert im.getchannel('A').getbbox(),p.name
    im.save(str(stem)+'.png')
def posed(name,label):
    return next(p['vertices'] for p in native.read_dump(out/f'{name}-{label}.txt') if p['part']=='chest')
for name,mesh in models.items():
    closed=posed(name,'closed');opened=posed(name,'open')
    bind=mesh.shapes[0].binds[:,0];assert len(closed)==len(bind)==len(opened)
    body=float(np.max(np.linalg.norm((closed-opened)[bind==0],axis=1)));lid=float(np.max(np.linalg.norm((closed-opened)[bind==1],axis=1)))
    assert body<.20 and lid>1.0
    print(name,'native body movement',body,'lid movement',lid)
for a,b in [('original-common','forest-common'),('original-special','forest-special')]:
    for state in ['closed','opening','open']:
        assert np.array_equal(posed(a,state),posed(b,state)),(a,b,state)
def board(items,title,cols):
    w=h=510;rows=(len(items)+cols-1)//cols
    img=Image.new('RGB',(w*cols,(h+30)*rows),(55,63,72));d=ImageDraw.Draw(img)
    for i,(name,label) in enumerate(items):
        x=i%cols*w;y=i//cols*(h+30);p=Image.open(out/(name+'.png')).convert('RGBA')
        img.paste(p,(x,y+30),p);d.text((x+10,y+10),label,fill='white')
    img.save(out/title)
board([('forest-common-closed-threequarter','Forest common chest: woven fibres'),('forest-special-closed-threequarter','Forest special chest: jade relic'),
       ('forest-common-open-inside','Forest common chest: open'),('forest-special-open-inside','Forest special chest: open')],
      'native-forest-common-and-special.png',2)
board([('original-special-closed-threequarter','Original metal special chest'),('forest-special-closed-threequarter','Forest jade relic chest'),
       ('original-special-open-inside','Original metal: open'),('forest-special-open-inside','Forest jade relic: open')],
      'native-special-chest-original-comparison.png',2)
board([('original-common-closed-threequarter','Original common'),('forest-common-closed-threequarter','Forest common'),
       ('original-special-closed-threequarter','Original special metal'),('forest-special-closed-threequarter','Forest special jade')],
      'native-chests-four-comparison.png',4)
print('PASS all four models actual native position equality, no gameplay changes')
