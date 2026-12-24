"""Focused forest hazard concealment / detector native proof. No user save or SRF edits."""
from pathlib import Path
import math,json,sys,subprocess
from PIL import Image,ImageDraw
from sfpipe import native,room_preview,sdf
root=Path(sys.argv[1]).resolve();root.mkdir(parents=True,exist_ok=True)
source=sdf.open_source(Path(sys.argv[2]));program=str(Path(sys.argv[3]).resolve())
base="6d0e01a877ed1e28a1d398634fa516019834af42"
subprocess.run(['git','diff','--exit-code',base,'HEAD','--','datadir/*.SRF','datadir/PTRAP.SRC','datadir/KZGEAR.SRC','datadir/PELTHRN.SRC','datadir/MAPGEN.SRC','qa/town/jungle-region-manifest.json'],check=True)
manifest=json.loads(Path("qa/town/jungle-region-manifest.json").read_text())
themed=[(s['stem'],o) for s in manifest['rooms'] for o in s.get('props',[]) if o['kind']=='themed-trap']
assert len(themed)==6 and sorted(o['detail'] for _,o in themed)==[244,244,245,245,246,246],themed
# Verify previously targeted real damage/cooldown fixture remain correct, then
# the real two-local-player detector fixture in native terrain.
# Existing native fixture tests varied real attack/poison/escape mechanics.
orders=['room JUNGLE00 WALLSET0 0 0 17 4 1 3 all',f'foresttraptest {root}/native-trap-regression.txt',
        'room JUNGLE00 WALLSET0 0 0 17 4 1 3 all',f'foresthiddencheck {root}/native-hidden-events.txt']
native.run(program,source.path,orders,(440,440))
print((root/'native-trap-regression.txt').read_text())
print((root/'native-hidden-events.txt').read_text())
# Each actual placed thematic hazard captured at a shared world camera.
phases=['ordinary-hidden','hubbin-reveal','gnome-scanner-icon','warning-visible','active-visible','rearmed-hidden']
for stem in ('JUNGLE01','JUNGLE03','JUNGLE04'):
    s=next(s for s in manifest['rooms'] if s['stem']==stem)
    a=next(o for o in s.get('props',[]) if o['kind']=='themed-trap')
    x,y,z=a['pos'];theme={244:'roots',245:'spores',246:'thorns'}[a['detail']]
    L=math.hypot(x,y)or 1;ux,uy=-x/L,-y/L
    view=(x+ux*10-uy*3,y+uy*10+ux*3,z+11.2,x,y,z+1.1)
    eye='eye '+' '.join(f'{c:.3f}'for c in view)
    dest=root/(stem+'-'+theme)
    first=room_preview.orders(source,stem+'.SRF',dest,{},ticks=0)[0].split()
    first[5]='7';first[7]='1';first[8]='3'
    orders=[' '.join(first)]
    for i,label in enumerate(phases):
        orders += [f'foresthidden {x} {y} {i}',eye,f'foresthiddenview {dest}-{label}']
    native.run(program,source.path,orders,(850,640))
    board=Image.new('RGB',(850*3,670*2+25),(64,70,77));draw=ImageDraw.Draw(board)
    for i,label in enumerate(phases):
        im=native.picture(Path(f'{dest}-{label}')).convert('RGB')
        im.save(Path(f'{dest}-{label}.png'))
        xx=i%3*850;yy=i//3*670
        board.paste(im,(xx,yy+30));draw.text((xx+12,yy+9),f'{theme} | {label}',fill='white')
    draw.text((12,670*2+6),'Native capture only: test avatars omitted from rendering, actual detector and activation events tested with two players.',fill='white')
    board.save(root/f'native-{theme}-concealment.png')
print('PASS six exact placements, no SRF or stock trap edits. Three actual placed trap themes, each captured hidden, Hubbin, Scanner icon, warning, active, rearm.')
