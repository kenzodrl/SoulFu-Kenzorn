"""Compare revised native jungle models with exactly three classic native mobs.
All four in each board use one union bounding volume, same world scale,
same 35 degree camera, original ACT_STAND (not boning) frame and cartoon renderer.
"""
from pathlib import Path
import hashlib,json,subprocess,sys,tempfile,itertools
import numpy as np
from PIL import Image,ImageDraw
from sfpipe import ddd,sdf,native,patch
root=Path(sys.argv[1]).resolve();archive=root/'datafile.sdf';source=sdf.open_source(str(archive))
out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
expected=[
  {
    "model": "JGFROG.DDD",
    "texture": "JGFROGT.JPG",
    "vertices": 976,
    "triangles": 1828,
    "bones": 5,
    "frames": 19,
    "bounds": [
      [
        -1.791,
        -1.47,
        0.045
      ],
      [
        1.791,
        1.578,
        1.916
      ]
    ],
    "sha256": "62745bf5568d1013f0cac8aa694652e3c41742799bead275d8ab292681afa134",
    "texture_sha256": "6b610d5881c221962e35e5ee13d4c090e5bc2ec20cf5d4a1b84c29cc9cd5db23"
  },
  {
    "model": "JGCENTI.DDD",
    "texture": "JGCENTT.JPG",
    "vertices": 1258,
    "triangles": 2282,
    "bones": 25,
    "frames": 19,
    "bounds": [
      [
        -2.05,
        -3.714,
        0.016
      ],
      [
        1.95,
        3.851,
        1.376
      ]
    ],
    "sha256": "72a8fd1e8bdef7954d574920221fac8635cbab5e71ff33735935e62bb7580c6d",
    "texture_sha256": "f9ac128c976cb2ea368feb121d24f2933a0d99dff182b64c9bb6e546a78a61f3"
  },
  {
    "model": "JGJAGUAR.DDD",
    "texture": "JGJAGUT.JPG",
    "vertices": 872,
    "triangles": 1540,
    "bones": 7,
    "frames": 19,
    "bounds": [
      [
        -0.937,
        -3.212,
        0
      ],
      [
        0.924,
        2.393,
        2.29
      ]
    ],
    "sha256": "9cbd05b5ff7e57f88c99a7afee69d091ab8192231cac415c12a4831eb28dd449",
    "texture_sha256": "8f776db0a685d11ae49f5759b0b7e214acea72cf5ef122b91b9f1bc496b915e3"
  },
  {
    "model": "JGPLANT.DDD",
    "texture": "JGPLANTT.JPG",
    "vertices": 725,
    "triangles": 1278,
    "bones": 4,
    "frames": 7,
    "bounds": [
      [
        -1.466,
        -1.315,
        -0.01
      ],
      [
        1.581,
        1.672,
        3.583
      ]
    ],
    "sha256": "3774fdfdbb17bd0cd84125a0162d5f07808de693a84e6f7167921df4d9d7f605",
    "texture_sha256": "04ab14b037dd1cf3495757a357efb3a4cc949c5f8c30b9850625a9452f3dbde0"
  },
  {
    "model": "JGGOLEM.DDD",
    "texture": "JGGOLEMT.JPG",
    "vertices": 863,
    "triangles": 1554,
    "bones": 6,
    "frames": 19,
    "bounds": [
      [
        -2.036,
        -0.629,
        -0.002
      ],
      [
        2.044,
        0.75,
        4.94
      ]
    ],
    "sha256": "eaac1c323b743be75587c35dc1cdbdbca3fb16ff888ad53c5f17787b0e2d40d4",
    "texture_sha256": "97f9a25a938717ab3da2afc076d5a316d56746623cdc65adb00b51a17a1a6c33"
  }
]
for rec in expected:
    raw=source.read(rec['model']);tex=source.read(rec['texture'])
    assert hashlib.sha256(raw).hexdigest()==rec['sha256']
    assert hashlib.sha256(tex).hexdigest()==rec['texture_sha256']
    m=ddd.decode(raw,rec['model']);ddd.check(m,rec['model'])
    assert ddd.encode(m)==raw and len(m.shapes[0].verts)==rec['vertices']
    assert m.shapes[0].triangles==rec['triangles']
groups=[
 ('frog','JGFROG','JGFROGT','Poison Frog', [('CRAT','RAT','Great Rat'),('CSLIME','SLIME','Slime'),('CSNAKE','SNAKE','Snake')]),
 ('centipede','JGCENTI','JGCENTT','Giant Centipede',[('CTRANCH','TRANCH','Tranch'),('CGRUBMUM','GRUBMUM','Grub Mum'),('CGRUBBUG','GRUBBUG','Grub Bug')]),
 ('jaguar','JGJAGUAR','JGJAGUT','Shadow Jaguar',[('CWUFF','WUFFANIM','Wuff'),('CKITTEN','KITTANIM','Kitten'),('CRAT','RAT','Great Rat')]),
 ('plant','JGPLANT','JGPLANTT','Carnivorous Plant',[('CMUSHI','MUSHI','Mushi'),('CLUMPKIN','LUMPANIM','Lumpkin'),('CGRUBBUG','GRUBBUG','Grub Bug')]),
 ('guardian','JGGOLEM','JGGOLEMT','Stone Guardian',[('CPORC','PORCANIM','Porc'),('CSKULTON','SKULANIM','Skulton'),('COGRE','OGREBOD0','Ogre')])]
def stand_file(src,base):
    m=ddd.decode(src.read(base+'.DDD'),base)
    runs=[(st,length) for act,st,length in m.runs() if act==1]
    if not runs:raise RuntimeError(f'{base}: no native standing action')
    st,n=runs[0]
    return st+min(3,n-1)
