from sfpipe import sdf,srf,patch
from pathlib import Path
import sys,hashlib
base,prior,new,out=sys.argv[1:]
a=sdf.open_source(base);b=sdf.open_source(prior);name='TOWN000.SRF';raw=Path(new).read_bytes()
old=srf.decode(b.read(name),name);cur=srf.decode(raw,name)
stock={(-61*256,-20*256):(-28.5,-39),(-53*256,-20*256):(-28.5,-34.5),(-45*256,-20*256):(-28.5,-30),(-43*256,-20*256):(-28.5,-25.5),
       (-16*256,-48*256):(9.2,-68.0),(-18*256,-44*256):(9.2,-63.5),(-3*256,-48*256):(9.2,-59.0),(-2*256,-47*256):(9.2,-54.5),(36*256,-36*256):(18.8,-40.1),(11228,-10098):(44.8,-30.5)}
def check_stock(old,new,allow):
 assert len(old.groups)==len(new.groups)
 found=set()
 for gg,hh in zip(old.groups,new.groups):
  additions=hh[len(gg):]
  assert len(hh)==len(gg)+(7 if allow else 0)
  if allow:
   expected=[('CNKMANL.RUN',0xf8,0,0,24.2,-36.82,1.2),('CNKMANC.RUN',0xf8,0,0,35.8,-36.82,1.2),
     ('KZINTABL.DDD',0x44,0x44,128,3.5,57.20,.94),('KZINTABL.DDD',0x44,0x44,128,-17.5,57.20,.94),
     ('CROWBOAT.RUN',0xf0,2,0,-48.,64.,-.98),
     ('PSHOP.RUN',0xfe,2,128,5.1,43.0,.94),('PSHOP.RUN',0xff,2,128,-19.1,43.0,9.24)]
   for obj,(n,detail,team,facing,X,Y,Z) in zip(additions,expected):
    assert obj.name==n and obj.detail==detail and obj.team==team and obj.facing==facing and tuple(obj.place)==(round(X*256),round(Y*256),round(Z*256)),(obj.name,obj.place)
  for t,u in zip(gg,hh):
   k=tuple(t.place[:2])
   if allow and k in stock and t.name in ('CCRATE.RUN','CBARREL.RUN','CCHEST.RUN','PFLUFF.RUN'):
    assert t.name=='PFLUFF.RUN' if k==(11228,-10098) else t.name in ('CCRATE.RUN','CBARREL.RUN','CCHEST.RUN')
    x,y=stock[k]
    assert t.raw==u.raw and t.detail==u.detail and t.team==u.team and t.facing==u.facing
    assert tuple(u.place)==(round(x*256),round(y*256),t.place[2]),(t.place,u.place)
    found.add(k)
   elif allow and t.name=='PSHOP.RUN' and t.detail&15 in (1,2):
    target=(-11550,-3180,2214) if t.detail&15==1 else (7680,-7398,2214)
    assert t.raw==u.raw and t.detail==u.detail and t.team==u.team and t.facing==u.facing
    assert tuple(u.place)==target,(t.place,u.place,target)
   elif allow and t.name in {'CNKSMTH.RUN':(-49,-14),'CNKMARK.RUN':(-12,-43),'CNKFARM.RUN':(58,15),'CNKGRDN.RUN':(53,55),'CNKGRDS.RUN':(52,-32),'CNKELF.RUN':(-44,19.5),'CNKELDR.RUN':(13,7),'CNKTRAV.RUN':(0,39)}:
    x,y={'CNKSMTH.RUN':(-49,-14),'CNKMARK.RUN':(-12,-43),'CNKFARM.RUN':(58,15),'CNKGRDN.RUN':(53,55),'CNKGRDS.RUN':(52,-32),'CNKELF.RUN':(-44,19.5),'CNKELDR.RUN':(13,7),'CNKTRAV.RUN':(0,39)}[t.name]
    assert t.raw==u.raw and t.detail==u.detail and t.team==u.team and t.facing==u.facing
    assert tuple(u.place)==(x*256,y*256,t.place[2]),(t.place,u.place)
   else:assert t.pack()==u.pack(),(t.name,t.place,u.place)
 assert found==(set(stock) if allow else set()),found
 print('PASS exact stock relocation',len(found),'all other object bytes identical')

check_stock(old,cur,True)
assert [f for v,f in old.walls]==[f for v,f in cur.walls]
for i in (2,3,6,7):assert tuple(old.verts[old.walls[i][0]])==tuple(cur.verts[cur.walls[i][0]]),i
print('PASS exact original gate spans and wall flags; only non-gate boundary reshaped')
assert old.head==cur.head
from sfpipe import textures,ddd
import numpy as np
assets={n+'.JPG':(Path(new).parent/'smith-textures'/(n+'.JPG')).read_bytes() for n in ('KZSMBASE','KZSMFORG','KZSMROOF','KZSMWOOD','LITEKZGL','KZINNSGN','KZPAVING','KZPLAZA0','KZSAND00','KZTREE2','KZLEAF2','KZBARK2','KZWALL02')}
for n,v in assets.items():
 assert n not in a and n not in b
 textures.decode(v,n)
# The original tavern table has a large footprint. Clone and resize just
# its native model for the two inn placements. Keep the original untouched.
table=ddd.decode(b.read('TABLE00.DDD'),'TABLE00.DDD')
original=ddd.decode(b.read('TABLE00.DDD'),'TABLE00.DDD')
table.scale=max(1,round(table.scale*.56))
for shape in table.shapes:
 shape.joint_sizes=np.rint(shape.joint_sizes.astype(float)*.56).astype(np.uint8)
ddd.check(table,'KZINTABL.DDD',known=original)
assets['KZINTABL.DDD']=ddd.encode(table)
assert 'KZINTABL.DDD' not in a and 'KZINTABL.DDD' not in b
ov=patch.Overlay(b,{name:raw,**assets})
p=patch.make(b,ov,[name,*assets],'Gentle unified roofs with exact wall-top welds');patch.check(p,b,allow=p['needs']);patch.check(p,ov,True)
Path(out,'moderate.patch.json').write_text(patch.to_text(p))
allp=patch.make(a,ov,[name,'KZPLAST.JPG','KZROOF1.JPG','KZROOF2.JPG','KZTRUNK.JPG',*assets,'CNKMANL.SRC','CNKMANC.SRC'],'Town: coherent fantasy roofs, original texture palette');assert set(allp['needs'])=={'collision','objects','waypoints','walls'},allp['needs'];patch.check(allp,a,allow=allp['needs']);patch.check(allp,ov,True)
Path(out,'final-town.patch.json').write_text(patch.to_text(allp))
print('PASS final combined',allp['sha256'],hashlib.sha256(raw).hexdigest())
