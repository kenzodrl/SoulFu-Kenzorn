from pathlib import Path
import sys,json,hashlib,itertools
from sfpipe import ddd,native,sdf,patch,room_preview
import numpy as np
from PIL import Image,ImageDraw
from sovereign_joint_polish import build
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(exist_ok=True,parents=True)
src=sdf.open_source(root/'datafile.sdf');raw=src.read('JSOVJAG.DDD')
paths={'before':src.path};report={}
for k in ('C','D'):
 b,rep=build(raw,k=='D');(out/f'JSOVJAG-{k}.DDD').write_bytes(b);arc=out/f'{k}.sdf';sdf.write_archive(patch.Overlay(src,{'JSOVJAG.DDD':b}),arc);paths[k]=arc
 report[k]=dict(rep,sha=hashlib.sha256(b).hexdigest())
(out/'joint-report.json').write_text(json.dumps(report,indent=2))
def setup(f):
 return native.scene_of_pieces([{'part':'base','model':'JSOVJAG.DDD','textures':['JSOVJAT','JSOVJAT','-','-'],'colour':0xffffff}],(f,0,0,0,0))
frames=[1,18,30,70,257,315,319,325]
for k,arc in paths.items():
 orders=[];stems=[]
 for f in frames:
  for view,yaw,pitch in [('side',90,12),('arenaangle',100,25)]:
   stem=out/f'{k}-{f}-{view}';stems.append(stem)
   orders+=setup(f)+['measure',f'aim {yaw} {pitch} 1.0',f'shot {stem}']
 native.run(root/'sfpreview',arc,orders,(620,620))
 for stem in stems:
  im=native.picture(stem);bg=Image.new('RGB',im.size,(60,66,72));bg.paste(im,(0,0),im);bg.save(str(stem)+'.png')
# Recreate exact observed game angle during bite, after contact, and recovery.
first=room_preview.orders(src,'JUNGBOS0.SRF',out/'room',{},ticks=0)[0]
for k,arc in paths.items():
 orders=[first,f'jagscene 0 {out}/{k}-arena-0','tick 14',f'jagscene 2 {out}/{k}-arena-14','tick 4',f'jagscene 2 {out}/{k}-arena-18','tick 6',f'jagscene 2 {out}/{k}-arena-24']
 native.run(root/'sfpreview',arc,orders,(960,720))
 for t in (0,14,18,24):
  stem=out/f'{k}-arena-{t}';native.picture(stem).convert('RGB').save(str(stem)+'.png')
