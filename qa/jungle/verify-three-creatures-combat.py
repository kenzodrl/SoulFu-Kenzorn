"""Actual native combat and model-preservation checks; no campaign build."""
from pathlib import Path
import sys,subprocess,hashlib,json
from PIL import Image
from sfpipe import sdf,srf,native,room_preview
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
source=sdf.open_source(root/'datafile.sdf')
base='08a361312382a5b95fe9a840761d1dadc9a5bdad'
def git(p):return subprocess.check_output(['git','show',base+':'+p])
for f in ['JGCENTI.DDD','JGCENTT.JPG','JGPLANT.DDD','JGPLANTT.JPG','JGDRAGON.DDD','JGDRAGT.JPG']:
 assert source.read(f)==git('datadir/'+f),f
count=0
for i in range(13):
 n='JUNGLE%02d.SRF'%i;a=git('datadir/'+n);b=source.read(n);assert len(a)==len(b)
 old=srf.decode(a,n);new=srf.decode(b,n)
 o=int.from_bytes(a[76:80],'big');assert a[:o+4]==b[:o+4]
 for j,(p,q) in enumerate(zip(old.groups[0],new.groups[0])):
  if p.name in ('CJPCENT.RUN','CJPPLANT.RUN','CJPDRAG.RUN'):
   assert p.team==0 and q.team==1 and p.pack()[:14]==q.pack()[:14] and p.pack()[15:]==q.pack()[15:],(n,p.name)
   count+=1
  else:assert p.pack()==q.pack(),(n,p.name)
assert count==40
for n in ['ELFTWN0','JUNGBOS0','JUNGBOS1','JUNGSHRN','JUNGCAV0']:
 assert source.read(n+'.SRF')==git('datadir/'+n+'.SRF')
first=room_preview.orders(source,'JUNGBOS1.SRF',out/'room',{},ticks=0)[0]
native.run(root/'sfpreview',source.path,[first,f'jgmobtest {out}/native-combat-report.txt'],(64,48),timeout=900)
print((out/'native-combat-report.txt').read_text())
for i,name in enumerate(['centipede','plant','dragonfly']):
 native.run(root/'sfpreview',source.path,[first,f'jgmobstage {i} 1 0',f'jgmobrender {out}/{name}'],(800,600),timeout=900)
 images=[native.picture(out/f'{name}-{j:02d}').convert('RGB')for j in range(24)]
 gif=[im.resize((480,360),Image.Resampling.LANCZOS).quantize(colors=128) for im in images]
 gif[0].save(out/f'{name}-native-combat.gif',save_all=True,append_images=gif[1:],duration=50,loop=0,optimize=True)
 for j in (3,8,15):images[j].save(out/f'{name}-{j:02d}.png')
native.run(root/'sfpreview',source.path,[first,f'jgmobturn {out}/turn'],(800,600),timeout=900)
images=[native.picture(out/f'turn-{j:02d}').convert('RGB')for j in range(40)]
gif=[im.resize((480,360),Image.Resampling.LANCZOS).quantize(colors=128) for im in images]
gif[0].save(out/'centipede-native-turn.gif',save_all=True,append_images=gif[1:],duration=50,loop=0,optimize=True)
for q in out.glob("*.gif"):assert q.stat().st_size<5_000_000,q
print((out/'turn-report.txt').read_text())
