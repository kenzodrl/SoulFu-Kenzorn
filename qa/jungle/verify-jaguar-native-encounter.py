"""Actual SRF Jaguar encounter, reward and KZS2 proof."""
from pathlib import Path
import sys,subprocess,hashlib,json
from PIL import Image
from sfpipe import sdf,srf,native,room_preview
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(root/'datafile.sdf')
base='75f6d52bfd79d6810fb457f69294378bc78984ed';approved='ccc334215b9256e186df6f91531ef6b434bcc4d3'
for n in ['ELFTWN0']+['JUNGLE%02d'%i for i in range(13)]+['JUNGBOS1','JUNGSHRN','JUNGCAV0']:
 assert src.read(n+'.SRF')==subprocess.check_output(['git','show',base+':datadir/'+n+'.SRF']),n
for n in ['JSOVJAG.DDD','JSOVJAT.PCX']:
 assert src.read(n)==subprocess.check_output(['git','show',approved+':datadir/'+n]),n
old=subprocess.check_output(['git','show',base+':datadir/JUNGBOS0.SRF']);raw=src.read('JUNGBOS0.SRF')
assert len(raw)==len(old)+22
o=int.from_bytes(old[76:80],'big')
assert old[:o+2]==raw[:o+2] and raw[o+4:len(old)]==old[o+4:]
a,b=srf.decode(old,'old'),srf.decode(raw,'new')
assert len(a.groups)==len(b.groups)==1 and len(a.groups[0])==11 and len(b.groups[0])==12
assert all(x.detail>>4==15 for x in a.groups[0])
g=b.groups[0][11];assert g.name=='CJAGGAT.RUN' and g.detail==244 and g.team==0
assert all(x.pack()==y.pack()for x,y in zip(a.groups[0],b.groups[0]))
assert len([x for x in a.groups[0] if x.name=='CELCHEST.RUN' and x.detail==247])==3
first=room_preview.orders(src,'JUNGBOS0.SRF',out/'room',{},ticks=0)[0]
# Actual persistent arena initial native seed, no fake gate or chest objects.
native.run(root/'sfpreview',src.path,[first,f'jagpersistent {out}/native-jaguar-encounter.txt'],(800,600),timeout=900)
print((out/'native-jaguar-encounter.txt').read_text())
for n in ('sealed','released'):
 p=out/f'native-jaguar-encounter.txt-{n}'
 native.picture(p).convert('RGB').save(out/f'rewards-{n}.png')
rot=first.split();rot[3]='16384';rot[5]='97'
native.run(root/'sfpreview',src.path,[' '.join(rot),f'jagrotated {out}/native-rotated-encounter.txt'],(64,48),timeout=900)
print((out/'native-rotated-encounter.txt').read_text())
# Approved attack logic unchanged, brief native integration replay: both moves,
# co-op, evasion, lethal interruption.
native.run(root/'sfpreview',src.path,[first,f'jagtest {out}/native-jaguar-attack-tests.txt'],(64,48),timeout=900)
print((out/'native-jaguar-attack-tests.txt').read_text())
native.run(root/'sfpreview',src.path,[first,f'jagintrocap {out}/intro'],(800,600),timeout=900)
imgs=[native.picture(out/'intro-before').convert('RGB')]+[native.picture(out/f'intro-{i:02d}').convert('RGB')for i in range(28)]
for n in (0,5,13,19,25):imgs[n].save(out/f'intro-phase-{n:02d}.png')
small=[im.resize((480,360),Image.Resampling.LANCZOS).quantize(colors=128)for im in imgs]
small[0].save(out/'native-jaguar-actual-entrance.gif',save_all=True,append_images=small[1:],duration=[600]+[100]*28,loop=0,optimize=True)
for mode,name in ((0,'bite'),(1,'leap')):
 orders=[first,f'jagscene {mode} {out}/{name}-00']
 for t in range(1,25):orders+=['tick 3',f'jagscene 2 {out}/{name}-{t:02d}']
 native.run(root/'sfpreview',src.path,orders,(800,600),timeout=900)
 ims=[native.picture(out/f'{name}-{i:02d}').convert('RGB')for i in range(25)]
 small=[im.resize((480,360),Image.Resampling.LANCZOS).quantize(colors=128)for im in ims]
 small[0].save(out/f'native-jaguar-{name}.gif',save_all=True,append_images=small[1:],duration=50,loop=0,optimize=True)
for p in out.glob('*.gif'):assert p.stat().st_size<5_000_000,p
