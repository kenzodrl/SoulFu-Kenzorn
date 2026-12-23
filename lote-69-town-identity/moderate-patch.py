from sfpipe import sdf,srf,patch
from pathlib import Path
import sys,hashlib
base,prior,new,out=sys.argv[1:]
a=sdf.open_source(base);b=sdf.open_source(prior);name='TOWN000.SRF';raw=Path(new).read_bytes()
old=srf.decode(b.read(name),name);cur=srf.decode(raw,name)
stock={(-61*256,-20*256):(-40.5,-46),(-53*256,-20*256):(-40.5,-41.5),(-45*256,-20*256):(-40.5,-37),(-43*256,-20*256):(-40.5,-32.5),
       (-16*256,-48*256):(9.2,-68.0),(-18*256,-44*256):(9.2,-63.5),(-3*256,-48*256):(9.2,-59.0),(-2*256,-47*256):(9.2,-54.5),(36*256,-36*256):(23.7,-44.1),(11228,-10098):(44.8,-30.5)}
def check_stock(old,new,allow):
 assert len(old.groups)==len(new.groups)
 found=set()
 for gg,hh in zip(old.groups,new.groups):
  assert len(gg)==len(hh)
  for t,u in zip(gg,hh):
   k=tuple(t.place[:2])
   if allow and k in stock and t.name in ('CCRATE.RUN','CBARREL.RUN','CCHEST.RUN','PFLUFF.RUN'):
    assert t.name=='PFLUFF.RUN' if k==(11228,-10098) else t.name in ('CCRATE.RUN','CBARREL.RUN','CCHEST.RUN')
    x,y=stock[k]
    assert t.raw==u.raw and t.detail==u.detail and t.team==u.team and t.facing==u.facing
    assert tuple(u.place)==(round(x*256),round(y*256),t.place[2]),(t.place,u.place)
    found.add(k)
   else:assert t.pack()==u.pack(),(t.name,t.place,u.place)
 assert found==(set(stock) if allow else set()),found
 print('PASS exact stock relocation',len(found),'all other object bytes identical')

check_stock(old,cur,True)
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
allp=patch.make(a,ov,[name,'KZPLAST.JPG','KZROOF1.JPG','KZROOF2.JPG','KZTRUNK.JPG',*assets],'Town: coherent fantasy roofs, original texture palette');assert allp['needs']==['collision','objects'];patch.check(allp,a,allow=allp['needs']);patch.check(allp,ov,True)
Path(out,'final-town.patch.json').write_text(patch.to_text(allp))
print('PASS final combined',allp['sha256'],hashlib.sha256(raw).hexdigest())
