from pathlib import Path
import hashlib,sys,json
from sfpipe import native,sdf,room_preview
from PIL import Image
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(exist_ok=True,parents=True)
src=sdf.open_source(root/'datafile.sdf')
assert hashlib.sha256(src.read('JSOVJAG.DDD')).hexdigest()=='960c373c57f7a72f2cef14ecd15afd3e936c483317b6726fd20b3a8d8843fbc5'
first=room_preview.orders(src,'JUNGBOS0.SRF',out/'room',{},ticks=0)[0]
native.run(root/'sfpreview',src.path,[first,f'jagtest {out}/combat-report.txt'],(800,600))
print((out/'combat-report.txt').read_text(),flush=True)
for name,mode,interval,count in [('bite',0,2,20),('pounce',1,4,33)]:
 orders=[first,f'jagscene {mode} {out}/{name}-000']
 for i in range(1,count):
  orders.extend([f'tick {interval}',f'jagscene 2 {out}/{name}-{i:03d}'])
 native.run(root/'sfpreview',src.path,orders,(960,720))
 frames=[]
 for i in range(count):
  stem=out/f'{name}-{i:03d}'
  im=native.picture(stem).convert('RGB');frames.append(im);im.save(str(stem)+'.png')
 frames[0].save(out/f'{name}.gif',save_all=True,append_images=frames[1:],duration=round(interval*1000/60),loop=0)
