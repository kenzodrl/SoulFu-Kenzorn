from sfpipe import sdf,srf,patch
from pathlib import Path
import sys,hashlib
base,prior,new,out=sys.argv[1:]
a=sdf.open_source(base);b=sdf.open_source(prior);name='TOWN000.SRF';raw=Path(new).read_bytes()
old=srf.decode(b.read(name),name);cur=srf.decode(raw,name)
assert [[x.pack() for x in g] for g in old.groups]==[[x.pack() for x in g] for g in cur.groups]
assert [(tuple(old.verts[v]),f) for v,f in old.walls]==[(tuple(cur.verts[v]),f) for v,f in cur.walls]
assert old.head==cur.head
from sfpipe import textures
assets={n+'.JPG':(Path(new).parent/'smith-textures'/(n+'.JPG')).read_bytes() for n in ('KZSMBASE','KZSMFORG','KZSMROOF','KZSMWOOD')}
for n,v in assets.items():
 assert n not in a and n not in b
 textures.decode(v,n)
ov=patch.Overlay(b,{name:raw,**assets})
p=patch.make(b,ov,[name,*assets],'Gentle unified roofs with exact wall-top welds');patch.check(p,b,allow=p['needs']);patch.check(p,ov,True)
Path(out,'moderate.patch.json').write_text(patch.to_text(p))
allp=patch.make(a,ov,[name,'KZPLAST.JPG','KZROOF1.JPG','KZROOF2.JPG','KZTRUNK.JPG',*assets],'Town: coherent fantasy roofs, original texture palette');assert allp['needs']==['collision'];patch.check(allp,a,allow=allp['needs']);patch.check(allp,ov,True)
Path(out,'final-town.patch.json').write_text(patch.to_text(allp))
print('PASS final combined',allp['sha256'],hashlib.sha256(raw).hexdigest())
