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
    "vertices": 674,
    "triangles": 1328,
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
        1.562,
        1.82
      ]
    ],
    "sha256": "5df0eafe8ec182a2806c0a15fdf2f06cebc10b60822c202c4f931bdc7f0b353f",
    "texture_sha256": "45a4fb995c1b6f58daede142d3e4dcc5881a56062282e96a887921cb079fc17f"
  },
  {
    "model": "JGCENTI.DDD",
    "texture": "JGCENTT.JPG",
    "vertices": 1224,
    "triangles": 2260,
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
    "sha256": "4e541395e368577e0058673e6559341dfc069d112bb1b5c3e9b905d6947b1a18",
    "texture_sha256": "2635899f3120418df1906596f44f82007147e95891dbb96abcad8ddcb36cb042"
  },
  {
    "model": "JGJAGUAR.DDD",
    "texture": "JGJAGUT.JPG",
    "vertices": 614,
    "triangles": 1144,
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
        2.32,
        2.29
      ]
    ],
    "sha256": "e3f6d21cc4487e6859a3aef55b7ed759e0dfd8a95b1d9c27f433ef3b9d87896b",
    "texture_sha256": "85fce10b30144062fc11bc42d7078a20771370986c949e9361ea1e26118e9e5a"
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
    "vertices": 720,
    "triangles": 1328,
    "bones": 6,
    "frames": 19,
    "bounds": [
      [
        -3.054,
        -0.944,
        0
      ],
      [
        3.066,
        1.125,
        7.413
      ]
    ],
    "sha256": "45a13c6f3fe52fa6afabd4d3664b7d3d6a3a0192d9e190a2542b413ada21734c",
    "texture_sha256": "9b1c33f102ec423f33823d9dbf26d9f374782b63017f72b266454d33feb2db02"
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

# Special size evidence: real player scale, larger guardian and three native mobs.
hero_frame=stand_file(source,'PLAYER')
hero=['clear','byte 78 2','byte 204 0','setup CPLAYER',native.frame_order((hero_frame,0,0,0,0))]
size_entries=[('Stone Guardian | new size',revised('JGGOLEM','JGGOLEMT')),('Soldier | original hero',hero),
              ('Ogre | original',original('COGRE','OGREBOD0')),('Skulton | original',original('CSKULTON','SKULANIM')),
              ('Lurker | original',original('CLURKER','LURKER'))]
orders=[]
for i,(label,setup) in enumerate(size_entries):orders+=setup+['measure',f'bounds {out}/guardian-size-{i}.txt']
native.run(root/'sfpreview',archive,orders,(440,440))
bounds=[get_bounds(out/f'guardian-size-{i}.txt')for i in range(len(size_entries))]
height=[float(b[1,2]-b[0,2])for b in bounds]
ratio=height[0]/height[1]
assert 1.50<=ratio<=1.70,(height,ratio)
pts,lo,hi=points_from(bounds);orders=[]
for i,(label,setup) in enumerate(size_entries):orders+=setup+['measure']+pts+['aim 35 18 1',f'shot {out}/guardian-hero-scale-{i}']
native.run(root/'sfpreview',archive,orders,(520,520))
board=Image.new('RGB',(520*len(size_entries),566),(64,70,77));draw=ImageDraw.Draw(board)
for i,(label,setup) in enumerate(size_entries):
    stem=out/f'guardian-hero-scale-{i}';im=native.picture(stem).convert('RGBA');assert im.getchannel('A').getbbox()
    im.save(str(stem)+'.png');board.paste(im,(i*520,30),im);draw.text((i*520+11,8),f'{label} | height {height[i]:.2f}',fill='white')
draw.text((12,550),f'Real native posed height ratio: Guardian / Soldier = {ratio:.2f}x | shared world scale',fill=(210,216,219))
board.save(out/'native-guardian-hero-scale.png')
print('PASS native guardian actual model/rig scaled, not camera resize:',height,'ratio',ratio)
(out/'native-guardian-real-scale.json').write_text(json.dumps({'height':height,'ratio':ratio,'labels':[x[0]for x in size_entries]},indent=2))
