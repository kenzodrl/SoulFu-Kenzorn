"""Native visual proof for forest trap meshes and original player scale."""
from pathlib import Path
from PIL import Image, ImageDraw
from sfpipe import ddd,sdf,native
import numpy as np,sys
root=Path(sys.argv[1]);archive=root/'datafile.sdf';source=sdf.open_source(str(archive))
out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
base=ddd.decode(source.read('CRATE.DDD'),'CRATE')
specs=[('ELROOT','Vine snare'),('ELSPORE','Spore mushrooms'),('ELTHRN','Thorn flower')]
orders=[]
for name,label in specs:
    for n in range(3):
        key=name+str(n)
        m=ddd.decode(source.read(key+'.DDD'),key);ddd.check(m,key)
        assert len(m.frames)==len(base.frames) and m.runs()==base.runs(),key
        verts=m.shapes[0].verts.astype(float)*m.unit
        assert verts[:,2].min()>=-.08 and verts[:,2].max()<=3.4,key
        assert np.ptp(verts[:,0])<5.4 and np.ptp(verts[:,1])<5.4,key
        print(key,len(m.shapes[0].verts),m.shapes[0].triangles,'dimensions',np.ptp(verts,axis=0))
        orders+=native.scene_of_pieces([{'part':'base','model':key+'.DDD','textures':['ELTRAPCL','-','-','-'],'colour':0xffffff}],(1,0,0,0,0))
        orders+=['measure','point -2.75 -2.75 0','point 2.75 2.75 5.3','aim 35 24 1',f'shot {out}/{key}-threequarter','aim 35 65 1',f'shot {out}/{key}-top']
orders+=['clear','byte 78 1','byte 204 0','setup CPLAYER',native.frame_order((1,0,0,0,0)),
    'measure','point -2.75 -2.75 0','point 2.75 2.75 5.3','aim 35 24 1',f'shot {out}/original-player-scale']
native.run(root/'sfpreview',archive,orders,(420,420))
board=Image.new('RGB',(420*4,448*3),(64,70,77));draw=ImageDraw.Draw(board)
for j,(name,label) in enumerate(specs):
    for i,state in enumerate(['Idle','Warning','Active']):
        key=name+str(i)
        for view in ['threequarter','top']:
            stem=out/f'{key}-{view}';im=native.picture(stem).convert('RGBA');assert im.getchannel('A').getbbox(),(key,view)
            pixels=np.asarray(im).astype(int);rgb=pixels[pixels[:,:,3]>220,:3]
            assert len(rgb)>100 and np.mean(np.ptp(rgb,axis=1)>14)>.16,(key,view,'palette visibility')
            im.save(str(stem)+'.png')
            if view=='threequarter':
                x=i*420;y=j*448;board.paste(im,(x,y+28),im);draw.text((x+8,y+8),f'{label} | {state}',fill='white')
im=native.picture(out/'original-player-scale').convert('RGBA');assert im.getchannel('A').getbbox()
im.save(out/'original-player-scale.png')
for j in range(3):
    board.paste(im,(1260,j*448+28),im);draw.text((1268,j*448+8),'Original character | same scale',fill='white')
board.save(out/'native-forest-traps-all-states.png')
print('PASS 9 distinct native trap state models, exact original static skeleton and native player reference.')

# Real game script behavior in private native forest room. Visual artifact was
# written already so it can still be inspected if a focused fixture fails.
orders=['room JUNGLE00 WALLSET0 0 0 17 4 1 3 all',f'foresttraptest {out}/native-trap-events.txt']
native.run(root/'sfpreview',archive,orders,(360,360))
print((out/'native-trap-events.txt').read_text())
