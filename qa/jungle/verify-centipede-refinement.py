"""Native same-camera before/revised centipede and original creature comparison."""
from pathlib import Path
from sfpipe import native,sdf,patch,ddd
from PIL import Image,ImageDraw
import subprocess,sys,numpy as np,tempfile
root=Path(sys.argv[1]).resolve();archive=root/'datafile.sdf';source=sdf.open_source(str(archive))
out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
old='ed5f2c71ddf332b221d8aaefe4a91696fd61f0fb'
before={f:subprocess.check_output(['git','show',f'{old}:datadir/{f}']) for f in ['JGCENTI.DDD','JGCENTT.JPG']}
views=[('front',0,10),('threequarter',35,18),('side',90,10),('back',180,10)]
def shots(label,arc):
    orders=native.scene_of_pieces([{'part':'base','model':'JGCENTI.DDD','textures':['JGCENTT','JGCENTT','-','-'],'colour':0xffffff}],(1,0,0,0,0))
    orders+=['measure','point -2.25 -4.15 0','point 2.25 4.15 2.20']
    for view,a,b in views:orders += [f'aim {a} {b} 1',f'shot {out}/{label}-{view}']
    native.run(root/'sfpreview',arc,orders,(520,520))
    for view,_,_ in views:
        stem=out/f'{label}-{view}';im=native.picture(stem).convert('RGBA')
        assert im.getchannel('A').getbbox(),label
        im.save(str(stem)+'.png')
with tempfile.TemporaryDirectory() as td:
    oldarc=Path(td)/'old.sdf';sdf.write_archive(patch.Overlay(source,before),oldarc)
    shots('centipede-before',oldarc)
shots('centipede-revised',archive)
# True original anatomy at shared world scale: native creature setup.
orders=[]
for script in ('CROACHIE','CTRANCH'):
    orders+=['clear','byte 78 2','byte 240 0',f'setup {script}',native.frame_order((1,0,0,0,0)),
             'measure','point -5.0 -5.0 0','point 5.0 5.0 4.0','aim 35 18 1',f'shot {out}/original-{script}']
orders+=native.scene_of_pieces([{'part':'base','model':'JGCENTI.DDD','textures':['JGCENTT','JGCENTT','-','-'],'colour':0xffffff}],(1,0,0,0,0))
orders+=['measure','point -5.0 -5.0 0','point 5.0 5.0 4.0','aim 35 18 1',f'shot {out}/centipede-scale']
native.run(root/'sfpreview',archive,orders,(520,520))
for k in ('original-CROACHIE','original-CTRANCH','centipede-scale'):
    img=native.picture(out/k).convert('RGBA');assert img.getchannel('A').getbbox(),k
    img.save(out/f'{k}.png')
board=Image.new('RGB',(520*4,548*2),(64,70,77));draw=ImageDraw.Draw(board)
for j,label in enumerate(('centipede-before','centipede-revised')):
    for i,(view,_,_) in enumerate(views):
        im=Image.open(out/f'{label}-{view}.png').convert('RGBA');x=i*520;y=j*548
        board.paste(im,(x,y+28),im);draw.text((x+10,y+9),f'{label} | {view}',fill='white')
board.save(out/'native-centipede-before-after.png')
scale=Image.new('RGB',(520*3,548),(64,70,77));draw=ImageDraw.Draw(scale)
for i,k in enumerate(('original-CROACHIE','centipede-scale','original-CTRANCH')):
    im=Image.open(out/f'{k}.png').convert('RGBA');scale.paste(im,(i*520,28),im);draw.text((i*520+10,9),k,fill='white')
scale.save(out/'native-centipede-original-creatures-scale.png')
print('PASS before/after native poses at same camera; original roach and tranch inline scale.')
