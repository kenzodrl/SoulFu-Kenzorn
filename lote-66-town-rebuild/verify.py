"""Validate intentionally changed room geometry using the actual Claude SRF tools."""
import sys, numpy as np
from sfpipe import sdf,srf,roomworld
before=sdf.open_source(sys.argv[1]);after=sdf.open_source(sys.argv[2]);a=srf.decode(before.read('TOWN000.SRF'),'TOWN000.SRF');r=srf.decode(after.read('TOWN000.SRF'),'TOWN000.SRF')
def area(q):
 p=q.verts[[i for i,_ in q.walls],:2]/256.;return abs(np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))*.5)
ratio=area(r)/area(a);assert ratio>1.8
for i in (3,7):
 assert a.walls[i][1]==r.walls[i][1]
 for j in (i-1,i):assert np.array_equal(a.verts[a.walls[j][0]],r.verts[r.walls[j][0]])
assert {i for i,(_,t) in enumerate(r.walls) if t&15>=3}=={3,7}
pieces,missing=roomworld.assemble(after,r,'TOWN000.SRF');assert not missing
roomworld.check_loaded(after,r,'TOWN000.SRF',a)
grid=roomworld.heightmap(r,pieces).astype(float)/409.6
def at(x,y):return grid[round(y*4)+512,round(x*4)+512]
for i in (3,7):
 pts=r.verts[[r.walls[i-1][0],r.walls[i][0]]]/256
 xy=pts.mean(0);assert .0<at(*xy[:2])<2.5,(i,xy,at(*xy[:2]))
store=[]
for t in r.groups[0]:
 x,y,z=np.array(t.place)/256
 if t.name=='PSHOP.RUN':
  role=t.detail&15;store.append(role)
  assert z>at(x,y)+2.5
  heights=[at(x+(d if role==3 else 0),y+(0 if role==3 else d)) for d in range(-2,12)]
  assert max(heights)<2.5,(role,heights)
 if t.name=='CVILLAGE.RUN': assert abs(at(x,y)-z)<.75,(t.place,at(x,y))
assert sorted(store)==[0,1,2,3]
assert len([t for t in r.groups[0] if t.name=='CVILLAGE.RUN'])==8
# Every waypoint link has a navigable floor; no links run through a house/wall.
ww=r.waypoints/256.
for i,j in r.links:
 pts=np.linspace(ww[i],ww[j],max(2,round(np.linalg.norm(ww[i]-ww[j])*3)))
 h=[at(x,y) for x,y in pts];assert min(h)>-0.8 and max(h)<2.5,(i,j,min(h),max(h))
assert at(-40,66)<-3 and -0.5<at(-40,47)<1, 'lake/depth/bank'
assert abs(at(-120,80)-roomworld.EMPTY/409.6)<1e-6,'outside terrain must not be playable'
print(f'PASS architectural outline area {area(a):.1f} -> {area(r):.1f} ft2 ({ratio:.2f}x), two exact door spans, four reachable shops, eight strategically placed NPCs, waypoint network, lake/bank/decorative outside')
print('Loaded:',roomworld.loaded_counts(r,pieces))
