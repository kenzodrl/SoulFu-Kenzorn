"""Validate final native-room revision, not only the artwork."""
import sys
import numpy as np
from scipy.ndimage import label,distance_transform_edt
from collections import Counter
from sfpipe import sdf,srf,roomworld
before,after=map(sdf.open_source,sys.argv[1:3]);name='TOWN000.SRF'
b,a=(srf.decode(x.read(name),name) for x in (before,after))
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
   elif allow and t.name in {'CNKSMTH.RUN':(-49,-14),'CNKMARK.RUN':(-12,-43),'CNKFARM.RUN':(55,12),'CNKGRDN.RUN':(53,55),'CNKGRDS.RUN':(52,-32),'CNKELF.RUN':(-44,19.5),'CNKELDR.RUN':(13,7),'CNKTRAV.RUN':(0,39)}:
    x,y={'CNKSMTH.RUN':(-49,-14),'CNKMARK.RUN':(-12,-43),'CNKFARM.RUN':(55,12),'CNKGRDN.RUN':(53,55),'CNKGRDS.RUN':(52,-32),'CNKELF.RUN':(-44,19.5),'CNKELDR.RUN':(13,7),'CNKTRAV.RUN':(0,39)}[t.name]
    assert t.raw==u.raw and t.detail==u.detail and t.team==u.team and t.facing==u.facing
    assert tuple(u.place)==(x*256,y*256,t.place[2]),(t.place,u.place)
   else:assert t.pack()==u.pack(),(t.name,t.place,u.place)
 assert found==(set(stock) if allow else set()),found
 print('PASS exact stock relocation',len(found),'all other object bytes identical')

check_stock(b,a,'--smith-stock' in sys.argv)
assert [f for v,f in a.walls]==[f for v,f in b.walls]
for i in (2,3,6,7):assert tuple(a.verts[a.walls[i][0]])==tuple(b.verts[b.walls[i][0]]),i
print('PASS real door wall indices and exact endpoints unchanged')
assert a.head==b.head
counts=Counter(t.name for g in a.groups for t in g)
assert counts['PSHOP.RUN']==(6 if '--smith-stock' in sys.argv else 4) and counts['CCRATE.RUN']==6 and counts['CBARREL.RUN']==4 and counts['CCHEST.RUN']==1
assert sum(n for k,n in counts.items() if k.startswith('CNK') and k not in ('CNKMANL.RUN','CNKMANC.RUN'))==8
if '--smith-stock' in sys.argv:
 assert counts['CNKMANL.RUN']==counts['CNKMANC.RUN']==1 and counts['KZINTABL.DDD']==2 and counts['CROWBOAT.RUN']==1
 from sfpipe import assembly
 w=assembly.open_world(after)
 for n,expected in [('CNKMANL',('PLRHELM0.DDD','PLRBODY0.DDD','PLRLEGS0.DDD')),('CNKMANC',('PLRHELM1.DDD','PLRBODY1.DDD','PLRLEGS1.DDD'))]:
  assert n+'.RUN' in after and n+'.SRC' in after
  pieces=assembly.character(w,n,byte_223=0)['pieces'];models={p['model'] for p in pieces};assert set(expected)<=models,(n,models)
  by={p['part']:p for p in pieces};assert by['head']['textures'][0].startswith('DBLACK') and by['arms']['textures'][0].startswith('DBLACK')
  print('PASS mannequin native CPLAYER equipped models and black exposed skin',n,expected)
pieces,missing=roomworld.assemble(after,a,name);assert not missing
grid=roomworld.heightmap(a,pieces)
if '--smith-stock' in sys.argv:
 for X in (24.2,35.8):
  h=float(grid[round(-36.82*4)+512,round(X*4)+512])/409.6
  print('Display floor',X,h)
  assert .90<=h<=1.5,(X,h)
walk=(grid!=32767)&(grid>=-410)&(grid<=820)
clear=distance_transform_edt(walk)/4
cc,num=label(walk&(clear>=1.5));l=cc[416,472];assert l
yy,xx=np.indices(grid.shape)
if '--smith-stock' in sys.argv:
 assert a.water['type']==0 and abs(a.water['level']+.980392)<.01
 assert float(grid[round(66*4)+512,round(-48*4)+512])/409.6<-5.8
 assert cc[512,512]==l and clear[512,512]>5.0,(cc[512,512],l,clear[512,512])
 # Actual respawn pad must stay clear for all players and remain dry.
 assert abs(float(grid[512,512])/409.6)<.15
 print('PASS unobstructed real respawn plaza, native lake water and basin depth')
 for X,Y in [(-7,42.35),(5.1,43.0),(-19.1,43.0),(-21.0,56.5),(7.0,56.5)]:
  row,col=round(Y*4)+512,round(X*4)+512
  h=float(grid[row,col])/409.6
  assert .80<=h<=1.10,(X,Y,h)
  print('Deck clearance',X,Y,clear[row,col],'connected component',cc[row,col],l)
  if cc[row,col]!=l:
   for yy0 in np.arange(41.75,48.25,.5):
    print('deck access sample',yy0,[(round(x,1),round(float(clear[round(yy0*4)+512,round(x*4)+512]),2),int(cc[round(yy0*4)+512,round(x*4)+512]==l)) for x in np.arange(-13,-.5,.5)])
  assert cc[row,col]==l,(X,Y,'deck point not connected to street')
  print('PASS walkable timber deck and service position',X,Y,round(h,2))
 for Y,z in [(38.75,.30),(39.85,.60),(41.2,.90)]:
  h=float(grid[round(Y*4)+512,round(-7*4)+512])/409.6
  assert abs(h-z)<.16,(Y,h,z)
  print('PASS entrance timber stairs',Y,h)
for t in a.groups[0]:
 if t.name in ['PSHOP.RUN','CBARREL.RUN','CCRATE.RUN','CCHEST.RUN'] or (t.name.startswith('CNK') and t.name not in ('CNKMANL.RUN','CNKMANC.RUN')):
  x,y,z=np.array(t.place)/256
  radius=5 if t.name=='PSHOP.RUN' else 2
  near=((xx-(x*4+512))**2+(yy-(y*4+512))**2)<(radius*4)**2
  n=int((near&(cc==l)).sum())
  assert n>=50,(t.name,t.place,n)
  print('PASS reachable original',t.name,t.detail&15,n)
# Both main arteries: the old guest house no longer cuts through the castle axis.
p0=np.array([0.,0.])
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
print('PASS native room route, preserved interactive records and authorized stock positions, eight NPCs, four original shops, two inn service points, eleven containers')
