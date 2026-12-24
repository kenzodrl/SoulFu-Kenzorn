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
    "vertices": 714,
    "triangles": 1408,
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
        2.006
      ]
    ],
    "sha256": "343708565716acb9321e36c3a32823383849d3912c2a26a39c01d60acb5f5f32",
    "texture_sha256": "a14e7428ea45854c8ea093a1bd9dbc0ebddb54d296753279999b8a84c10eb57d"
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
        3.885,
        1.376
      ]
    ],
    "sha256": "cfda89ce75690964a7a75dc65f4deb6342cdba1d34904b18b6839f798ef76570",
    "texture_sha256": "b1e1d8e8eb15fb1a3ac0e42b1f5da1ee37dd4706d60c6c48f5f7c1f38853483a"
  },
  {
    "model": "JGJAGUAR.DDD",
    "texture": "JGJAGUT.JPG",
    "vertices": 628,
    "triangles": 1172,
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
        2.4,
        2.29
      ]
    ],
    "sha256": "eae087f61094622a8e9671e194e2aadb68e272efd8e3269cb00473ae573c3733",
    "texture_sha256": "2d7eaf341192be3cb46173900c70fa8b9e46fa9959b025605013d700785e18c1"
  },
  {
    "model": "JGPLANT.DDD",
    "texture": "JGPLANTT.JPG",
    "vertices": 767,
    "triangles": 1362,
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
        1.681,
        3.583
      ]
    ],
    "sha256": "8569ee56caec54fff9a3339aa18fb0308674283b93f3094afdf07626e51d56e7",
    "texture_sha256": "04ab14b037dd1cf3495757a357efb3a4cc949c5f8c30b9850625a9452f3dbde0"
  },
  {
    "model": "JGGOLEM.DDD",
    "texture": "JGGOLEMT.JPG",
    "vertices": 744,
    "triangles": 1376,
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
    "sha256": "d485712e88132c9f19e47848ab53c70511265eae4ad2eb92931e2890611217c3",
    "texture_sha256": "ff1eea98c1a629cca527c32de82421efdade2f60dc2394c2fbb9d59d3b28b62d"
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
# Three model generations at one measured native camera: earlier sculpted,
# fully painted flat version, and the current hybrid. All comparison geometry
# stays private in temporary archives; the canonical game has only current art.
oldrefs={'before':'3d93c6363dc3f93c2da165458b8d8a3c9624e754','painted':'dee21d3a6fef0d0b0ee5dead09e90a4dbf75f767'}
with tempfile.TemporaryDirectory() as td:
    variants={}
    for label,ref in oldrefs.items():
        replace={}
        for group,model,tex,_,_ in groups:
            for name in [model+'.DDD',tex+'.JPG']:
                replace[name]=subprocess.check_output(['git','show',f'{ref}:datadir/{name}'])
        arc=Path(td)/(label+'.sdf');sdf.write_archive(patch.Overlay(source,replace),arc)
        variants[label]=(arc,sdf.open_source(arc))
    variants['revised']=(archive,source)
    for key,(arc,src) in variants.items():
        orders=[]
        for group,model,tex,label,refs in groups:
            orders+=revised(model,tex,src)+['measure',f'bounds {out}/{key}-{group}-bounds.txt']
        native.run(root/'sfpreview',arc,orders,(400,400))
    for key,(arc,src) in variants.items():
        orders=[]
        for group,model,tex,label,refs in groups:
            pts,lo,hi=points_from([get_bounds(out/f'{variant}-{group}-bounds.txt')for variant in variants])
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
    board=Image.new('RGB',(1500,1590),(64,70,77));draw=ImageDraw.Draw(board)
    for j,key in enumerate(['before','painted','revised']):
        for i,view in enumerate(['front','threequarter','side']):
            im=Image.open(out/f'{group}-{key}-{view}.png').convert('RGBA');x=i*500;y=j*530
            board.paste(im,(x,y+28),im);draw.text((x+8,y+8),f'{label} | {dict(before="sculpted",painted="flat painted",revised="hybrid")[key]} | {view}',fill='white')
    board.save(out/f'native-{group}-three-variants.png')
print(json.dumps(records,indent=2))
print('PASS 5 same-camera 1+3 original native style boards and 5 three-generation comparison sheets.')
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
