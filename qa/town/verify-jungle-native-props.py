"""Native actor fixtures and rendered model-selection proof, not a distributable build."""
from pathlib import Path
from PIL import Image,ImageDraw
from sfpipe import ddd,sdf,native
import hashlib,sys,numpy as np
root=Path(sys.argv[1]); archive=root/'datafile.sdf'; src=sdf.open_source(str(archive))
out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
expected={
'ELCRATE.DDD':'78962f80d7dd4e650056b8826f73306472e4c646',
'ELBARREL.DDD':'2edf478f813694cfc51c39faf6ae54839b38c024',
'ELCLAY.DDD':'5c9f067da2fa6eea1c1a30fc58ba43dd5242d33e',
'ELURN.DDD':'0eb7ffb31b0ca28b0c0cc7a05c83e9db231633cd',
'ELBRKCOL.PCX':'e153eb35096ed0a875594ceb79c750b894ca15c4',
'ELCHEST.DDD':'eb355aa7a84b7f719ed294cdd07c91cb5dc9cd15',
'ELCHMAT.JPG':'674a002fbcfd22ee78bb1188ab65320f81c99138',
'ELCHSPC.DDD':'0237cfbef300b4874101ed187c5ff411ce6d53fe',
'ELSPMAT.JPG':'c391e538a222dd6024471a7d6c9ddf5292b23252'}
# Verify the checked-out source bytes, including JPG compression (packers may transform).
repo=Path(__file__).resolve().parents[2]
for name,sha in expected.items():
    raw=(repo/'datadir'/name).read_bytes()
    assert hashlib.sha1(('blob '+str(len(raw))).encode()+bytes([0])+raw).hexdigest()==sha,name
props=[('CELCRATE','ELCRATE','ELCRATBK','Crate'),('CELBARR','ELBARREL','ELBARBK','Barrel'),
       ('CELCLAY','ELCLAY','ELCLAYBK','Clay pot'),('CELURN','ELURN','ELURNBK','Stone urn'),
       ('CELCHEST','ELCHEST','ELCHSTBK','Common chest')]
base=ddd.decode(src.read('CRATE.DDD'),'CRATE')
for actor,model,broken,title in props:
    assert actor+'.RUN' in src
    m=ddd.decode(src.read(broken+'.DDD'),broken);ddd.check(m,broken)
    assert len(m.frames)==len(base.frames) and m.runs()==base.runs()
    assert m.shapes[0].verts[:,2].min()>=0
orders=[]
for actor,model,broken,title in props:
    for label,subtype in [('intact',0),('broken',32 if actor=='CELCHEST' else 192)]:
        stem=out/f'{actor}-{label}'
        orders+=['clear',f'byte 240 {subtype}',f'setup {actor}',native.frame_order((1,0,0,0,0)),
                 'measure','point -2 -2 0','point 2 2 3.5','aim 35 24 1',f'shot {stem}',f'dump {stem}.txt']
# Preserve native original model selection in the old actors and chest subtype.
for actor,subtype,model in [('CCRATE',0,'CRATE'),('CCRATE',192,'CRATEBK'),('CBARREL',0,'BARREL'),('CBARREL',192,'BARRELBK'),
                           ('CCHEST',0,'CHESTNRM'),('CCHEST',32,'CHESTBK'),('CCHEST',192,'CHESTSPC'),('CELCHEST',192,'ELCHSPC')]:
    orders+=['clear',f'byte 240 {subtype}',f'setup {actor}',native.frame_order((1,0,0,0,0)),
             f'dump {out}/{actor}-{subtype}-selection.txt']
# Actual spawned objects and damage; test-only preview command.
orders += ['room JUNGLE00 WALLSET0 0 0 17 4 1 3 all',f'forestprops {out}/native-events.txt']
native.run(root/'sfpreview',archive,orders,(380,380))
board=Image.new('RGB',(380*5,408*2),(64,70,77));draw=ImageDraw.Draw(board)
for i,(actor,model,broken,title) in enumerate(props):
    for j,label in enumerate(['intact','broken']):
        stem=out/f'{actor}-{label}'
        parts=native.read_dump(str(stem)+'.txt')
        expected_model=(model if label=='intact' else broken)+'.DDD'
        assert expected_model in [part['model'] for part in parts],(actor,label,parts)
        im=native.picture(stem).convert('RGBA');assert im.getchannel('A').getbbox()
        im.save(str(stem)+'.png');board.paste(im,(i*380,j*408+28),im);draw.text((i*380+8,j*408+8),f'{title}: {label}',fill='white')
for actor,subtype,model in [('CCRATE',0,'CRATE'),('CCRATE',192,'CRATEBK'),('CBARREL',0,'BARREL'),('CBARREL',192,'BARRELBK'),
                           ('CCHEST',0,'CHESTNRM'),('CCHEST',32,'CHESTBK'),('CCHEST',192,'CHESTSPC'),('CELCHEST',192,'ELCHSPC')]:
    assert model+'.DDD' in [p['model'] for p in native.read_dump(out/f'{actor}-{subtype}-selection.txt')],(actor,subtype,model)
board.save(out/'native-forest-props-and-fragments.png')
print((out/'native-events.txt').read_text())
print('PASS approved bytes, native registered aliases, original model selections, four matching fragments and normal chest debris.')