def revised(model,tex,src=source):
    return native.scene_of_pieces([{'part':'base','model':model+'.DDD','textures':[tex,tex,'-','-'],'colour':0xffffff}],(stand_file(src,model),0,0,0,0))
def original(actor,model):
    frame=stand_file(source,model)
    return ['clear','byte 78 1','byte 240 0',f'setup {actor}',native.frame_order((frame,0,0,0,0))]
def get_bounds(stem):
    a=np.loadtxt(stem).reshape(2,3);assert np.all(np.isfinite(a)) and np.all(a[1]>=a[0])
    return a
def points_from(bounds):
    lo=np.min([b[0] for b in bounds],axis=0);hi=np.max([b[1] for b in bounds],axis=0)
    assert np.ptp(np.vstack([lo,hi]),axis=0).max()>0
    lo=lo-.10;hi=hi+.10
    return [f'point {x:.5f} {y:.5f} {z:.5f}' for x,y,z in itertools.product((lo[0],hi[0]),(lo[1],hi[1]),(lo[2],hi[2]))],lo,hi
# Bounds measured after actual native posing, not just the DDD mesh coordinate file.
scene={};orders=[];records={}
for group,model,tex,label,refs in groups:
    entries=[(label,revised(model,tex),stand_file(source,model))]
    entries += [(label0,original(actor,base),stand_file(source,base))for actor,base,label0 in refs]
    scene[group]=entries
    for i,(label0,setup,frame) in enumerate(entries):
        orders += setup + ['measure',f'bounds {out}/{group}-{i}-bounds.txt']
native.run(root/'sfpreview',archive,orders,(440,440))
orders=[]
for group,model,tex,label,refs in groups:
    entries=scene[group];bounds=[get_bounds(out/f'{group}-{i}-bounds.txt')for i in range(4)]
    points,lo,hi=points_from(bounds)
    records[group]={'camera_bounds':[lo.tolist(),hi.tolist()],'native_stand_frames':[x[2]for x in entries],
                    'characters':[x[0]for x in entries],'posed_bounds':[b.tolist()for b in bounds]}
    for i,(label0,setup,frame) in enumerate(entries):
        orders+=setup+['measure']+points+['aim 35 18 1',f'shot {out}/style-{group}-{i}']
native.run(root/'sfpreview',archive,orders,(520,520))
for group,model,tex,label,refs in groups:
    board=Image.new('RGB',(520*4,566),(64,70,77));draw=ImageDraw.Draw(board)
    for i,(label0,setup,frame) in enumerate(scene[group]):
        stem=out/f'style-{group}-{i}';im=native.picture(stem).convert('RGBA')
        assert im.getchannel('A').getbbox(),(group,i,label0)
        im.save(str(stem)+'.png')
        board.paste(im,(i*520,30),im);draw.text((i*520+11,8),label0+(' | revised' if i==0 else ' | original'),fill='white')
    draw.text((12,550),'Native SoulFu renderer | same camera, angle and world scale in all four slots',fill=(210,216,219))
    board.save(out/f'native-{group}-style-comparison.png')
(out/'native-style-poses.json').write_text(json.dumps(records,indent=2))
# Independent same-camera old/new art views for the five classic artistic revisions.
base='3d93c6363dc3f93c2da165458b8d8a3c9624e754'
before={}
for group,model,tex,label,refs in groups:
    for name in [model+'.DDD',tex+'.JPG']:
        before[name]=subprocess.check_output(['git','show',f'{base}:datadir/{name}'])
with tempfile.TemporaryDirectory() as td:
    oldarc=Path(td)/'old.sdf';sdf.write_archive(patch.Overlay(source,before),oldarc);old=sdf.open_source(oldarc)
    orders=[]
    for group,model,tex,label,refs in groups:
        orders+=revised(model,tex,old)+['measure',f'bounds {out}/old-{group}-bounds.txt']
    native.run(root/'sfpreview',oldarc,orders,(400,400))
    for arc,src,key in [(oldarc,old,'before'),(archive,source,'revised')]:
        orders=[]
        for group,model,tex,label,refs in groups:
            pts,lo,hi=points_from([get_bounds(out/f'{group}-0-bounds.txt'),get_bounds(out/f'old-{group}-bounds.txt')])
            orders+=revised(model,tex,src)+['measure']+pts
            for view,a,b in [('front',0,10),('threequarter',35,18),('side',90,10),('back',180,10)]:
                orders += [f'aim {a} {b} 1',f'shot {out}/{group}-{key}-{view}']
        native.run(root/'sfpreview',arc,orders,(500,500))
        for group,model,tex,label,refs in groups:
            for view in ['front','threequarter','side','back']:
                stem=out/f'{group}-{key}-{view}';im=native.picture(stem).convert('RGBA');assert im.getchannel('A').getbbox()
                im.save(str(stem)+'.png')
for group,model,tex,label,refs in groups:
    board=Image.new('RGB',(2000,1060),(64,70,77));draw=ImageDraw.Draw(board)
    for j,key in enumerate(['before','revised']):
        for i,view in enumerate(['front','threequarter','side','back']):
            im=Image.open(out/f'{group}-{key}-{view}.png').convert('RGBA');x=i*500;y=j*530
            board.paste(im,(x,y+28),im);draw.text((x+8,y+8),f'{label} | {key} | {view}',fill='white')
    board.save(out/f'native-{group}-before-after.png')
print(json.dumps(records,indent=2))
print('PASS 5 boards of exactly 1 revised and 3 original native standing poses, same measured camera extents and angle, 5 old/new comparisons.')
