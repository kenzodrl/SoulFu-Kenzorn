"""Validate final native-room revision, not only the artwork."""
import sys
import numpy as np
from scipy.ndimage import label,distance_transform_edt
from collections import Counter
from sfpipe import sdf,srf,roomworld
before,after=map(sdf.open_source,sys.argv[1:3]);name='TOWN000.SRF'
b,a=(srf.decode(x.read(name),name) for x in (before,after))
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

check_stock(b,a,'--smith-stock' in sys.argv)
assert [(tuple(a.verts[v]),f) for v,f in a.walls]==[(tuple(b.verts[v]),f) for v,f in b.walls]
assert a.head==b.head
counts=Counter(t.name for g in a.groups for t in g)
assert counts['PSHOP.RUN']==4 and counts['CCRATE.RUN']==6 and counts['CBARREL.RUN']==4 and counts['CCHEST.RUN']==1
assert sum(n for k,n in counts.items() if k.startswith('CNK'))==8
pieces,missing=roomworld.assemble(after,a,name);assert not missing
grid=roomworld.heightmap(a,pieces)
walk=(grid!=32767)&(grid>=-410)&(grid<=820)
clear=distance_transform_edt(walk)/4
cc,num=label(walk&(clear>=1.5));l=cc[416,472];assert l
yy,xx=np.indices(grid.shape)
for t in a.groups[0]:
 if t.name in ['PSHOP.RUN','CBARREL.RUN','CCRATE.RUN','CCHEST.RUN'] or t.name.startswith('CNK'):
  x,y,z=np.array(t.place)/256
  radius=5 if t.name=='PSHOP.RUN' else 2
  near=((xx-(x*4+512))**2+(yy-(y*4+512))**2)<(radius*4)**2
  n=int((near&(cc==l)).sum())
  assert n>=50,(t.name,t.place,n)
  print('PASS reachable original',t.name,t.detail&15,n)
# Both main arteries: the old guest house no longer cuts through the castle axis.
p0=np.array([-10.,3.])
for i in (3,7):
 gate=(a.verts[a.walls[i-1][0],:2].astype(float)+a.verts[a.walls[i][0],:2].astype(float))/512
 v=gate-p0;L=np.linalg.norm(v);v/=L
 widths=[]
 for d in np.arange(27,L-5,.5):
  x,y=p0+v*d
  widths.append(float(clear[round(y*4)+512,round(x*4)+512]))
 assert min(widths)>=3.0,(i,min(widths))
 print('PASS main road',i,'min clearance',round(min(widths),2),'ft')
assert before.read('TOWN000.SRF')!=after.read('TOWN000.SRF')
print('PASS native room route, preserved interactive records and authorized stock positions, eight NPCs, four shops, eleven containers')
