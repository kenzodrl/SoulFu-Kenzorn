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
    "vertices": 946,
    "triangles": 1816,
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
        1.576,
        1.868
      ]
    ],
    "sha256": "af8b368676003d2901be7a8f9488cd122d577d8ce7a814a687c42bcb292bf136",
    "texture_sha256": "fce310040da4fe4132c89566598d3779d12f86c0591359ac0a175355d783b517"
  },
  {
    "model": "JGCENTI.DDD",
    "texture": "JGCENTT.JPG",
    "vertices": 1330,
    "triangles": 2448,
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
    "sha256": "bd3697a2d39e30bc4b67fb6138b5c8a9cddacd681c716a96d77ca98da8df8160",
    "texture_sha256": "de5ab34fcf13fca672aa63c597f6ea120c65793a5f521571d3dc49736d6566d8"
  },
  {
    "model": "JGJAGUAR.DDD",
    "texture": "JGJAGUT.JPG",
    "vertices": 780,
    "triangles": 1388,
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
    "sha256": "f5d566fc99435804e3c20eb38789c148234e7f09f54bbc1ff3ad029aefef4b0a",
    "texture_sha256": "6dc18d554666ec873989d262b10e77268299b1c9533843b935f63b0c5e3ccb6f"
  },
  {
    "model": "JGPLANT.DDD",
    "texture": "JGPLANTT.JPG",
    "vertices": 901,
    "triangles": 1582,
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
    "sha256": "18f1861421edbfcfec4853f10114a5482231b3b148d45cca2d94343d04d1958c",
    "texture_sha256": "00a93b232453ca3dc7b5f87bd5e8f1374396a8fcb1dad7cd2c798cd68fbcdf32"
  },
  {
    "model": "JGGOLEM.DDD",
    "texture": "JGGOLEMT.JPG",
    "vertices": 926,
    "triangles": 1664,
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
    "sha256": "a7c4872f205670a72a9aa0ad5c4651aa3647f188a0ccfd4061c8bb0617ca3ccc",
    "texture_sha256": "11b032bb348199f2951eb80e266c71218499628679163fcbf356b5eca84d9ccf"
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
 ('centipede','JGCENTI','JGCENTT','Giant Centipede',[('CTRANCH','TRANCH','Tranch'),('CROACHIE','ROACHIE','Roachie'),('CGRUBBUG','GRUBBUG','Grub Bug')]),
 ('jaguar','JGJAGUAR','JGJAGUT','Shadow Jaguar',[('CWUFF','WUFFANIM','Wuff'),('CKITTEN','KITTANIM','Kitten'),('CRAT','RAT','Great Rat')]),
 ('plant','JGPLANT','JGPLANTT','Carnivorous Plant',[('CMUSHI','MUSHI','Mushi'),('CLUMPKIN','LUMPANIM','Lumpkin'),('CGRUBBUG','GRUBBUG','Grub Bug')]),
 ('guardian','JGGOLEM','JGGOLEMT','Stone Guardian',[('CLURKER','LURKER','Lurker'),('CSKULTON','SKULANIM','Skulton'),('COGRE','OGREBOD0','Ogre')])]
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
# Independent same-camera old/new art views for the final three revisions.
base='ed5f2c71ddf332b221d8aaefe4a91696fd61f0fb'
before={}
for group,model,tex,label,refs in groups[2:]:
    for name in [model+'.DDD',tex+'.JPG']:
        before[name]=subprocess.check_output(['git','show',f'{base}:datadir/{name}'])
with tempfile.TemporaryDirectory() as td:
    oldarc=Path(td)/'old.sdf';sdf.write_archive(patch.Overlay(source,before),oldarc);old=sdf.open_source(oldarc)
    orders=[]
    for group,model,tex,label,refs in groups[2:]:
        orders+=revised(model,tex,old)+['measure',f'bounds {out}/old-{group}-bounds.txt']
    native.run(root/'sfpreview',oldarc,orders,(400,400))
    for arc,src,key in [(oldarc,old,'before'),(archive,source,'revised')]:
        orders=[]
        for group,model,tex,label,refs in groups[2:]:
            pts,lo,hi=points_from([get_bounds(out/f'{group}-0-bounds.txt'),get_bounds(out/f'old-{group}-bounds.txt')])
            orders+=revised(model,tex,src)+['measure']+pts
            for view,a,b in [('front',0,10),('threequarter',35,18),('side',90,10),('back',180,10)]:
                orders += [f'aim {a} {b} 1',f'shot {out}/{group}-{key}-{view}']
        native.run(root/'sfpreview',arc,orders,(500,500))
        for group,model,tex,label,refs in groups[2:]:
            for view in ['front','threequarter','side','back']:
                stem=out/f'{group}-{key}-{view}';im=native.picture(stem).convert('RGBA');assert im.getchannel('A').getbbox()
                im.save(str(stem)+'.png')
for group,model,tex,label,refs in groups[2:]:
    board=Image.new('RGB',(2000,1060),(64,70,77));draw=ImageDraw.Draw(board)
    for j,key in enumerate(['before','revised']):
        for i,view in enumerate(['front','threequarter','side','back']):
            im=Image.open(out/f'{group}-{key}-{view}.png').convert('RGBA');x=i*500;y=j*530
            board.paste(im,(x,y+28),im);draw.text((x+8,y+8),f'{label} | {key} | {view}',fill='white')
    board.save(out/f'native-{group}-before-after.png')
print(json.dumps(records,indent=2))
print('PASS 5 boards of exactly 1 revised and 3 original native standing poses, same measured camera extents and angle, 3 old/new comparisons.')
