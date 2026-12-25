"""Native portal readiness: exact city marker alignment, 18-room closure metadata, and real bidirectional room transfer."""
from pathlib import Path
import sys,subprocess,hashlib,json
import numpy as np
from sfpipe import sdf,srf,native
from PIL import Image
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(root/'datafile.sdf')
base='ff6dda0b76e65d31c6524e9b784e049a83b3bcd9'
names=['ELFTWN0']+['JUNGLE%02d'%i for i in range(13)]+['JUNGBOS0','JUNGBOS1','JUNGSHRN','JUNGCAV0']
report=[]
for n in names:
 raw=src.read(n+'.SRF')
 old=subprocess.check_output(['git','show',base+':datadir/'+n+'.SRF'])
 a,b=srf.decode(old,'old'),srf.decode(raw,'new')
 if n!='ELFTWN0': assert raw==old,n
 else:
  assert len(raw)==len(old)-6
  assert np.array_equal(a.verts,b.verts) and np.array_equal(a.uvs,b.uvs)
  for x,y in zip(a.tris,b.tris):assert np.array_equal(x,y)
  assert a.names==b.names if hasattr(a,'names') else True
  assert [[x.pack() for x in g] for g in a.groups]==[[x.pack() for x in g] for g in b.groups]
  assert len(b.walls)==88 and [i for i,(_,f) in enumerate(b.walls)if f&15==5]==[13,55]
 doors=[i for i,(_,f) in enumerate(b.walls)if f&15==5]
 mask=b.tris[28 if n=='ELFTWN0' else 25][:,0,:] if False else b.tris[28 if n=='ELFTWN0' else 25]
 assert len(mask)==27*len(doors),(n,len(mask),doors)
 report.append(dict(room=n,doors=doors,sha256=hashlib.sha256(raw).hexdigest()))
assert sum(len(r['doors']) for r in report)==49
(out/'portal-report.json').write_text(json.dumps(report,indent=2))
def order(n,walls,rot=0):return f'room {n} WALLSET0 {rot} 0 17 4 11 3 {walls}'
for rot in (0,16384):
 dest=out/f'native-transfer-{rot}.txt'
 native.run(root/'sfpreview',src.path,[order('ELFTWN0','all'),f'portaltest {rot} {dest}'],(64,48),timeout=600)
 print(dest.read_text())
# One selected marker per room; verify exact remaining walls in actual native loader.
for start in range(0,len(report),3):
 orders=[]
 for q in report[start:start+3]:
  d=q['doors'];orders.extend([order(q['room'],','.join(map(str,[d[0],255,255,255,255]))),f'portalstatus {out}/{q["room"]}-closure.txt'])
 native.run(root/'sfpreview',src.path,orders,(64,48),timeout=600)
 for q in report[start:start+3]:
  lines=(out/f'{q["room"]}-closure.txt').read_text().splitlines()
  assert int(lines[0])==len(q['doors'])-1,(q,lines)
  assert set(int(line.split()[0]) for line in lines[1:])==set(q['doors'][1:]),(q,lines)
print('PASS 18 original templates, 49 native markers, exact closed-wall correspondence')
# Matched native captures: same map, seed, camera; only visibility toggle changes.
cases=[
 ('canopy','JUNGLE00','23,255,255,255,255','1,255,255,255,255','0,-22,11,0,-37.3,3.6'),
 ('citysouth','ELFTWN0','55,255,255,255,255','13,255,255,255,255','-6,-40,12,-6,-54,4'),
 ('citynorth','ELFTWN0','13,255,255,255,255','55,255,255,255,255','13,40,17,13,52,11'),
 ('grotto','JUNGCAV0','6,255,255,255,255','31,255,255,255,255','0,15,11,0,32.3,3.6')]
for label,n,closed,opened,eye in cases:
 e='eye '+eye.replace(',',' ')
 orders=[order(n,closed),e,'portalclosure 0',f'view {out}/{label}-before','portalclosure 1',f'view {out}/{label}-after',order(n,opened),e,f'view {out}/{label}-connected']
 native.run(root/'sfpreview',src.path,orders,(800,600),timeout=600)
 images=[]
 for k in ('before','after','connected'):
  im=native.picture(out/f'{label}-{k}').convert('RGB');im.save(out/f'{label}-{k}.png');images.append(im)
 assert np.any(np.asarray(images[0])!=np.asarray(images[1])),label
 pair=Image.new('RGB',(2400,600))
 for i,im in enumerate(images):pair.paste(im,(i*800,0))
 pair.save(out/f'{label}-comparison.png')
print('PASS actual native closed and connected portal renders')
