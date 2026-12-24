"""Native model-only visual proof: compare the concept models and original props
at one shared world-space camera. No playable level or object is spawned."""
from pathlib import Path
from PIL import Image,ImageDraw
from sfpipe import ddd,sdf,native
import hashlib,sys,numpy as np
root=Path(sys.argv[1]);archive=root/'datafile.sdf';source=sdf.open_source(str(archive))
out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
orig=ddd.decode(source.read('CRATE.DDD'),'CRATE.DDD')
original_shas={'CRATE.DDD':'e19b8830c0ca3546a41f3a3f03aff1fbf87360d2','BARREL.DDD':'d5fb16cbdccda67f1f5161b0804e0b2f3decfa5d','CRATEBK.DDD':'18531284e0f95590fbb1b141573aa07f81bdd818','BARRELBK.DDD':'b81b4545bbac9a5c504778daa818d18377cb8b27'}
for name,digest in original_shas.items():
    raw=source.read(name)
    assert hashlib.sha1(('blob '+str(len(raw))).encode()+bytes([0])+raw).hexdigest()==digest,name
atlas=source.read('ELBRKCOL.PCX')
assert atlas[:4]==bytes((10,5,1,8)) and atlas[-769]==12
assert atlas[8:12]==bytes((127,0,127,0))
specs=[('CRATE',['YELLOW','DBLACK','WHITE','MPSHADCR'],'Original crate'),
       ('BARREL',['CYELLOW','MPSHADBR','BLACK','MPSHADBA'],'Original barrel'),
       ('ELCRATE',['ELBRKCOL','-','-','-'],'Forest lashing crate'),
       ('ELBARREL',['ELBRKCOL','-','-','-'],'Rope-bound barrel'),
       ('ELCLAY',['ELBRKCOL','-','-','-'],'Ancient clay pot'),
       ('ELURN',['ELBRKCOL','-','-','-'],'Forest stone urn')]
for name,tex,title in specs[2:]:
    raw=source.read(name+'.DDD');m=ddd.decode(raw,name)
    ddd.check(m,name)
    assert len(m.frames)==len(orig.frames) and m.runs()==orig.runs()
    assert len(m.shapes)==1 and np.array_equal(m.shapes[0].bone_joints,orig.shapes[0].bone_joints)
    assert m.shapes[0].triangles<900 and len(m.shapes[0].verts)<700
    assert np.all(m.shapes[0].binds==0)
    p=m.shapes[0].verts.astype(float)*m.unit
    assert p[:,2].min()>=0 and p[:,2].max()<=3.6
    print(name,len(m.shapes[0].verts),m.shapes[0].triangles,'height',float(p[:,2].max()))
orders=[]
for name,tex,title in specs:
    orders+=native.scene_of_pieces([{'part':'base','model':name+'.DDD','textures':tex,'colour':0xffffff}],(1,0,0,0,0))
    orders+=['measure']
    orders += [f'point {x} {y} {z}' for x in [-1.9,1.9] for y in [-1.9,1.9] for z in [0,3.9]]
    for view,yaw,pitch in [('threequarter',35,18),('front',0,12),('top',35,50)]:
        orders += [f'aim {yaw} {pitch} 1',f'shot {out/name}-{view}']
native.run(root/'sfpreview',archive,orders,(460,460))
for name,tex,title in specs:
    for view in ['threequarter','front','top']:
        stem=out/f'{name}-{view}'
        im=native.picture(stem).convert('RGBA')
        assert im.getchannel('A').getbbox(),(name,view)
        if name.startswith('EL'):
            pixels=np.asarray(im).astype(int); rgb=pixels[pixels[:,:,3]>220,:3]
            assert len(rgb)>1000 and np.mean(np.ptp(rgb,axis=1)>14)>.22,(name,view,'palette not visible')
        im.save(str(stem)+'.png')
w,h=460,460
board=Image.new('RGB',(w*3,(h+28)*2),(64,70,77));draw=ImageDraw.Draw(board)
for i,(name,tex,title) in enumerate(specs):
    x=i%3*w;y=i//3*(h+28);im=Image.open(out/f'{name}-threequarter.png').convert('RGBA')
    # preserve native scale; no rescaling between subjects
    im=im.resize((w,h),Image.Resampling.LANCZOS)
    board.paste(im,(x,y+28),im);draw.text((x+8,y+8),title,fill=(255,255,255))
board.save(out/'native-breakables-comparison.png')
print('PASS native models rendered with common camera and original reference objects; no room modified')
