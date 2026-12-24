"""Native same-camera before/revised frog and original creature comparison."""
from pathlib import Path
from sfpipe import native,sdf,patch,ddd
from PIL import Image,ImageDraw
import subprocess,sys,numpy as np,tempfile
root=Path(sys.argv[1]).resolve();archive=root/'datafile.sdf';source=sdf.open_source(str(archive))
out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
old='bc3ccb9b56e9c68ae32e7f573f6ef7983c0fd991'
before={f:subprocess.check_output(['git','show',f'{old}:datadir/{f}']) for f in ['JGFROG.DDD','JGFROGT.JPG']}
views=[('front',0,10),('threequarter',35,18),('side',90,10),('back',180,10)]
def shots(label,arc):
    orders=native.scene_of_pieces([{'part':'base','model':'JGFROG.DDD','textures':['JGFROGT','JGFROGT','-','-'],'colour':0xffffff}],(1,0,0,0,0))
    orders+=['measure','point -1.95 -1.80 0','point 1.95 1.80 2.50']
    for view,a,b in views:orders += [f'aim {a} {b} 1',f'shot {out}/{label}-{view}']
    native.run(root/'sfpreview',arc,orders,(520,520))
    for view,_,_ in views:
        stem=out/f'{label}-{view}';im=native.picture(stem).convert('RGBA')
        assert im.getchannel('A').getbbox(),label
        im.save(str(stem)+'.png')
with tempfile.TemporaryDirectory() as td:
    oldarc=Path(td)/'old.sdf';sdf.write_archive(patch.Overlay(source,before),oldarc)
    shots('frog-before',oldarc)
shots('frog-revised',archive)
# True original anatomy at shared world scale: native creature setup.
orders=[]
for script in ('CRAT','CWUFF'):
    orders+=['clear','byte 78 2','byte 240 0',f'setup {script}',native.frame_order((1,0,0,0,0)),
             'measure','point -3.0 -3.0 0','point 3.0 3.0 4.0','aim 35 18 1',f'shot {out}/original-{script}']
orders+=native.scene_of_pieces([{'part':'base','model':'JGFROG.DDD','textures':['JGFROGT','JGFROGT','-','-'],'colour':0xffffff}],(1,0,0,0,0))
orders+=['measure','point -3.0 -3.0 0','point 3.0 3.0 4.0','aim 35 18 1',f'shot {out}/frog-scale']
native.run(root/'sfpreview',archive,orders,(520,520))
for k in ('original-CRAT','original-CWUFF','frog-scale'):
    img=native.picture(out/k).convert('RGBA');assert img.getchannel('A').getbbox(),k
    img.save(out/f'{k}.png')
board=Image.new('RGB',(520*4,548*2),(64,70,77));draw=ImageDraw.Draw(board)
for j,label in enumerate(('frog-before','frog-revised')):
    for i,(view,_,_) in enumerate(views):
        im=Image.open(out/f'{label}-{view}.png').convert('RGBA');x=i*520;y=j*548
        board.paste(im,(x,y+28),im);draw.text((x+10,y+9),f'{label} | {view}',fill='white')
board.save(out/'native-frog-before-after.png')
scale=Image.new('RGB',(520*3,548),(64,70,77));draw=ImageDraw.Draw(scale)
for i,k in enumerate(('original-CRAT','frog-scale','original-CWUFF')):
    im=Image.open(out/f'{k}.png').convert('RGBA');scale.paste(im,(i*520,28),im);draw.text((i*520+10,9),k,fill='white')
scale.save(out/'native-frog-original-creatures-scale.png')
print('PASS before/after native poses at same camera; original rat and Wuff inline scale.')
