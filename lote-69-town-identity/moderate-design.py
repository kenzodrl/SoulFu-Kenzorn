"""Terrain and architecture of a larger Kenzorn town, generated as native SRF.
Keep both real door spans and all interactive objects; use map tool guard,
stage/patch/preview to validate the intentionally redesigned room.
"""
from pathlib import Path
import sys,json,math
import numpy as np
from scipy.spatial import Delaunay
from collections import defaultdict
from PIL import Image,ImageDraw
P=Path(__file__).parent
sys.path.insert(0,str(P.parent/'town-pilot/pipeline'))
from sfpipe import sdf,srf,roomworld,patch,textures
source=sdf.open_source(sys.argv[1])
inn_variant=sys.argv[2] if len(sys.argv)>2 else "A"
assert inn_variant in ("A","B")
old=source.read('TOWN000.SRF')
room=srf.decode(old,'TOWN000.SRF');before=srf.decode(old,'TOWN000.SRF')
# Strategic pre-layout. Two engine door spans deliberately retain their exact indices,
# endpoints and elevations. Extend the west, north and south perimeter.
# A rectangular town with short chamfered gates at the original immutable
# exits. The north/west/south edges are straight, laid out as town blocks.
boundary=[(0,-82),(54.8984375,-82),(54.8984375,-39.09375),(65.6640625,-28.1171875),(80,-28.1171875),(80,47.1640625),(70.625,47.1640625),(52.41015625,66.9609375),(52.41015625,89),(-6,89),(-65,89),(-87,78),(-87,36),(-87,-7),(-87,-65),(-65,-82)]
area=lambda p:sum(p[i][0]*p[(i+1)%len(p)][1]-p[i][1]*p[(i+1)%len(p)][0] for i in range(len(p)))*.5
assert area(boundary)>0
# geometry builder, vertex and UV welding
class B:
 def __init__(self):self.v=[];self.vmap={};self.uv=[];self.umap={};self.t=[[] for _ in range(32)]
 def vi(self,x):
  q=tuple(int(round(k*256)) for k in x);assert all(-32768<=a<=32767 for a in q),q
  if q not in self.vmap:self.vmap[q]=len(self.v);self.v.append(q)
  return self.vmap[q]
 def ui(self,x):
  q=tuple(int(round(k*256)) for k in x);assert all(-32768<=a<=32767 for a in q),q
  if q not in self.umap:self.umap[q]=len(self.uv);self.uv.append(q)
  return self.umap[q]
 def tri(self,s,pts,uv=None):
  if uv is None:uv=[(a[0]/12,a[1]/12) for a in pts]
  ids=[(self.vi(p),self.ui(t)) for p,t in zip(pts,uv)]
  if len(set(v for v,u in ids))!=3:return
  self.t[s].append(ids)
 def quad(self,s,a,b,c,d,uv=None):
  if uv is None:
   length=np.linalg.norm(np.array(b)-a);h=np.linalg.norm(np.array(c)-b)
   uv=[(0,0),(length/10,0),(length/10,h/10),(0,h/10)]
  self.tri(s,[a,b,c],uv[:3]);self.tri(s,[a,c,d],[uv[0],uv[2],uv[3]])
 def floor(self,s,x0,y0,x1,y1,z):
  self.quad(s,(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z),[(x0/10,y0/10),(x1/10,y0/10),(x1/10,y1/10),(x0/10,y1/10)])
 def prism(self,poly,z0,z1,side=4,top=5,cap=True):
  p=list(poly)
  if area(p)<0:p.reverse()
  for i,(x,y) in enumerate(p):
   x2,y2=p[(i+1)%len(p)]
   self.quad(side,(x,y,z0),(x2,y2,z0),(x2,y2,z1),(x,y,z1))
  if cap and len(p)>=3 and all((p[(i+1)%len(p)][0]-p[i][0])*(p[(i+2)%len(p)][1]-p[(i+1)%len(p)][1])-(p[(i+1)%len(p)][1]-p[i][1])*(p[(i+2)%len(p)][0]-p[(i+1)%len(p)][0])>0 for i in range(len(p))):
   # Convex planar caps use the minimum n-2 triangles; exact boundary
   # and world UV preserved (no center vertex). Includes cylindrical rims.
   q=[(x,y,z1) for x,y in p]
   for j in range(1,len(q)-1):self.tri(top,[q[0],q[j],q[j+1]])
  elif cap:
   xx=sum(x for x,y in p)/len(p);yy=sum(y for x,y in p)/len(p)
   for i,(x,y) in enumerate(p):
    x2,y2=p[(i+1)%len(p)]
    self.tri(top,[(xx,yy,z1),(x,y,z1),(x2,y2,z1)])
 def box(self,x0,y0,x1,y1,z0,z1,side=4,top=5):
  self.prism([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],z0,z1,side,top)
 def beam(self,xy1,xy2,width,z0,z1,slot=16,top=None):
  a=np.array(xy1,float);c=np.array(xy2,float);t=c-a;t=t/np.linalg.norm(t);n=np.array([-t[1],t[0]])*width/2
  self.prism([tuple(a-n),tuple(c-n),tuple(c+n),tuple(a+n)],z0,z1,slot,slot if top is None else top)
 def cyl(self,x,y,r,z0,z1,side=4,top=5,n=10):
  self.prism([(x+r*math.cos(i*2*math.pi/n),y+r*math.sin(i*2*math.pi/n)) for i in range(n)],z0,z1,side,top)
 def cone(self,x,y,r,z0,z1,s,n=8):
  for i in range(n):
   a=i*2*math.pi/n;b=(i+1)*2*math.pi/n
   self.tri(s,[(x+r*math.cos(a),y+r*math.sin(a),z0),(x+r*math.cos(b),y+r*math.sin(b),z0),(x,y,z1)],[(0,0),(1,0),(.5,1)])
b=B()
glass_faces=[]
inn_sign_faces=[]
arena_sign_faces=[]
magic_tris=[]
# Room wall vertices kept distinct and registered first. The door positions
# use exact original integer coordinates and wall IDs.
wallids=[b.vi((x,y,1.59375)) for x,y in boundary]
assert len(set(wallids))==16
for i in (2,3,6,7):
 assert tuple(b.v[wallids[i]])==tuple(before.verts[before.walls[i][0]])
room.walls=[(wallids[i],flags) for i,(_,flags) in enumerate(before.walls)]
# All outer fence surfaces hidden (not the door geometry), replaced by real
# thick geometry. Dedicated slot flags for nonwalkable outside and decorative roofs.
for slot in range(32):room.tris[slot]=np.zeros((0,3,2),np.uint16)
def tex(slot,name,flags=None):
 room.names[slot]=name.encode().ljust(8,b'\0');assert len(room.names[slot])==8
 if flags is not None:room.flags[slot]=flags
F=srf.FLAGS
room.flags[1]|=F['NODRAW'];room.flags[2]|=F['NODRAW']
tex(4,'KZWALL02',0);tex(5,'KZWALL02',0);tex(6,'MPWL03A',0)
tex(7,'MPFL07A',F['FLOORTEX']|F['NOLINE']);tex(8,'LAWN',F['FLOORTEX']|F['NOLINE']|F['SMOOTH'])
tex(10,'KZPAVING',F['FLOORTEX']|F['NOLINE']);tex(12,'KZSAND00',F['FLOORTEX']|F['NOLINE'])
# The original house texture contains the classic black doorway. Sample its
# darkest continuous patch, and use a solid shallow doorway plug.
from scipy.ndimage import uniform_filter
native_house=textures.decode(source.read('MPHSMD00.JPG'),'MPHSMD00.JPG').rgb
shade=uniform_filter(native_house.max(axis=2).astype(float),size=5)
shade[:3,:]=255;shade[-3:,:]=255;shade[:,:3]=255;shade[:,-3:]=255
yy,xx=np.unravel_index(np.argmin(shade),shade.shape)
assert shade[yy,xx]<40,shade[yy,xx]
door_uv=((xx+.5)/native_house.shape[1],(yy+.5)/native_house.shape[0])
print('Original dark door texel',xx,yy,float(shade[yy,xx]),door_uv)
tex(9,'MPHSMD00',F['NOLINE']|F['NOSHADOW'])
tex(14,'LAWN',F['NOHEIGHT']|F['NOLINE']|F['SMOOTH']|F['FLOORTEX']|F['NOSHADOW'])
tex(15,'KZTREE2',F['NOHEIGHT']);tex(16,'MPBR05A',0)
tex(17,'KZWINDOW',F['NOHEIGHT']|F['NOLINE']);tex(18,'KZPLAST',0)
tex(19,'KZROOF1',F['NOHEIGHT']);tex(20,'KZROOF2',F['NOHEIGHT'])
tex(21,'KZPLAST',F['NOHEIGHT']|F['NOLINE']);tex(22,'KZBANNER',F['NOHEIGHT']|F['NOLINE']);tex(28,'KZLEAF2',F['NOHEIGHT']);tex(23,'MPFL09A',F['NOSHADOW'])
tex(24,'MPCP03A',F['NOSHADOW']);tex(25,'KZWALL02',F['NOHEIGHT']|F['NOSHADOW'])
tex(26,'MPBR05A',F['FLOORTEX']|F['NOLINE']);tex(27,'KZPLAZA0',F['FLOORTEX']|F['NOLINE']);tex(29,'KZBARK2',F['NOHEIGHT'])
# Site plan: polygon, streets and a sculpted lake in the north-west.
plaza=np.array([0.,0.]);lake=np.array([-48.,66.]);lr=np.array([17.,16.6])
# Rounded natural pond, gently asymmetric shoreline, clear of inn and wall.
def shore(a):return (1+.11*math.sin(3*a+.5)+.055*math.cos(2*a-.4))*(1-.22*max(0.,math.cos(a-2.39))**4)
def lake_radius(p):
 q=(np.asarray(p)-lake)/lr;a=math.atan2(q[1],q[0]);return np.linalg.norm(q)/shore(a)
def lake_xy(r,a):return lake+lr*r*shore(a)*np.array([math.cos(a),math.sin(a)])
houses=[
 # x,y, width, depth, wall height, ridge height, orientation, alternate roof, shop type
 (-46,-30,29,22,10.5,5.8,0,True,1), # Smith, faces north
 ( -8,-61,32,23,13,6.8,0,False,0), # General
 ( 30,-47,27,23,16,5.5,0,False,2), # Armour
 (-63,15,27,25,12,6,90,True,3), # Magic, faces east
 (-7,59,25,20,17,8,180,True,None), # Lodge
 # Former placeholder cottage omitted: keep east civic approach for gates.
]
# A house has a real door and front patio, no solid roof hovering over entry.
shop_centers={};fronts=[]
def zground(x,y):
 p=np.array([x,y],float)
 r=lake_radius(p)
 # Native water basin: gentle shoreline into deep swimming bowl.
 if r<=.50:return -9.25
 if r<.86:return -9.25+(r-.50)/.36*6.20
 if r<1.04:return -3.05+(r-.86)/.18*2.03
 if r<=1.12+1.e-8:return -1.02+(r-1.04)/.08*1.02
 z=max(-.62,min(1.75,.92*math.sin((x+13)*.041)*math.cos((y+7)*.049)+.66*math.sin((y-9)*.062)*math.cos(x*.039)+.38))
 flat=min(1.,max(0.,(np.linalg.norm(p-plaza)-28.)/10.))
 # Keep the five approved houses and merchant aprons level; modest hills
 # appear between buildings and near the perimeter, not under their walls.
 for cx,cy,rx,ry in [(-46,-30,23,22),(-8,-61,23,25),(30,-47,20,22),(-63,15,24,22),(-7,59,20,25),(59,10,16,21)]:
  v=max(abs(x-cx)/rx,abs(y-cy)/ry)
  flat=min(flat,max(0.,min(1.,(v-1.)/.35)))
 for px,py in [(59,40),(-50,-20),(-8,-41),(-45,15),(-24,20),(-35,-32),(38,12),(49,-26)]:
  flat=min(flat,max(0.,min(1.,(math.hypot(x-px,y-py)-3.)/5.)))
 z*=flat
 # Low natural embankment at the far side, level at the dock and inn.
 if 1.12<r<1.70:
  a=math.atan2((y-lake[1])/lr[1],(x-lake[0])/lr[0]);z+=flat*2.4*max(0.,math.sin(a))*math.sin(math.pi*(r-1.12)/.58)**1.3
 for i in (3,7):
  mid=np.mean(np.array(boundary)[i-1:i+1],0)
  g=max(0.,1.-np.linalg.norm(p-mid)/16.)
  z=z*(1-g)+1.59375*g
 return z
def orient(x,y,ang):
 a=math.radians(ang);return (x*math.cos(a)+y*math.sin(a),-x*math.sin(a)+y*math.cos(a))
def house(x,y,w,d,h,rise,ang,alternate,shop):
 # local front +y faces plaza. floor no ceiling collision, door open.
 first_vertex=len(b.v)
 # Exaggerated hand-built silhouettes: each shop has a distinct lean and eaves.
 shape={0:(.65,-.35,1.2),1:(-.75,.3,1.1),2:(.45,-.2,1),3:(-.1,.05,1),None:(.85,-.30,1.3)}
 leanx,leany,swell=shape[shop]
 if shop is None and h<15:leanx=-.75;leany=.3

 def t(a,b,z):
  u,v=orient(a,b,ang);return (x+u,y+v,z)
 def quad(slot,a,c,d0,e):b.quad(slot,t(*a),t(*c),t(*d0),t(*e))
 def poly(slot,pts):b.tri(slot,[t(*q) for q in pts])
 def boxloc(x0,y0,x1,y1,z0,z1,s,top):b.prism([t(x0,y0,0)[:2],t(x1,y0,0)[:2],t(x1,y1,0)[:2],t(x0,y1,0)[:2]],z0,z1,s,top)
 # FIRST authored residence: the blacksmith alone. Separate closed
 # masonry-and-timber house on the left, covered working forge to the right.
 # This is deliberately a one-building art pass, all other houses unchanged.
 if shop==1:
  smith_start=[len(g) for g in b.t];atlas_tags={}
  # Material IDs exclusive to this building: never overwrite a source texture.
  tex(11,'KZSMBASE',0);tex(24,'KZSMFORG',0)
  tex(23,'KZSMROOF',F['NOHEIGHT']);tex(3,'KZSMWOOD',F['NOHEIGHT']|F['NOLINE'])
  assert len(before.tris[3])==len(before.tris[23])==len(before.tris[24])==0
  basepieces,missing=roomworld.assemble(source,before,'TOWN000.SRF');assert not missing
  assert not any(slot in (3,23,24) and len(tri) for piece in basepieces for slot,tri in piece.tris),"reserved smith texture slot used by a placed/native wall model"

  dx0,dx1=-14.45,2.35;dy0,dy1=-10.65,10.85
  mid=(dx0+dx1)/2;zbase=.32;lower=7.0;upper=14.6
  ink=(3.5/256,3.5/256)
  def inkface(pts):b.quad(3,*[t(*q) for q in pts],[ink]*4)
  # A distinct approach, workshop deck, foundation skirt and side stock pad.
  # Existing true terrain remains beneath every decorative platform.
  boxloc(-15.8,-11.85,3.2,11.95,0,.32,11,7)
  # Original wooden floor TOWNST0 uses MPFL05A. Copy its exact source
  # texture into the dedicated smith atlas, repeat evenly on a flat deck.
  boxloc(3.2,-10.9,15.35,10.75,0,.32,11,7)
  fstart=len(b.t[3])
  for xa,xb in [(3.22,9.27),(9.27,15.33)]:
   for ya,yb in [(-10.88,-3.67),(-3.67,3.55),(3.55,10.73)]:
    pts=[(xa,ya,.337),(xb,ya,.337),(xb,yb,.337),(xa,yb,.337)]
    b.quad(3,*[t(*pt) for pt in pts],[(.025,.025),(.975,.025),(.975,.975),(.025,.975)])
  for idx in range(fstart,len(b.t[3])):atlas_tags[idx]='floor'
  # Landing extends from the covered workshop to the stone pedestrian path.
  land=[(5.5,10.65),(12.25,10.65),(12.8,12.8),(11.9,14.6),(6.05,14.55),(5.2,12.75)]
  b.prism([t(*q,0)[:2] for q in land],0,.32,11,7)

  boxloc(15.7,-12.0,19.2,7.5,0,.32,11,7)
  # Uneven edged entrance paving, aligned with door and actual exterior counter.
  path=[(-10.15,11.65),(-2.5,11.65),(-1.55,14.35),(3.6,14.8),(10.8,14.25),(13.2,17.2),(11.75,19.25),(3.0,19.25),(-3.65,17.7),(-9.85,15.9)]
  b.prism([t(*q,0)[:2] for q in path],0,.30,11,7)
  # Short, visible flagstone step at the original black door, not an entrance to the interior.
  boxloc(mid-3.15,dy1+.28,mid+3.15,dy1+2.35,.30,.45,11,7)
  # A few small flat stones and dirt joints form a purposeful walk-up path.
  for sx,sy,sw,sd in [(-7.6,14.0,2.3,1.4),(-4.9,14.8,2.5,1.25),(-2.0,16.1,2.45,1.25),(.9,17.35,2.5,1.35),(3.8,17.7,2.4,1.3),(7.2,17.5,2.3,1.35)]:
   # exactly at walkable grade; tiny bevel gives depth but no obstacle
   fp=[(sx-sw/2+.2,sy-sd/2),(sx+sw/2-.19,sy-sd/2+.09),(sx+sw/2,sy+.31),(sx+sw/2-.26,sy+sd/2),(sx-sw/2+.12,sy+sd/2)]
   b.prism([t(*q,0)[:2] for q in fp],.30,.37,11,7)
  # Stone foundation lower storey, open toward a deliberately black sealed door.
  door0=mid-2.55;door1=mid+2.55
  for a,c in [((dx0,dy0),(dx1,dy0)),((dx0,dy1),(dx0,dy0)),((dx1,dy0),(dx1,dy1)),((dx1,dy1),(door1,dy1)),((door0,dy1),(dx0,dy1))]:
   quad(11,(*a,zbase),(*c,zbase),(*c,lower),(*a,lower))
  # Arched dark recessed non-enterable facade, classic SoulFu convention.
  # Real black insert forms a solid collision cap; no accessible fake interior.
  ring=[(door0,dy1-.07,zbase),(door1,dy1-.07,zbase),(door1,dy1-.07,5.4),(mid+1.68,dy1-.07,6.35),(mid,dy1-.07,6.78),(mid-1.68,dy1-.07,6.35),(door0,dy1-.07,5.4)]
  for n in range(1,len(ring)-1):b.tri(9,[t(*ring[0]),t(*ring[n]),t(*ring[n+1])],[door_uv]*3)
  # Closed door backing is shallow and solid, same dark sample on both sides.
  for n in range(len(ring)):
   a=ring[n];c=ring[(n+1)%len(ring)];a1=(a[0],a[1]-.5,a[2]);c1=(c[0],c[1]-.5,c[2])
   b.quad(9,t(*a),t(*c),t(*c1),t(*a1),[door_uv]*4)
  for n in range(1,len(ring)-1):
   pts=[(q[0],q[1]-.5,q[2]) for q in (ring[0],ring[n+1],ring[n])]
   b.tri(9,[t(*pt) for pt in pts],[door_uv]*3)
  # Continuous black backing behind the shaped arch covers every side gap,
  # including the upper corners. The old unenterable door cannot show sky/grass.
  backx0=door0-.30;backx1=door1+.30;backy0=dy1-.66;backy1=dy1-.014
  sq=[(backx0,backy0),(backx1,backy0),(backx1,backy1),(backx0,backy1)]
  for j in range(4):
   p=sq[j];q=sq[(j+1)%4];b.quad(9,t(*p,zbase),t(*q,zbase),t(*q,lower),t(*p,lower),[door_uv]*4)
  b.quad(9,*[t(*p,lower) for p in sq],[door_uv]*4)
  # Stone voussoirs around arched top and doorway jambs in the original dark masonry.
  def arch(cx,cy,r,zbase,width):
   for j in range(8):
    a=j*math.pi/8;c=(j+1)*math.pi/8
    quad(11,(cx+r*math.cos(a),cy,zbase+r*math.sin(a)),(cx+r*math.cos(c),cy,zbase+r*math.sin(c)),(cx+(r+width)*math.cos(c),cy,zbase+(r+width)*math.sin(c)),(cx+(r+width)*math.cos(a),cy,zbase+(r+width)*math.sin(a)))
  # Front-facing stone pillars and projecting sill.
  for xx in (door0-.50,door1+.50):
   boxloc(xx-.42,dy1-.11,xx+.42,dy1+.55,zbase,5.55,11,11)
  arch(mid,dy1+.12,2.55,4.45,.68)
  quad(11,(door1,dy1,6.78),(door0,dy1,6.78),(door0,dy1,lower),(door1,dy1,lower))
  # Slightly jettied plaster second storey, framed with strong three-dimensional oak beams.
  ux0,ux1=dx0-1.14,dx1+.75;uy0,uy1=dy0-.65,dy1+.78
  boxloc(ux0,uy0,ux1,uy1,lower-.46,lower+.33,3,3)
  for a,c in [((ux0,uy0),(ux1,uy0)),((ux0,uy1),(ux0,uy0)),((ux1,uy0),(ux1,uy1)),((ux1,uy1),(ux0,uy1))]:
   # Original house atlas white plaster, as requested. Only this smith
   # face uses the sample; no texture from another model is replaced.
   # The timber on top frames the original painted shading.
   qs=[(*a,lower+.33),(*c,lower+.33),(*c,upper),(*a,upper)]
   b.quad(9,*[t(*q) for q in qs],[(.113,.98),(.387,.98),(.387,.704),(.113,.704)])
  # Corner posts, eaves and horizontal sill band; not flat painted lines.
  for xx in (ux0,ux1):
   for yy in (uy0,uy1):
    boxloc(xx-.29,yy-.29,xx+.29,yy+.29,lower-.35,upper-.40,3,3)
  boxloc(ux0+.03,uy0+.03,ux1-.03,uy1-.03,upper-.82,upper-.35,3,3)
  # A beam is one solid piece of timber, with grain following its long axis.
  # Its dark border underlaps slightly; ends finish at real structural joints.
  def beamplane(P,Q,coord,sg,width=.65):
   a,z=P;c,hz=Q;dx=c-a;dz=hz-z;L=math.hypot(dx,dz)
   if L<.2:return
   nx=-dz/L*width/2;nz=dx/L*width/2
   def strip(m,depth):
    a0,z0=a+nx*m,z+nz*m;c0,h0=c+nx*m,hz+nz*m
    a1,z1=a-nx*m,z-nz*m;c1,h1=c-nx*m,hz-nz*m
    return [coord(a0,z0,depth),coord(c0,h0,depth),coord(c1,h1,depth),coord(a1,z1,depth)]
   black=strip(1.30,0);inkface(black);inkface(black[::-1])
   q=strip(1.,.11*sg)
   uv=[(.05,.05),(.05,.95),(.95,.95),(.95,.05)]
   b.quad(3,*[t(*p) for p in q],uv);b.quad(3,*[t(*p) for p in q[::-1]],uv[::-1])
   # Return the solid sides into the black outline without floating ribbons.
   for k in (0,2):
    nxt=(k+1)%4
    quad(3,q[k],q[nxt],black[nxt],black[k]);quad(3,black[k],black[nxt],q[nxt],q[k])
  def facebrace(a,z,c,hz,side=1,width=.64):
   yy=uy1+.17 if side==1 else uy0-.17
   beamplane((a,z),(c,hz),lambda u,v,depth:(u,yy+depth,v),side,width)
  def sidebrace(a,z,c,hz,side=1,width=.64):
   xx=ux1+.17 if side==1 else ux0-.17
   beamplane((a,z),(c,hz),lambda u,v,depth:(xx+depth,u,v),side,width)
  # Both walls use the same sparse timber grammar: a continuous sill,
  # eave beam, corner and centre posts, and one long brace in each outer bay.
  def framework(draw,lo,hi,midpoint,windowcenters,side,sill=9.0,lintel=12.63):
   low=lower+.42;high=upper-.78
   L=lo+.42;R=hi-.42
   edges=[windowcenters[0]-1.90,windowcenters[0]+1.90,windowcenters[1]-1.90,windowcenters[1]+1.90]
   for X in [L,midpoint,R]:draw(X,low,X,high,side,.78)
   draw(L,low,R,low,side,.83);draw(L,high,R,high,side,.83)
   for X in edges:draw(X,low,X,high,side,.58)
   # Two braces, each sharing the real bottom corner and the top jamb.
   draw(L,low,edges[0],high,side,.69)
   draw(edges[3],high,R,low,side,.69)
   for wx in windowcenters:
    # Each window sits between continuous studs and is actually framed.
    draw(wx-1.90,sill,wx+1.90,sill,side,.48)
    draw(wx-1.90,lintel,wx+1.90,lintel,side,.48)
    draw(wx,sill,wx,lintel,side,.21)
    draw(wx-1.90,(sill+lintel)/2,wx+1.90,(sill+lintel)/2,side,.21)
  for side in (-1,1):
   Y=uy1+.10 if side==1 else uy0-.10
   windows=(mid-4.15,mid+3.6)
   for wx in windows:
    q=[(wx-1.68,Y,9.05),(wx+1.68,Y,9.05),(wx+1.68,Y,12.60),(wx-1.68,Y,12.60)]
    quad(17,*q);quad(17,*q[::-1])
   framework(facebrace,ux0,ux1,mid,windows,side)
  # Side walls are plastered and timber-framed, with no lateral windows.
  # Continuous structural posts and diagonal braces join actual horizontal
  # sill/eave beams; preserve the front/rear and roof dormer windows.
  for side in (-1,1):
   L=uy0+.42;R=uy1-.42;M=(L+R)/2;low=lower+.42;high=upper-.78
   for P0 in (L,M,R):sidebrace(P0,low,P0,high,side,.77)
   sidebrace(L,low,R,low,side,.82);sidebrace(L,high,R,high,side,.82)
   sidebrace(L,low,M,high,side,.62);sidebrace(M,high,R,low,side,.62)
  # Jettied upper floor rests on real projecting curved knee brackets.
  # The bottom ends are embedded in the stone wall, not hanging in front of it.
  for xx in (dx0+.75,dx1-.75):
   a=(xx,dy1-.06,lower-2.3);bb=(xx,uy1+.02,lower+.10)
   off=.27
   q=[(a[0]-off,a[1],a[2]),(bb[0]-off,bb[1],bb[2]),(bb[0]+off,bb[1],bb[2]),(a[0]+off,a[1],a[2])]
   quad(3,*q);quad(3,*q[::-1])
  # Real curved roof tiles, with gable and roof sharing exact wall-top vertices.
  # The large red clay roof is slightly off-centre, not an exaggerated crooked roof.
  A=(ux1-ux0)/2;C=(ux1+ux0)/2;H=9.0
  xx=[ux0-1.15,ux0,ux0+A*.27,ux0+A*.60,C+.38,ux1-A*.59,ux1-A*.27,ux1,ux1+1.10]
  zz=[upper-.42,upper,upper+H*.13,upper+H*.42,upper+H,upper+H*.57,upper+H*.16,upper,upper-.40]
  ddx0=C+3.08;ddx1=C+5.48;ddy0=2.25;ddy1=6.25
  srcx=xx[:];srcz=zz[:]
  xx=sorted(set(xx+[ddx0,ddx1]));zz=list(np.interp(xx,srcx,srcz))
  def roofpt(i,y):
   end=(y-(uy0+uy1)/2)/((uy1-uy0)/2)
   weight=max(0,1-abs((xx[i]-C)/A))
   return (xx[i],y,zz[i]+(.57*end*end+.17*end)*weight)
  ys=sorted(set([uy0-.88,uy0,0,uy1,uy1+.88,ddy0,ddy1]))
  for i in range(len(xx)-1):
   for y0,y1r in zip(ys,ys[1:]):
    if xx[i]>=ddx0 and xx[i+1]<=ddx1 and y0>=ddy0 and y1r<=ddy1:continue
    q=[roofpt(i,y0),roofpt(i+1,y0),roofpt(i+1,y1r),roofpt(i,y1r)]
    uv=[((xx[i]-ux0)/8,(y0-uy0)/10),((xx[i+1]-ux0)/8,(y0-uy0)/10),((xx[i+1]-ux0)/8,(y1r-uy0)/10),((xx[i]-ux0)/8,(y1r-uy0)/10)]
    b.quad(23,*[t(*pt) for pt in q],uv)
    if y0<uy0 or y1r>uy1 or i in (0,len(xx)-2):
     # Solid timber soffit underneath every overhang panel. Both camera
     # orientations show the enclosed thickness instead of a floating trim.
     q=[(u,v,z-.10) for u,v,z in q];quad(3,*q[::-1]);quad(3,*q)
  # Gables: exact shared vertices at the wall-plane, and oak fascia.
  for yv,Y in [(uy0,uy0-.88),(uy1,uy1+.88)]:
   for i in range(1,len(xx)-2):
    a=roofpt(i,yv);c=roofpt(i+1,yv)
    q=[(a[0],yv,upper),(c[0],yv,upper),c,a]
    if yv==uy1:q.reverse()
    # Same original plaster sample as the lower framed facade, continuous across the gable.
    uvs=[(.113+.274*max(0,min(1,(x-ux0)/(ux1-ux0))),.98-.276*max(0,min(1,(z-upper)/H))) for x,y,z in q]
    b.quad(9,*[t(*v) for v in q],uvs)
   for i in range(len(xx)-1):
    a,c=roofpt(i,Y),roofpt(i+1,Y);q=[a,c,(c[0],c[1],c[2]-.42),(a[0],a[1],a[2]-.42)]
    quad(3,*q);quad(3,*q[::-1])
    # A dark fascia stroke, actually on the rim, not suspended from the gable.
    p=[(a[0],a[1]+(.026 if Y>0 else -.026),a[2]),(c[0],c[1]+(.026 if Y>0 else -.026),c[2]),(c[0],c[1]+(.026 if Y>0 else -.026),c[2]-.22),(a[0],a[1]+(.026 if Y>0 else -.026),a[2]-.22)]
    inkface(p);inkface(p[::-1])
  # Continuous wood framing on both front and rear gables, capped by a
  # steep small dark window to break up the broad planked area.
  for sign in (-1,1):
   gy=uy1 if sign==1 else uy0
   gy+=sign*.12
   cx=C+.38
   def gablebeam(x0,z0,x1,z1,wd=.54):
    dx=x1-x0;dz=z1-z0;le=math.hypot(dx,dz);nx=-dz/le*wd/2;nz=dx/le*wd/2
    def polyq(scale,Y):return [(x0+nx*scale,Y,z0+nz*scale),(x1+nx*scale,Y,z1+nz*scale),(x1-nx*scale,Y,z1-nz*scale),(x0-nx*scale,Y,z0-nz*scale)]
    q=polyq(1.25,gy);inkface(q);inkface(q[::-1]);q=polyq(1.,gy+sign*.035)
    uv=[(.05,.05),(.05,.95),(.95,.95),(.95,.05)]
    b.quad(3,*[t(*p) for p in q],uv);b.quad(3,*[t(*p) for p in q[::-1]],uv[::-1])
   # The fascia already follows the roof; no redundant sloping sticks or
   # timber overlapping the slate. All braces terminate at actual window sill.
   winz=upper+H*.45;winH=1.86;winR=1.02
   gablebeam(ux0+.91,upper+.01,ux1-.91,upper+.01,.55)
   gablebeam(cx,upper+.16,cx,winz-.57,.61)
   # The upper post joins the inside of the ridge, and the diagonal timbers
   # run directly to the window sill corners, behind its projecting frame.
   peak=roofpt(xx.index(cx),uy1 if sign==1 else uy0)[2]
   gablebeam(cx,winz+winH-.10,cx,peak-.12,.61)
   gablebeam(ux0+1.15,upper+.16,cx-winR+.02,winz-.38,.59)
   gablebeam(ux1-1.15,upper+.16,cx+winR-.02,winz-.38,.59)
   def gablewindow(r,base,top,depth):
    Y=gy+sign*depth
    return [(cx-r,Y,base),(cx+r,Y,base),(cx+r,Y,top-.78),
            (cx+r*.72,Y,top-.26),(cx,Y,top),(cx-r*.72,Y,top-.26),(cx-r,Y,top-.78)]
   def gablefill(pts,mat):
    start=len(b.t[3])
    for j in range(1,len(pts)-1):
     p=[pts[k] for k in (0,j,j+1)]
     uv=[((x-(cx-winR))/(2*winR),(z-(winz-.35))/(winH+.35)) for x,y,z in p]
     b.tri(3,[t(*q) for q in p],uv);b.tri(3,[t(*q) for q in p[::-1]],uv[::-1])
    for idx in range(start,len(b.t[3])):atlas_tags[idx]=mat
   outer=gablewindow(winR+.12,winz-.43,winz+winH+.08,.045)
   for j in range(1,len(outer)-1):
    p=[t(*outer[k]) for k in (0,j,j+1)];b.tri(3,p,[ink]*3);b.tri(3,p[::-1],[ink]*3)
   gablefill(gablewindow(winR-.15,winz-.19,winz+winH-.15,.16),'glass')
   points=gablewindow(winR,winz-.35,winz+winH,.12)
   gy+=sign*.19
   for P0,P1 in zip(points,points[1:]+points[:1]):
    gablebeam(P0[0],P0[2],P1[0],P1[2],.26)
   gablebeam(cx,winz-.28,cx,winz+winH-.19,.16)
   gablebeam(cx-winR+.08,winz+.67,cx+winR-.08,winz+.67,.15)
  # Entrance intentionally has no secondary projecting canopy.
  # Rebuilt miniature dormer: a proper small half-timbered gabled
  # roof, solid plaster cheeks, roof-aligned base and a hand-framed window.
  # The opening is cut in the main roof grid; no overlapping tile panels.
  cy=(ddy0+ddy1)/2;px=ddx1;ix0=xx.index(ddx0);ix1=xx.index(ddx1)
  FRONT=[roofpt(ix1,Y) for Y in (ddy0,cy,ddy1)]
  BACK=[roofpt(ix0,Y) for Y in (ddy0,cy,ddy1)]
  frontfloor=max(pt[2] for pt in FRONT)
  rearfloor=max(pt[2] for pt in BACK)
  frontE=frontfloor+3.05;rearE=max(rearfloor+.72,frontE+.12)
  peakFront=frontE+1.52;peakRear=rearE+1.48
  FT=[(px,ddy0,frontE),(px,cy,peakFront),(px,ddy1,frontE)]
  BT=[(ddx0,ddy0,rearE),(ddx0,cy,peakRear),(ddx0,ddy1,rearE)]
  # White original SoulFu plaster source, sampled inside its original atlas.
  plasterUV=[(.12,.98),(.38,.98),(.38,.71),(.12,.71)]
  def plaster(pts):
   b.quad(9,*[t(*p) for p in pts],plasterUV);b.quad(9,*[t(*p) for p in pts[::-1]],plasterUV[::-1])
  def plastertri(pts):
   pp=[t(*p) for p in pts];uv=[(.12,.95),(.38,.95),(.25,.73)]
   b.tri(9,pp,uv);b.tri(9,pp[::-1],uv[::-1])
  # Front and rear cheeks, exact top/bottom four vertices plus solid gables.
  plaster([FRONT[0],FRONT[2],FT[2],FT[0]])
  plaster([BACK[2],BACK[0],BT[0],BT[2]])
  plastertri([FT[0],FT[2],FT[1]]);plastertri([BT[2],BT[0],BT[1]])
  for k in (0,2):plaster([BACK[k],FRONT[k],FT[k],BT[k]])
  # Compact, slightly bell-curved tiled dormer roof. Real eaves and a
  # narrow fascia wrap the four edges, so it reads as a miniature roof.
  half=(ddy1-ddy0)/2;ry=[ddy0-.24,ddy0,cy-half*.43,cy,cy+half*.43,ddy1,ddy1+.24]
  def dz(y,e,p):
   d=abs(y-cy)/half
   if d>1:return e-.12*(d-1)/(.24/half)
   return e+(p-e)*(1-d)**1.07
  def dr(x,y):
   f=(x-ddx0)/(px-ddx0)
   z=dz(y,rearE,peakRear)*(1-f)+dz(y,frontE,peakFront)*f
   return (x,y,z)
  xs=[ddx0-.20,ddx0,px,px+.32]
  for X0,X1 in zip(xs,xs[1:]):
   for Y0,Y1 in zip(ry,ry[1:]):
    q=[dr(X0,Y0),dr(X1,Y0),dr(X1,Y1),dr(X0,Y1)]
    uv=[((X0-ddx0)/4.5,(Y0-ddy0)/4.5),((X1-ddx0)/4.5,(Y0-ddy0)/4.5),((X1-ddx0)/4.5,(Y1-ddy0)/4.5),((X0-ddx0)/4.5,(Y1-ddy0)/4.5)]
    b.quad(23,*[t(*p) for p in q],uv)
    if X0<ddx0 or X1>px or Y0<ddy0 or Y1>ddy1:
     under=[(u,v,z-.09) for u,v,z in q];quad(3,*under);quad(3,*under[::-1])
  for X in xs[::3]:
   for Y0,Y1 in zip(ry,ry[1:]):
    p,q=dr(X,Y0),dr(X,Y1)
    face=[p,q,(q[0],q[1],q[2]-.18),(p[0],p[1],p[2]-.18)]
    inkface(face);inkface(face[::-1])
  for Y in (ry[0],ry[-1]):
   for X0,X1 in zip(xs,xs[1:]):
    p,q=dr(X0,Y),dr(X1,Y);face=[p,q,(q[0],q[1],q[2]-.18),(p[0],p[1],p[2]-.18)]
    inkface(face);inkface(face[::-1])
  # Structural oak: corner uprights, bottom and top rails, two diagonal
  # rafters and side braces. No broad flat wood cladding: wood is structural.
  def trim3(P,Q,width=.22):
   p=np.array(P,float);q=np.array(Q,float);axis=q-p;L=np.linalg.norm(axis);axis/=L
   normal=np.cross(axis,np.array([0.,0.,1.]))
   if np.linalg.norm(normal)<.01:normal=np.array([1.,0.,0.])
   else:normal/=np.linalg.norm(normal)
   v=np.cross(axis,normal);R=width/2
   ring=[normal*R+v*R,-normal*R+v*R,-normal*R-v*R,normal*R-v*R]
   for k in range(4):
    j=(k+1)%4
    u=[tuple(p+ring[k]),tuple(q+ring[k]),tuple(q+ring[j]),tuple(p+ring[j])]
    b.quad(3,*[t(*p0) for p0 in u],[(.22,.07),(.22,.96),(.78,.96),(.78,.07)])
   for u0 in (p,q):
    u=[tuple(u0+v0) for v0 in ring];quad(3,*u);quad(3,*u[::-1])
  for V,W in [(FRONT,FT),(BACK,BT)]:
   for k in (0,2):trim3(V[k],W[k],.29)
   trim3(V[0],V[2],.28);trim3(W[0],W[2],.28)
   trim3(W[0],W[1],.31);trim3(W[1],W[2],.31)
  for k in (0,2):
   trim3(BACK[k],FRONT[k],.22);trim3(BT[k],FT[k],.27)
   trim3(BACK[k],FT[k],.21)
  # A rounded-arched, dark blue SoulFu window with a chunky inset frame,
  # visible mullion and a wooden sill. Its ornament stays within plaster.
  wz0=frontfloor+.49;wz1=frontE-.40;R=1.01
  def arched(X,rr,z0,z1):
   spring=z1-.73
   return [(X,cy-rr,z0),(X,cy+rr,z0),(X,cy+rr,spring)]+[(X,cy+rr*math.cos(k*math.pi/8),spring+.73*math.sin(k*math.pi/8)) for k in range(1,9)]
  def fill(pts,slot,uv=None):
   for j in range(1,len(pts)-1):
    pp=[t(*pts[k]) for k in (0,j,j+1)]
    if uv is None:b.tri(slot,pp);b.tri(slot,pp[::-1])
    else:b.tri(slot,pp,[uv]*3);b.tri(slot,pp[::-1],[uv]*3)
  outer=arched(px+.07,R+.16,wz0-.15,wz1+.14);fill(outer,3,ink)
  frame=arched(px+.105,R,wz0,wz1);fill(frame,3)
  glass=arched(px+.144,R-.27,wz0+.24,wz1-.25)
  for j in range(1,len(glass)-1):
   p=[glass[k] for k in (0,j,j+1)]
   uv=[((y-cy+R)/(2*R),(wz1-z)/(wz1-wz0)) for x,y,z in p]
   start=len(b.t[3]);b.tri(3,[t(*q) for q in p],uv);b.tri(3,[t(*q) for q in p[::-1]],uv[::-1])
   for idx in range(start,len(b.t[3])):atlas_tags[idx]='glass'
  trim3((px+.18,cy,wz0+.19),(px+.18,cy,wz1-.21),.15)
  trim3((px+.18,cy-R+.25,wz0+.99),(px+.18,cy+R-.25,wz0+.99),.15)
  boxloc(px-.12,cy-R-.22,px+.24,cy+R+.22,wz0-.18,wz0+.03,3,3)
  # Exterior smithing wing under a LOWER attached canopy. Visible forge,
  # timber posts, work table, anvil, sword rack and black coal aperture.
  wx0=ux1-.35;wx1=14.4;wy0=-9.8;wy1=9.5;eave=8.8;ridge=11.7
  # Low rear stone wall under the canopy; front and right remain open.
  boxloc(wx0,wy0,wx1,wy0+.80,.32,7.7,11,11)
  for xx in (wx0+.32,wx1-.32):
   for yy in (wy0+.35,wy1-.35):boxloc(xx-.36,yy-.36,xx+.36,yy+.36,.32,eave-.55,3,3)
  boxloc(wx0-.28,wy1-.33,wx1+.28,wy1+.33,eave-1.0,eave-.48,3,3)
  boxloc(wx0-.28,wy0-.33,wx1+.28,wy0+.33,eave-.38,eave+.15,3,3)
  # Canopy ridge runs parallel to front; close roof shell, place visible fascia.
  canopyY=[wy0-1.1,wy0+1.8,(wy0+wy1)/2,wy1-2,wy1+1.05]
  canopyZ=[eave-.44,eave+.28,ridge,eave+.50,eave-.38]
  for Ya,Yb,Za,Zb in zip(canopyY,canopyY[1:],canopyZ,canopyZ[1:]):
   for xa,xb in [(wx0-.18,(wx0+wx1)/2),((wx0+wx1)/2,wx1+.85)]:
    def bow(x):return .38*((x-(wx0+wx1)/2)/((wx1-wx0)/2))**2
    pts=[(xa,Ya,Za+bow(xa)),(xb,Ya,Za+bow(xb)),(xb,Yb,Zb+bow(xb)),(xa,Yb,Zb+bow(xa))]
    b.quad(23,*[t(*p) for p in pts],[(xa/8,Ya/9),(xb/8,Ya/9),(xb/8,Yb/9),(xa/8,Yb/9)])
    quad(3,*[(u,v,z-.13) for u,v,z in pts[::-1]])
  # Bent oak knee braces supporting the porch; curved profile rather than pure rectangles.
  for xx,sg in ((wx0+.32,1),(wx1-.32,-1)):
   path=[(xx,eave-3.2),(xx+sg*.55,eave-1.9),(xx+sg*1.6,eave-1.05),(xx+sg*2.5,eave-.68)]
   for (u,z),(v,k) in zip(path,path[1:]):
    quad(3,(u,wy1-.40,z),(v,wy1-.40,k),(v,wy1-.40,k-.44),(u,wy1-.40,z-.44))
    quad(3,(v,wy1-.12,k),(u,wy1-.12,z),(u,wy1-.12,z-.44),(v,wy1-.12,k-.44))

  # Stone forge, with a real vaulted chamber (open front, recessed jambs,
  # stone hearth, back wall, charcoal bed and original SoulFu flame artwork).
  fx=9.9;fy=-4.7
  rings=[(0,0,.32,3.35),(0,0,4.7,3.35),(0,0,7.7,2.75),(-.30,.10,10.7,1.95),(-.48,.25,15.6,1.72),(-.52,.25,16.0,2.2),(-.52,.25,16.65,2.2)]
  def ch(r,i):
   dx,dy,z,R=r;ox,oy=[(-1,-1),(1,-1),(1,1),(-1,1)][i];return (fx+dx+R*ox,fy+dy+R*oy,z)
  for ri,(a,c) in enumerate(zip(rings,rings[1:])):
   for i in range(4):
    if ri==0 and i==2:continue
    quad(24,ch(a,i),ch(a,(i+1)%4),ch(c,(i+1)%4),ch(c,i))
  quad(24,*[ch(rings[-1],i) for i in range(4)])
  Ffront=fy+3.35;back=Ffront-2.85;bottom=.86;spring=2.85;R=2.05;rise=1.46
  def stone(pts):
   quad(24,*pts);quad(24,*pts[::-1])
  def painted(pts,mat,uv=None):
   start=len(b.t[3])
   if uv is None:uv=[(.02,.02),(.98,.02),(.98,.98),(.02,.98)]
   b.quad(3,*[t(*p) for p in pts],uv);b.quad(3,*[t(*p) for p in pts[::-1]],uv[::-1])
   for k in range(start,len(b.t[3])):atlas_tags[k]=mat
  # Front wall is physically tessellated around the opening, not a black
  # decal. Lower sill, broad left/right piers, segmented arched lintel.
  for x0,x1,z0,z1 in [(fx-3.35,fx+3.35,.32,bottom),(fx-3.35,fx-R,bottom,4.7),(fx+R,fx+3.35,bottom,4.7)]:
   stone([(x0,Ffront,z0),(x1,Ffront,z0),(x1,Ffront,z1),(x0,Ffront,z1)])
  crown=[(fx+R*math.cos(k*math.pi/12),spring+rise*math.sin(k*math.pi/12)) for k in range(13)]
  for (u,z),(v,w) in zip(crown,crown[1:]):
   stone([(u,Ffront,z),(v,Ffront,w),(v,Ffront,4.7),(u,Ffront,4.7)])
   # Visible curved masonry vault runs the full depth into the dark interior.
   painted([(u,Ffront,z),(v,Ffront,w),(v,back,w),(u,back,z)],'charcoal')
   # Thick arch voussoirs added outside opening without occluding it.
   ang=math.atan2((z-spring)/rise,(u-fx)/R);ang2=math.atan2((w-spring)/rise,(v-fx)/R)
   p=(fx+(R+.39)*math.cos(ang),Ffront+.14,spring+(rise+.39)*math.sin(ang))
   q=(fx+(R+.39)*math.cos(ang2),Ffront+.14,spring+(rise+.39)*math.sin(ang2))
   stone([(u,Ffront+.14,z),(v,Ffront+.14,w),q,p])
  for X in (fx-R,fx+R):
   painted([(X,Ffront,bottom),(X,back,bottom),(X,back,spring),(X,Ffront,spring)],'charcoal')
  painted([(fx-R,back,bottom),(fx+R,back,bottom),(fx+R,Ffront,bottom),(fx-R,Ffront,bottom)],'coals')
  wall=[(fx-R,back,bottom),(fx+R,back,bottom),(fx+R,back,spring)]+[(u,back,z) for u,z in crown[1:]]
  for k in range(1,len(wall)-1):
   pts=[t(*wall[j]) for j in (0,k,k+1)];b.tri(9,pts,[door_uv]*3);b.tri(9,pts[::-1],[door_uv]*3)
  # Shaped coals in the hearth, each a dark faceted solid with a warm top.
  for k,(ox,oy,rr,h) in enumerate([(-1.24,-.44,.48,.30),(-.55,-.51,.43,.40),(.23,-.43,.51,.32),(1.16,-.49,.43,.36),(-.82,-1.24,.52,.39),(.14,-1.22,.55,.43),(.95,-1.28,.45,.37)]):
   cx=fx+ox;cy=Ffront+oy;ring=[(cx+rr*math.cos(j*math.pi/3),cy+rr*.73*math.sin(j*math.pi/3),bottom+.05) for j in range(6)]
   top=[(cx+(p[0]-cx)*.67,cy+(p[1]-cy)*.67,bottom+h) for p in ring]
   for j in range(6):
    n=(j+1)%6;painted([ring[j],ring[n],top[n],top[j]],'charcoal')
   for j in range(1,5):
    start=len(b.t[3]);poly(3,[top[0],top[j],top[j+1]])
    for idx in range(start,len(b.t[3])):atlas_tags[idx]='coals'
  # Actual native FIRE2 sprite painted on two angled surfaces inside the
  # chamber (black background stays in the recessed dark vault).
  for cx,cy,sx,sy,h in [(fx-.49,Ffront-.84,1.04,.25,2.10),(fx+.57,Ffront-1.31,.99,-.38,2.35),(fx+.05,Ffront-1.72,.36,.97,2.48)]:
   z0=bottom+.20;z1=z0+h
   painted([(cx-sx,cy-sy,z0),(cx+sx,cy+sy,z0),(cx+sx,cy+sy,z1),(cx-sx,cy-sy,z1)],'fire',[(.02,.98),(.98,.98),(.98,.02),(.02,.02)])
  # Native-style props in the smith's working bay (NOT interactive or destructible).
  # Furniture uses a muted crop of original MPTABLE0, anvil uses a painted
  # steel tile derived from original STEEL. No original file is altered.
  bx=11.4;by=5.0
  props_start=len(b.t[3])
  def tag(start,mat):
   for idx in range(start,len(b.t[3])):atlas_tags[idx]=mat
  def bench(x0,y0,x1,y1,z=2.3):
   start=len(b.t[3])
   # Four solid taper legs; visible cross rails and separate thick top.
   for px in (x0+.38,x1-.38):
    for py in (y0+.30,y1-.30):
     boxloc(px-.24,py-.24,px+.24,py+.24,.337,z-.30,3,3)
   boxloc(x0+.14,y0+.16,x1-.14,y0+.40,.98,1.29,3,3)
   boxloc(x0+.14,y1-.40,x1-.14,y1-.16,.98,1.29,3,3)
   boxloc(x0-.1,y0-.13,x1+.1,y1+.13,z-.39,z,3,3)
   # Rounded visible plank rim and corner rivets from the native furniture palette.
   for X in (x0+.30,x1-.30):
    boxloc(X-.12,y1+.12,X+.12,y1+.17,z-.32,z-.11,3,3)
   tag(start,'bench')
  bench(bx-2.3,by-1.05,bx+2.3,by+1.05,1.83)
  bench(wx0+.34,wy1-2.85,wx0+3.75,wy1-1.15,2.24)
  # Heavy cartoon anvil: flared base, tapered waist, large flat face,
  # long pyramidal horn and squared heel. Convex beveled native silhouette.
  start=len(b.t[3])
  def ring(cx,cy,rx,ry,z,bevel=.17):
   return [(cx-rx+bevel,cy-ry,z),(cx+rx-bevel,cy-ry,z),(cx+rx,cy-ry+bevel,z),(cx+rx,cy+ry-bevel,z),(cx+rx-bevel,cy+ry,z),(cx-rx+bevel,cy+ry,z),(cx-rx,cy+ry-bevel,z),(cx-rx,cy-ry+bevel,z)]
  rings=[ring(bx,by,1.25,.74,1.83),ring(bx,by,1.35,.78,2.14),ring(bx,by,.68,.49,2.55,.12),ring(bx,by,.91,.62,2.86),ring(bx,by,1.52,.77,3.14),ring(bx,by,1.52,.77,3.62)]
  for ro,ri in zip(rings,rings[1:]):
   for j in range(8):quad(3,ro[j],ro[(j+1)%8],ri[(j+1)%8],ri[j])
  for j in range(1,7):poly(3,[rings[-1][0],rings[-1][j],rings[-1][j+1]])
  # Long conical faceted horn widening from the waist and tapering to a point.
  profiles=[(bx+1.36,.72,3.16,3.64),(bx+2.06,.49,3.25,3.60),(bx+2.72,.23,3.43,3.55),(bx+2.98,.04,3.53,3.55)]
  for (x0,r0,z0,z1),(x1,r1,z2,z3) in zip(profiles,profiles[1:]):
   aa=[(x0,by-r0,z0),(x0,by+r0,z0),(x0,by+r0,z1),(x0,by-r0,z1)]
   bb=[(x1,by-r1,z2),(x1,by+r1,z2),(x1,by+r1,z3),(x1,by-r1,z3)]
   for j in range(4):quad(3,aa[j],aa[(j+1)%4],bb[(j+1)%4],bb[j])
  boxloc(bx-2.05,by-.67,bx-1.30,by+.67,3.02,3.62,3,3)
  tag(start,'metal')
  props_end=len(b.t[3])
  # Wall-mounted weapon rack: wooden rail, three broad decorative steel blades.
  for j in range(3):
   xx=wx0+1.2+j*.95;Y=wy0+.95
   quad(5,(xx-.24,Y,3.5),(xx+.24,Y,3.5),(xx+.22,Y,6.1),(xx-.16,Y,6.1))
   poly(5,[(xx-.16,Y,6.1),(xx+.22,Y,6.1),(xx+.05,Y,6.65)])
   boxloc(xx-.42,Y-.12,xx+.42,Y+.12,3.15,3.45,3,3)
  # Cartoon sign artwork painted onto a real hanging oak plaque.
  # Separate hand-painted icon, unlike the previous dark extruded silhouette.
  sc=wx0+3.75;Y=wy1+.98;zlo=4.78;zhi=7.63
  board=[(sc-2.84,Y,zlo+.30),(sc-2.48,Y,zlo),(sc+2.48,Y,zlo),(sc+2.84,Y,zlo+.30),(sc+2.84,Y,zhi-.30),(sc+2.48,Y,zhi),(sc-2.48,Y,zhi),(sc-2.84,Y,zhi-.30)]
  for k in range(1,len(board)-1):
   p=[t(*board[j]) for j in (0,k,k+1)];b.tri(3,p,[ink]*3);b.tri(3,p[::-1],[ink]*3)
  face=[(sc+(x-sc)*.95,y+.055,(zlo+zhi)/2+(z-(zlo+zhi)/2)*.93) for x,y,z in board]
  start=len(b.t[3])
  for k in range(1,len(face)-1):
   p=[face[j] for j in (0,k,k+1)]
   uv=[((x-sc+2.84)/5.68,(zhi-z)/(zhi-zlo)) for x,y,z in p]
   b.tri(3,[t(*q) for q in p],uv);b.tri(3,[t(*q) for q in p[::-1]],uv[::-1])
  tag(start,'sign')
  for X in (sc-1.77,sc+1.77):
   q=[(X-.095,wy1+.17,eave-.80),(X+.095,wy1+.17,eave-.80),(X+.095,Y,zhi),(X-.095,Y,zhi)]
   inkface(q);inkface(q[::-1])
  # Smith-only material atlas: timber upper-left, castle floor upper-right,
  # native furniture lower-left, steel lower-right. All shared source assets
  # remain byte-identical. Ink coordinates stay in the reserved black texel.
  for idx in range(smith_start[3],len(b.t[3])):
   tri=b.t[3][idx]
   if all(tuple(b.uv[u])==(round(ink[0]*256),round(ink[1]*256)) for v,u in tri):continue
   mat=atlas_tags.get(idx,'wood')
   off,sz={'wood':((0.,0.),(.5,.5)),'floor':((.5,0.),(.5,.5)),'bench':((0.,.5),(.5,.5)),
           'metal':((.5,.5),(.25,.25)),'sign':((.75,.5),(.25,.25)),
           'fire':((.5,.75),(.25,.25)),'coals':((.75,.75),(.125,.125)),
           'charcoal':((.875,.75),(.125,.125)),'glass':((.75,.875),(.25,.125))}[mat]
   uv=[np.array(b.uv[u],float)/256 for v,u in tri]
   umin=min(0.,min(v[0] for v in uv));vmin=min(0.,min(v[1] for v in uv))
   us=max(1.,max(v[0] for v in uv)-umin);vs=max(1.,max(v[1] for v in uv)-vmin)
   b.t[3][idx]=[(v,b.ui((off[0]+.006+(sz[0]-.012)*(u[0]-umin)/us,off[1]+.006+(sz[1]-.012)*(u[1]-vmin)/vs))) for (v,old),u in zip(tri,uv)]
  # SoulFu-style ink around the three-dimensional structure, on ALL sides.
  # Derive the actual outer/crease edges, never the internal triangulation.
  # Duplicated front/back faces are collapsed by face identity; ink rays
  # are exclusive non-colliding geometry, no edits to original shared assets.
  from collections import defaultdict
  edge_faces=defaultdict(list);seen=set()
  for slot in (3,5,6,11,17,18,21,22,23,24):
   for tri in b.t[slot][smith_start[slot]:]:
    ids=tuple(int(v) for v,u in tri);face=tuple(sorted(ids))
    if face in seen:continue
    seen.add(face)
    if slot==3 and all(tuple(b.uv[u])==(round(ink[0]*256),round(ink[1]*256)) for v,u in tri):continue
    p=np.array([b.v[n] for n in ids],float)/256
    nor=np.cross(p[1]-p[0],p[2]-p[0]);ln=np.linalg.norm(nor)
    if ln<1e-6:continue
    nor/=ln
    for i in range(3):
     key=tuple(sorted((ids[i],ids[(i+1)%3])))
     edge_faces[key].append((slot,nor))
  edges=[]
  for (ia,ib),fs in edge_faces.items():
   aa=np.array(b.v[ia],float)/256;cc=np.array(b.v[ib],float)/256
   L=np.linalg.norm(cc-aa)
   if L<1.02 or max(aa[2],cc[2])<.78:continue
   if len(fs)>1 and all(abs(float(np.dot(fs[0][1],f[1])))>.86 for f in fs[1:]):continue
   edges.append((L,ia,ib))
  # Long silhouette and architectural crease strokes first, bounded geometry cost.
  for L,ia,ib in sorted(edges,reverse=True)[:360]:
   aa=np.array(b.v[ia],float)/256;cc=np.array(b.v[ib],float)/256
   axis=(cc-aa)/L;ref=np.array([0.,0.,1.]) if abs(axis[2])<.85 else np.array([1.,0.,0.])
   U=np.cross(axis,ref);U/=np.linalg.norm(U);V=np.cross(axis,U)
   rad=.112 if L>4 else .085
   q=[U*rad,V*rad,-U*rad,-V*rad]
   for k in range(4):
    j=(k+1)%4
    b.quad(3,tuple(aa+q[k]),tuple(cc+q[k]),tuple(cc+q[j]),tuple(aa+q[j]),[ink]*4)
  # Dedicated bold prop outlines, independent of the architecture's long-edge
  # budget. Real crease/silhouette edges only, not triangulation seams.
  pf=defaultdict(list)
  for tri in b.t[3][props_start:props_end]:
   ids=tuple(int(v) for v,u in tri)
   p=np.array([b.v[n] for n in ids],float)/256
   n=np.cross(p[1]-p[0],p[2]-p[0]);L=np.linalg.norm(n)
   if L<1e-7:continue
   n/=L
   for j in range(3):pf[tuple(sorted((ids[j],ids[(j+1)%3])))].append(n)
  prop_count=0
  for (ia,ib),fs in pf.items():
   aa=np.array(b.v[ia],float)/256;cc=np.array(b.v[ib],float)/256
   L=np.linalg.norm(cc-aa)
   if L<.30 or max(aa[2],cc[2])<.55:continue
   if len(fs)>1 and all(abs(float(np.dot(fs[0],p)))>.86 for p in fs[1:]):continue
   axis=(cc-aa)/L;ref=np.array([0.,0.,1.]) if abs(axis[2])<.85 else np.array([1.,0.,0.])
   U=np.cross(axis,ref);U/=np.linalg.norm(U);V=np.cross(axis,U)
   rad=.105 if L<.9 else .125
   ring=[U*rad,V*rad,-U*rad,-V*rad]
   for k in range(4):
    j=(k+1)%4
    b.quad(3,tuple(aa+ring[k]),tuple(cc+ring[k]),tuple(cc+ring[j]),tuple(aa+ring[j]),[ink]*4)
   prop_count+=1
  print('Smith native inked crease edges',min(360,len(edges)),'bold furniture and anvil strokes',prop_count)
  assert prop_count>=30
  # Main home base and exact external shop point remain in same site positions.
  shop_centers[1]=t(0,d/2+6.6,8.65);fronts.append(np.array(t(0,d/2+10,0)[:2]))
  return
 # SECOND authored residence: general supplies and open roadside market.
 # Deliberately a compact tall merchant house + low storage wing, not a
 # recolor of the smith. The original shop anchor and street remain fixed.
 if shop==0:
  from collections import defaultdict
  starts=[len(g) for g in b.t];mats={}
  # Slot 30 is temporary staging only: final art is merged into the same
  # proven visible private texture slot as the smith, below.
  assert len(b.t[30])==0
  ax0,ax1=-13.85,5.25;ay0,ay1=-10.25,10.20;wallz=12.6;step=.32
  ink=(3.5/256,3.5/256)
  def painted(slot,pts,uv):
   b.quad(slot,*[t(*p) for p in pts],uv);b.quad(slot,*[t(*p) for p in pts[::-1]],uv[::-1])
  def art(pts,kind,uv=None):
   start=len(b.t[30])
   if uv is None:uv=[(.04,.96),(.96,.96),(.96,.04),(.04,.04)]
   painted(30,pts,uv)
   for j in range(start,len(b.t[30])):mats[30,j]=kind
  def wood(pts,kind='wood',uv=None):
   start=len(b.t[3])
   if uv is None:uv=[(.04,.04),(.04,.96),(.96,.96),(.96,.04)]
   painted(3,pts,uv)
   for j in range(start,len(b.t[3])):mats[3,j]=kind
  def dark(pts):painted(3,pts,[ink]*4)
  def plaster(pts):
   painted(9,pts,[(.113,.98),(.387,.98),(.387,.704),(.113,.704)])
  def boxwood(x0,y0,x1,y1,z0,z1,kind='wood'):
   start=len(b.t[3]);boxloc(x0,y0,x1,y1,z0,z1,3,3)
   for j in range(start,len(b.t[3])):mats[3,j]=kind
  def boxart(x0,y0,x1,y1,z0,z1,kind):
   start=len(b.t[30]);boxloc(x0,y0,x1,y1,z0,z1,30,30)
   for j in range(start,len(b.t[30])):mats[30,j]=kind
  def beam(P,Q,coord,sg,width=.54):
   a,z=P;c,hz=Q;dx=c-a;dz=hz-z;L=math.hypot(dx,dz)
   if L<.21:return
   nx=-dz/L*width/2;nz=dx/L*width/2
   def strip(m,depth):
    return [coord(a+nx*m,z+nz*m,depth),coord(c+nx*m,hz+nz*m,depth),coord(c-nx*m,hz-nz*m,depth),coord(a-nx*m,z-nz*m,depth)]
   black=strip(1.27,0);dark(black)
   q=strip(1.,.11*sg);wood(q)
   for k in (0,2):
    j=(k+1)%4;wood([q[k],q[j],black[j],black[k]])
  def brace(a,z,c,hz,side=1,width=.54):
   Y=ay1+.14 if side==1 else ay0-.14
   beam((a,z),(c,hz),lambda u,v,dep:(u,Y+dep,v),side,width)
  def sidebrace(a,z,c,hz,side=1,width=.54):
   X=ax1+.14 if side==1 else ax0-.14
   beam((a,z),(c,hz),lambda u,v,dep:(X+dep,u,v),side,width)
  # Ground stone step and clearly connected frontage; existing objects
  # remain at their prior exterior positions, not buried inside new counters.
  boxloc(-15.0,-11.0,15.0,11.15,0,step,11,7)
  # Dedicated paved stock strip beside the storage wing, not in front of either counter.
  boxloc(15.05,-10.25,18.98,10.15,0,.28,11,7)
  fore=[(-14.7,10.8),(14.6,10.8),(14.1,17.4),(5.8,18.6),(-5.3,18.6),(-13.4,17.2)]
  b.prism([t(*p,0)[:2] for p in fore],0,.24,11,7)
  # Main shop volume: warm stone base, cream native plaster above, real
  # dark non-enterable door in front on existing shop's exact approach.
  doorL=-2.35;doorR=2.35;dado=2.65
  for a,c in [((ax0,ay0),(ax1,ay0)),((ax0,ay1),(ax0,ay0)),((ax1,ay0),(ax1,ay1)),((ax1,ay1),(doorR,ay1)),((doorL,ay1),(ax0,ay1))]:
   quad(11,(*a,step),(*c,step),(*c,dado),(*a,dado))
   plaster([(*a,dado),(*c,dado),(*c,wallz),(*a,wallz)])
  Y=ay1-.045
  # Segmented arched head with stone lintel corners. Deep black solid door.
  q=[(doorL,Y,step),(doorR,Y,step),(doorR,Y,5.3),(1.5,Y,6.22),(0,Y,6.70),(-1.5,Y,6.22),(doorL,Y,5.3)]
  for j in range(1,len(q)-1):
   p=[t(*q[k]) for k in (0,j,j+1)];b.tri(9,p,[door_uv]*3);b.tri(9,p[::-1],[door_uv]*3)
  # Opaque backing and side caps, exactly like other nontraversable doors.
  for j in range(len(q)):
   p=q[j];r=q[(j+1)%len(q)];p2=(p[0],p[1]-.5,p[2]);r2=(r[0],r[1]-.5,r[2]);painted(9,[p,r,r2,p2],[door_uv]*4)
  for j in range(1,len(q)-1):
   pp=[(p[0],p[1]-.5,p[2]) for p in (q[0],q[j],q[j+1])]
   b.tri(9,[t(*p) for p in pp],[door_uv]*3);b.tri(9,[t(*p) for p in pp[::-1]],[door_uv]*3)
  # Solid collision cap behind the arched entrance. The floor grid must
  # explicitly block walk-through at the new facade's real coordinates.
  sq=[(doorL-.15,ay1-.70),(doorR+.15,ay1-.70),(doorR+.15,ay1-.07),(doorL-.15,ay1-.07)]
  for j in range(4):
   p=sq[j];r=sq[(j+1)%4];painted(9,[(*p,step),(*r,step),(*r,6.68),(*p,6.68)],[door_uv]*4)
  painted(9,[(*p,6.68) for p in sq],[door_uv]*4)
  plaster([(doorL,ay1,6.65),(doorR,ay1,6.65),(doorR,ay1,wallz),(doorL,ay1,wallz)])
  # Close shoulders physically behind a solid black arched entry.
  for u,v,z0,z1 in [(doorL,doorR,5.28,6.69)]:
   for a,c in zip(q[2:6],q[3:7]):
    plaster([(a[0],ay1,a[2]),(c[0],ay1,c[2]),(c[0],ay1,6.71),(a[0],ay1,6.71)])
  for X in (doorL-.32,doorR+.32):boxloc(X-.30,ay1-.16,X+.30,ay1+.47,step,5.56,11,11)
  for j in range(9):
   a=j*math.pi/9;c=(j+1)*math.pi/9;r=2.35;rr=2.95
   quad(11,(r*math.cos(a),ay1+.22,5.3+1.4*math.sin(a)),(r*math.cos(c),ay1+.22,5.3+1.4*math.sin(c)),(rr*math.cos(c),ay1+.22,5.3+1.92*math.sin(c)),(rr*math.cos(a),ay1+.22,5.3+1.92*math.sin(a)))
  # Framing: tall vertical posts and broad diagonal braces; window surrounds
  # use the same continuous timber paint and black frame as the smith.
  for X in (ax0,ax1):
   for U in (ay0,ay1):boxwood(X-.25,U-.25,X+.25,U+.25,dado,wallz-.42)
  for sg in (-1,1):
   L=ax0+.36;R=ax1-.36;mid=(L+R)/2
   # Do not draw a horizontal crossbar through the black entry.
   if sg==1:
    brace(L,dado+.16,doorL-.35,dado+.16,sg,.65)
    brace(doorR+.35,dado+.16,R,dado+.16,sg,.65)
   else:brace(L,dado+.16,R,dado+.16,sg,.65)
   for z0 in (7.4,wallz-.72):brace(L,z0,R,z0,sg,.65)
   for X in (L,mid,R):brace(X,7.4,X,wallz-.72,sg,.62)
   # Two tall glazed windows on upper storey, not on sides.
   for cx in (L+4.15,R-3.7):
    lo=9.42;hi=11.67;Y0=ay1+.20 if sg==1 else ay0-.20
    dark([(cx-1.67,Y0,lo-.16),(cx+1.67,Y0,lo-.16),(cx+1.67,Y0,hi+.16),(cx-1.67,Y0,hi+.16)])
    wood([(cx-1.52,Y0+sg*.035,lo),(cx+1.52,Y0+sg*.035,lo),(cx+1.52,Y0+sg*.035,hi),(cx-1.52,Y0+sg*.035,hi)])
    wood([(cx-1.26,Y0+sg*.075,lo+.23),(cx+1.26,Y0+sg*.075,lo+.23),(cx+1.26,Y0+sg*.075,hi-.25),(cx-1.26,Y0+sg*.075,hi-.25)],'glass')
    for z0 in (lo,hi,(lo+hi)/2):brace(cx-1.54,z0,cx+1.54,z0,sg,.21)
    brace(cx,lo,cx,hi,sg,.19)
    brace(cx-1.55,lo,cx-1.55,hi,sg,.23);brace(cx+1.55,lo,cx+1.55,hi,sg,.23)
   brace(L,7.45,L+2.5,wallz-.72,sg,.55);brace(R,7.45,R-2.15,wallz-.72,sg,.55)
  for sg in (-1,1):
   L=ay0+.35;R=ay1-.35;M=(L+R)/2
   for z0 in (dado+.18,7.4,wallz-.72):sidebrace(L,z0,R,z0,sg,.65)
   for U in (L,M,R):sidebrace(U,dado+.18,U,wallz-.72,sg,.61)
   sidebrace(L,7.4,M,wallz-.72,sg,.58);sidebrace(M,wallz-.72,R,7.4,sg,.58)
  # Distinct red-tiled large bell gable with slightly off-center peak.
  # Continuous eaves and matching plaster gables; no separate floating cap.
  roof_x=[ax0-1.03,ax0,ax0+2.2,ax0+6.2,-4.05,1.85,ax1,ax1+.92]
  roof_z=[wallz-.44,wallz,wallz+1.3,wallz+4.4,wallz+9.0,wallz+3.43,wallz,wallz-.43]
  def rp(i,y):
   v=(y-(ay0+ay1)/2)/((ay1-ay0)/2)
   return (roof_x[i],y,roof_z[i]+.28*v*v*max(0.,1-abs((roof_x[i]+4.05)/9.5)))
  yy=[ay0-.85,ay0,0,ay1,ay1+.87]
  for i in range(len(roof_x)-1):
   for a,c in zip(yy,yy[1:]):
    pts=[rp(i,a),rp(i+1,a),rp(i+1,c),rp(i,c)]
    b.quad(19,*[t(*p) for p in pts],[(p[0]/8,p[1]/8) for p in pts])
    if i in (0,len(roof_x)-2) or a<ay0 or c>ay1:wood([(u,v,z-.12) for u,v,z in pts])
  for sg in (-1,1):
   Y=ay1 if sg==1 else ay0;E=Y+sg*.85
   for i in range(1,len(roof_x)-2):
    a=rp(i,Y);c=rp(i+1,Y);plaster([(a[0],Y,wallz),(c[0],Y,wallz),c,a])
   for i in range(len(roof_x)-1):
    a=rp(i,E);c=rp(i+1,E);wood([a,c,(c[0],c[1],c[2]-.38),(a[0],a[1],a[2]-.38)])
   cx=-4.05;zc=wallz+3.2;R=1.65
   # Small round loft window, painted turquoise glass and continuous frame.
   for k in range(12):
    a=k*math.tau/12;c=(k+1)*math.tau/12
    p=(cx+R*math.cos(a),Y+sg*.22,zc+R*math.sin(a));q=(cx+R*math.cos(c),Y+sg*.22,zc+R*math.sin(c))
    p2=(cx+R*.77*math.cos(a),Y+sg*.23,zc+R*.77*math.sin(a));q2=(cx+R*.77*math.cos(c),Y+sg*.23,zc+R*.77*math.sin(c));wood([p,q,q2,p2])
    center=(cx,Y+sg*.235,zc)
    start=len(b.t[3]);pp=[p2,q2,center];uv=[((p[0]-cx+R)/(2*R),(zc+R-p[2])/(2*R)) for p in pp];b.tri(3,[t(*p) for p in pp],uv);b.tri(3,[t(*p) for p in pp[::-1]],uv[::-1])
    for j in range(start,len(b.t[3])):mats[3,j]='glass'
   brace(cx,wallz-.72,cx,zc-R+.04,sg,.60);brace(cx,zc+R-.04,cx,roof_z[4]-.15,sg,.60)
   brace(ax0+1.6,wallz-.72,cx-R+.10,zc-.54,sg,.51);brace(ax1-1.15,wallz-.72,cx+R-.1,zc-.54,sg,.51)
   brace(cx-R*.76,zc,cx+R*.76,zc,sg,.16)
  # Low enclosed storehouse to the right attached to tall structure, a
  # single sloping roof pitched outwards (not another identical house).
  sx0=ax1; sx1=14.1; sy0=-8.9;sy1=9.0;sz=7.6
  for a,c in [((sx0,sy0),(sx1,sy0)),((sx1,sy0),(sx1,sy1)),((sx1,sy1),(sx0,sy1))]:
   quad(11,(*a,step),(*c,step),(*c,dado),(*a,dado));plaster([(*a,dado),(*c,dado),(*c,sz),(*a,sz)])
  for U in (sy0,sy1):
   plaster([(sx0,U,sz),(sx1,U,sz),(sx1,U,sz),(sx0,U,10.5)])
   boxwood(sx1-.24,U-.24,sx1+.24,U+.24,dado,sz-.40)
  lowroof=[(sx0-.08,sy0-.75,10.5),(sx1+.94,sy0-.75,sz-.34),(sx1+.94,sy1+.75,sz-.34),(sx0-.08,sy1+.75,10.5)]
  b.quad(19,*[t(*p) for p in lowroof],[(p[0]/6,p[1]/9) for p in lowroof]);wood([(u,v,z-.11) for u,v,z in lowroof])
  for a,c in zip(lowroof,lowroof[1:]+lowroof[:1]):wood([a,c,(c[0],c[1],c[2]-.30),(a[0],a[1],a[2]-.30)])
  # SoulFu-style bold ink strokes, real 3D volumes so the lines survive
  # perspective/lighting and cannot disappear when the camera rotates.
  def inkstroke(P,Q,r=.065):
   r*=1.85 # strong readable cartoon contour, comparable to native crates
   p=np.array(t(*P),float);q=np.array(t(*Q),float);axis=q-p;L=np.linalg.norm(axis)
   if L<.015:return
   axis/=L;ref=np.array([0.,0.,1.]) if abs(axis[2])<.88 else np.array([1.,0.,0.])
   U=np.cross(axis,ref);U/=np.linalg.norm(U);V=np.cross(axis,U)
   ring=[U*r,V*r,-U*r,-V*r]
   for k in range(4):
    j=(k+1)%4;b.quad(3,tuple(p+ring[k]),tuple(q+ring[k]),tuple(q+ring[j]),tuple(p+ring[j]),[ink]*4)
  def inkpath(pts,r=.065,closed=False):
   for p,q in zip(pts,pts[1:]+(pts[:1] if closed else [])):inkstroke(p,q,r)
  # Market windows/counter open to the street (never a walk-in store).
  # Two cloth awnings, each a striped sagging tent of solid geometry.
  for x0,x1,Y0,Z in [(-13.1,-5.2,ay1,7.0),(6.15,13.55,sy1,6.2)]:
   # Dark inset merchandising window behind counters.
   dark([(x0+.38,Y0+.09,2.6),(x1-.38,Y0+.09,2.6),(x1-.38,Y0+.09,5.88),(x0+.38,Y0+.09,5.88)])
   boxwood(x0-.15,Y0-.12,x0+.20,Y0+.45,step,Z+.12)
   boxwood(x1-.20,Y0-.12,x1+.15,Y0+.45,step,Z+.12)
   # Counter shelves recessed close to front, not over breakable crates.
   boxwood(x0+.23,Y0+.12,x1-.23,Y0+1.25,.36,2.54,'bench')
   boxwood(x0+.08,Y0+.04,x1-.08,Y0+1.34,2.54,2.86,'bench')
   boxwood(x0+.35,Y0+.095,x1-.35,Y0+.29,4.03,4.24,'bench')
   # Draw the plank boundaries and rim on the front of the merchant counter.
   CY=Y0+1.27
   inkpath([(x0+.23,CY,.38),(x1-.23,CY,.38),(x1-.23,CY,2.54),(x0+.23,CY,2.54)],.105,True)
   for xf in np.linspace(x0+.28,x1-.28,5)[1:-1]:
    inkstroke((xf,CY,.46),(xf,CY,2.48),.058)
   inkstroke((x0+.1,Y0+1.35,2.62),(x1-.1,Y0+1.35,2.62),.085)
   # Shallow striped curved cloth, a short tasseled scalloped edge.
   xvals=np.linspace(x0-.36,x1+.36,9)
   for k,(a,c) in enumerate(zip(xvals,xvals[1:])):
    mat='canvasGreen' if k%2==0 else 'canvasCream'
    for ya,yb,za,zb in [(Y0-.03,Y0+.62,Z+.58,Z+.36),(Y0+.62,Y0+1.29,Z+.36,Z-.01),(Y0+1.29,Y0+1.94,Z-.01,Z-.30)]:
     art([(a,ya,za),(c,ya,za),(c,yb,zb),(a,yb,zb)],mat)
    mid=(a+c)/2;valance_y=Y0+1.94
    art([(a,valance_y,Z-.30),(mid,valance_y,Z-.30),(mid,valance_y,Z-.83),(a,valance_y,Z-.56)],mat)
    art([(mid,valance_y,Z-.30),(c,valance_y,Z-.30),(c,valance_y,Z-.56),(mid,valance_y,Z-.83)],mat)
    # Black sewing lines at joins, and a chunky continuous hem around cloth.
    inkpath([(a,Y0-.03,Z+.60),(a,Y0+.62,Z+.38),(a,Y0+1.29,Z+.01),(a,valance_y,Z-.28)],.073 if k in (0,7) else .046)
    inkstroke((a,valance_y,Z-.28),(a,valance_y,Z-.56),.053)
    inkpath([(a,valance_y,Z-.56),(mid,valance_y,Z-.83),(c,valance_y,Z-.56)],.084)
   Xend=xvals[-1]
   inkpath([(Xend,Y0-.03,Z+.60),(Xend,Y0+.62,Z+.38),(Xend,Y0+1.29,Z+.01),(Xend,Y0+1.94,Z-.28),(Xend,Y0+1.94,Z-.56)],.082)
   inkstroke((xvals[0],Y0+1.94,Z-.27),(Xend,Y0+1.94,Z-.27),.079)
  # Display the actual six catalog items from original PSHOP: Healing
  # and Mana potions (red/blue), fish, tripe, gold bar and gold 1-Up cup.
  # Real low-poly geometry uses colors sampled from the original inventory icons.
  def solid_ring(cx,cy,levels,material,n=8):
   rings=[[(cx+r*math.cos(k*math.tau/n),cy+r*math.sin(k*math.tau/n),z) for k in range(n)] for z,r in levels]
   for rr,qq in zip(rings,rings[1:]):
    for k in range(n):art([rr[k],rr[(k+1)%n],qq[(k+1)%n],qq[k]],material)
   for k in range(1,n-1):
    p=[rings[-1][0],rings[-1][k],rings[-1][k+1]];b.tri(30,[t(*q) for q in p],[(.5,.5)]*3);mats[30,len(b.t[30])-1]=material
   # Each item has characteristic silhouettes and selected bold contour bands.
   # No triangular face diagonals are outlined.
   if material in ('heal','mana'):
    for j in (0,2,4,5):inkpath(rings[j],.054,True)
    for k in (0,n//2):inkpath([rr[k] for rr in rings],.054)
   elif material=='silver':
    inkpath(rings[-1],.050,True)
   elif material=='gold':
    for j in (0,2,4,len(rings)-1):inkpath(rings[j],.055,True)
    for k in (0,n//2):inkpath([rr[k] for rr in rings],.055)
   elif material=='tripe':
    inkpath(rings[-1],.052,True);inkpath(rings[0],.042,True)
    for k in (0,n//2):inkstroke(rings[0][k],rings[-1][k],.048)
  for i,(cx,cy) in enumerate([(-12.25,10.92),(-10.85,10.92),(-9.40,10.92)]):
   col='heal' if i!=1 else 'mana'
   solid_ring(cx,cy,[(2.86,.29),(3.00,.47),(3.39,.48),(3.68,.31),(3.94,.16),(4.2,.16)],col)
   solid_ring(cx,cy,[(4.15,.18),(4.29,.19)],'silver',6)
  # Fish fillets shaped like the native pink fish icon, clear tails and ridges.
  def lowfish(cx,cy,z):
   pts=[(cx-.78,cy,z+.12),(cx-.35,cy-.26,z+.12),(cx+.34,cy-.20,z+.12),(cx+.61,cy,z+.12),(cx+.34,cy+.20,z+.12),(cx-.35,cy+.26,z+.12)]
   top=[(cx+(p[0]-cx)*.73,cy+(p[1]-cy)*.70,z+.43) for p in pts]
   for j in range(6):art([pts[j],pts[(j+1)%6],top[(j+1)%6],top[j]],'fish')
   for j in range(1,5):
    p=[top[0],top[j],top[j+1]];b.tri(30,[t(*q) for q in p],[(.5,.5)]*3);mats[30,len(b.t[30])-1]='fish'
   art([(cx-.50,cy,z+.20),(cx-.99,cy-.32,z+.13),(cx-.99,cy+.32,z+.13),(cx-.50,cy,z+.20)],'fish')
   inkpath(top,.061,True)
   inkpath([(cx-.50,cy,z+.20),(cx-.99,cy-.32,z+.13),(cx-.99,cy+.32,z+.13),(cx-.50,cy,z+.20)],.052)
   inkstroke((cx+.22,cy-.11,z+.45),(cx+.29,cy+.10,z+.45),.043)
  lowfish(-7.45,11.00,2.86);lowfish(-7.31,11.00,3.19)
  # Golden bar and 1-Up goblet on right-hand secure counter; tan tripe
  # echoes the original bone-shaped icon (two rounded ends + thick centre).
  for X in (7.4,8.35):
   solid_ring(X,9.75,[(2.86,.35),(3.10,.35)],'tripe',7)
   solid_ring(X+.32,9.75,[(2.86,.29),(3.08,.29)],'tripe',7)
  for X in (9.6,10.52):
   p=[(X-.47,9.44,2.87),(X+.47,9.44,2.87),(X+.47,10.05,2.87),(X-.47,10.05,2.87)]
   q=[(X-.35,9.52,3.22),(X+.35,9.52,3.22),(X+.35,9.97,3.22),(X-.35,9.97,3.22)]
   for i in range(4):art([p[i],p[(i+1)%4],q[(i+1)%4],q[i]],'gold')
   art(q,'gold')
   inkpath(p,.048,True);inkpath(q,.060,True)
   for j in range(4):inkstroke(p[j],q[j],.052)
   # Stamped ingot mark with a single thick line, not text at this scale.
   inkstroke((X-.15,9.74,3.225),(X+.15,9.74,3.225),.038)
  solid_ring(12.15,9.75,[(2.86,.45),(2.99,.42),(3.15,.15),(3.44,.15),(3.62,.33),(4.09,.46),(4.16,.48)],'gold')
  # Hanging hand-painted sign: supply bag and apple; leave the doorway clear.
  X=-.1;Y=ay1+.64;z0=7.47;z1=9.12
  boxwood(X-2.72,Y-.16,X+2.72,Y+.05,z0,z1)
  art([(X-2.65,Y+.095,z0+.10),(X+2.65,Y+.095,z0+.10),(X+2.65,Y+.095,z1-.10),(X-2.65,Y+.095,z1-.10)],'sign',[(.02,.98),(.98,.98),(.98,.02),(.02,.02)])
  for X0 in (-1.76,1.56):dark([(X0-.08,ay1+.20,z1+.16),(X0+.08,ay1+.20,z1+.16),(X0+.08,Y,z1),(X0-.08,Y,z1)])
  # Map only our new triangles into both exclusive atlases. Smith already
  # remapped its own geometry; never remap any previous triangles.
  M3={'wood':((0.,0.),(.5,.5)),'bench':((0.,.5),(.5,.5)),'glass':((.75,.875),(.25,.125))}
  M30={'sign':((0.,0.),(.5,.5)),'canvasGreen':((.5,0.),(.25,.25)),'canvasCream':((.75,0.),(.25,.25)),'heal':((.5,.25),(.25,.25)), 'mana':((.75,.25),(.25,.25)),
       'fish':((0.,.5),(.25,.25)),'tripe':((.25,.5),(.25,.25)), 'gold':((.5,.5),(.25,.25)), 'silver':((.75,.5),(.25,.25))}
  for slot,table in [(3,M3),(30,M30)]:
   for idx in range(starts[slot],len(b.t[slot])):
    tri=b.t[slot][idx]
    if slot==3 and all(tuple(b.uv[u])==(round(ink[0]*256),round(ink[1]*256)) for v,u in tri):continue
    mat=mats.get((slot,idx),'wood' if slot==3 else 'tripe');off,sz=table[mat]
    uv=[np.array(b.uv[u],float)/256 for v,u in tri];mn=[min(0.,min(q[j] for q in uv)) for j in (0,1)];scale=[max(1.,max(q[j] for q in uv)-mn[j]) for j in (0,1)]
    b.t[slot][idx]=[(v,b.ui(tuple(off[j]+.006+(sz[j]-.012)*(q[j]-mn[j])/scale[j] for j in (0,1)))) for (v,old),q in zip(tri,uv)]
  # Bold native ink contours on structural and merchandise crease edges.
  faces=defaultdict(list);seen=set()
  for slot in (3,11,19,30):
   for tri in b.t[slot][starts[slot]:]:
    ids=tuple(int(v) for v,u in tri);key=tuple(sorted(ids))
    if key in seen:continue
    seen.add(key)
    if slot==3 and all(tuple(b.uv[u])==(round(ink[0]*256),round(ink[1]*256)) for v,u in tri):continue
    p=np.array([b.v[i] for i in ids],float)/256;n=np.cross(p[1]-p[0],p[2]-p[0]);l=np.linalg.norm(n)
    if l<1e-6:continue
    n/=l
    for k in range(3):faces[tuple(sorted((ids[k],ids[(k+1)%3])))].append(n)
  edges=[]
  for (a,c),ns in faces.items():
   p=np.array(b.v[a],float)/256;q=np.array(b.v[c],float)/256;L=np.linalg.norm(q-p)
   if L<.38 or max(p[2],q[2])<.53:continue
   if len(ns)>1 and all(abs(np.dot(ns[0],n))>.88 for n in ns[1:]):continue
   edges.append((L,a,c))
  for L,a,c in sorted(edges,reverse=True)[:650]:
   p=np.array(b.v[a],float)/256;q=np.array(b.v[c],float)/256;axis=(q-p)/L
   ref=np.array([0.,0.,1.]) if abs(axis[2])<.85 else np.array([1.,0.,0.]);U=np.cross(axis,ref);U/=np.linalg.norm(U);V=np.cross(axis,U)
   rad=.105 if L>1.5 else .070;ring=[U*rad,V*rad,-U*rad,-V*rad]
   for j in range(4):
    k=(j+1)%4;b.quad(3,tuple(p+ring[j]),tuple(q+ring[j]),tuple(q+ring[k]),tuple(p+ring[k]),[ink]*4)
  # Every general-store vertex must remain on its original building site.
  # This catches accidental coordinate shadowing by local prop loops.
  assert (x,y)==(-8,-61),(x,y)
  assert all(-29.0<=b.v[i][0]/256<=11.0 and -75.0<=b.v[i][1]/256<=-40.0 for i in range(first_vertex,len(b.v))), 'general store geometry escaped its site'
  print('General store bold crease strokes',min(650,len(edges)))
  shop_centers[0]=t(0,d/2+6.6,8.65);fronts.append(np.array(t(0,d/2+10,0)[:2]))
  return
 # THIRD authored residence: armourer. A compact, sturdy stone guildhouse
 # with a transverse burgundy roof, deep framed display niches and two
 # complete sets of the six actual PSHOP armour items, not a second forge.
 if shop==2:
  # Slot zero is an in-memory staging slot only, merged into the proven
  # room-exclusive art atlas before export. Never reassign native slot zero.
  from collections import defaultdict
  assert len(b.t[0])==0
  start3=len(b.t[3]);start0=len(b.t[0]);mt={}
  ax0,ax1=-8.8,8.8;ay0,ay1=-7.9,11.5;h=12.8;stonez=7.4;step=.32
  ink=(3.5/256,3.5/256)
  def paint(slot,pts,uv):
   b.quad(slot,*[t(*p) for p in pts],uv);b.quad(slot,*[t(*p) for p in pts[::-1]],uv[::-1])
  def material(pts,name,uv=None):
   n=len(b.t[0])
   if uv is None:uv=[(.04,.96),(.96,.96),(.96,.04),(.04,.04)]
   paint(0,pts,uv)
   for j in range(n,len(b.t[0])):mt[j]=name
  def triangle(pts,name,uv=None):
   if uv is None:uv=[(.05,.85),(.95,.85),(.50,.05)]
   n=len(b.t[0]);b.tri(0,[t(*p) for p in pts],uv);b.tri(0,[t(*p) for p in pts[::-1]],uv[::-1])
   for j in range(n,len(b.t[0])):mt[j]=name
  def wood(pts):
   paint(3,pts,[(.04,.05),(.04,.95),(.95,.95),(.95,.05)])
  def timberbox(x0,y0,x1,y1,z0,z1):boxloc(x0,y0,x1,y1,z0,z1,3,3)
  def dark(pts):paint(3,pts,[ink]*4)
  def plaster(pts):paint(9,pts,[(.113,.98),(.387,.98),(.387,.704),(.113,.704)])
  def inkline(P,Q,r=.095):
   p=np.array(t(*P),float);q=np.array(t(*Q),float);axis=q-p;L=np.linalg.norm(axis)
   if L<.025:return
   axis/=L;ref=np.array([0.,0.,1.]) if abs(axis[2])<.88 else np.array([1.,0.,0.])
   U=np.cross(axis,ref);U/=np.linalg.norm(U);V=np.cross(axis,U);ring=[U*r,V*r,-U*r,-V*r]
   for j in range(4):
    k=(j+1)%4;b.quad(3,tuple(p+ring[j]),tuple(q+ring[j]),tuple(q+ring[k]),tuple(p+ring[k]),[ink]*4)
  def contour(pts,r=.095,closed=False):
   for p,q in zip(pts,pts[1:]+(pts[:1] if closed else [])):inkline(p,q,r)
  def beam(P,Q,coord,sg,width=.52):
   a,z=P;c,k=Q;dx=c-a;dz=k-z;L=math.hypot(dx,dz)
   if L<.2:return
   nx=-dz/L*width/2;nz=dx/L*width/2
   def strip(mult,depth):return [coord(a+nx*mult,z+nz*mult,depth),coord(c+nx*mult,k+nz*mult,depth),coord(c-nx*mult,k-nz*mult,depth),coord(a-nx*mult,z-nz*mult,depth)]
   q=strip(1.30,0);dark(q);wood(strip(1.,sg*.13))
  def fb(a,z,c,k,sg=1,width=.58):
   Y=ay1+.15 if sg==1 else ay0-.15;beam((a,z),(c,k),lambda x,z,d:(x,Y+d,z),sg,width)
  def sb(a,z,c,k,sg=1,width=.58):
   X=ax1+.15 if sg==1 else ax0-.15;beam((a,z),(c,k),lambda y,z,d:(X+d,y,z),sg,width)
  # Paved approach remains linked to original merchant marker. Keep every
  # existing container/merchant and door index exact.
  boxloc(ax0-.65,ay0-.80,ax1+.75,ay1+.60,0,.30,11,7)
  boxloc(-13.30,3.0,-9.10,10.25,0,.28,11,7)
  paving=[(ax0-.45,ay1+.56),(ax1+.62,ay1+.56),(ax1+.29,18.4),(3.6,19.2),(-4.9,19.2),(ax0-.12,17.5)]
  b.prism([t(*p,0)[:2] for p in paving],0,.24,11,7)
  dl=-2.55;dr=2.55;Zspring=5.5;Ztop=7.05;Y=ay1
  # Heavy stone lower volume with closed side/back walls, and genuine black
  # arched entrance (not traversable; same external shop mechanic).
  for a,c in [((ax0,ay0),(ax1,ay0)),((ax0,ay1),(ax0,ay0)),((ax1,ay0),(ax1,ay1))]:
   quad(11,(*a,step),(*c,step),(*c,stonez),(*a,stonez))
   plaster([(*a,stonez),(*c,stonez),(*c,h),(*a,h)])
  # Actual glazed display alcoves are openings cut into the lower wall.
  # Keep only piers and lintel/sill where there is a vitrined display.
  windows=[(-5.8,1.9),(5.8,1.9)]
  for l,r in [(ax0,-7.7),(-3.9,dl),(dr,3.9),(7.7,ax1)]:
   pts=[(l,Y,step),(r,Y,step),(r,Y,stonez),(l,Y,stonez)];quad(11,*pts);quad(11,*pts[::-1])
  for cx,half in windows:
   L=cx-half;R=cx+half
   for z0,z1 in [(step,.98),(6.65,stonez)]:
    pts=[(L,Y,z0),(R,Y,z0),(R,Y,z1),(L,Y,z1)];quad(11,*pts);quad(11,*pts[::-1])
  plaster([(ax0,Y,stonez),(ax1,Y,stonez),(ax1,Y,h),(ax0,Y,h)])
  backing=[(dl-.16,Y-.78),(dr+.16,Y-.78),(dr+.16,Y-.06),(dl-.16,Y-.06)]
  for j in range(4):
   p=backing[j];q=backing[(j+1)%4];paint(9,[(*p,step),(*q,step),(*q,Ztop),(*p,Ztop)],[door_uv]*4)
  paint(9,[(*p,Ztop) for p in backing],[door_uv]*4)
  archpts=[(2.55*math.cos(k*math.pi/12),Y, Zspring+1.55*math.sin(k*math.pi/12)) for k in range(13)]
  for p,q in zip(archpts,archpts[1:]):
   pts=[p,q,(q[0],Y,stonez),(p[0],Y,stonez)];quad(11,*pts);quad(11,*pts[::-1])
  plaster([(dl,Y,stonez),(dr,Y,stonez),(dr,Y,h),(dl,Y,h)])
  for X in (dl-.38,dr+.38):boxloc(X-.32,Y-.11,X+.32,Y+.56,step,Zspring,11,11)
  for k in range(11):
   a=k*math.pi/11;c=(k+1)*math.pi/11;r0=2.55;r1=3.28
   p=[(r0*math.cos(a),Y+.18,Zspring+1.55*math.sin(a)),(r0*math.cos(c),Y+.18,Zspring+1.55*math.sin(c)),(r1*math.cos(c),Y+.24,Zspring+2.20*math.sin(c)),(r1*math.cos(a),Y+.24,Zspring+2.20*math.sin(a))]
   quad(11,*p)
   inkline(p[0],p[3],.064)
  # Stone corner buttresses, wider bases and stepped caps, make a sturdy
  # armorer guild silhouette. The wood sits back under the roof.
  for X in (ax0+.05,ax1-.05):
   for U in (ay0+.08,ay1-.08):
    boxloc(X-.66,U-.61,X+.66,U+.61,.32,7.28,11,11)
    boxloc(X-.79,U-.74,X+.79,U+.74,.32,1.10,11,11)
    boxloc(X-.72,U-.67,X+.72,U+.67,6.96,7.55,11,11)
    timberbox(X-.34,U-.34,X+.34,U+.34,7.53,h-.52)
  # A stone stringcourse follows the four exterior walls. A solid slab
  # across the entire building would put the native single-height map at
  # z=7.56, lifting display characters out of the ground-floor windows.
  for a,c,U,V in [(ax0-.22,ax1+.22,ay0-.22,ay0+.22),(ax0-.22,ax1+.22,ay1-.22,ay1+.22),(ax0-.22,ax0+.22,ay0+.22,ay1-.22),(ax1-.22,ax1+.22,ay0+.22,ay1-.22)]:
   boxloc(a,U,c,V,stonez-.20,stonez+.16,11,11)
  for sg in (-1,1):
   L=ax0+.42;R=ax1-.42;mid=(L+R)/2
   for z in (stonez+.24,h-.76):fb(L,z,R,z,sg,.68)
   # Vertical window jambs and the center timber carry the load. Braces
   # occupy only the solid central plaster panels, never cross a pane.
   for X in (L,-7.45,-4.15,0,4.15,7.45,R):fb(X,stonez+.24,X,h-.76,sg,.52)
   fb(-4.15,stonez+.24,0,h-.76,sg,.58)
   fb(4.15,stonez+.24,0,h-.76,sg,.58)
  for sg in (-1,1):
   L=ay0+.42;R=ay1-.42;M=(L+R)/2
   for z in (stonez+.24,h-.76):sb(L,z,R,z,sg,.68)
   for U in (L,M,R):sb(U,stonez+.24,U,h-.76,sg,.65)
   sb(L,stonez+.24,M,h-.76,sg,.54);sb(R,stonez+.24,M,h-.76,sg,.54)
  # Window on each upper facade behind thick timber, in native blue glass.
  for sg in (-1,1):
   U=ay1+.42 if sg==1 else ay0-.42
   for cx in (-5.8,5.8):
    lo=8.15;hi=11.4;r=1.47
    dark([(cx-r-.12,U,lo-.12),(cx+r+.12,U,lo-.12),(cx+r+.12,U,hi+.12),(cx-r-.12,U,hi+.12)])
    wood([(cx-r,U+sg*.035,lo),(cx+r,U+sg*.035,lo),(cx+r,U+sg*.035,hi),(cx-r,U+sg*.035,hi)])
    material([(cx-r+.23,U+sg*.075,lo+.23),(cx+r-.23,U+sg*.075,lo+.23),(cx+r-.23,U+sg*.075,hi-.23),(cx-r+.23,U+sg*.075,hi-.23)],'windowBlue')
    inkline((cx,U+sg*.09,lo+.12),(cx,U+sg*.09,hi-.12),.105);inkline((cx-r+.11,U+sg*.09,(lo+hi)/2),(cx+r-.11,U+sg*.09,(lo+hi)/2),.100)
  # Burgundy transverse roof, across the front rather than gable-to-street.
  # Continuous welded curved cross-section, clear under-eaves and solid ends.
  ys=[ay0-.92,ay0,ay0+2.6,ay0+6.3,1.55,6.7,ay1,ay1+.90]
  zs=[h-.42,h,h+1.35,h+4.10,h+7.1,h+3.50,h,h-.40]
  xs=[ax0-.87,ax0,ax0/2,0,ax1/2,ax1,ax1+.87]
  def rp(x,i):
   f=(x-(ax0+ax1)/2)/((ax1-ax0)/2)
   return (x,ys[i],zs[i]+.38*f*f*max(0,1-abs(ys[i]-1.55)/9.8))
  for u,v in zip(xs,xs[1:]):
   for k in range(len(ys)-1):
    pts=[rp(u,k),rp(v,k),rp(v,k+1),rp(u,k+1)]
    material(pts,'roof',[(.02,.02),(.98,.02),(.98,.98),(.02,.98)])
    if u<ax0 or v>ax1 or k in (0,len(ys)-2):wood([(x,y,z-.12) for x,y,z in pts])
  for sg in (-1,1):
   X=ax1 if sg==1 else ax0;E=X+sg*.87
   for k in range(1,len(ys)-2):
    p=rp(X,k);q=rp(X,k+1);plaster([(X,p[1],h),(X,q[1],h),q,p])
   for k in range(len(ys)-1):
    p=rp(E,k);q=rp(E,k+1);wood([p,q,(q[0],q[1],q[2]-.31),(p[0],p[1],p[2]-.31)])
    inkline(p,q,.105)
   M=1.55;sb(M,h-.72,M,h+6.82,sg,.63);sb(ay0+1.2,h-.72,M,h+3.2,sg,.58);sb(ay1-1.2,h-.72,M,h+3.2,sg,.58)
  for k in (0,len(ys)-1):
   for u,v in zip(xs,xs[1:]):
    p=rp(u,k);q=rp(v,k);wood([p,q,(q[0],q[1],q[2]-.32),(p[0],p[1],p[2]-.32)]);inkline(p,q,.11)
  # Symmetric recessed display windows with actual blue translucent panes.
  # The model is a native non-interacting character in the window itself:
  # CNKMANL/CNKMANC run CPLAYER.ModelSetup with genuine equipped items.
  for cx,half in windows:
   L=cx-half;R=cx+half;Y0=ay1;back=Y0-3.55;z0=.98;z1=6.65
   plaster([(L,back,z0),(R,back,z0),(R,back,z1),(L,back,z1)])
   for X in (L,R):
    plaster([(X,back,z0),(X,Y0,z0),(X,Y0,z1),(X,back,z1)])
    timberbox(X-.14,Y0-.13,X+.14,Y0+.21,z0,z1)
   timberbox(L-.14,back,R+.14,Y0+.31,.64,z0)
   timberbox(L-.14,Y0-.15,R+.14,Y0+.29,z1-.12,z1+.14)
   # Equal plinth dimensions, true physical platform inside each display.
   # Stable collision floor at mannequin feet, with drawn wood over its
   # walkable substrate. Keep the blue glass face vertical (no roof-like
   # hidden horizontal cap which could raise a spawned character).
   boxloc(cx-.93,back+.47,cx+.93,Y0-.28,z0,z0+.20,11,11)
   wood([(cx-.93,back+.47,z0+.215),(cx+.93,back+.47,z0+.215),(cx+.93,Y0-.28,z0+.215),(cx-.93,Y0-.28,z0+.215)])
   quad(1,(L+.02,Y0+.015,z0),(R-.02,Y0+.015,z0),(R-.02,Y0+.015,z1),(L+.02,Y0+.015,z1))
   contour([(L,Y0+.23,z0),(R,Y0+.23,z0),(R,Y0+.23,z1),(L,Y0+.23,z1)],.112,True)
   # A transparent native LITE texture; all pixels have 15-30 percent opacity,
   # tinted sky blue. Draw both faces but keep the collision cap invisible.
   glass_faces.append([t(L+.08,Y0+.24,z0+.14),t(R-.08,Y0+.24,z0+.14),t(R-.08,Y0+.24,z1-.14),t(L+.08,Y0+.24,z1-.14)])
   material([(L+.19,Y0+.26,z1-.39),(L+.40,Y0+.26,z1-.39),(L+.86,Y0+.26,z1-1.20),(L+.67,Y0+.26,z1-1.20)],'glassGlint')
   material([(R-.55,Y0+.26,z0+.18),(R-.36,Y0+.26,z0+.18),(R-.18,Y0+.26,z0+.52),(R-.18,Y0+.26,z0+.88)],'glassGlint')
  # Small leatherworker's service yard on the same side as existing stock.
  # The door, two displays, shop trigger and walkable forecourt stay clear.
  # Ground is continuous around the existing crate, with separate paving
  # sections (no coplanar overlapping surfaces).
  boxloc(-14.05,10.25,-9.10,17.0,0,.28,11,7)
  # Decorative, non-breakable merchant handcart: chunky muted native wood,
  # fully modeled rims, axle, four spokes, plank boards and two tow handles.
  C=-11.72;D=12.85;Z=.29
  def board(x0,y0,x1,y1,z0,z1):
   timberbox(x0,y0,x1,y1,z0,z1)
   for Y in (y0,y1):contour([(x0,Y,z0),(x1,Y,z0),(x1,Y,z1),(x0,Y,z1)],.064,True)
   for X in (x0,x1):contour([(X,y0,z0),(X,y1,z0),(X,y1,z1),(X,y0,z1)],.064,True)
  # Low invisible volume prevents walking through the cart; separate
  # drawing material on every decorative piece avoids extra collision.
  boxloc(C-1.28,D-1.63,C+1.28,D+1.72,Z,2.23,1,1)
  board(C-1.12,D-1.8,C+1.12,D+1.65,1.12,1.38)
  for X in (C-1.15,C+.90):
   for j in range(2):
    a=1.40+j*.39;board(X,D-1.83,X+.25,D+1.72,a,a+.35)
   for U in (D-1.53,D+1.43):
    board(X-.10,U-.10,X+.35,U+.13,1.06,2.23)
  for U in (D-1.83,D+1.46):
   for j in range(2):
    a=1.40+j*.39;board(C-.91,U,C+.91,U+.25,a,a+.35)
  # Shafts extend forward to the carrying end, supported by a short stand.
  for X in (C-.71,C+.71):
   board(X-.09,D+1.60,X+.09,D+3.31,.92,1.16)
  board(C-.95,D+2.70,C-.77,D+2.91,Z,.98)
  board(C-.94,D-.25,C+.94,D+.10,.92,1.19)
  # Real three-dimensional radial tire, wooden rim and hub. Two wheel
  # faces rather than a flat billboard, with strong graphite contour.
  for sg in (-1,1):
   Q=C+sg*1.38;wc=D-.03;zc=Z+1.08
   for k in range(12):
    a=math.tau*k/12;c=math.tau*(k+1)/12
    def wh(X,r,v):return (X,wc+r*math.cos(v),zc+r*math.sin(v))
    P=wh(Q+sg*.13,1.08,a);R=wh(Q+sg*.13,1.08,c)
    P0=wh(Q+sg*.13,.75,a);R0=wh(Q+sg*.13,.75,c)
    wood([P,R,R0,P0]);dark([P,wh(Q-sg*.15,1.08,a),wh(Q-sg*.15,1.08,c),R])
    inkline(P,R,.075);inkline(P0,R0,.065)
   for k in range(6):
    a=math.tau*k/6;X=Q+sg*.14
    # wide rectangular spoke with dark silhouette and wood face
    A=(X,wc+math.cos(a)*.18,zc+math.sin(a)*.18)
    B=(X,wc+math.cos(a)*.79,zc+math.sin(a)*.79)
    nx=-math.sin(a)*.105;nz=math.cos(a)*.105
    dark([(X,A[1]+nx*1.4,A[2]+nz*1.4),(X,B[1]+nx*1.4,B[2]+nz*1.4),(X,B[1]-nx*1.4,B[2]-nz*1.4),(X,A[1]-nx*1.4,A[2]-nz*1.4)])
    u=X+sg*.035
    wood([(u,A[1]+nx,A[2]+nz),(u,B[1]+nx,B[2]+nz),(u,B[1]-nx,B[2]-nz),(u,A[1]-nx,A[2]-nz)])
   board(Q-.20,wc-.25,Q+.20,wc+.25,zc-.24,zc+.24)
  # Two tied rolls of leather in the cart, actual polygonal cylinders,
  # dark ends and straps. Quiet browns remain distinct from loot crates.
  for k,(U,V,R) in enumerate([(D-1.05,D+.31,.39),(D+.43,D+1.25,.46)]):
   X=C+(-.32 if k==0 else .38);H=2.12
   for j in range(10):
    a=math.tau*j/10;c=math.tau*(j+1)/10
    def p(y,v,r=R):return (X+r*math.cos(v),y,H+r*math.sin(v))
    material([p(U,a),p(U,c),p(V,c),p(V,a)],'leather' if k==0 else 'leatherLight')
    for roll_y in (U,V):
     triangle([(X,roll_y,H),p(roll_y,a),p(roll_y,c)],'leatherLight');inkline(p(roll_y,a),p(roll_y,c),.05)
    for roll_y in (U+(V-U)*.30,U+(V-U)*.70):
     dark([p(roll_y-.075,a,R+.025),p(roll_y-.075,c,R+.025),p(roll_y+.075,c,R+.025),p(roll_y+.075,a,R+.025)])
  # No icon plaque. Native display characters are appended later, after
  # every original room object, leaving all published IDs unchanged.
  # Remap the new wood triangles into the same original smith wood tile,
  # and new shop artwork into a third quadrant. Explicit ink texel is kept.
  for i in range(start3,len(b.t[3])):
   tri=b.t[3][i]
   if all(tuple(b.uv[u])==(round(ink[0]*256),round(ink[1]*256)) for v,u in tri):continue
   uv=[np.array(b.uv[u],float)/256 for v,u in tri];mn=[min(0.,min(q[j] for q in uv)) for j in (0,1)];scales=[max(1.,max(q[j] for q in uv)-mn[j]) for j in (0,1)]
   b.t[3][i]=[(v,b.ui(tuple(.008+.482*(q[j]-mn[j])/scales[j] for j in (0,1)))) for (v,old),q in zip(tri,uv)]
  tiles={'roof':((0.,0.),(.5,.5)),'leather':((.5,0.),(.25,.25)),'leatherLight':((.75,0.),(.25,.25)),
         'chain':((.5,.25),(.25,.25)),'steel':((.75,.25),(.25,.25)),'sign':((0.,.5),(.5,.5)),
         'blue':((.5,.5),(.25,.25)),'gold':((.75,.5),(.25,.25)),'dark':((.5,.75),(.25,.25)),
         'chainOverlay':((0.,.5),(.25,.25)),'windowBlue':((.25,.5),(.25,.25)),'glassGlint':((.75,.75),(.25,.25))}
  for i in range(start0,len(b.t[0])):
   tri=b.t[0][i];off,sz=tiles[mt[i]]
   uv=[np.array(b.uv[u],float)/256 for v,u in tri];mn=[min(0.,min(q[j] for q in uv)) for j in (0,1)];scale=[max(1.,max(q[j] for q in uv)-mn[j]) for j in (0,1)]
   b.t[0][i]=[(v,b.ui(tuple(off[j]+.007+(sz[j]-.014)*(q[j]-mn[j])/scale[j] for j in (0,1)))) for (v,old),q in zip(tri,uv)]
  # Native black outline on actual long structural creases and plinths.
  edges=defaultdict(list);seen=set()
  for slot in (0,3,11):
   begin=start0 if slot==0 else start3 if slot==3 else 0
   for tri in b.t[slot][begin:]:
    ids=tuple(int(v) for v,u in tri);key=tuple(sorted(ids))
    if key in seen:continue
    seen.add(key)
    if slot==3 and all(tuple(b.uv[u])==(round(ink[0]*256),round(ink[1]*256)) for v,u in tri):continue
    pp=np.array([b.v[v] for v in ids],float)/256
    if slot==11 and not all(x-14<=p[0]<=x+10 and y-10<=p[1]<=y+20 for p in pp):continue
    n=np.cross(pp[1]-pp[0],pp[2]-pp[0]);L=np.linalg.norm(n)
    if L<1e-6:continue
    n/=L
    for j in range(3):edges[tuple(sorted((ids[j],ids[(j+1)%3])))].append(n)
  strokes=[]
  for (a,c),ns in edges.items():
   p=np.array(b.v[a],float)/256;q=np.array(b.v[c],float)/256;L=np.linalg.norm(q-p)
   if L<1.25 or max(p[2],q[2])<.6:continue
   if len(ns)>1 and all(abs(np.dot(ns[0],n))>.84 for n in ns[1:]):continue
   strokes.append((L,a,c))
  for L,a,c in sorted(strokes,reverse=True)[:160]:
   p=np.array(b.v[a],float)/256;q=np.array(b.v[c],float)/256;axis=(q-p)/L;ref=np.array([0.,0.,1.]) if abs(axis[2])<.85 else np.array([1.,0.,0.]);U=np.cross(axis,ref);U/=np.linalg.norm(U);V=np.cross(axis,U);r=.112;ring=[U*r,V*r,-U*r,-V*r]
   for j in range(4):
    k=(j+1)%4;b.quad(3,tuple(p+ring[j]),tuple(q+ring[j]),tuple(q+ring[k]),tuple(p+ring[k]),[ink]*4)
  assert (x,y)==(30,-47) and all(x-14.2<=b.v[i][0]/256<=x+10 and y-11<=b.v[i][1]/256<=y+20 for i in range(first_vertex,len(b.v)))
  print('Armour guild native outlines',min(len(strokes),160))
  shop_centers[2]=t(0,d/2+6.6,8.65);fronts.append(np.array(t(0,d/2+10,0)[:2]))
  return
 # FOURTH authored residence: arcane merchant. A small timber/plaster
 # guild shop built against a tall, tapered octagonal observatory, with a
 # sculpted crescent and crystal emblem. The original shop is unchanged.
 if shop==3:
  assert (x,y,ang)==(-63,15,90)
  start30=len(b.t[30]);start3=len(b.t[3]);mats={}
  ink=(3.5/256,3.5/256)
  def paint(slot,pts,uv=None):
   if uv is None:uv=[(.04,.96),(.96,.96),(.96,.04),(.04,.04)]
   b.quad(slot,*[t(*p) for p in pts],uv);b.quad(slot,*[t(*p) for p in pts[::-1]],uv[::-1])
  def mat(pts,kind,uv=None):
   n=len(b.t[30]);paint(30,pts,uv)
   for j in range(n,len(b.t[30])):mats[j]=kind
  def tri(pts,kind,uv=None):
   if uv is None:uv=[(.07,.88),(.93,.88),(.5,.06)]
   n=len(b.t[30]);b.tri(30,[t(*p) for p in pts],uv);b.tri(30,[t(*p) for p in pts[::-1]],uv[::-1])
   for j in range(n,len(b.t[30])):mats[j]=kind
  def wood(pts):paint(3,pts,[(.04,.05),(.04,.95),(.95,.95),(.95,.05)])
  def dark(pts):paint(3,pts,[ink]*4)
  def line(P,Q,r=.085):
   p=np.array(t(*P),float);q=np.array(t(*Q),float);u=q-p;L=np.linalg.norm(u)
   if L<.01:return
   u/=L;ref=np.array([0.,0.,1.]) if abs(u[2])<.87 else np.array([1.,0.,0.])
   v=np.cross(u,ref);v/=np.linalg.norm(v);w0=np.cross(u,v);ring=[v*r,w0*r,-v*r,-w0*r]
   for j in range(4):
    k=(j+1)%4;b.quad(3,tuple(p+ring[j]),tuple(q+ring[j]),tuple(q+ring[k]),tuple(p+ring[k]),[ink]*4)
  def contour(pts,r=.10):
   for a,c in zip(pts,pts[1:]+pts[:1]):line(a,c,r)
  def timber(x0,y0,x1,y1,z0,z1):boxloc(x0,y0,x1,y1,z0,z1,3,3)
  def beam(P,Q,coord,width=.56):
   a,z=P;c,k=Q;dx=c-a;dz=k-z;L=math.hypot(dx,dz);nx=-dz/L*width/2;nz=dx/L*width/2
   def panel(m,d):return [coord(a+nx*m,z+nz*m,d),coord(c+nx*m,k+nz*m,d),coord(c-nx*m,k-nz*m,d),coord(a-nx*m,z-nz*m,d)]
   dark(panel(1.30,0));wood(panel(1.,.10))
  def plaster(pts):mat(pts,'whitePlaster')
  X0,X1=-10.4,10.4;Y0,Y1=-8.7,12.5;Z=.32;H=12.6;D=2.85
  # Separate threshold stone paving and side stock pads. Keep the
  # original shop marker, centered entrance, and all interactive records.
  boxloc(X0-.5,Y0-.55,X1+.5,Y1+.35,0,Z,11,7)
  b.prism([t(*p,0)[:2] for p in [(X0-.6,Y1+.31),(X1+.5,Y1+.31),(X1+.9,19.4),(X0-.9,19.4)]],0,.23,11,7)
  boxloc(-18.7,3.2,-12.5,9.5,0,.28,11,7) # original magic merchant stock
  # Main walls, native plaster and charcoal stone plinth. Tower overlaps
  # the closed rear part only, never the doorway or the display.
  for a,c in [((X0,Y0),(X1,Y0)),((X1,Y0),(X1,Y1)),((X0,Y1),(X0,Y0)),((X0,Y1),(-D,Y1)),((D,Y1),(X1,Y1))]:
   # Both faces of the stone base are drawn: the former front-facing
   # winding hid the entire lower facade under the windows.
   P=[(*a,Z),(*c,Z),(*c,3.4),(*a,3.4)];quad(11,*P);quad(11,*P[::-1]);plaster([(*a,3.4),(*c,3.4),(*c,H),(*a,H)])
  # A clear original-style, non-enterable arch; the shop is activated
  # outside. Arch voussoirs and solid black interior, not a floating decal.
  # Four shallow ascending stone steps and a landing, centered on the
  # real black non-enterable shop portal. External trigger stays at grade.
  Zd=2.56
  for U,V,hstep in [(18.0,19.0,.54),(17.0,18.0,.94),(16.0,17.0,1.34),(15.0,16.0,1.75),(14.0,15.0,2.15),(12.44,14.0,Zd)]:
   # Grey stone steps and treads, visually distinct from the cobble plaza.
   boxloc(-3.70,U,3.70,V,.23,hstep,11,11)
   line((-3.70,V,hstep),(3.70,V,hstep),.085)
   for X in (-3.70,3.70):line((X,U,hstep),(X,V,hstep),.084)
  spring=6.85;top=9.25
  arc=[(D*math.cos(k*math.pi/14),Y1,spring+2.4*math.sin(k*math.pi/14)) for k in range(15)]
  def overdoor(pts):
   mat(pts,'whitePlaster',[(.04+.92*((a+D)/(2*D)),.96-.92*((z-spring)/(H-spring))) for a,u,z in pts])
  for a,c in zip(arc,arc[1:]):
   overdoor([a,c,(c[0],Y1,H),(a[0],Y1,H)])
  # Physically closed native black doorway; collision and visual backing
  # agree at the original front-door coordinate. The top is solid.
  plug=[(-D-.04,Y1-.84),(D+.04,Y1-.84),(D+.04,Y1-.06),(-D-.04,Y1-.06)]
  for k in range(4):
   a,c=plug[k],plug[(k+1)%4];paint(9,[(*a,Zd),(*c,Zd),(*c,spring),(*a,spring)],[door_uv]*4)
  paint(9,[(*a,spring) for a in plug],[door_uv]*4)
  # Upper arched black aperture stays inside the visible stone rim.

  for a,c in zip(arc,arc[1:]):tri([(0,Y1-.14,spring),(a[0],Y1-.14,a[2]),(c[0],Y1-.14,c[2])],'dark')
  for X in (-D-.27,D+.27):boxloc(X-.32,Y1-.03,X+.32,Y1+.42,Zd,spring,11,11)
  for k in range(14):
   a=k*math.pi/14;c=(k+1)*math.pi/14
   ring=[(D*math.cos(a),Y1+.24,spring+2.4*math.sin(a)),(D*math.cos(c),Y1+.24,spring+2.4*math.sin(c)),((D+.74)*math.cos(c),Y1+.24,spring+3.2*math.sin(c)),((D+.74)*math.cos(a),Y1+.24,spring+3.2*math.sin(a))]
   quad(11,*ring);line(ring[0],ring[3],.06)
  contour([(-D,Y1+.15,Zd),(D,Y1+.15,Zd),(D,Y1+.15,spring)]+[(a,Y1+.15,z) for a,u,z in arc[1:]],.095)
  # Logical structural posts and beams; leave the tall display windows
  # wholly within a framed bay. Native painted wood, no disconnected sticks.
  for sg in (-1,1):
   U=Y1+.13 if sg>0 else Y0-.13;coord=lambda a,z,d:(a,U+sg*d,z)
   for A in (X0+.3,-3.4,3.4,X1-.3):beam((A,3.45),(A,H-.3),coord,.58)
   beam((X0+.3,H-.35),(X1-.3,H-.35),coord,.62)
   beam((X0+.3,3.45),(-D-.40,3.45),coord,.62)
   beam((D+.40,3.45),(X1-.3,3.45),coord,.62)
  for sg in (-1,1):
   X=X1 if sg>0 else X0;coord=lambda a,z,d:(X+sg*(.13+d),a,z)
   for U in (Y0+.3,Y1-.3):beam((U,3.45),(U,H-.35),coord,.58)
   for z in (3.45,H-.35):beam((Y0+.3,z),(Y1-.3,z),coord,.60)
   for U in (-2.2,3.3):beam((U,3.45),(U,H-.35),coord,.48)
   # Diagonal bracing within the two solid side bays, tied to the posts.
   beam((Y0+.3,3.45),(-2.2,H-.35),coord,.50)
   beam((3.3,H-.35),(Y1-.3,3.45),coord,.50)
  def framed_window(A,U,Z0,Z1,W,sg=1):
   # arched stained glass with thick cartoon black mullions.
   rad=W;sp=Z1-rad
   pts=[(A-W,U,Z0),(A+W,U,Z0),(A+W,U,sp)]+[(A+rad*math.cos(k*math.pi/10),U,sp+rad*math.sin(k*math.pi/10)) for k in range(1,11)]
   center=(A,U,(Z0+sp)/2)
   def winuv(p):return (.04+.92*(p[0]-A+W)/(2*W),.96-.92*(p[2]-Z0)/(Z1-Z0))
   for a,c in zip(pts,pts[1:]+pts[:1]):tri([center,a,c],'glass',[winuv(center),winuv(a),winuv(c)])
   contour(pts,.19);line((A,U+.04*sg,Z0),(A,U+.04*sg,Z1),.11)
   line((A-W,U+.04*sg,(Z0+sp)/2),(A+W,U+.04*sg,(Z0+sp)/2),.10)
  # Two genuine chamfered, projecting bays flank the recessed entrance.
  # They have their own wall volumes, foundations, supporting timbers
  # and low hipped rooflets; the center retains the original black door.
  for sg in (-1,1):
   P=[(sg*3.65,Y1),(sg*4.48,Y1+1.55),(sg*9.55,Y1+1.55),(sg*10.4,Y1)]
   def cap(u):return 12.08-.72*(u-Y1)/1.55
   for k in range(3):
    a,c=P[k],P[k+1];za,zc=cap(a[1]),cap(c[1])
    base=[(*a,Z),(*c,Z),(*c,3.4),(*a,3.4)];quad(11,*base);quad(11,*base[::-1])
    plaster([(*a,3.4),(*c,3.4),(*c,zc),(*a,za)])
    # Full-height masonry-plaster joins with real projected timber piers.
    dx,dy=c[0]-a[0],c[1]-a[1];L=math.hypot(dx,dy)
    nx,ny=-dy/L,dx/L
    # Choose outward normal pointing away from original facade.
    if ny<0:nx=-nx;ny=-ny
    A0=(a[0]+nx*.10,a[1]+ny*.10);A1=(c[0]+nx*.10,c[1]+ny*.10)
    wood([(*A0,3.40),(*A1,3.40),(*A1,3.78),(*A0,3.78)])
    wood([(*A0,za-.45),(*A1,zc-.45),(*A1,zc),(*A0,za)])
    line((*A0,3.40),(*A1,3.40),.085);line((*A0,za-.45),(*A1,zc-.45),.085)
   for A,U in P:
    timber(A-.24,U-.24,A+.24,U+.24,3.38,cap(U)-.14)
    line((A,U+.27,3.38),(A,U+.27,cap(U)-.16),.105)
   # The sill and window sit on the outward face rather than floating over
   # the original wall. Frame and glazing follow the real front volume.
   framed_window(sg*7.02,Y1+1.84,4.36,10.44,1.94)
   qa=(sg*3.48,Y1-.17,12.12);qb=(sg*4.36,Y1+1.86,11.14)
   qc=(sg*9.68,Y1+1.86,11.14);qd=(sg*10.56,Y1-.17,12.12)
   M=(sg*7.02,Y1-.17,12.12);N=(sg*7.02,Y1+1.86,11.14)
   for pts in ([qa,qb,N,M],[M,N,qc,qd]):
    mat(pts,'roof',[(.02,.02),(.98,.02),(.98,.98),(.02,.98)])
    wood([(a,u,z-.15) for a,u,z in pts])
   for a,c in ((qa,qb),(qb,qc),(qc,qd)):
    P0=[a,c,(c[0],c[1],c[2]-.28),(a[0],a[1],a[2]-.28)]
    wood(P0);line(a,c,.105)

  # Broad curved gable roof with a slightly skewed crown and native-scale
  # violet slate tiles. End-wall joins are welded, fascia follows edges.
  xs=[X0-.86,X0,-7.0,-3.20,0.,3.20,7.0,X1,X1+.86]
  zs=[H-.35,H,H+1.45,H+3.65,H+5.7,H+3.65,H+1.45,H,H-.35]
  ys=[Y0-.85,Y0,-4.3,1.2,6.7,Y1,Y1+.85]
  def rp(k,U):return (xs[k],U,zs[k]+.31*(U/11)**2*(1-abs(k-4)/4))
  for U,V in zip(ys,ys[1:]):
   for k in range(len(xs)-1):
    pts=[rp(k,U),rp(k+1,U),rp(k+1,V),rp(k,V)]
    mat(pts,'roof',[(.02,.02),(.98,.02),(.98,.98),(.02,.98)])
    if U<Y0 or V>Y1 or k in (0,len(xs)-2):wood([(a,c,z-.13) for a,c,z in pts])
  for sg in (-1,1):
   U=Y1 if sg>0 else Y0;E=U+sg*.85
   for k in range(1,len(xs)-2):
    a=rp(k,U);c=rp(k+1,U);plaster([(a[0],U,H),(c[0],U,H),c,a])
   for k in range(len(xs)-1):
    a=rp(k,E);c=rp(k+1,E);wood([a,c,(c[0],c[1],c[2]-.34),(a[0],a[1],a[2]-.34)]);line(a,c,.11)
   for k in (0,len(xs)-1):
    for U0,V in zip(ys,ys[1:]):line(rp(k,U0),rp(k,V),.085)
  # Oversized sculpted arcane orb on the main roof, like a merchant's
  # physical landmark rather than an icon pasted to the wall. A pedestal
  # follows the slope of the roof and the gold cradle supports its weight.
  ox,oy,oz=0.0,8.45,21.88;OR=2.45;Norb=16
  def pedestal(R,z):
   return [(ox+R*math.cos(k*math.tau/Norb),oy+R*math.sin(k*math.tau/Norb),z) for k in range(Norb)]
  foot=pedestal(1.54,17.4)
  foot=[(a,u,float(np.interp(a,xs,zs))+.19) for a,u,z in foot]
  pl=[foot,pedestal(1.57,18.73),pedestal(1.27,19.23),pedestal(1.71,19.55)]
  for j in range(len(pl)-1):
   for k in range(Norb):
    l=(k+1)%Norb;P=[pl[j][k],pl[j][l],pl[j+1][l],pl[j+1][k]]
    mat(P,'stone' if j==0 else 'gold')
    if j in (0,2):line(P[2],P[3],.075)
  for k in range(Norb):
   l=(k+1)%Norb;tri([(ox,oy,19.55),pl[-1][k],pl[-1][l]],'dark')
  # Orb surface itself uses a single coherent hand-painted spherical UV.
  # Its magical swirl and bright highlights continue across neighboring
  # faces, rather than repeating a square graphic on every polygon.
  lat=np.linspace(-math.pi/2,math.pi/2,11)
  def op(j,k,r=OR):
   a=lat[j];c=k*math.tau/Norb
   return (ox+r*math.cos(a)*math.cos(c),oy+r*math.cos(a)*math.sin(c),oz+r*math.sin(a))
  for j in range(len(lat)-1):
   for k in range(Norb):
    P=[op(j,k),op(j,k+1),op(j+1,k+1),op(j+1,k)]
    uv=[(k/Norb,1-j/10),((k+1)/Norb,1-j/10),((k+1)/Norb,1-(j+1)/10),(k/Norb,1-(j+1)/10)]
    mat(P,'roofOrb',uv)
  # One wide brass orbit ring, inclined through the orb; black edge on
  # both sides reads clearly at gameplay zoom.
  def orbit(k,r,zoff):
   a=k*math.tau/Norb
   return (ox+r*math.cos(a),oy+r*math.sin(a)*math.cos(.40),oz+r*math.sin(a)*math.sin(.40)+zoff)
  for k in range(Norb):
   l=(k+1)%Norb
   P=[orbit(k,2.71,.10),orbit(l,2.71,.10),orbit(l,2.90,.10),orbit(k,2.90,.10)]
   mat(P,'gold')
   mat([orbit(k,2.90,.10),orbit(l,2.90,.10),orbit(l,2.90,-.10),orbit(k,2.90,-.10)],'gold')
   mat([orbit(k,2.71,-.10),orbit(l,2.71,-.10),orbit(l,2.90,-.10),orbit(k,2.90,-.10)],'gold')
   mat([orbit(k,2.71,.10),orbit(l,2.71,.10),orbit(l,2.71,-.10),orbit(k,2.71,-.10)],'gold')
   line(orbit(k,2.90,.12),orbit(l,2.90,.12),.075)
   line(orbit(k,2.71,-.12),orbit(l,2.71,-.12),.066)
  # Three short claw supports lock into the pedestal collar.
  for k in (0,5,11):
   a=k*math.tau/Norb;v=np.array([math.cos(a),math.sin(a)]);n0=np.array([-v[1],v[0]])*.13
   def cl(r,z,sg):
    p=np.array([ox,oy])+v*r+n0*sg;return (p[0],p[1],z)
   pts=[(1.38,19.17),(1.83,19.63),(2.19,20.36),(2.31,20.87)]
   for (r0,z0),(r1,z1) in zip(pts,pts[1:]):
    P=[cl(r0,z0,-1),cl(r0,z0,1),cl(r1,z1,1),cl(r1,z1,-1)]
    mat(P,'gold');line(P[0],P[3],.085);line(P[1],P[2],.085)
  # Moon medallion on the front gable: faceted metal disk, curved crescent
  # and star cut in 3D. No pasted inventory icon or unreadable text label.
  U=Y1+.23;A=0.;B=15.15;R=1.40
  pts=[(A+R*math.cos(k*math.tau/16),U,B+R*math.sin(k*math.tau/16)) for k in range(16)]
  for a,c in zip(pts,pts[1:]+pts[:1]):tri([(A,U,B),a,c],'dark')
  contour(pts,.12)
  for k in range(12):
   a=(-.5+k/12)*math.pi*1.5;c=(-.5+(k+1)/12)*math.pi*1.5
   p=[(A-.16+1.10*math.cos(a),U+.12,B+1.1*math.sin(a)),(A-.16+1.10*math.cos(c),U+.12,B+1.1*math.sin(c)),(A-.37+.67*math.cos(c),U+.12,B+.67*math.sin(c)),(A-.37+.67*math.cos(a),U+.12,B+.67*math.sin(a))]
   mat(p,'gold')
  star=[(A+.50+(.48 if k%2==0 else .18)*math.cos(k*math.tau/10+math.pi/2),U+.15,B+.35+(.48 if k%2==0 else .18)*math.sin(k*math.tau/10+math.pi/2)) for k in range(10)]
  for a,c in zip(star,star[1:]+star[:1]):tri([(A+.5,U+.16,B+.35),a,c],'gold')
  # The tall octagonal tower is a different silhouette from the armorer's
  # house. Tapered stone base, lavender upper plaster, window frames, and
  # several smoothly bent conical roof rings.
  cx=-8.15;cy=-4.75;n=8
  def ring(R,z,dx=0.,dy=0.):return [(cx+dx+R*math.cos((k+.5)*math.tau/n),cy+dy+R*math.sin((k+.5)*math.tau/n),z) for k in range(n)]
  rs=[ring(6.0,Z),ring(6.0,6.1),ring(5.5,17.3),ring(5.25,22.8)]
  for j in range(len(rs)-1):
   for k in range(n):
    l=(k+1)%n;p=[rs[j][k],rs[j][l],rs[j+1][l],rs[j+1][k]]
    if j==0:quad(11,*p)
    else:mat(p,'plaster')
    line(p[0],p[3],.095)
  # Decorative stone belts: visible contours, not disconnected ledges.
  for z,R in ((6.0,6.12),(16.90,5.66),(22.65,5.49)):
   low=ring(R,z-.16);high=ring(R,z+.23)
   for k in range(n):
    j=(k+1)%n;mat([low[k],low[j],high[j],high[k]],'stone');line(high[k],high[j],.095)
  # Tall windows on four visible tower panels, with perspective-correct
  # local tangent and radial normal. They are not painted on the roof.
  for k in range(n):
   a=(k+1)*math.tau/n;N0=np.array([math.cos(a),math.sin(a)]);V0=np.array([-N0[1],N0[0]])
   def tw(v,z,depth=0):
    R=6.0+(5.5-6.0)*(z-6.1)/(17.3-6.1) if z<=17.3 else 5.5+(5.25-5.5)*(z-17.3)/(22.8-17.3)
    mid=np.array([cx,cy])+N0*(R*math.cos(math.pi/8)+.23)
    p=mid+V0*v+N0*depth;return (p[0],p[1],z)
   def towerwin(z0,z1,W):
    shape=[(-W,z0),(W,z0),(W,z1-W),(W*.70,z1-W*.30),(0,z1),(-W*.70,z1-W*.30),(-W,z1-W)]
    center=(0,(z0+z1)/2);P=[tw(a,z) for a,z in shape]
    def uv(q):return (.04+.92*(q[0]+W)/(2*W),.96-.92*(q[1]-z0)/(z1-z0))
    for k0 in range(len(shape)):
     k1=(k0+1)%len(shape);tri([tw(*center,.018),P[k0],P[k1]],'glass',[uv(center),uv(shape[k0]),uv(shape[k1])])
    contour(P,.17);line(tw(0,z0,.07),tw(0,z1-.10,.07),.11)
   towerwin(18.05,21.34,.90)
   # Lower tier has arched lancets on the exposed around-tower facets.
   if k in (2,3,4,5,6):towerwin(10.4,14.55,1.18)
  rings=[ring(6.22,22.65),ring(5.84,23.55),ring(4.81,26.2,.10,.04),ring(3.45,29.85,.34,.10),ring(1.75,33.0,.72,.16),ring(.61,35.3,1.08,.25),ring(.045,36.35,1.5,.30)]
  for j in range(len(rings)-1):
   for k in range(n):
    l=(k+1)%n;P=[rings[j][k],rings[j][l],rings[j+1][l],rings[j+1][k]]
    mat(P,'roof',[(.02,.02),(.98,.02),(.98,.98),(.02,.98)])
    line(P[0],P[3],.075 if j>0 else .11)
  for k in range(n):line(rings[0][k],rings[0][(k+1)%n],.12)
  # Gold finial cap, sculpted rather than floating UI sign.
  small=[ring(.24,36.25,1.5,.3),ring(.43,36.85,1.56,.31),ring(.03,37.45,1.61,.32)]
  for j in range(2):
   for k in range(n):
    l=(k+1)%n;mat([small[j][k],small[j][l],small[j+1][l],small[j+1][k]],'gold')
  # A neat magical workbench outside the right window; books, crystals
  # and one orb on a stand signal arcane wares, not purchasable props.
  def board(a,u,c,v,z0,z1):
   timber(a,u,c,v,z0,z1)
   for Q in (u,v):contour([(a,Q,z0),(c,Q,z0),(c,Q,z1),(a,Q,z1)],.105)
   for X in (a,c):contour([(X,u,z0),(X,v,z0),(X,v,z1),(X,u,z1)],.09)
  for A in (5.05,10.35):
   for U in (15.0,17.3):board(A-.20,U-.18,A+.20,U+.18,Z,2.7)
  board(4.65,14.45,10.76,17.85,2.60,3.0)
  board(4.87,14.72,10.55,17.58,2.31,2.63)
  boxloc(4.82,14.72,10.61,17.57,Z,3.0,1,1)
  # Organic drape: a continuous 3D fabric ring extends to a few inches
  # above the paving. All four corners are welded, and irregular folds
  # create a soft wavy hem rather than four rigid square panels.
  L,R=4.57,10.84;F0,F1=14.38,17.92;T=3.025
  mat([(L,F0,T),(R,F0,T),(R,F1,T),(L,F1,T)],'cloth')
  path=[];sizes=[12,6,12,6]
  corners=[(L,F0),(R,F0),(R,F1),(L,F1)]
  for side,N in enumerate(sizes):
   X,U=corners[side];V,W=corners[(side+1)%4]
   for k in range(N):
    p=k/N;path.append((X+(V-X)*p,U+(W-U)*p,side,k,N))
  rings=[[],[],[]]
  for k,(X,U,side,j,N) in enumerate(path):
   nx=(-1 if abs(X-L)<.001 else (1 if abs(X-R)<.001 else 0))
   ny=(-1 if abs(U-F0)<.001 else (1 if abs(U-F1)<.001 else 0))
   norm=math.hypot(nx,ny);nx/=norm;ny/=norm
   fold=.5+.5*math.sin(k*1.87+.38)
   sway=math.sin(k*1.37+.65)
   rings[0].append((X,U,T))
   rings[1].append((X+nx*(.06+.16*fold),U+ny*(.06+.16*fold),1.70+.09*sway))
   rings[2].append((X+nx*(.09+.22*fold),U+ny*(.09+.22*fold),.58+.18*fold+.055*sway))
  for k,info in enumerate(path):
   l=(k+1)%len(path);side,j,N=info[2:]
   for row in (0,1):
    a0,b0=rings[row][k],rings[row][l];c0,d0=rings[row+1][l],rings[row+1][k]
    uv=[(j/N,.04+row*.46),((j+1)/N,.04+row*.46),((j+1)/N,.50+row*.46),(j/N,.50+row*.46)]
    mat([a0,b0,c0,d0],'cloth',uv)
    if row==1:line(d0,c0,.075)
    if j%4==1:line(a0,d0,.050)
  contour(rings[0],.072)
  for k in range(3):
   A=5.06+k*.11;U=15.05+k*.07;z=3.0+k*.25
   # Real lit page blocks and differently colored book covers, visible
   # on the street-facing side, with the same heavy black lines as chests.
   C=A+1.68;V=U+1.02
   board(A,U,C,V,z+.035,z+.23)
   kind=('violet','blue','gold')[k]
   mat([(A-.045,U-.045,z+.255),(C+.045,U-.045,z+.255),(C+.045,V+.045,z+.255),(A-.045,V+.045,z+.255)],kind)
   for Q in (U-.045,V+.045):
    mat([(A+.12,Q,z+.065),(C-.05,Q,z+.065),(C-.05,Q,z+.205),(A+.12,Q,z+.205)],'paper')
    contour([(A,Q,z+.035),(C,Q,z+.035),(C,Q,z+.255),(A,Q,z+.255)],.05)
   mat([(A-.045,U,z+.035),(A-.045,V,z+.035),(A-.045,V,z+.255),(A-.045,U,z+.255)],kind)
   contour([(A-.045,U-.045,z+.255),(C+.045,U-.045,z+.255),(C+.045,V+.045,z+.255),(A-.045,V+.045,z+.255)],.05)
  def gem(A,U,z,r,h,kind):
   N=6;ring0=[(A+r*math.cos(k*math.tau/N),U+r*math.sin(k*math.tau/N),z+h*.33) for k in range(N)]
   top=(A+.12,U,z+h);low=(A,U,z)
   for k in range(N):
    p=ring0[k];q=ring0[(k+1)%N];tri([low,p,q],kind);tri([p,q,top],kind);line(p,top,.082);line(low,p,.075);line(p,q,.065)
  gem(8.84,16.63,3.02,.58,1.93,'violet');gem(9.80,16.75,3.02,.41,1.23,'blue')
  # Native shaped 3D orb, faceted and with a painted highlight.
  A=7.78;U=15.28;ZC=4.27
  board(A-.48,U-.48,A+.48,U+.48,3.00,3.19)
  board(A-.16,U-.16,A+.16,U+.16,3.15,3.70)
  nr=10
  rr=[[(A+.68*math.cos(a)*math.cos(k*math.tau/nr),U+.68*math.cos(a)*math.sin(k*math.tau/nr),ZC+.68*math.sin(a)) for k in range(nr)] for a in np.linspace(-math.pi/2,math.pi/2,7)]
  for j in range(6):
   for k in range(nr):mat([rr[j][k],rr[j][(k+1)%nr],rr[j+1][(k+1)%nr],rr[j+1][k]],'orb',[(k/nr,1-j/6),((k+1)/nr,1-j/6),((k+1)/nr,1-(j+1)/6),(k/nr,1-(j+1)/6)])
  for k in range(nr):line(rr[3][k],rr[3][(k+1)%nr],.085)
  # Every new timber triangle UV maps into the same native timber tile
  # used on the other residences. Preserve shared art and solid ink.
  for i in range(start3,len(b.t[3])):
   T=b.t[3][i]
   if all(tuple(b.uv[u])==(round(ink[0]*256),round(ink[1]*256)) for v,u in T):continue
   uv=[np.array(b.uv[u],float)/256 for v,u in T];mn=[min(0.,min(q[j] for q in uv)) for j in (0,1)];sc=[max(1.,max(q[j] for q in uv)-mn[j]) for j in (0,1)]
   b.t[3][i]=[(v,b.ui(tuple(.008+.482*(q[j]-mn[j])/sc[j] for j in (0,1)))) for (v,old),q in zip(T,uv)]
  tiles={'roof':((0.,0.),(.5,.5)),'plaster':((.5,0.),(.25,.25)),'stone':((.75,0.),(.25,.25)),'glass':((.5,.25),(.25,.25)),'gold':((.75,.25),(.25,.25)),'dark':((0.,.5),(.25,.25)),'paper':((.25,.5),(.25,.25)),'violet':((.5,.5),(.25,.25)),'blue':((.75,.5),(.25,.25)),'orb':((0.,.75),(.25,.25)),'roofOrb':((.25,.75),(.25,.25)),'whitePlaster':((.5,.75),(.25,.25)),'cloth':((.75,.75),(.25,.25))}
  for i in range(start30,len(b.t[30])):
   T=b.t[30][i];off,sz=tiles[mats[i]];uv=[np.array(b.uv[u],float)/256 for v,u in T]
   mn=[min(0.,min(q[j] for q in uv)) for j in (0,1)];sc=[max(1.,max(q[j] for q in uv)-mn[j]) for j in (0,1)]
   b.t[30][i]=[(v,b.ui(tuple(off[j]+.007+(sz[j]-.014)*(q[j]-mn[j])/sc[j] for j in (0,1)))) for (v,old),q in zip(T,uv)]
  magic_tris.extend(b.t[30][start30:]);del b.t[30][start30:]
  assert (x,y)==(-63,15) and all(-80<=b.v[i][0]/256<=-42 and 1<=b.v[i][1]/256<=35 for i in range(first_vertex,len(b.v)))
  shop_centers[3]=t(0,d/2+6.6,8.65);fronts.append(np.array(t(0,d/2+10,0)[:2]))
  return
 # FIFTH authored residence: the town's inn, not a new shop.
 # A welcoming coaching inn with a tall central timber hall and low side wings.
 # No new commerce, map doors, NPC records or campaign logic.
 if shop is None and h>15:
  def ink(pts):
   b.quad(9,*[t(*q) for q in pts],[door_uv]*4)
   b.quad(9,*[t(*q) for q in pts[::-1]],[door_uv]*4)
  def plasterface(pts):
   b.quad(9,*[t(*q) for q in pts],[(.113,.98),(.387,.98),(.387,.704),(.113,.704)])
  def woodface(pts,two=True):
   # Existing exclusive smith timber quadrant, hand-painted grain. The
   # face is inked with a real narrow perimeter and no floating overlays.
   p=[np.array(q,float) for q in pts]
   U=max(.001,np.linalg.norm(p[1]-p[0]));V=max(.001,np.linalg.norm(p[3]-p[0]))
   fu=min(.21,.09/U);fv=min(.21,.09/V)
   def at(a,c):return tuple((1-a)*(1-c)*p[0]+a*(1-c)*p[1]+a*c*p[2]+(1-a)*c*p[3])
   inner=[at(fu,fv),at(1-fu,fv),at(1-fu,1-fv),at(fu,1-fv)]
   for k in range(4):
    n=(k+1)%4;edge=[tuple(p[k]),tuple(p[n]),inner[n],inner[k]]
    if two:ink(edge)
    else:b.quad(9,*[t(*v) for v in edge],[door_uv]*4)
   # Orient the long-axis grain along the longest face dimension.
   uv=[(.04,.04),(.48,.04),(.48,.48),(.04,.48)]
   if U>V:uv=[(.04,.04),(.04,.48),(.48,.48),(.48,.04)]
   b.quad(3,*[t(*q) for q in inner],uv)
   if two:b.quad(3,*[t(*q) for q in inner[::-1]],uv[::-1])
  def woodbox(x0,y0,x1,y1,z0,z1):
   # Native collision body plus a separately inked opaque skin.
   boxloc(x0,y0,x1,y1,z0,z1,16,16)
   e=.025
   p=[(x0-e,y0-e),(x1+e,y0-e),(x1+e,y1+e),(x0-e,y1+e)]
   for j in range(4):
    a,c=p[j],p[(j+1)%4];woodface([(*a,z0),(*c,z0),(*c,z1+e),(*a,z1+e)],False)
   woodface([(*a,z1+e) for a in p],False)
  def post(X,Y,z0,z1,r=.34):
   woodbox(X-r,Y-r,X+r,Y+r,z0,z1)
  def rim(a,c,Y,z0,z1):
   # thick native painted black rim behind the actual oak edge.
   ink([(c+.14,Y,z0-.12),(a-.14,Y,z0-.12),(a-.14,Y,z1+.12),(c+.14,Y,z1+.12)])
   woodbox(a,Y+.05,c,Y+.30,z0,z1)
  def window(cx,Y,z0,ww,hh,warm=False):
   # Same small rounded, timber-framed window and exact glass tile as forge.
   # Thin ink outline instead of the previous thick black surround.
   R=ww/2;spring=hh*.60
   def arch(r,base,top):
    return [(-r,base),(r,base),(r,spring)]+[(r*math.cos(k*math.pi/8),spring+(top-spring)*math.sin(k*math.pi/8)) for k in range(1,9)]
   outer=arch(R+.14,-.14,hh+.13)
   glass=arch(R-.24,.24,hh-.24)
   frame=arch(R,0,hh)
   def fill(points,depth,which):
    for j in range(1,len(points)-1):
     P=[points[k] for k in (0,j,j+1)]
     pp=[t(cx+X,Y+depth,z0+Z) for X,Z in P]
     if which=="ink":
      b.tri(9,pp,[door_uv]*3);b.tri(9,pp[::-1],[door_uv]*3)
     elif which=="glass":
      uv=[(.759+.232*(X+R)/(2*R),.885+.101*(1-Z/hh)) for X,Z in P]
      b.tri(3,pp,uv);b.tri(3,pp[::-1],uv[::-1])
     else:
      # Warm window uses actual native GOLD texture already in the
      # magic-shop atlas; append to that quadrant without changing its art.
      uv=[(.759+.232*(X+R)/(2*R),.259+.232*(1-Z/hh)) for X,Z in P]
      k=len(b.t[30]);b.tri(30,pp,uv);b.tri(30,pp[::-1],uv[::-1])
      magic_tris.extend(b.t[30][k:]);del b.t[30][k:]
   fill(outer,.06,"ink");fill(glass,.13,"warm" if warm else "glass")
   # Reverse face orientation handled by woodface; four contiguous frame
   # segments across the arch, ends exactly at sill and window jambs.
   for k in range(len(frame)):
    n=(k+1)%len(frame);p=np.array(frame[k]);q=np.array(frame[n]);d=q-p
    D=np.linalg.norm(d)
    if D<.01:continue
    nn=np.array([-d[1],d[0]])*.12/D
    woodface([(cx+X,Y+.18,z0+Z) for X,Z in [p+nn,q+nn,q-nn,p-nn]])
   woodbox(cx-R-.23,Y+.08,cx+R+.23,Y+.44,z0-.21,z0+.04)
   woodbox(cx-.105,Y+.16,cx+.105,Y+.36,z0+.22,z0+hh-.19)
   woodbox(cx-R+.23,Y+.16,cx+R-.23,Y+.32,z0+hh*.48,z0+hh*.53)
  def brace(a,z0,c,z1,Y,width=.60):
   dx=c-a;dz=z1-z0;L=math.hypot(dx,dz);nx=-dz/L*width/2;nz=dx/L*width/2
   def face(m,depth):
    return [(c+nx*m,Y+depth,z1+nz*m),(a+nx*m,Y+depth,z0+nz*m),(a-nx*m,Y+depth,z0-nz*m),(c-nx*m,Y+depth,z1-nz*m)]
   woodface(face(1.,.11))
  def walls(x0,x1,y0,y1,zbase,top,base=3.6):
   for a,c in [((x0,y0),(x1,y0)),((x0,y1),(x0,y0)),((x1,y0),(x1,y1)),((x1,y1),(x0,y1))]:
    quad(11,(*a,zbase),(*c,zbase),(*c,base),(*a,base))
    plasterface([(*a,base),(*c,base),(*c,top),(*a,top)])
   for X in (x0,x1):
    for Y in (y0,y1):post(X,Y,base,top-.25,.31)
  def gabled(x0,x1,y0,y1,base,H):
   # Closed hand-sculpted stepped curvature; all gable wall/roof joins share edges.
   mid=(x0+x1)/2;half=(x1-x0)/2
   us=[-1,-.70,-.34,0,.34,.70,1];zs=[0,.24,.64,1,.65,.25,0]
   if inn_variant=="B":zs=[0,.10,.38,1,.40,.12,0]
   def r(i,Y):
    end=(Y-(y0+y1)/2)/max(1,(y1-y0)/2)
    lift=(.67*end*end+.08*end)*(1-abs(us[i])) if inn_variant=="B" else 0
    return (mid+us[i]*half+.25*(1-abs(us[i])),Y,base+H*zs[i]+lift)
   for Y0,Y1 in zip([y0-.72,y0,(y0+y1)/2,y1],[y0,(y0+y1)/2,y1,y1+.72]):
    for j in range(6):
     pts=[r(j,Y0),r(j+1,Y0),r(j+1,Y1),r(j,Y1)]
     quad(19,*pts)
     if Y0<y0 or Y1>y1:
      p=[(X,Y,Z-.20) for X,Y,Z in pts];quad(16,*p[::-1])
   for Y,side in ((y0,-1),(y1,1)):
    for j in range(6):
     a=r(j,Y);c=r(j+1,Y)
     pts=[(a[0],Y,base),(c[0],Y,base),c,a]
     # Entire gable shares one plaster coordinate system, eliminating
     # repeated vertical strips between the roof's curved segments.
     if side>0:pts.reverse()
     uv=[(.113+.274*max(0,min(1,(X-x0)/(x1-x0))),.98-.276*max(0,min(1,(Z-base)/H))) for X,Y0,Z in pts]
     b.quad(9,*[t(*q) for q in pts],uv)
     aa=r(j,Y+side*.74);cc=r(j+1,Y+side*.74)
     edge=[aa,cc,(cc[0],cc[1],cc[2]-.52),(aa[0],aa[1],aa[2]-.52)]
     woodface(edge)
   for X in (x0,x1):
    woodbox(X-.34,y0-.72,X+.34,y1+.72,base-.35,base+.03)
  def functional_veranda(front):
   deck=.90;back=7.40 if inn_variant=='B' else max(8.9,front);yfront=18.55;aa=-16.25 if inn_variant=='B' else -14.75;cc=-aa
   # Collision-bearing plank floor, with the original castle plank texture
   # already in the smith atlas. The actual heightmap sees the deck and steps.
   boxloc(aa,back,cc,yfront,.28,deck,11,26)
   def decking(x0,y0,x1,y1,z):
    pts=[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)]
    uv=[(.516,.020),(.984,.020),(.984,.480),(.516,.480)]
    b.quad(3,*[t(*p) for p in pts],uv)
   for xa,xb in zip(np.linspace(aa,cc,7),np.linspace(aa,cc,7)[1:]):
    for ya,yb in zip(np.linspace(back,yfront,4),np.linspace(back,yfront,4)[1:]):decking(xa,ya,xb,yb,deck+.028)
   # Two lateral terraces meet the front planks exactly at the wall and
   # share the same collision height, extending the veranda into a U.
   if inn_variant=='B':
    for a,c in ((aa,-7.45),(7.45,cc)):
     boxloc(a,-6.8,c,back,.28,deck,11,26)
     for ya,yb in zip(np.linspace(-6.8,back,5),np.linspace(-6.8,back,5)[1:]):
      decking(a,ya,c,yb,deck+.028)
   # Three broad, modest steps on the central street-facing approach.
   for j,(a,c,h) in enumerate([(18.55,19.65,.60),(19.65,20.75,.30)]):
    boxloc(-4.25,a,4.25,c,0,h,11,26);decking(-4.25,a,4.25,c,h+.027)
   # Framed low railing wraps the outer side and front shoulders, with
   # the centre open to the same broad stair and clear of the approach.
   def railing(x0,y0,x1,y1):
    side=abs(x1-x0)<.01
    for u in np.linspace(0.,1.,max(2,math.ceil(math.hypot(x1-x0,y1-y0)/4.4)+1)):
     post(x0+(x1-x0)*u,y0+(y1-y0)*u,deck,deck+2.1,.22)
    for z0,z1 in ((deck+.48,deck+.69),(deck+1.75,deck+2.05)):
     if side:woodbox(x0-.19,min(y0,y1),x0+.19,max(y0,y1),z0,z1)
     else:woodbox(min(x0,x1),y0-.19,max(x0,x1),y0+.19,z0,z1)
   for X in (-15.85,15.85) if inn_variant=='B' else (-14.35,14.35):
    railing(X,-6.55 if inn_variant=='B' else back+.20,X,yfront-.25)
    if inn_variant=='B':railing(X,-6.55,math.copysign(7.75,X),-6.55)
   railing(aa+.40,yfront-.25,-4.65,yfront-.25)
   railing(4.65,yfront-.25,cc-.40,yfront-.25)
   if inn_variant=='B':
    # Four small matching seats beside original castle tables, orientation
    # faces the table. Full geometry and painted native timber outlines.
    def chair(cx,cy,sg):
     # sg=+1 back on north side; use square legs and visible slat back.
     for xx in (cx-.57,cx+.57):
      for yy in (cy-.52,cy+.52):boxloc(xx-.11,yy-.11,xx+.11,yy+.11,deck,deck+1.03,16,16)
     woodbox(cx-.76,cy-.67,cx+.76,cy+.67,deck+.96,deck+1.18)
     Y=cy+sg*.59
     for xx in (cx-.58,cx+.58):woodbox(xx-.12,Y-.13,xx+.12,Y+.13,deck+1.15,deck+2.47)
     for z in (deck+1.72,deck+2.20):woodbox(cx-.66,Y-.16,cx+.66,Y+.16,z,z+.22)
    for X in (-10.50,10.50):
     chair(X,-.95,-1);chair(X,4.55,1)
   # Two distinct service boards at the back of the veranda. Open centre
   # aisle and two real tables from the castle pets room remain reachable.
   for index,X in enumerate((-5.60,5.60)):
    # Slim solid wooden sign, a single central support and true painted
    # approved art. No black glyphs cut through a plaster billboard.
    Y=18.60 if inn_variant=='B' else back+.90
    X=math.copysign(12.10,X)
    post(X,Y-.22,deck,deck+3.75,.25)
    woodbox(X-2.35,Y-.22,X+2.35,Y+.10,deck+1.75,deck+4.05)
    pts=[(X+2.31,Y+.135,deck+1.79),(X-2.31,Y+.135,deck+1.79),
         (X-2.31,Y+.135,deck+4.01),(X+2.31,Y+.135,deck+4.01)]
    inn_sign_faces.append((index,[t(*q) for q in pts]))
   print("Inn deck and two service points",inn_variant)
  if inn_variant=="A":
   # Approach delineated from street and two quiet seating areas, all level.
   boxloc(-14,-11,14,18.55,0,.28,11,7)
   # Tall central hall with jettied white upper story and two single-storey lodging wings.
   walls(-8.45,8.45,-9.65,8.35,.28,8.5)
   walls(-9.08,9.08,-10.05,9.0,8.5,16.0,8.51)
   # continuous sill at the jetty, supporting the exposed timbers.
   woodbox(-9.26,-10.24,9.26,9.20,8.31,8.92)
   for sg in (-1,1):
    a,c=sorted((sg*8.43,sg*12.7))
    walls(a,c,-8.6,9.0,.28,6.55)
    # low outward-slope roof, joined to the central volume below the jetty.
    inner=sg*8.65;outer=sg*13.18
    p=[(inner,-9.16,8.25),(outer,-9.16,6.95),(outer,9.58,6.95),(inner,9.58,8.25)]
    if sg<0:p.reverse()
    quad(19,*p);quad(16,*[(X,Y,Z-.18) for X,Y,Z in p[::-1]])
    for Y in (-9.16,9.58):
     v=[(inner,Y,8.25),(outer,Y,6.95),(outer,Y,6.57),(inner,Y,7.87)]
     quad(16,*v);quad(16,*v[::-1])
    # Close the slope at both actual wall lines and the outside eave.
    for Y in (-8.6,9.0):
     q=[(inner,Y,6.55),(outer,Y,6.55),(outer,Y,6.95),(inner,Y,8.25)]
     plasterface(q);plasterface(q[::-1])
    X=sg*12.7;z=6.95+(8.25-6.95)*(13.18-12.7)/(13.18-8.65)
    q=[(X,-8.6,6.55),(X,9.0,6.55),(X,9.0,z),(X,-8.6,z)]
    plasterface(q);plasterface(q[::-1])
    # End cap and eaves, no gap at wing wall.
    boxloc(outer-.22,-9.16,outer+.22,9.58,6.57,6.98,16,16)
   gabled(-9.08,9.08,-10.05,9.0,16.0,8.1)
   # Native black door visibly non-enterable, with solid stone backing.
   # Place it in front of closed wall; only this building's facade changes.
   arch=[(-2.8,0),(2.8,0),(2.8,4.5),(2.04,5.85),(0,6.5),(-2.04,5.85),(-2.8,4.5)]
   for j in range(1,len(arch)-1):
    b.tri(9,[t(arch[k][0],8.58,.30+arch[k][1]) for k in (0,j+1,j)],[door_uv]*3)
   for X in (-3.08,3.08):post(X,8.6,.28,5.0,.35)
   for j in range(6):
    a,c=arch[j],arch[(j+1)%len(arch)]
    if j in (1,2,3,4,5):
     quad(16,(c[0],8.67,c[1]+.30),(a[0],8.67,a[1]+.30),(a[0]*1.17,8.67,.30+a[1]*1.10),(c[0]*1.17,8.67,.30+c[1]*1.10))
   # Three long timber bays, never cross windows; bold horizontal rails.
   for X in (-8.72,-2.1,2.1,8.72):rim(X-.29,X+.29,9.01,8.89,15.72)
   for zz in (8.89,15.25):rim(-8.85,8.85,9.01,zz,zz+.49)
   for X in (-5.38,0,5.38):window(X,9.04,10.60,2.65,3.1)
   for sg in (-1,1):
    # Gable braces run from the eave beam to real window jamb joins, never
    # end as tiny isolated black stumps.
    brace(sg*7.75,16.1,sg*2.23,19.10,9.025,.65)
    window(sg*10.72,9.05,2.84,2.40,2.72)
   window(.10,9.03,17.35,3.1,3.3)
   # Full uninterrupted timber frames on both sides and rear, no empty
   # giant plaster planes. Native white infill and no inaccessible side windows.
   def side_frame(X):
    for Y in (-9.8,-3.5,3.5,8.75):
     woodbox(X-.23,Y-.28,X+.23,Y+.28,9.05,15.72)
    for z in (9.00,15.22):
     woodbox(X-.25,-9.8,X+.25,8.75,z,z+.48)
    for ya,yc in ((-9.75,-3.55),(3.55,8.70)):
     p=np.array([ya,9.48]);q=np.array([yc,15.22]);d=q-p;D=np.linalg.norm(d);n=np.array([-d[1],d[0]])*.30/D
     v=[tuple(p+n),tuple(q+n),tuple(q-n),tuple(p-n)]
     woodface([(X,yy,zz) for yy,zz in v])
   side_frame(-9.15);side_frame(9.15)
   for X in (-8.8,-2.55,2.55,8.8):
    woodbox(X-.27,-10.24,X+.27,-10.02,9.03,15.74)
   for z in (9.03,15.23):woodbox(-8.8,-10.30,8.8,-10.03,z,z+.50)
   for sg in (-1,1):
    # full structural diagonals across the broad rear bays.
    P=np.array([sg*8.6,9.53]);Q=np.array([sg*2.75,15.23]);D=Q-P;n=np.array([-D[1],D[0]])*.30/np.linalg.norm(D)
    woodface([(xx,-10.32,zz) for xx,zz in [P+n,Q+n,Q-n,P-n]])
   # Rear gable uses the same continuous frame, with a simple center beam.
   woodbox(-.27,-10.20,.27,-10.03,16.0,23.05)
   for sg in (-1,1):
    P=np.array([sg*7.7,16.25]);Q=np.array([0.,21.5]);D=Q-P;n=np.array([-D[1],D[0]])*.29/np.linalg.norm(D)
    woodface([(xx,-10.24,zz) for xx,zz in [P+n,Q+n,Q-n,P-n]])
   # A real open porch, broad curved tiled canopy on wooden columns.
   # Clear center approach; no fake interior or merchant marker.
   for X in (-7.45,7.45):post(X,12.0,.28,8.05,.43)
   woodbox(-7.85,11.75,7.85,12.24,7.63,8.08)
   for q0,q1,z0,z1 in [(8.65,10.55,9.1,8.52),(10.55,12.52,8.52,8.02)]:
    quad(19,(-7.84,q0,z0),(7.84,q0,z0),(7.84,q1,z1),(-7.84,q1,z1))
    quad(16,(-7.84,q1,z1-.20),(7.84,q1,z1-.20),(7.84,q0,z0-.20),(-7.84,q0,z0-.20))
   woodbox(-7.87,12.43,7.87,12.65,7.75,8.03)
   # Large readable three-dimensional hanging tankard sign: no icon billboard.
   sx=-6.4;sy=12.75
   woodbox(sx-.22,12.16,sx+.22,13.12,7.65,7.93)
   for X in (sx-.80,sx+.80):woodbox(X-.10,12.79,X+.10,12.98,7.08,7.70)
   body=[(-1.40,0),(1.10,0),(1.43,2.95),(-1.62,2.95)]
   def signface(slot,pp,Y):
    vs=[(sx+X,Y,3.8+Z) for X,Z in pp]
    if slot==9:ink(vs)
    elif slot==16:woodface(vs)
    else:quad(slot,*vs);quad(slot,*vs[::-1])
   # The tankard has a thick solid sculpted body behind the inked front.
   back=[(sx+X,sy-.32,3.8+Z) for X,Z in body];fore=[(sx+X,sy+.07,3.8+Z) for X,Z in body]
   quad(16,*back)
   for j in range(4):quad(16,back[j],back[(j+1)%4],fore[(j+1)%4],fore[j])
   signface(9,[(-1.58,-.18),(1.28,-.18),(1.64,3.12),(-1.84,3.12)],sy)
   signface(16,body,sy+.09)
   for Z in (.47,2.40):signface(11,[(-1.34,Z),(1.27,Z),(1.34,Z+.33),(-1.41,Z+.33)],sy+.15)
   # exaggerated foamy upper lip, sand-white native plaster.
   plasterface([(sx-1.64,sy+.17,6.82),(sx+1.44,sy+.17,6.82),(sx+1.34,sy+.17,7.35),(sx-1.73,sy+.17,7.35)][::-1])
   # Rounded foam relief, not a straight block.
   for X,Z,R in [(-1.12,7.25,.43),(-.42,7.45,.58),(.39,7.34,.50),(1.03,7.20,.37)]:
    pp=[(sx+X+R*math.cos(j*math.tau/10),sy+.19,Z+R*.72*math.sin(j*math.tau/10)) for j in range(10)]
    for j in range(1,9):b.tri(9,[t(*pp[k]) for k in (0,j+1,j)],[(.22,.83)]*3)
   # Wooden handle loop, black outline around the carved relief; no floating gap.
   for a,c in zip([(1.12,.55),(2.03,.60),(2.42,1.20),(2.28,2.12)],[(2.03,.60),(2.42,1.20),(2.28,2.12),(1.29,2.45)]):
    dx=c[0]-a[0];dz=c[1]-a[1];L=math.hypot(dx,dz);nx=-dz/L*.37;nz=dx/L*.37
    pp=[(a[0]+nx,a[1]+nz),(c[0]+nx,c[1]+nz),(c[0]-nx,c[1]-nz),(a[0]-nx,a[1]-nz)]
    signface(9,pp,sy+.04)
    pp=[(a[0]+nx*.70,a[1]+nz*.70),(c[0]+nx*.70,c[1]+nz*.70),(c[0]-nx*.70,c[1]-nz*.70),(a[0]-nx*.70,a[1]-nz*.70)]
    signface(16,pp,sy+.14)
   # Chimney on the rear shoulder with stone cap and recessed dark top.
   boxloc(4.8,-8.5,7.35,-5.85,15.5,23.0,11,11)
   boxloc(4.47,-8.8,7.68,-5.55,22.80,23.40,11,11)
   ink([(4.91,-8.32,23.41),(7.24,-8.32,23.41),(7.24,-6.02,23.41),(4.91,-6.02,23.41)])
   functional_veranda(8.85)

  else:
   # Reference-inspired three-storey coaching inn. Every jettied volume
   # is a closed solid; curved steep twin gables share exact wall vertices.
   boxloc(-16.25,-12.0,16.25,18.55,0,.28,11,7)
   # Ground-floor house is noticeably narrower than upper living quarters.
   walls(-7.45,7.45,-8.65,7.4,.28,8.0,2.85)
   walls(-9.30,9.30,-9.95,8.25,8.0,15.55,8.02)
   # Offset upper volumes create a genuine recess in the facade, rather
   # than two peaks on an uninterrupted flat wall. Left bay projects;
   # right bay is lower and recessed, with a perpendicular roof ridge.
   LX0,LX1,LY0,LY1=-11.35,-.70,-10.45,11.15
   RX0,RX1,RY0,RY1=-.70,11.35,-10.10,7.25
   walls(LX0,LX1,LY0,LY1,15.55,23.20,15.57)
   walls(RX0,RX1,RY0,RY1,15.55,23.20,15.57)
   woodbox(-9.50,-10.15,9.50,8.42,7.68,8.30)
   woodbox(LX0-.20,LY0-.20,LX1+.13,LY1+.17,15.24,15.89)
   woodbox(RX0-.13,RY0-.20,RX1+.20,RY1+.17,15.24,15.89)
   # Genuinely joined cross-gable: right roof intersects the sloped
   # left roof along a shared valley. Split each surface at the exact
   # height intersection; there are no coincident/hidden overlapping faces.
   BZ=23.20;HL=8.20;HR=5.35
   Xs=np.linspace(LX0,LX1,7)
   Ls=np.array([0.,.22,.62,1.,.64,.23,0.])*HL
   Ys=np.array([RY0,RY0+(RY1-RY0)*.14,RY0+(RY1-RY0)*.315,(RY0+RY1)/2,RY0+(RY1-RY0)*.685,RY0+(RY1-RY0)*.86,RY1])
   Rs=np.array([0.,.28,.71,1.,.69,.25,0.])*HR
   def zl(X):return BZ+float(np.interp(X,Xs,Ls))
   def zr(Y):return BZ+float(np.interp(Y,Ys,Rs,left=0.,right=0.))
   def seam(Y):
    return float(np.interp(zr(Y)-BZ,Ls[3:][::-1],Xs[3:][::-1]))
   ycuts=[LY0-.72,LY0,RY0,RY1,LY1,LY1+.72,*Ys.tolist()]
   # Subdivide at each slope profile boundary, so shared diagonal edges
   # are identical on both meshes and no T-junction follows the valley.
   for k in range(6):
    z0,z1=Rs[k],Rs[k+1]
    if abs(z1-z0)<.001:continue
    for hcut in Ls[3:]:
     if min(z0,z1)<hcut<max(z0,z1):
      ycuts.append(float(Ys[k]+(Ys[k+1]-Ys[k])*(hcut-z0)/(z1-z0)))
   ycuts=sorted(set(ycuts))
   assert all(abs(zl(seam(Y))-zr(Y))<1.e-5 for Y in ycuts)
   print('PASS exact cross-gable roof valley welds',len(ycuts))
   for Y0,Y1 in zip(ycuts,ycuts[1:]):
    xend0,xend1=seam(Y0),seam(Y1)
    for xa,xb in zip(Xs,Xs[1:]):
     C0,C1=min(xb,xend0),min(xb,xend1)
     if max(C0,C1)<=xa+1e-7:continue
     C0=max(xa,C0);C1=max(xa,C1)
     q=[(xa,Y0,zl(xa)),(C0,Y0,zl(C0)),(C1,Y1,zl(C1)),(xa,Y1,zl(xa))]
     quad(19,*q)
     if Y0<LY0 or Y1>LY1:quad(16,*[(X,Y,Z-.18) for X,Y,Z in q[::-1]])
    if Y0>=RY0-1.e-6 and Y1<=RY1+1.e-6:
     # Water flows out of the same shared valley towards the front/back
     # eaves of the transverse bay. Tile coordinates remain room-scale.
     for frac0,frac1 in ((0,.5),(.5,1)):
      A0=xend0+(RX1+.70-xend0)*frac0;C0=xend0+(RX1+.70-xend0)*frac1
      A1=xend1+(RX1+.70-xend1)*frac0;C1=xend1+(RX1+.70-xend1)*frac1
      q=[(A0,Y0,zr(Y0)),(C0,Y0,zr(Y0)),(C1,Y1,zr(Y1)),(A1,Y1,zr(Y1))]
      quad(19,*q)
   # Shared roof profiles are closed by exact gable faces and narrow
   # continuous verge timbers, including a real central kingpost.
   for Y,sg in ((LY0,-1),(LY1,1)):
    for xa,xb in zip(Xs,Xs[1:]):
     p=[(xa,Y,BZ),(xb,Y,BZ),(xb,Y,zl(xb)),(xa,Y,zl(xa))]
     if sg>0:p.reverse()
     plasterface(p)
     E=Y+sg*.73
     woodface([(xa,E,zl(xa)),(xb,E,zl(xb)),(xb,E,zl(xb)-.43),(xa,E,zl(xa)-.43)])
    woodbox((LX0+LX1)/2-.25,Y-.10,(LX0+LX1)/2+.25,Y+.10,BZ,BZ+HL-.16)
   for ya,yb in zip(Ys,Ys[1:]):
    p=[(RX1,ya,BZ),(RX1,yb,BZ),(RX1,yb,zr(yb)),(RX1,ya,zr(ya))]
    plasterface(p)
    E=RX1+.71
    woodface([(E,ya,zr(ya)),(E,yb,zr(yb)),(E,yb,zr(yb)-.40),(E,ya,zr(ya)-.40)])
   woodbox(RX1-.06,(RY0+RY1)/2-.24,RX1+.12,(RY0+RY1)/2+.24,BZ,BZ+HR-.15)
   woodbox(LX0-.26,LY0-.72,LX0+.26,LY1+.72,BZ-.32,BZ+.01)
   for Y in (RY0,RY1):woodbox(RX0,Y-.25,RX1+.70,Y+.25,BZ-.32,BZ+.01)
   # Connector at the exposed front/rear steps only; no beam crosses the valley.
   for Y0,Y1 in ((LY0,RY0),(RY1,LY1)):
    woodbox(LX1-.24,Y0,LX1+.24,Y1,BZ-.32,BZ+.01)
   # Closed timber door, a solid noninteractive architectural entrance.
   # Grain mapped continuously across an arched panel with dark seams.
   door=[(-2.65,0),(2.65,0),(2.65,3.9),(1.93,5.15),(0,5.73),(-1.93,5.15),(-2.65,3.9)]
   for j in range(1,len(door)-1):
    P=[door[k] for k in (0,j+1,j)]
    pp=[t(X,7.49,.9+Z) for X,Z in P]
    b.tri(9,pp,[door_uv]*3);b.tri(9,pp[::-1],[door_uv]*3)
    inner=[(X*.92,.12+Z*.94) for X,Z in P]
    v=[t(X,7.54,.9+Z) for X,Z in inner]
    uv=[(.04+.44*(X+2.65)/5.3,.48-.44*Z/5.73) for X,Z in inner]
    b.tri(3,v,uv);b.tri(3,v[::-1],uv[::-1])
   for X in (-1.70,-.85,0,.85,1.70):
    top=.12+.94*float(np.interp(abs(X)/.92,[0,1.93,2.65],[5.73,5.15,3.9]))-.12
    ink([(X-.045,7.58,1.04),(X+.045,7.58,1.04),(X+.045,7.58,.90+top),(X-.045,7.58,.90+top)])
   # Small iron latch and rounded knob, clearly distinct from a shop door.
   woodbox(1.48,7.53,1.85,7.72,3.02,3.26)
   for j in range(10):
    A=j*math.tau/10;C=(j+1)*math.tau/10
    q=[(1.48,7.76,3.14),(1.48+.18*math.cos(A),7.76,3.14+.18*math.sin(A)),(1.48+.18*math.cos(C),7.76,3.14+.18*math.sin(C))]
    b.tri(9,[t(*p) for p in q],[door_uv]*3)

   for xx in (-2.89,2.89):post(xx,7.49,.28,5.0,.30)
   for P,Q in zip(door[2:],door[3:]+door[2:3]):
    if P[1]<3.8 or Q[1]<3.8:continue
    brace(P[0],.9+P[1],Q[0],.9+Q[1],7.48,.35)
   # Full corner posts, horizontal tie beams, and braced jetties
   # with the reference's restrained organic bowed timber details.
   def frame_level(x0,x1,y0,y1,z0,z1,front_windows):
    for side in (-1,1):
     X=x0-.07 if side<0 else x1+.07
     for Y in (y0+.30,(y0+y1)*.5,y1-.30):
      woodbox(X-.24,Y-.26,X+.24,Y+.26,z0,z1)
     for z in (z0,z1-.38):woodbox(X-.27,y0+.30,X+.27,y1-.30,z,z+.38)
     for ya,yb in ((y0+.35,(y0+y1)*.5-.28),((y0+y1)*.5+.28,y1-.35)):
      # long continuous curvature, anchored in top and bottom posts.
      P0=np.array([ya,z0+.40]);P3=np.array([yb,z1-.42])
      for j in range(3):
       u=j/3;v=(j+1)/3
       p=P0+(P3-P0)*u+np.array([.52*math.sin(u*math.pi),0])
       q=P0+(P3-P0)*v+np.array([.52*math.sin(v*math.pi),0])
       d=q-p;nn=np.array([-d[1],d[0]])*.26/np.linalg.norm(d)
       woodface([(X,yy,zz) for yy,zz in (p+nn,q+nn,q-nn,p-nn)])
    # Back has the same structural bays rather than blank white planes.
    for xx in (x0+.27,0,x1-.27):woodbox(xx-.26,y0-.23,xx+.26,y0+.05,z0,z1)
    for z in (z0,z1-.38):woodbox(x0+.25,y0-.25,x1-.25,y0+.05,z,z+.38)
    for sg in (-1,1):
     P=np.array([sg*(x1-.28),z0+.40]);Q=np.array([sg*.28,z1-.40])
     d=Q-P;nn=np.array([-d[1],d[0]])*.25/np.linalg.norm(d)
     woodface([(xx,y0-.27,zz) for xx,zz in (P+nn,Q+nn,Q-nn,P-nn)])
    # Front has uninterrupted posts between all deliberately asymmetric windows.
    Y=y1+.05
    if z0<4.: # the lower floor has a real unobstructed doorway
     rim(x0+.18,-3.05,Y,z0,z0+.40);rim(3.05,x1-.18,Y,z0,z0+.40)
     rim(x0+.18,x1-.18,Y,z1-.40,z1)
     for xx in (x0+.22,x1-.22):rim(xx-.24,xx+.24,Y,z0,z1)
    else:
     for z in (z0,z1-.40):rim(x0+.18,x1-.18,Y,z,z+.40)
     for xx in (x0+.22,0,x1-.22):rim(xx-.24,xx+.24,Y,z0,z1)
    for cx,base,ww,hh,warm in front_windows:window(cx,Y,base,ww,hh,warm)
   frame_level(-7.45,7.45,-8.65,7.4,3.0,7.72,[(-5.15,3.48,1.85,2.65,True),(5.15,3.48,1.85,2.65,False)])
   frame_level(-9.30,9.30,-9.95,8.25,8.37,15.25,[(-5.9,10.05,2.65,3.5,False),(5.6,10.05,2.65,3.5,True)])
   # Upper level is framed per bay; every brace terminates in a post.
   def upper_frame(x0,x1,y0,y1,z0,z1,cx,ww,hh,warm):
    mid=(x0+x1)/2
    for X in (x0,x1):
     for Y in (y0+.28,(y0+y1)/2,y1-.28):
      post(X,Y,z0,z1,.26)
     for z in (z0,z1-.38):woodbox(X-.25,y0+.15,X+.25,y1-.15,z,z+.38)
     for ya,yb in ((y0+.35,(y0+y1)/2-.28),((y0+y1)/2+.28,y1-.35)):
      P=np.array([ya,z0+.40]);Q=np.array([yb,z1-.41]);d=Q-P;nn=np.array([-d[1],d[0]])*.23/np.linalg.norm(d)
      woodface([(X,yy,zz) for yy,zz in (P+nn,Q+nn,Q-nn,P-nn)])
    Y=y1+.06
    for z in (z0,z1-.38):rim(x0+.22,x1-.22,Y,z,z+.38)
    for X in (x0+.25,x1-.25):rim(X-.24,X+.24,Y,z0,z1)
    # Back is opaque inked wood, not the front-facing frame's black back.
    for z in (z0,z1-.38):woodbox(x0+.22,y0-.28,x1-.22,y0+.04,z,z+.38)
    for X in (x0+.25,mid,x1-.25):woodbox(X-.24,y0-.28,X+.24,y0+.04,z0,z1)
    for xa,xb in ((x0+.35,mid-.28),(mid+.28,x1-.35)):
     P=np.array([xa,z0+.4]);Q=np.array([xb,z1-.4]);d=Q-P;nn=np.array([-d[1],d[0]])*.24/np.linalg.norm(d)
     woodface([(xx,y0-.30,zz) for xx,zz in (P+nn,Q+nn,Q-nn,P-nn)])
    window(cx,y1+.07,z0+1.05,ww,hh,warm)
    # Short bowed timber between the front window and corner supports.
    for X,sg in ((x0+.40,1),(x1-.40,-1)):
     brace(X,z0+.46,X+sg*2.30,z1-.45,y1+.07,.42)
   upper_frame(LX0,LX1,LY0,LY1,15.98,22.90,-6.1,2.6,3.78,False)
   upper_frame(RX0,RX1,RY0,RY1,15.98,22.90,5.3,4.0,4.2,True)
   # Reference-inspired projecting oriel, a small true volume on the
   # left of the middle storey. Recessed right balcony remains visible.
   boxloc(-8.65,8.23,-3.8,9.72,9.05,13.98,16,16)
   plasterface([(-3.92,9.77,9.42),(-8.52,9.77,9.42),(-8.52,9.77,13.72),(-3.92,9.77,13.72)])
   for X in (-8.49,-3.95):post(X,9.72,9.14,13.82,.24)
   window(-6.25,9.76,10.0,2.48,3.25,False)
   q=[(-8.83,8.16,14.67),(-3.65,8.16,14.67),(-3.65,10.03,13.76),(-8.83,10.03,13.76)]
   quad(19,*q);quad(16,*[(X,Y,Z-.19) for X,Y,Z in q[::-1]])
   woodbox(-8.88,9.98,-3.60,10.13,13.57,13.81)
   woodbox(-8.68,9.55,-3.79,9.91,9.03,9.37)
   # Jettied corner braces: physical angled supports beneath the upper
   # rooms, with ends embedded in the corresponding base wall and sill.
   for sg in (-1,1):
    for Y,z0,z1,x0,x1 in ((6.84,5.45,8.02,6.95,9.05),(7.62,12.64,15.55,8.80,11.12)):
     p=np.array([sg*x0,z0]);q=np.array([sg*x1,z1]);d=q-p;nn=np.array([-d[1],d[0]])*.36/np.linalg.norm(d)
     woodface([(xx,Y,zz) for xx,zz in (p+nn,q+nn,q-nn,p-nn)])
   # Two decorative small upper balconies, characteristic of the reference;
   # lie behind the ground veranda, no inaccessible fake entrance.
   for sg in (1,):
    X=sg*6.0;Y=8.4;Z=8.24
    woodbox(X-2.60,Y-.1,X+2.60,Y+1.26,Z,Z+.36)
    for xx in np.linspace(X-2.38,X+2.38,5):
     post(xx,Y+1.1,Z+.36,Z+2.08,.16)
    woodbox(X-2.56,Y+.94,X+2.56,Y+1.28,Z+1.78,Z+2.11)
    for xx in (X-2.38,X+2.38):
     woodbox(xx-.17,Y-.04,xx+.17,Y+1.23,Z+1.78,Z+2.11)
    # Full flower box in the corner, with stylized native leaf and blossom geometry.
    bx=X+sg*1.7
    woodbox(bx-.66,Y+.47,bx+.66,Y+1.23,Z+.35,Z+.83)
    for j in range(5):
     x1=bx-.44+j*.21
     u,v,_=t(x1,Y+.78,Z+1.0);b.cone(u,v,.25,Z+.78,Z+1.28,28,5)
     b.cone(u,v,.16,Z+1.12,Z+1.38,22,5)
   # Deep curved red-tile ground awning, echoed by the upper roof; enough
   # room for a walkable porch without duplicating the reference's blocked patio.
   for X in (-7.15,7.15):post(X,12.75,.9,7.2,.38)
   boxloc(-7.55,12.54,7.55,12.96,6.89,7.25,16,16)
   ya=[7.35,9.35,11.55,13.12];za=[8.1,7.72,7.24,7.0]
   for y0,y1,z0,z1 in zip(ya,ya[1:],za,za[1:]):
    q=[(-7.55,y0,z0),(7.55,y0,z0),(7.55,y1,z1),(-7.55,y1,z1)]
    quad(19,*q);quad(16,*[(x,y,z-.15) for x,y,z in q[::-1]])
   woodbox(-7.63,12.98,7.63,13.20,6.78,7.05)
   # Ivy accents restricted to wall margins and real structural posts.
   for sg in (-1,1):
    X=sg*9.05;Y=8.51
    for j in range(16):
     zz=8.8+j*.39;xx=X+.36*math.sin(j*.70)
     for side in (-1,1):
      q=[(xx,Y+.09,zz),(xx+.48*side,Y+.12,zz+.15),(xx+.31*side,Y+.11,zz+.48),(xx,Y+.13,zz+.31)]
      quad(28,*q);quad(28,*q[::-1])
    for j in range(10):
     xx=sg*(8.5-j*.42);zz=16.03+.22*math.sin(j*.8)
     Y2=LY1+.12 if sg<0 else RY1+.12
     q=[(xx,Y2+.15,zz),(xx+.31*sg,Y2+.12,zz+.31),(xx+.52*sg,Y2+.16,zz+.20),(xx,Y2+.13,zz-.13)]
     quad(28,*q);quad(28,*q[::-1])
   # Long chimneystack rising from rear left wing with a hollow, stone rim.
   boxloc(-8.10,-8.45,-5.95,-6.08,22.8,31.6,11,11)
   boxloc(-8.43,-8.76,-5.62,-5.77,31.35,31.96,11,11)
   ink([(-8.01,-8.31,31.97),(-6.04,-8.31,31.97),(-6.04,-6.22,31.97),(-8.01,-6.22,31.97)])
   # Large readable three-dimensional hanging tankard sign: no icon billboard.
   sx=-5.95;sy=13.30
   woodbox(sx-.22,12.85,sx+.22,13.60,6.93,7.23)
   for X in (sx-.80,sx+.80):woodbox(X-.10,13.34,X+.10,13.52,6.80,7.18)
   body=[(-1.40,0),(1.10,0),(1.43,2.95),(-1.62,2.95)]
   def signface(slot,pp,Y):
    vs=[(sx+X,Y,3.8+Z) for X,Z in pp]
    if slot==9:ink(vs)
    elif slot==16:woodface(vs)
    else:quad(slot,*vs);quad(slot,*vs[::-1])
   # The tankard has a thick solid sculpted body behind the inked front.
   back=[(sx+X,sy-.32,3.8+Z) for X,Z in body];fore=[(sx+X,sy+.07,3.8+Z) for X,Z in body]
   quad(16,*back)
   for j in range(4):quad(16,back[j],back[(j+1)%4],fore[(j+1)%4],fore[j])
   signface(9,[(-1.58,-.18),(1.28,-.18),(1.64,3.12),(-1.84,3.12)],sy)
   signface(16,body,sy+.09)
   for Z in (.47,2.40):signface(11,[(-1.34,Z),(1.27,Z),(1.34,Z+.33),(-1.41,Z+.33)],sy+.15)
   # exaggerated foamy upper lip, sand-white native plaster.
   plasterface([(sx-1.64,sy+.17,6.82),(sx+1.44,sy+.17,6.82),(sx+1.34,sy+.17,7.35),(sx-1.73,sy+.17,7.35)][::-1])
   # Rounded foam relief, not a straight block.
   for X,Z,R in [(-1.12,7.25,.43),(-.42,7.45,.58),(.39,7.34,.50),(1.03,7.20,.37)]:
    pp=[(sx+X+R*math.cos(j*math.tau/10),sy+.19,Z+R*.72*math.sin(j*math.tau/10)) for j in range(10)]
    for j in range(1,9):b.tri(9,[t(*pp[k]) for k in (0,j+1,j)],[(.22,.83)]*3)
   # Wooden handle loop, black outline around the carved relief; no floating gap.
   for a,c in zip([(1.12,.55),(2.03,.60),(2.42,1.20),(2.28,2.12)],[(2.03,.60),(2.42,1.20),(2.28,2.12),(1.29,2.45)]):
    dx=c[0]-a[0];dz=c[1]-a[1];L=math.hypot(dx,dz);nx=-dz/L*.37;nz=dx/L*.37
    pp=[(a[0]+nx,a[1]+nz),(c[0]+nx,c[1]+nz),(c[0]-nx,c[1]-nz),(a[0]-nx,a[1]-nz)]
    signface(9,pp,sy+.04)
    pp=[(a[0]+nx*.70,a[1]+nz*.70),(c[0]+nx*.70,c[1]+nz*.70),(c[0]-nx*.70,c[1]-nz*.70),(a[0]-nx*.70,a[1]-nz*.70)]
    signface(16,pp,sy+.14)
   functional_veranda(9.85)

  assert (x,y)==(-7,59)
  fronts.append(np.array(t(0,20,0)[:2]))
  print('Inn authored with native plaster, timber, tankard sign, porch and two benches')
  return
 # paved entrance forecourt set at grade (floor texture), decorative step
 boxloc(-w/2-3,-d/2-2,w/2+3,d/2+8,0,.32,4,7)
 # rear, sides and front walls; stone base dado + timber/plaster top.
 x0,x1=-w/2,w/2;y0,y1=-d/2,d/2
 for a,c in [((x0,y0),(x1,y0)),((x0,y1),(x0,y0)),((x1,y0),(x1,y1)),((x1,y1),(3.8,y1)),((-3.8,y1),(x0,y1))]:
  quad(4,(*a,.32),(*c,.32),(*c,3.6),(*a,3.6))
  quad(18,(*a,3.6),(*c,3.6),(*c,h),(*a,h))
 quad(21,(3.8,y1,8.6),(-3.8,y1,8.6),(-3.8,y1,h),(3.8,y1,h))
 # Classic black, non-traversable doorway, inset behind frame.
 # Full-depth collision cap closes the former open gap. Shop point remains outside.
 d0=y1-.84;d1=y1-.06;z0=.32;z1=8.65
 sq=[(-3.82,d0),(3.82,d0),(3.82,d1),(-3.82,d1)]
 for n in range(4):
  a=sq[n];c=sq[(n+1)%4]
  b.quad(9,t(*a,z0),t(*c,z0),t(*c,z1),t(*a,z1),[door_uv]*4)
 b.quad(9,*[t(*a,z1) for a in sq],[door_uv]*4)

 for xx in (-4.05,4.05):boxloc(xx-.35,y1-.1,xx+.35,y1+.25,.32,9.1,16,16)
 boxloc(-4.4,y1-.1,4.4,y1+.25,8.65,9.25,29,29)
 # timber beam projections and cross braces, two front windows, solid sill.
 for xx in (x0+.25,x1-.25):
  boxloc(xx-.30,y1-.15,xx+.30,y1+.30,3.6,h,16,16)
 for z in (3.6,h-.35):
  boxloc(x0,y1-.12,x1,y1+.28,z,z+.5,29,29)
 for wx in (-w*.32,w*.32):
  quad(17,(wx+2.4,y1+.35,6),(wx-2.4,y1+.35,6),(wx-2.4,y1+.35,9.4),(wx+2.4,y1+.35,9.4))
  boxloc(wx-2.6,y1+.2,wx+2.6,y1+.8,5.65,6.05,16,16)
  for dx in (-2.5,0,2.5):boxloc(wx+dx-.13,y1+.25,wx+dx+.13,y1+.45,6,9.6,16,16)
 # Softly curved medieval roofs. The end-wall and tile surface share every
 # contact vertex at the wall line. Closing the overhang with an underside
 # and fascia makes the entire roof physically attached from every camera.
 xr=w/2;yr=d/2
 roof=20 if alternate else 19
 def swept_gable(along_x=False,base=h,height=None,half=None,long=None,slot=roof,lean=1.0,offset=(0,0),gables=True):
  # A and L are the actual supporting wall footprint, not the roof overhang.
  A=yr if along_x else xr; L=xr if along_x else yr
  H=height if height is not None else rise*1.14+1.3
  us=[-1,-.68,-.34,0,.34,.68,1]
  zs=[0,H*.27,H*.61,H,H*.63,H*.29,0]
  ext=1.05;over=.92
  def q(i,v):
   U=us[i]*A;V=v
   # Barely shifted crown and lightly convex/concave surfaces. Fixed eaves.
   U+=lean*.40*(1-abs(us[i]))*(.55+.45*v/L)
   z=base+zs[i]+.35*(v/L)**2*(1-abs(us[i]))
   return (V,U,z) if along_x else (U,V,z)
  def edge(i,v):
   x,y,z=q(i,v)
   if along_x:return (x,y+(ext if i==6 else -ext),z-.28)
   return (x+(ext if i==6 else -ext),y,z-.28)
  vs=[-L-over,-L,-L*.5,0,L*.5,L,L+over]
  def panel(pts,uv):
   if along_x:pts=pts[::-1];uv=uv[::-1]
   b.quad(slot,*[t(*pt) for pt in pts],uv)
  def close_strip(pts):
   # The wooden underside lies just beneath the tiles and is drawn both ways.
   zpts=[(x,y,z-.10) for x,y,z in pts]
   quad(29,*zpts);quad(29,*zpts[::-1])
  def fascia(p0,p1):
   quad(29,p0,p1,(p1[0],p1[1],p1[2]-.44),(p0[0],p0[1],p0[2]-.44))
   quad(29,p1,p0,(p0[0],p0[1],p0[2]-.44),(p1[0],p1[1],p1[2]-.44))
  for v0,v1 in zip(vs,vs[1:]):
   for i in range(6):
    pts=[q(i,v0),q(i+1,v0),q(i+1,v1),q(i,v1)]
    uv=[((us[i]+1)*A/14,(v0+L)/14),((us[i+1]+1)*A/14,(v0+L)/14),((us[i+1]+1)*A/14,(v1+L)/14),((us[i]+1)*A/14,(v1+L)/14)]
    panel(pts,uv)
    if abs(v0)>L or abs(v1)>L:close_strip(pts)
   for i in (0,6):
    e0,e1=edge(i,v0),edge(i,v1);a0,a1=q(i,v0),q(i,v1)
    pts=[e0,a0,a1,e1] if i==0 else [a0,e0,e1,a1]
    panel(pts,[(0,(v0+L)/14),(.2,(v0+L)/14),(.2,(v1+L)/14),(0,(v1+L)/14)])
    close_strip(pts);fascia(e0,e1)
  if gables:
   for side in (-1,1):
    v=side*L
    for i in range(6):
     a=q(i,v);c=q(i+1,v)
     pts=[(a[0],a[1],h),(c[0],c[1],h),c,a]
     # End-cap and roof top use the exact same a,c vertices.
     if (side>0)!=along_x:pts.reverse()
     quad(21,*pts)
     a=q(i,side*(L+over));c=q(i+1,side*(L+over));fascia(a,c)
    for i in (0,6):fascia(q(i,side*(L+over)),edge(i,side*(L+over)))
   def front_point(X,Z,side=1,depth=.26):
    return ((side*(L+depth),X,Z) if along_x else (X,side*(L+depth),Z))
   def face_poly(slot,pts,side=1,depth=.26):
    vv=[front_point(X,Z,side,depth) for X,Z in pts]
    winding=area(pts)
    if (winding>0)==(side>0 if not along_x else side<0):vv.reverse()
    for k in range(1,len(vv)-1):poly(slot,[vv[0],vv[k],vv[k+1]])
   def brace(x0,z0,x1,z1,wid=.52,side=1,depth=.31):
    dx=x1-x0;dz=z1-z0;D=math.hypot(dx,dz);nx=-dz/D*wid/2;nz=dx/D*wid/2
    face_poly(29,[(x0+nx,z0+nz),(x1+nx,z1+nz),(x1-nx,z1-nz),(x0-nx,z0-nz)],side,depth)
   for side in (-1,1):
    center=lean*.25;zc=base+H*.51
    brace(-A*.62,h+.14,center-1.4,zc,.54,side)
    brace(A*.61,h+.14,center+1.4,zc,.54,side)
    brace(-A*.68,h+.16,A*.68,h+.16,.62,side)
    brace(center-.15,zc+1.35,center+.3,base+H*.87,.55,side)
    R=min(1.72,A*.17,H*.19);rz=R*1.12
    outline=[(center+R*math.cos(k*math.tau/12),zc+rz*math.sin(k*math.tau/12)) for k in range(12)]
    face_poly(29,outline,side,.36)
    face_poly(17,[(center+(X-center)*.78,zc+(Z-zc)*.78) for X,Z in outline],side,.42)
    brace(center-.03,zc-rz*.72,center+.03,zc+rz*.72,.23,side,.48)
    brace(center-R*.71,zc,center+R*.71,zc+.04,.23,side,.48)
 def bent_spire(cx,cy,base,rad,H,slot=20,tilt=1):
  rings=[(0,rad,0,0),(.18,rad*.83,.1,0),(.42,rad*.56,.3,.09),(.65,rad*.31,.55,.13),(.84,rad*.15,.8,.2),(1,0,1.15,.25)]
  n=12
  for k in range(len(rings)-1):
   for i in range(n):
    a0=i*math.tau/n;a1=(i+1)*math.tau/n
    def pt(k,a):
     z,r,dx,dy=rings[k];return (cx+r*math.cos(a)+tilt*dx,cy+r*math.sin(a)+dy,base+H*z)
    pts=[pt(k,a0),pt(k,a1),pt(k+1,a1),pt(k+1,a0)]
    b.quad(slot,*[t(*pt) for pt in pts],[(i/n*4,k/2),((i+1)/n*4,k/2),((i+1)/n*4,(k+1)/2),(i/n*4,(k+1)/2)])
  return (cx+tilt*1.15,cy+.25,base+H)
 if shop==1:
  swept_gable(True,height=7.8,lean=-.8)
 elif shop==2:
  # Fortified guild hall, irregular stone parapet under high curved tiled crown.
  for a,c in [((-w/2,-d/2),(w/2,-d/2)),((w/2,-d/2),(w/2,d/2)),((w/2,d/2),(-w/2,d/2)),((-w/2,d/2),(-w/2,-d/2))]:
   v=np.array(c)-a; L=np.linalg.norm(v);v=v/L
   a0=t(*a,0);c0=t(*c,0);b.beam(a0[:2],c0[:2],1.35,h-1,h+.5,4,5)
   for j in range(max(1,int(L/5.5))):
    st=j*5.5;pa=np.array(a)+v*st;pc=np.array(a)+v*min(st+2.9,L)
    b.beam(t(*pa,0)[:2],t(*pc,0)[:2],1.55,h+.5,h+2.2+.65*(j%2),4,5)
  swept_gable(False,base=h,height=9,lean=-.65)
 elif shop==3:
  swept_gable(False,height=7,lean=.45)
  tx,ty=t(-5,-3,0)[:2]
  b.cyl(tx,ty,7.7,0,23.5,4,5,8)
  b.cyl(tx,ty,8.15,17.0,17.8,5,5,8)
  b.cyl(tx,ty,8.3,23.0,24.0,5,5,8)
  tip=bent_spire(-5,-3,24,10.3,17,20,1)
  u,v,z=t(*tip);b.cyl(u,v,.35,z-.2,z+1.8,16,5,6);b.cone(u,v,.92,z+1.4,z+2.9,22,6)
  for k in range(8):
   a=(k+.5)*math.pi/4;q=np.array([math.cos(a),math.sin(a)]);v=np.array([-q[1],q[0]])
   u=np.array([tx,ty])+q*7.26
   b.quad(17,(*(u-v*1.15),18.2),(*(u+v*1.15),18.2),(*(u+v*1.15),21.8),(*(u-v*1.15),21.8))
 else:
  swept_gable(False,height=rise*1.12+1.3,lean=.75 if h>15 or shop==0 else -.65)
 # gable ridge/edge has real timber trim, with front braces and side window variants.
 for xx in (-w/2+.4,w/2-.4):
  boxloc(xx-.25,y1-.1,xx+.25,y1+.35,3.6,h,29,29)
 for xx in (-w/2+.7,w/2-.7):
  boxloc(xx-.2,-d/2-.22,xx+.2,-d/2+.2,3.6,h,29,29)
 # Decorative gable framework and tall shutters; different facades by purpose.
 def trim(a,z0,c,z1,width=.55):
  dx=c-a;dz=z1-z0;L=math.hypot(dx,dz);nx=-dz/L*width/2;nz=dx/L*width/2
  quad(29,(c+nx,y1+.43,z1+nz),(a+nx,y1+.43,z0+nz),(a-nx,y1+.43,z0-nz),(c-nx,y1+.43,z1-nz))
 for wx in (-w*.32,w*.32):
  for side in (-1,1):
   xx=wx+side*3.25
   boxloc(xx-.6,y1+.18,xx+.6,y1+.65,6,9.4,29,29)
 # Three-dimensional recognizable merchandise, not generic plaque dots.
 def signpoly(points,slot=22,zbase=0.):
  # face front, no paper decal; relief has side thickness
  poly(slot,[(a,y1+.91,zbase+z) for a,z in points])
 def signboard(cx,z):
  boxloc(cx-3.9,y1+.2,cx+3.9,y1+.85,z-2.4,z+2.4,29,29)
 if shop==0:
  # General store: long market awning, post framing and supply shelves.
  for j in range(4):
   z=[11.4,10.9,9.4,7.9,7.5];a=y1+.3+j*1.5;c=a+1.5
   quad(19,(-w/2,a,z[j]),(w/2,a,z[j]),(w/2,c,z[j+1]),(-w/2,c,z[j+1]))
  for xx in (-w/2+.8,w/2-.8):
   boxloc(xx-.35,y1+5.9,xx+.35,y1+6.4,.32,7.8,29,29)
  for xx in (-13,13):
   boxloc(xx-2.9,y1+2,xx+2.9,y1+5,.32,3.1,16,26)
   for dd in (-1.5,1.5):
    boxloc(xx+dd-.7,y1+2.5,xx+dd+.7,y1+4,3.1,4.0,26,26)
  signboard(0,11.3)
  # bottle and crate silhouette
  boxloc(-2.55,y1+.87,-.35,y1+1.2,10.0,12.2,26,26)
  boxloc( .65,y1+.87,1.95,y1+1.2,10.0,12.15,22,22)
  boxloc(1.02,y1+.87,1.58,y1+1.2,12.15,12.95,22,22)
 elif shop==1:
  # Weaponsmith: massive forge chimney, anvil and a crossed-swords relief.
  cx=-w/2+4;cy=d/2-5.5
  rings=[(0,0,.32,3),(0,0,10,3),(-.6,.25,17,2.7),(-.65,.3,22,2.35),(-.85,.45,23,3.2),(-.95,.5,24,3.2)]
  def ch(r,i):
   dx,dy,z,R=r;ox,oy=[(-1,-1),(1,-1),(1,1),(-1,1)][i];return (cx+dx+R*ox,cy+dy+R*oy,z)
  for a,c in zip(rings,rings[1:]):
   for i in range(4):quad(4,ch(a,i),ch(a,(i+1)%4),ch(c,(i+1)%4),ch(c,i))
  quad(5,*[ch(rings[-1],i) for i in range(4)])
  boxloc(w/2-7,y1+1.2,w/2-2,y1+6,.32,2.6,4,5)
  boxloc(w/2-6,y1+2.3,w/2-3,y1+4.9,2.6,4.25,6,5)
  signboard(0,8.2)
  # blade diamond and crossguard rendered as chunky relief
  for sg in (-1,1):
   signpoly([(-sg*2.55,-1.55),(0,1.6),(sg*.48,1.95),(sg*2.55,-1.15),(sg*2.2,-1.8)],5,8.2)
  boxloc(-2.8,y1+.95,2.8,y1+1.15,7.25,7.7,26,26)
 elif shop==2:
  # Armour shop: stone pillars, recessed porch and large shield emblems.
  for xx in (-w/2+.85,w/2-.85):
   boxloc(xx-.9,y1-.3,xx+.9,y1+1.3,.32,14.7,4,5)
  for xx in (-w*.29,w*.29):
   z=12.0
   signpoly([(xx-2.15,2.3),(xx+2.15,2.3),(xx+1.8,-.75)],22,z)
   signpoly([(xx-2.15,2.3),(xx+1.8,-.75),(xx,-2.4)],22,z)
   signpoly([(xx-2.15,2.3),(xx,-2.4),(xx-1.8,-.75)],22,z)
   boxloc(xx-.28,y1+.96,xx+.28,y1+1.14,z-1.2,z+1.9,5,5)
  boxloc(-5.8,y1+.2,5.8,y1+1.6,9,10.1,4,5)
 elif shop==3:
  # Mage shop: rune-carved sign and moon-like gem set into the low annex.
  signboard(0,10.1)
  for j in range(8):
   a=j*math.pi/4;c=(j+1)*math.pi/4
   signpoly([(0,0),(2.05*math.cos(a),2.05*math.sin(a)),(2.05*math.cos(c),2.05*math.sin(c))],27,10.1)
  signpoly([(-.6,0),(0,1.8),(.6,0)],22,10.1);signpoly([(-.6,0),(0,-1.8),(.6,0)],22,10.1)
 elif h>15:
  # Inn: projected second floor balcony, split upper windows and dormer.
  boxloc(-w/2-.7,y1+.2,w/2+.7,y1+3.5,h-5,h-4.4,29,26)
  for xx in np.linspace(-w/2,w/2,8):
   boxloc(xx-.16,y1+3.12,xx+.16,y1+3.45,h-4.4,h-1.8,29,29)
  boxloc(-w/2-.6,y1+3.05,w/2+.6,y1+3.5,h-1.85,h-1.4,29,29)
  for xx in (-w*.26,w*.26):
   quad(17,(xx+2.2,y1+.8,h-4),(xx-2.2,y1+.8,h-4),(xx-1.9,y1+.8,h-.9),(xx+2.0,y1+.8,h-.9))
   boxloc(xx-2.5,y1+.38,xx+2.5,y1+.78,h-4.33,h-3.95,29,29)
   boxloc(xx-2.35,y1+.38,xx-2.05,y1+.85,h-4.25,h-.65,29,29)
   boxloc(xx+2.05,y1+.38,xx+2.35,y1+.85,h-4.25,h-.65,29,29)
   boxloc(xx-.16,y1+.65,xx+.16,y1+.94,h-4.05,h-.65,29,29)
  signboard(0,h-7.4)
  boxloc(-1.6,y1+.9,1.6,y1+1.2,h-9,h-6.1,26,26)
 else:
  # Guest house: small cottage, side loggia and flower box.
  boxloc(-w/2+1,y1+1,-w/2+6,y1+2.1,.5,2.2,29,26)
  for xx in np.linspace(-w/2+1.7,-w/2+5.3,4):
   tx,ty=t(xx,y1+1.5,0)[:2];b.cone(tx,ty,.45,2.0,3.0,28,5)
 # Warped upper story, deliberately asymmetric; lower doors and all path/collision
 # anchors stay fixed. Transformation in local basis for every shell and prop.
 a=math.radians(ang)
 for i in range(first_vertex,len(b.v)):
  X,Y,Z=np.array(b.v[i],float)/256;dx=X-x;dy=Y-y
  u=dx*math.cos(a)-dy*math.sin(a);v=dx*math.sin(a)+dy*math.cos(a)
  # Keep ground and approach entirely fixed; pronounced top-heavy, leaning structure.
  f=max(0,min(1.7,(Z-4.0)/max(8,h-4)))
  u=u*(1+(.003 if shop==3 else .028)*f)+leanx*f*f*.72
  v=v*(1+(.003 if shop==3 else .018)*f)+leany*f
  Z+=.018*f*u+ .012*f*v
  new=t(u,v,Z);b.v[i]=tuple(round(q*256) for q in new)
 # Rebuild welded vertex indices after in-place warp.
 b.vmap={v:i for i,v in enumerate(b.v)}
 if shop is not None:
  q=t(0,y1+6.6,8.65);shop_centers[shop]=q
 f=t(0,y1+10,0);fronts.append(np.array(f[:2]))
for h in houses:
 start=len(b.v);house(*h)
 footprint=np.array(b.v[start:],dtype=float)[:,:2]/256
 def edge_d(q,a,c):
  a,c=np.array(a,float),np.array(c,float);v=c-a;t=np.clip(((q-a)@v)/(v@v),0,1)
  return np.linalg.norm(q-a-t[:,None]*v,axis=1)
 clear=min(float(edge_d(footprint,boundary[i-1],p).min()) for i,p in enumerate(boundary))
 lakeclear=min(lake_radius(q) for q in footprint)
 print("Site clearance",h[-1],"wall centerline",round(clear,2),"lake radius",round(lakeclear,2))

# Civic square: clear central spawn and circulation, four deliberate
# raised flower islands with paired seats along the quiet edges.
for xx,yy in [(-17,-12),(17,12),(-17,12),(17,-12)]:
 b.cyl(xx,yy,2.20,0,.54,4,5,8)
 b.cyl(xx,yy,1.84,.54,.67,29,29,8)
 for qx,qy in [(-.74,0),(.74,0),(0,.70),(0,-.60)]:
  b.cone(xx+qx,yy+qy,.72,.67,2.05,28,6)
 # one bench keyed to each planting, facing the middle of the square
 X=xx;Y=yy+math.copysign(3.20,yy)
 for dx in (-1.75,1.75):b.box(X+dx-.31,Y-.38,X+dx+.31,Y+.38,.05,.80,4,5)
 b.box(X-2.25,Y-.68,X+2.25,Y+.68,.80,1.20,16,16)
 B_y=Y+math.copysign(.48,yy)
 b.box(X-2.25,B_y-.16,X+2.25,B_y+.16,1.20,2.24,29,29)
# Stone perimeter depth plus parapet and regular merlons; no billboard fences.
def battlement(a,c,h,width):
 a=np.array(a,float);c=np.array(c,float);t=c-a;L=np.linalg.norm(t);t=t/L
 b.beam(a,c,width,0,h,4,5)
 b.beam(a,c,width+.8,h,h+.75,5,5)
 for j in range(int(L/8.3)+1):
  st=j*8.3
  if st+4.0>L:break
  b.beam(a+t*st,a+t*(st+4.0),width+.2,h+.75,h+3.0,4,5)
def tower(pt,r=6.0,h=24.0,roof=False):
 x,y=pt;b.cyl(x,y,r,0,h,4,5,12);b.cyl(x,y,r+.8,h-1,h+.5,5,5,12)
 if roof:
  # High, steeply roofed gate/watch towers inspired by the reference.
  b.cyl(x,y,r*.84,h+.5,h+3.15,4,5,10)
  b.cyl(x,y,r+.30,h+2.9,h+3.48,5,5,10)
  b.cone(x,y,r+.55,h+3.48,h+12.6,19,12)
  return
 for j in range(8):
  a=2*math.pi*j/8;xx=x+(r-.3)*math.cos(a);yy=y+(r-.3)*math.sin(a)
  b.box(xx-1.05,yy-1.05,xx+1.05,yy+1.05,h+.5,h+3.6,4,5)
for i,pt in enumerate(boundary):
 if i not in (3,7):battlement(boundary[i-1],pt,16.5,3.4)
for i in (0,4,8,10,12,14):tower(boundary[i],5.6,22,roof=i in (4,8,10,14))
# Gatehouses flank the genuine existing passages; arch opening is unobstructed.
for i,high,r in [(3,21,4.3),(7,22,5.1)]:
 a=np.array(boundary[i-1]);c=np.array(boundary[i]);t=(c-a)/np.linalg.norm(c-a)
 outward=np.array([t[1],-t[0]])
 tower(a-t*(r*.55)+outward*1.0,r,high);tower(c+t*(r*.55)+outward*1.0,r,high)
 # One coherent gatehouse with deep stone arch and solid jambs.
 centre=(a+c)/2.0; L=np.linalg.norm(c-a);half=min(7.2,L/2-.8)
 depth=4.6;d=outward*depth
 def local(xx,yy,z):
  p=centre+t*xx+outward*yy
  return (*p,z)
 for sign in (-1,1):
  x0=sign*half;x1=sign*(L/2+2.6)
  b.prism([local(x0,-depth,0)[:2],local(x1,-depth,0)[:2],local(x1,depth,0)[:2],local(x0,depth,0)[:2]],0,high-2.2,4,5)
 for k in range(16):
  q0=math.pi*k/16;q1=math.pi*(k+1)/16
  x0=half*math.cos(q0);x1=half*math.cos(q1)
  z0=8.2+5.9*math.sin(q0);z1=8.2+5.9*math.sin(q1)
  for sg in (-1,1):
   q=[local(x0,sg*depth,z0),local(x1,sg*depth,z1),local(x1,sg*depth,high-2.2),local(x0,sg*depth,high-2.2)]
   if sg<0:q.reverse()
   b.quad(25,*q)
   rr=sg*(depth+.28)
   q=[local(x0,rr,z0),local(x1,rr,z1),local(x1,rr,z1+1.15),local(x0,rr,z0+1.15)]
   if sg<0:q.reverse()
   b.quad(25,*q)
  b.quad(25,local(x0,-depth,z0),local(x1,-depth,z1),local(x1,depth,z1),local(x0,depth,z0))
 b.beam(a,c,2*depth+.7,high-2.2,high-1.45,25,25)
 for u in np.linspace(-L/2,L/2,6):
  b.beam(local(u-1,-depth,0)[:2],local(u+1,-depth,0)[:2],1.4,high-1.45,high+1.1,25,25)
 # A continuous causeway visible through the genuine doorway. Orient its
 # top upward regardless of gate's reversed local frame, and raise the
 # exterior deck above the decorative terrain ring, never altering exits.
 tex(13,'KZPAVING',F['NOHEIGHT']|F['NOLINE']|F['FLOORTEX']|F['NOSHADOW'])
 for z0,z1,yy0,yy1 in [(1.68375,1.68,0,5),(1.68,2.35,5,10),(2.35,2.35,10,24),(2.35,2.35,24,37)]:
  q=[local(-5.8,yy0,z0),local(5.8,yy0,z0),local(5.8,yy1,z1),local(-5.8,yy1,z1)]
  if area([r[:2] for r in q])<0:q.reverse()
  b.quad(13,*q,[(float((np.array(r[:2])-centre)@outward)/12,float((np.array(r[:2])-centre)@t)/12) for r in q])
 # Extend the same oriented paving from the existing inner road over the gate threshold.
 for ya,yb in [(-10,-7),(-7,-4),(-4,-1),(-1,0)]:
  pts=[]
  for sg,Y in [(-1.,ya),(1.,ya),(1.,yb),(-1.,yb)]:
   X=sg*(5.+.8*max(0.,1.+Y/7.))
   px,py,_=local(X,Y,0);pts.append((px,py,(1.68375 if Y==0 else zground(px,py)+.09)))
  if area([r[:2] for r in pts])<0:pts.reverse()
  b.quad(13,*pts,[(float((np.array(r[:2])-centre)@outward)/12,float((np.array(r[:2])-centre)@t)/12) for r in pts])
 if i==7:
  # Stone bridge frame follows the road all the way to the castle door.
  for sg in (-1,1):
   a0=local(sg*5.7,6,0)[:2];a1=local(sg*5.7,23.8,0)[:2]
   b.beam(a0,a1,.75,.25,3.2,25,25)
   b.beam(a0,a1,1.05,3.2,3.5,25,25)
  b.prism([local(-5.8,5,0)[:2],local(5.8,5,0)[:2],local(5.8,23.8,0)[:2],local(-5.8,23.8,0)[:2]],-.5,1.4,25,25)
 # Portal silhouettes behind the actual linked gate, built with closed
 # geometry and NOHEIGHT so the original map exits remain authoritative.
 def mass(x0,y0,x1,y1,z0,z1,slot=25):
  b.prism([local(x0,y0,0)[:2],local(x1,y0,0)[:2],local(x1,y1,0)[:2],local(x0,y1,0)[:2]],z0,z1,slot,slot)
 def vtower(X,Y,r,h):
  xx,yy,_=local(X,Y,0);b.cyl(xx,yy,r,0,h,25,25,12)
  b.cyl(xx,yy,r+.40,h-.60,h+.20,25,25,12)
  b.cone(xx,yy,r+.66,h+.20,h+8.6,19,12)
 if i==7:
  # Castle behind the gate: central keep, wings, tall roofed turrets,
  # battlements and dark openings. Entire building is real 3D architecture.
  mass(-16,24,16,39,0,31)
  mass(-10,31,10,45,0,42)
  mass(-10,23.6,10,25,28,32)
  for X in (-16.,16.):vtower(X,33,5.7,38)
  for X in (-7.4,7.4):vtower(X,41,4.6,44)
  for X in np.linspace(-13,13,6):mass(X-1.15,23.8,X+1.15,27,31,34)
  # Gate face has a grounded black arched opening, not a floating image.
  for A,C in zip(np.linspace(0,math.pi,11),np.linspace(0,math.pi,11)[1:]):
   x0=4.8*math.cos(A);x1=4.8*math.cos(C)
   z0=8.5+4.2*math.sin(A);z1=8.5+4.2*math.sin(C)
   pts=[local(x0,23.55,1.2),local(x1,23.55,1.2),local(x1,23.55,z1),local(x0,23.55,z0)]
   b.quad(9,*pts,[door_uv]*4);b.quad(9,*pts[::-1],[door_uv]*4)
   mass(x0-.35,23.4,x0+.35,24.1,z0,z0+.75,25)
  # Deep lancet windows over the solid castle walls.
  for X in (-11,-5,5,11):
   for H in (15.5,24.):
    pts=[local(X-.62,23.93,H),local(X+.62,23.93,H),local(X+.62,23.93,H+2.7),local(X,23.93,H+3.6),local(X-.62,23.93,H+2.7)]
    for j in range(1,4):
     v=[pts[k] for k in (0,j,j+1)];b.tri(9,v,[door_uv]*3);b.tri(9,v[::-1],[door_uv]*3)
  # Real flags visible above gatehouse and keep.
  for X in (-8,8):
   mass(X-.20,25,X+.20,25.4,33,42)
   b.quad(22,local(X,24.8,40),local(X+4,24.8,39),local(X+4,24.8,35),local(X,24.8,36))
 else:
  # Arena portal: stone stadium behind it, open arcade silhouette and
  # a readable front-facing emblem above the original real entry.
  A=16.5;B0=13.8;cy=24
  ring=[(A*math.cos(k*math.tau/12),cy+B0*math.sin(k*math.tau/12)) for k in range(12)]
  for j,(x0,y0) in enumerate(ring):
   x1,y1=ring[(j+1)%len(ring)]
   p0=local(x0,y0,0)[:2];p1=local(x1,y1,0)[:2]
   b.beam(p0,p1,2.3,16,23,25,25)
   b.cyl(*p0,1.9,0,18,25,25,7)
   # Genuine arches and solid plinth give the stadium a recognizable facade.
   b.beam(p0,p1,2.6,0,4.1,25,25)
   p0,p1=np.asarray(p0,float),np.asarray(p1,float)
   v=p1-p0;L=np.linalg.norm(v);u=v/L;n=np.array([-u[1],u[0]])*1.12
   for k in range(5):
    t0=k/5;t1=(k+1)/5;za=10.2+4.1*math.sin(math.pi*t0);zb=10.2+4.1*math.sin(math.pi*t1)
    p_start=p0+v*t0;p_end=p0+v*t1
    for sg in (-1,1):
     pp=[(*(p_start+n*sg),za),(*(p_end+n*sg),zb),(*(p_end+n*sg),16.2),(*(p_start+n*sg),16.2)]
     b.quad(25,*pp)
    b.quad(25,(*(p_start-n),za),(*(p_end-n),zb),(*(p_end+n),zb),(*(p_start+n),za))
   # upper red flags evoke the original arena's martial character.
   if j%3==0:
    b.beam(p0,p1,2.8,22.8,24.4,25,25)
  arena_sign_faces.append([local(-5.1,-depth-.66,15.35),local(5.1,-depth-.66,15.35),
                           local(5.1,-depth-.66,19.15),local(-5.1,-depth-.66,19.15)])
  # Gold/stone sign surround rendered as an attached actual panel.
  mass(-5.45,-depth-.56,5.45,-depth-.12,15.0,19.48,25)
  for X in (-8.7,8.7):
   b.quad(22,local(X-1.7,-depth-.62,7.0),local(X+1.7,-depth-.62,7.0),local(X+1.7,-depth-.62,15.0),local(X-1.7,-depth-.62,15.0))
# Trees on the lawn/exterior, with trunks, layered foliage and variable sizes.
# Stylized native geometry: twisted tapered trunks with bark ink and
# asymmetrical layered crowns, not primitives repeated at every site.
def stylized_trunk(x,y,z,S,lean):
 rings=[]
 for H,R,shift in ((0,.77,0),(2.9,.55,.55),(6.2,.35,1.)):
  ring=[]
  for k in range(6):
   a=k*math.tau/6;rr=R*(1+.10*math.sin(k*2.1+x*.13))
   ring.append((x+S*(lean*shift+rr*math.cos(a)),y+S*(.24*shift+rr*math.sin(a)),z+H*S))
  rings.append(ring)
 for j in range(2):
  for k in range(6):
   q=[rings[j][k],rings[j][(k+1)%6],rings[j+1][(k+1)%6],rings[j+1][k]]
   b.quad(29,*q,[(k/6,j/2),((k+1)/6,j/2),((k+1)/6,(j+1)/2),(k/6,(j+1)/2)])
def crown(x,y,z,R,H,seed,slot,lean,n=8,cap=True):
 # A scalloped lower lip and angular, leaning upper ring. Eight vertices
 # per ring keep all vegetation inexpensive in the original engine.
 low=[];up=[]
 for k in range(n):
  a=k*math.tau/n;f=1+.18*math.sin(k*2.4+seed)+.09*math.cos(k*1.7+seed)
  low.append((x+R*f*math.cos(a),y+R*f*math.sin(a),z+H*.12*math.sin(k*2.1+seed)))
  up.append((x+lean+R*.57*f*math.cos(a+.17),y+R*.57*f*math.sin(a+.17),z+H*.55+.13*H*math.sin(k+seed)))
 top=(x+lean*1.5,y+R*.13,z+H)
 for k in range(n):
  nxt=(k+1)%n
  b.quad(slot,low[k],low[nxt],up[nxt],up[k],[(k/n,1),(nxt/n if nxt else 1.,1),(nxt/n if nxt else 1.,.44),(k/n,.44)])
  b.tri(slot,[up[k],up[nxt],top],[(k/n,.44),(nxt/n if nxt else 1.,.44),((k+.5)/n,.04)])
  if cap:b.tri(slot,[low[nxt],low[k],(x,y,z-.28)],[(1.,.98),(0.,.98),(.5,.7)])
def tree(x,y,scale=1):
 z=zground(x,y);seed=x*.41+y*.19;lean=.70*math.sin(seed)
 stylized_trunk(x,y,z,scale,lean)
 crown(x+lean*.6*scale,y,z+3.5*scale,3.45*scale,5.4*scale,seed,15,lean*.85*scale)
 crown(x+lean*scale,y+.25*scale,z+7.2*scale,2.55*scale,6.1*scale,seed+1.4,15,lean*.76*scale)
def broadleaf(x,y,scale):
 z=zground(x,y);seed=x*.31+y*.29;lean=.95*math.sin(seed)
 stylized_trunk(x,y,z,scale,lean)
 for ox,oy,h,r,hh in [(-1.7,.3,5.5,3.15,3.4),(1.6,.8,6.3,3.25,3.7),(lean,-.8,8.0,3.7,4.1)]:
  crown(x+ox*scale,y+oy*scale,z+h*scale,r*scale,hh*scale,seed+ox,28,lean*.4*scale)
for x,y,s in [(-75,50,1.1),(-72,70,.8),(-18,80,1.1),(-69,-8,.9),(-48,-66,1.2),(-23,-34,.8),(17,-24,.8),(73,31,1),(73,-9,1.05),(34,80,.9),(-80,14,.85),(-35,81,.8),(-30,40,.85),(-69,45,.85),(-78,-48,1.0),(98,57,.9)]:(broadleaf if int(x+y)%3==0 else tree)(x,y,s)
# Designed green pockets: low scalloped hedges and clustered shrubs mark
# quiet areas away from merchant entrances and the central movement aisle.
# Each patch has one clear edge towards the neighboring street; no props
# are scattered arbitrarily down the roads.
def park_shrub(x,y,size,seed):
 Z=zground(x,y)
 crown(x,y,Z+.12,size,1.15*size,seed,28,.17*size,n=6,cap=False)
# West garden between the retail plots; northern inn-side garden; southern
# green courtyard against the wall and a grove by the eastern farm.
for x,y,sz in [(-58,-3,1.65),(-61,1,1.45),(-65,4,1.72),
               (-26,73,1.5),(-22,77,1.32),
               (8,-68,1.42),(12,-71,1.35),
               (71,34,1.45),(74,36,1.3)]:
 park_shrub(x,y,sz,x*.15+y*.21)
# A short garden rest area near the lake, with a native wooden bench:
# placed beside, not across, the footpath.
bx,by=-35,43;zz=zground(bx,by)
for dy in (-1.65,1.65):b.box(bx-.42,by+dy-.32,bx+.42,by+dy+.32,zz,zz+.76,4,5)
b.box(bx-.80,by-2.2,bx+.80,by+2.2,zz+.76,zz+1.06,16,16)
b.box(bx+.53,by-2.2,bx+.82,by+2.2,zz+1.06,zz+2.0,16,16)
# Inn-side quiet nook: a garden bench and two raised flower beds,
# set back from the dock approach and the recruitment signposts.
def garden_box(x,y,w,d):
 z=zground(x,y)
 b.box(x-w/2,y-d/2,x+w/2,y+d/2,z-.06,z+.50,4,5)
 b.box(x-w/2-.10,y-d/2-.10,x+w/2+.10,y+d/2+.10,z+.50,z+.72,4,5)
 for dx in (-w*.23,w*.23):
  crown(x+dx,y,z+.80,d*.39,d*.58,x+y+dx,28,.06,n=6,cap=False)
garden_box(-32,38,4.4,2.25)
garden_box(-37,40,3.2,2.20)
# Retail garden at the side of the general store/armor block, aligned
# with the commercial walkway rather than scattered along it.
garden_box(1,-40,4.6,2.0)
garden_box(6,-40,3.5,2.0)
# A real small farm: direct soil in the ground mesh, a rustic storehouse
# at the back, a working handcart and tools. No raised flowerbed boxes.
farmland=[(47,-10),(49,-12),(67,-12),(70,-9),(70,11),(68,13),(48,13),(46,10),(46,-8)]
soil_ids=set()
def farm_leaf(X,Y,Z,a,R,H,w):
 vx,vy=math.cos(a),math.sin(a);nx,ny=-vy,vx
 p=(X,Y,Z);q=(X+vx*R*.52+nx*w,Y+vy*R*.52+ny*w,Z+H*.76)
 c=(X+vx*R*.60,Y+vy*R*.60,Z+H);r=(X+vx*R*.52-nx*w,Y+vy*R*.52-ny*w,Z+H*.76)
 tip=(X+vx*R,Y+vy*R,Z+H*.38)
 for pts in ((p,q,tip),(p,tip,r)):
  uv=[(.12,.91),(.50,.16),(.88,.66)]
  # Camera is always above the ground; omit invisible leaf underside
  # while keeping the exact same upper silhouette, ink and foliage texture.
  if area([p[:2] for p in pts])<0:pts=pts[::-1];uv=uv[::-1]
  b.tri(28,pts,uv)
# Four substantial crop rows, a fifth left fallow for visibly worked soil.
# Spacing is wide enough to walk between them, crops stay purely decorative.
for k,X in enumerate((49.1,53.5,57.8,62.1)):
 for j,Y in enumerate((-8.2,-4.4,-.6,3.2,7.0,10.7)):
  Z=zground(X,Y)+.05
  if k in (0,2):
   crown(X,Y,Z+.09,.69,1.14,j*.8+k,28,.05,n=5,cap=False)
   for m in range(3):farm_leaf(X,Y,Z,m*math.tau/3+j*.27,1.40,.84,.48)
  elif k==1:
   b.cyl(X,Y,.10,Z,2.65,29,29,5)
   for m,a in enumerate((.2,2.45,4.6)):farm_leaf(X,Y,.62+m*.52,a+j*.22,.96,.72,.23)
  else:
   for m in range(3):farm_leaf(X,Y,Z,m*math.tau/3+j*.4,.93,1.28-.11*(m%2),.27)
# Simple, intentional split-rail enclosure, open along the street and at
# the workyard entrance. No fence crosses public roads or the gates.
def farm_rail(a,c):
 for h in (.48,1.20):b.beam(a,c,.20,h-.15,h+.15,16,16)
def farm_post(X,Y):
 b.box(X-.23,Y-.23,X+.23,Y+.23,0,1.75,16,16)
 b.cone(X,Y,.34,1.75,2.02,29,4)
for X,Y in ((47,-12.6),(54,-12.6),(62,-12.6),(70.6,-10),(70.6,0),(70.6,10.5),(47,13.6),(53,13.6),(63,13.6),(70.6,13.6)):
 farm_post(X,Y)
for a,c in [((47,-12.6),(54,-12.6)),((54,-12.6),(62,-12.6)),((62,-12.6),(70.6,-10)),((70.6,-10),(70.6,0)),((70.6,0),(70.6,10.5)),((70.6,10.5),(70.6,13.6)),((47,13.6),(53,13.6)),((63,13.6),(70.6,13.6))]:
 farm_rail(a,c)
# Native cartoony farm materials: sample the same approved smith oak
# and steel atlas, with an opaque dark backing and an inset front face.
farm_ink=(3.5/256,3.5/256)
def farm_panel(pts,kind='wood',edge=.085):
 ps=np.array(pts,float);centre=ps.mean(axis=0)
 n=np.cross(ps[1]-ps[0],ps[2]-ps[0]);n/=np.linalg.norm(n)
 # A black edge of real world thickness, independent of distance/texture.
 spans=[np.linalg.norm(ps[(i+1)%4]-ps[i]) for i in range(4)]
 f=min(.26,max(.025,edge/max(.18,min(spans))));inner=centre+(ps-centre)*(1-2*f)+n*.018
 b.quad(3,*[tuple(p) for p in ps],[farm_ink]*4)
 if kind=='steel':uv=[(.52,.52),(.72,.52),(.72,.72),(.52,.72)]
 elif kind=='floor':uv=[(.52,.03),(.97,.03),(.97,.47),(.52,.47)]
 else:uv=[(.03,.03),(.47,.03),(.47,.47),(.03,.47)]
 b.quad(3,*[tuple(p) for p in inner],uv)
def farm_box(x0,y0,x1,y1,z0,z1,kind='wood',edge=.065,solid=True):
 # Keep exact previous solid collision; visible surfaces sit just outside it.
 if solid:b.box(x0,y0,x1,y1,z0,z1,16,16)
 E=.019
 farm_panel([(x0-E,y1,z0),(x0-E,y0,z0),(x0-E,y0,z1),(x0-E,y1,z1)],kind,edge)
 farm_panel([(x1+E,y0,z0),(x1+E,y1,z0),(x1+E,y1,z1),(x1+E,y0,z1)],kind,edge)
 farm_panel([(x0,y0-E,z0),(x1,y0-E,z0),(x1,y0-E,z1),(x0,y0-E,z1)],kind,edge)
 farm_panel([(x1,y1+E,z0),(x0,y1+E,z0),(x0,y1+E,z1),(x1,y1+E,z1)],kind,edge)
 farm_panel([(x0,y0,z1+E),(x1,y0,z1+E),(x1,y1,z1+E),(x0,y1,z1+E)],kind,edge)
def farm_line(A,C,r=.09):
 A=np.array(A,float);C=np.array(C,float);v=C-A;v/=np.linalg.norm(v)
 ref=np.array([0.,0.,1.]) if abs(v[2])<.85 else np.array([1.,0.,0.])
 q=np.cross(v,ref);q=q/np.linalg.norm(q)*r;u=np.cross(v,q)
 ring=[q,u,-q,-u]
 for j in range(4):
  k=(j+1)%4;b.quad(3,tuple(A+ring[j]),tuple(C+ring[j]),tuple(C+ring[k]),tuple(A+ring[k]),[farm_ink]*4)
# Farm storehouse. Wooden plank walls, substantial stone footings and one
# slightly uneven gable; its closed door faces the working yard and avenue.
X0,X1,Y0,Y1=61.5,70.1,17.0,28.0;H=6.8;R=(Y0+Y1)*.5+.40
b.box(X0-.40,Y0-.40,X1+.40,Y1+.40,0,.46,4,5)
b.box(X0,Y0,X1,Y1,.46,H,16,16)
# Upright overlapping timber boards, heavy inked joints around every panel,
# darker and less saturated than breakable crates.
for j in range(7):
 a=Y0+(Y1-Y0)*j/7;c=Y0+(Y1-Y0)*(j+1)/7
 farm_panel([(X0-.022,c,.46),(X0-.022,a,.46),(X0-.022,a,H),(X0-.022,c,H)],edge=.065)
 farm_panel([(X1+.022,a,.46),(X1+.022,c,.46),(X1+.022,c,H),(X1+.022,a,H)],edge=.065)
for j in range(6):
 a=X0+(X1-X0)*j/6;c=X0+(X1-X0)*(j+1)/6
 farm_panel([(a,Y0-.022,.46),(c,Y0-.022,.46),(c,Y0-.022,H),(a,Y0-.022,H)],edge=.065)
 farm_panel([(c,Y1+.022,.46),(a,Y1+.022,.46),(a,Y1+.022,H),(c,Y1+.022,H)],edge=.065)
for X in (X0-.14,X1+.14):
 for Y in (Y0-.14,Y1+.14):farm_line((X,Y,.44),(X,Y,H+.01),.13)
for X in (X0-.15,X1-.10):
 for Y in (Y0-.12,Y1-.15):b.box(X-.13,Y-.13,X+.16,Y+.15,.46,H+.12,29,29)
# West and east gables connect directly to both roof slopes.
for X in (X0,X1):
 q=[(X,Y0,H),(X,Y1,H),(X,R,H+3.0)]
 b.tri(16,q,[(0,.99),(1,.99),(.5,.05)]);b.tri(16,q[::-1],[(.5,.05),(1,.99),(0,.99)])
for xlow,xhigh in ((X0-.65,X1+.65),):
 b.quad(19,(xlow,Y0-.63,H-.14),(xhigh,Y0-.63,H-.14),(xhigh,R,H+3.16),(xlow,R,H+3.16),[(0,0),(1,0),(1,1),(0,1)])
 b.quad(19,(xlow,R,H+3.16),(xhigh,R,H+3.16),(xhigh,Y1+.66,H-.14),(xlow,Y1+.66,H-.14),[(0,0),(1,0),(1,1),(0,1)])
# Bold brown-black roof edges and connected fascia.
for X in (X0-.65,X1+.65):
 for Y in (Y0-.63,Y1+.66):farm_line((X,Y,H-.14),(X,R,H+3.16),.11)
for Y in (Y0-.63,Y1+.66):farm_line((X0-.65,Y,H-.14),(X1+.65,Y,H-.14),.11)
farm_line((X0-.65,R,H+3.16),(X1+.65,R,H+3.16),.085)
# Broad timber door with frame and diagonal brace; no fake enterable hole.
D=22.1
farm_panel([(X0-.075,D+1.52,.46),(X0-.075,D-1.52,.46),(X0-.075,D-1.52,4.25),(X0-.075,D+1.52,4.25)],edge=.14)
for Y in (D-.75,D,D+.75):farm_line((X0-.10,Y,.65),(X0-.10,Y,4.15),.041)
for Y in (D-1.60,D+1.60):farm_box(X0-.21,Y-.14,X0+.10,Y+.14,.44,4.43,edge=.047,solid=False)
for Z in (.55,2.0,4.22):farm_box(X0-.24,D-1.65,X0-.09,D+1.65,Z,Z+.19,edge=.035,solid=False)
b.quad(16,(X0-.255,D-1.40,.68),(X0-.255,D-1.40,1.06),(X0-.255,D+1.40,3.90),(X0-.255,D+1.40,3.52))
b.box(X0-.38,D+.94,X0-.19,D+1.22,2.03,2.36,4,5)
# A real small shaded window in the side wall; separate thick timber frame.
b.quad(17,(64.0,Y0-.05,3.06),(67.0,Y0-.05,3.06),(67.0,Y0-.05,4.87),(64.0,Y0-.05,4.87))
for X in (63.8,67.2):b.box(X-.14,Y0-.20,X+.14,Y0+.06,2.9,5.02,29,29)
for Z in (2.88,4.86):b.box(63.66,Y0-.20,67.34,Y0+.06,Z,Z+.17,29,29)
# Farm cart, box with planked walls, two visible solid spoked wheels,
# axle and handles, muted wood distinct from breakable golden crates.
cx,cy=53.5,17.0
farm_box(cx-1.37,cy-2.2,cx+1.37,cy+1.8,1.06,1.34,'floor',.07)
for X in (cx-1.37,cx+1.13):farm_box(X,cy-2.20,X+.24,cy+1.80,1.34,2.45,edge=.075)
for Y in (cy-2.2,cy+1.57):farm_box(cx-1.13,Y,cx+1.13,Y+.23,1.34,2.45,edge=.075)
for X in (cx-.72,cx+.72):farm_box(X-.13,cy-3.8,X+.13,cy-2.12,.79,1.08,edge=.04,solid=False)
b.box(cx-1.58,cy-.16,cx+1.58,cy+.16,.94,1.18,29,29)
for sg in (-1,1):
 X=cx+sg*1.52;Z=1.02
 def wheel(r,a,dx=0):return (X+dx,cy+r*math.cos(a),Z+r*math.sin(a))
 for j in range(10):
  a=j*math.tau/10;c=(j+1)*math.tau/10
  b.quad(3,wheel(1.08,a,sg*.13),wheel(1.08,c,sg*.13),wheel(.77,c,sg*.13),wheel(.77,a,sg*.13),[farm_ink]*4)
  b.quad(3,wheel(1.0,a,sg*.15),wheel(1.0,c,sg*.15),wheel(.84,c,sg*.15),wheel(.84,a,sg*.15),[(.07,.08),(.43,.08),(.43,.43),(.07,.43)])
  b.quad(3,wheel(1.08,a,sg*.13),wheel(1.08,a,-sg*.13),wheel(1.08,c,-sg*.13),wheel(1.08,c,sg*.13),[farm_ink]*4)
  b.quad(29,wheel(.77,a,-sg*.13),wheel(.77,c,-sg*.13),wheel(1.08,c,-sg*.13),wheel(1.08,a,-sg*.13))
 for j in range(4):
  a=j*math.tau/4;d=.12
  b.quad(16,wheel(.10,a-d,sg*.14),wheel(.83,a-d,sg*.14),wheel(.83,a+d,sg*.14),wheel(.10,a+d,sg*.14))
 b.box(X-.20,cy-.18,X+.20,cy+.18,Z-.18,Z+.18,16,16)
# Spade, hoe and rake leaning against a rack on the near side of the shed.
# Handle is a true 3D hexagonal timber rod; tool heads have thick contours.
def farm_rod(A,C,r,s=29):
 A=np.array(A,float);C=np.array(C,float);v=C-A;v/=np.linalg.norm(v)
 v1=np.cross(v,[0.,1.,0.]);v1/=np.linalg.norm(v1);v2=np.cross(v,v1)
 for j in range(6):
  a=j*math.tau/6;c=(j+1)*math.tau/6
  e=r*(v1*math.cos(a)+v2*math.sin(a));f=r*(v1*math.cos(c)+v2*math.sin(c))
  farm_panel([tuple(A+e),tuple(A+f),tuple(C+f),tuple(C+e)],edge=.035)
for j,Y in enumerate((18.4,19.55,20.7)):
 farm_rod((60.15,Y,.65),(61.3,Y,3.9),.115)
 # metal tool heads use a muted grey native stone sample, with geometry
 # that reads as separate spade, hoe and rake silhouettes in the engine.
 farm_box(59.93,Y-(.36 if j!=1 else .49),60.26,Y+(.36 if j!=1 else .49),.22,.88 if j==0 else .48,'steel',.06,False)
 if j==2:
  for q in (-.29,0,.29):farm_box(59.78,Y+q-.055,59.97,Y+q+.055,.05,.34,'steel',.025,False)
# Native castle plank artwork, individual irregular boards and dark seams.
# Solid platform collision and attached drawn planks using smith atlas.
b.box(-51,47,-45,60,-.55,.36,16,26)
for j in range(12):
 Y=47+j*1.08
 xa=-51+.13*math.sin(j*2.1);xb=-45+.13*math.cos(j*1.7)
 pts=[(xa,Y,.40),(xb,Y+.035,.40),(xb,Y+1.025,.40),(xa,Y+1.04,.40)]
 b.quad(3,*pts,[(.52,.02),(.98,.02),(.98,.11),(.52,.11)])
 for X in (xa+.23,xb-.23):
  b.quad(3,(X-.075,Y+.18,.411),(X+.075,Y+.18,.411),(X+.075,Y+.33,.411),(X-.075,Y+.33,.411),[(.014,.014)]*4)
for X in (-51,-45):
 for Y in (48,53,58):
  b.cyl(X,Y,.41,-4,.92,16,16,6)
# Sparse rock groupings and shrubs frame the far bank, not the dock or inn.
for k in (9,13,18,23,27):
 a=k*math.tau/40;X,Y=lake_xy(1.25,a);Z=zground(X,Y)
 b.cyl(X,Y,1.25,Z-.12,Z+.75,7,7,7)
 b.cyl(X+.9,Y+.5,.75,Z-.08,Z+.54,7,7,6)
 if k in (9,18,27):crown(X-1.3,Y+.5,Z+.20,1.35,1.65,a,28,.1,n=6,cap=False)
# Reed clusters and low rounded stones at the water's edge, no collision.
for k in (2,5,8,12,15,18,22,26,30,34,38):
 a=k*2*math.pi/40;x,y=lake_xy(1.04,a)
 z=zground(x,y)
 for j in range(3):
  b.cone(x+(j-1)*.58,y+.34*(j%2),.31,z,z+1.7+.45*(j%2),28,5)
 if k in (2,8,12,15,22,34):
  b.cyl(x+1.1,y,.92,z,z+.55,7,7,6)
  if k in (8,12,15):b.cyl(x+2.,y+.6,1.43,z-.15,z+1.05,7,7,7)
# Connect footpaths with main plaza/paving and gates through a triangulated ground mesh.
def inside(pt,poly):
 x,y=pt;flag=False
 for i,(a,c) in enumerate(poly):
  q,r=poly[(i+1)%len(poly)]
  if (c>y)!=(r>y) and x<(q-a)*(y-c)/(r-c)+a:flag=not flag
 return flag
def distseg(p,a,c):
 a=np.asarray(a);c=np.asarray(c);v=c-a;t=np.clip(np.dot(p-a,v)/np.dot(v,v),0,1);return np.linalg.norm(p-(a+t*v))
# Linear alternative: two axial streets and short merchant cross streets.
# Preserve original shops, spawn and both engine exits; no radial spokes.
paths=[]
def path(*nodes):
 nodes=list(map(lambda q:np.asarray(q,float),nodes))
 paths.extend(zip(nodes[:-1],nodes[1:]))
# Main north/south street links general store and inn, via the civic square.
path((-8,-42.9),(-8,-29),(-8,0),(-8,21),(-7,39))
# Retail cross-streets lead to the existing two west-facing forecourts.
path((-8,-12.4),(-45.1,-12.4))
path((-8,15),(-43.9,15))
# South retail street ends at the armour display.
path((-8,-29),(30,-29))
# Straight eastern avenues reach original angled gate spans only at the end.
a,c=np.array(boundary[2]),np.array(boundary[3]);v=(c-a)/np.linalg.norm(c-a);mid=(a+c)/2;normal=np.array([v[1],-v[0]])
path((18,0),(39,0),(39,-23),mid-normal*14,mid)
a,c=np.array(boundary[6]),np.array(boundary[7]);v=(c-a)/np.linalg.norm(c-a);mid=(a+c)/2;normal=np.array([v[1],-v[0]])
path((39,0),(39,46),mid-normal*14,mid)
# Quiet narrow garden/lake promenade, not a major arterial road.
path((-8,29),(-30,29),(-48,47))
def pathwidth(k):return 2.45 if k>=len(paths)-2 else 5.0
# Gravel workyard lane connects the public avenue to the shed's actual door.
farm_lane=[(39,19.8),(47,19.8),(52,20.1),(61.50,20.1),(61.50,24.0),(52,24.0),(47,23.3),(39,23.3)]
def groundslot(p):
 if abs(p[0])<22 and abs(p[1])<17:return 27
 # Main streets and the narrow footpath use the same hand-painted setts.
 # The lake path is intentionally half the width of major streets.
 if any(distseg(p,a,c)<pathwidth(k) for k,(a,c) in enumerate(paths)):return 10
 if any(distseg(p,a,c)<pathwidth(k)+.70 for k,(a,c) in enumerate(paths)):return 7
 if inside(p,farm_lane):return 7
 if inside(p,farmland):return 12
 if lake_radius(p)<1.23:return 12
 return 8
points=[]
# boundary subdivided (with exact gate points), triangulation grid and lake rings
for i,a in enumerate(boundary):
 c=np.array(boundary[(i+1)%len(boundary)]);a=np.array(a)
 for j in range(max(1,int(np.linalg.norm(c-a)/5))):points.append(tuple(a+(c-a)*j/max(1,int(np.linalg.norm(c-a)/5))))
for x in range(-95,101,6):
 for y in range(-88,107,6):
  if inside((x,y),boundary) and lake_radius((x,y))>=1.23:points.append((x,y))
for r in (1.23,1.34):
 for k in range(40):
  a=k*2*math.pi/40;points.append(tuple(lake_xy(r,a)))
for q in np.linspace(-22,22,23):
 points.extend([(q,-17),(q,17)])
for q in np.linspace(-17,17,18):
 points.extend([(-22,q),(22,q)])
for k,(a,c) in enumerate(paths):
 v=c-a;L=np.linalg.norm(v);n=np.array([-v[1],v[0]])/L
 for i in range(max(1,int(L/3))+1):
  for side in (-1,1):
   for width in (pathwidth(k),pathwidth(k)+.70):
    q=a+v*i/max(1,int(L/3))+n*width*side
    if inside(q,boundary) and lake_radius(q)>=1.23:points.append(tuple(q))
# Weld farm boundary into the actual terrain triangulation; no raised
# overlay or separate rectangular boxes. Every small patch shares vertices.
for poly in (farmland,farm_lane):
 for i,A in enumerate(poly):
  C=np.array(poly[(i+1)%len(poly)],float);A=np.array(A,float)
  n=max(1,int(np.linalg.norm(C-A)/2.0))
  for j in range(n+1):points.append(tuple(A+(C-A)*j/n))
points=np.unique(np.round(points,4),axis=0)
tri=Delaunay(points)
def permitted(p):
 if inside(p,boundary):return True
 return min(distseg(p,np.array(a),np.array(boundary[(i+1)%16])) for i,a in enumerate(boundary))<.04
for ids in tri.simplices:
 p=points[ids];mid=p.mean(0)
 if not permitted(mid) or not all(permitted((p[i]+p[(i+1)%3])/2) for i in range(3)):continue
 if lake_radius(mid)<1.23:continue
 if area(p)<0:p=p[::-1]
 slot=groundslot(mid)
 pts=[(float(x),float(y),zground(x,y)) for x,y in p]
 if slot==27:b.tri(slot,pts,[((x+22)/44,(y+17)/34) for x,y,z in pts])
 elif slot==10:
  k=min(range(len(paths)),key=lambda i:distseg(mid,*paths[i]));A,C=paths[k];v=C-A;v=v/np.linalg.norm(v);n=np.array([-v[1],v[0]])
  b.tri(slot,pts,[(float((np.array([x,y])-A)@v)/12,float((np.array([x,y])-A)@n)/12) for x,y,z in pts])
 elif slot==12 and inside(mid,farmland):
  soil_ids.add(len(b.t[12]))
  b.tri(12,pts,[(.525+.445*np.clip((x-46)/24,0,1),.04+.92*np.clip((y+12)/25,0,1)) for x,y,z in pts])
 else:b.tri(slot,pts)
# Clean curb edging follows each straight street, clipped near junctions,
# plaza and shoreline. Low visible band only; height change is negligible.
for k,(A,C) in enumerate(paths):
 v=C-A;L=np.linalg.norm(v);v=v/L;n=np.array([-v[1],v[0]])
 steps=max(1,int(L/5))
 for z0 in range(steps):
  for side in (-1,1):
   curb_mid=A+v*(L*(z0+.5)/steps)+n*side*(pathwidth(k)+.20)
   if abs(curb_mid[0])<22.6 and abs(curb_mid[1])<17.6:continue
   if lake_radius(curb_mid)<1.27 or not inside(curb_mid,boundary):continue
   if any(j!=k and distseg(curb_mid,a,c)<pathwidth(j)+.45 for j,(a,c) in enumerate(paths)):continue
   q=[]
   for frac,w in [(z0/steps,pathwidth(k)-.05),((z0+1)/steps,pathwidth(k)-.05),((z0+1)/steps,pathwidth(k)+.48),(z0/steps,pathwidth(k)+.48)]:
    x,y=A+v*(L*frac)+n*side*w;q.append((x,y,zground(x,y)+.045))
   if not all(inside(p[:2],boundary) and lake_radius(p[:2])>1.23 for p in q):continue
   if area([p[:2] for p in q])<0:q.reverse()
   b.quad(7,*q,[(p[0]/12,p[1]/12) for p in q])
# Lake bowl is built from concentric matching shore profiles, rather
# than irregular ground triangulation cutting across the waterline.
print('Lake beach wall centreline clearance',min(distseg(lake_xy(1.23,k*math.tau/80),boundary[i-1],p) for i,p in enumerate(boundary) for k in range(80)))
def lakept(r,k):
 A=k*math.tau/40;X,Y=lake_xy(r,A)
 return (X,Y,zground(X,Y))
for k in range(40):
 b.tri(12,[(lake[0],lake[1],-9.25),lakept(.50,k),lakept(.50,k+1)],[(.5,.2),(.02,.02),(.98,.02)])
 for a,c in ((.50,.86),(.86,1.04),(1.04,1.12)):
  q=[lakept(a,k),lakept(c,k),lakept(c,k+1),lakept(a,k+1)]
  b.quad(12,*q,[(.02,.06),(.02,.45),(.98,.45),(.98,.06)])
 # Explicitly welded sand-to-turf band; no random terrain triangles inside it.
 q=[lakept(1.12,k),lakept(1.23,k),lakept(1.23,k+1),lakept(1.12,k+1)]
 b.quad(12,*q,[(.02,.51),(.02,.99),(.98,.99),(.98,.51)])
# Slot 12 texture atlas: left half keeps the existing exact sand/beach
# painting, right half is reserved for explicit soil faces authored above.
for i,tri0 in enumerate(b.t[12]):
 if i in soil_ids:continue
 b.t[12][i]=[(v,b.ui((b.uv[u][0]/512,b.uv[u][1]/256))) for v,u in tri0]
# Lake water native plane. Actual bowl geometry below the playable shoreline.
wp=[tuple(lake_xy(1.04,i*2*math.pi/40)) for i in range(40)]
for i,(x,y) in enumerate(wp):
 x1,y1=wp[(i+1)%len(wp)]
 b.tri(31,[(lake[0],lake[1],-.98),(x,y,-.98),(x1,y1,-.98)])
# exterior retaining ground extends to the native limit, with terrain shaped into hills.
# Entire ring is NOHEIGHT and cannot open an unintended traversable area.
centre=np.array([3.,6.]);rings=[]
for k in (0,.35,.72,1):
 rr=[]
 for i,(x,y) in enumerate(boundary):
  a=np.array([x,y]);d=a-centre;limit=min((124-centre[j])/d[j] if d[j]>0 else (-124-centre[j])/d[j] for j in (0,1));edge=centre+d*limit
  p=a+(edge-a)*k
  z=-.15 if k==0 else -1.0+math.sin(i*2.1+k*3.8)*k*6+math.sin(i*.8)*k*3
  if i in (2,3,6,7):z=min(z,.55)
  rr.append((float(p[0]),float(p[1]),z))
 rings.append(rr)
for k in range(3):
 for i in range(16):
  j=(i+1)%16
  # inner -> outer ring orientation
  q=[rings[k][i],rings[k+1][i],rings[k+1][j],rings[k][j]]
  if area([(x,y) for x,y,z in q])<0:q.reverse()
  b.quad(14,*q,uv=[(x/12,y/12) for x,y,z in q])
for i in (1,4,11,14):
 x,y,z=rings[2][i]
 # cone-like distant ridges, actual volumes outside.
 b.cone(x,y,7.5,z,z+11,14,9)
# Keep four shop subtype particles, 11 crates/barrels and 8 ambient residents.
# Delete original house/tower/cardboard castle/bridge model records only; new architecture replaces them.
npcpos=[(59,40,0),( -50,-20,64),(-8,-41,64),(-45,15,0),(-24,20,32),(-35,-32,128),(38,12,192),(49,-26,128)]
# shop stock and crate positions remain associated with buildings instead of streets.
cratepos=[(-16,-48),(-18,-44),(-61,-20),(-53,-20),(-45,-20),(-43,-20),(-56,30),(-58,32),(-3,-48),(-2,-47),(36,-36)]
objects=[];ci=0
for i,thing in enumerate(before.groups[0]):
 if thing.kind=='model':continue
 t=srf.Thing(thing.raw,thing.detail,thing.team,thing.facing,thing.place)
 if thing.name=='PSHOP.RUN':
  x,y,z=shop_centers[thing.detail&15];t.place=tuple(round(k*256) for k in (x,y,z))
 elif thing.name=='CVILLAGE.RUN':
  x,y,face=npcpos[(thing.detail&15)-8];t.place=tuple(round(k*256) for k in (x,y,zground(x,y)));t.facing=face
 elif thing.name in ('CCRATE.RUN','CCHEST.RUN','CBARREL.RUN'):
  x,y=cratepos[ci];ci+=1;t.place=tuple(round(k*256) for k in (x,y,zground(x,y)+.35))
 elif thing.name=='PFLUFF.RUN':
  # Keep original ambient dust/flower particle spawns only if on safe ground; original locations now may overlap buildings.
  x,y,z=thing.place; x=x/256;y=y/256
  t.place=tuple(round(k*256) for k in (x,y,zground(x,y)+3.18))
 objects.append(t)
finalsrc=source
finalroom=srf.decode(finalsrc.read('TOWN000.SRF'),'TOWN000.SRF')
room.groups=[list(g) for g in finalroom.groups]
stock={( -61*256,-20*256):(-28.5,-39),( -53*256,-20*256):(-28.5,-34.5),( -45*256,-20*256):(-28.5,-30),( -43*256,-20*256):(-28.5,-25.5),
       (-16*256,-48*256):(9.2,-68.0),(-18*256,-44*256):(9.2,-63.5),(-3*256,-48*256):(9.2,-59.0),(-2*256,-47*256):(9.2,-54.5),(36*256,-36*256):(18.8,-40.1),(11228,-10098):(44.8,-30.5)}
moved=set()
# Relocate known original records with their buildings and garden.
actor_moves={'CNKSMTH.RUN':(-49,-14),'CNKMARK.RUN':(-12,-43),'CNKFARM.RUN':(58,15),'CNKGRDN.RUN':(53,55),'CNKGRDS.RUN':(52,-32),'CNKELF.RUN':(-44,19.5),'CNKELDR.RUN':(13,7),'CNKTRAV.RUN':(0,39)}
for idx,obj in enumerate(room.groups[0]):
 key=tuple(obj.place[:2])
 if obj.name=='PSHOP.RUN' and obj.detail&15 in (1,2):
  x,y,z=shop_centers[obj.detail&15];room.groups[0][idx]=srf.Thing(obj.raw,obj.detail,obj.team,obj.facing,tuple(round(k*256) for k in (x,y,z)))
 elif obj.name in actor_moves:
  x,y=actor_moves[obj.name];room.groups[0][idx]=srf.Thing(obj.raw,obj.detail,obj.team,obj.facing,(round(x*256),round(y*256),obj.place[2]));print('Strategic resident',obj.name,x,y)
 elif key in stock:
  assert obj.name=='PFLUFF.RUN' if key==(11228,-10098) else obj.name in ('CCRATE.RUN','CBARREL.RUN','CCHEST.RUN')
  u,v=stock[key];newplace=(round(u*256),round(v*256),obj.place[2])
  room.groups[0][idx]=srf.Thing(obj.raw,obj.detail,obj.team,obj.facing,newplace)
  moved.add(key);print('Relocated merchant stock',obj.name,key,newplace)
assert moved==set(stock),moved

# Preserve all existing interactive objects; guest house relocation does not move merchants.
# Existing traveler is already standing near new cottage approach.

# The smith and general shop each keep their own 256x256 art, now side
# by side on a 512x512 room-exclusive atlas. No existing game texture is
# replaced. Use the already validated visible opaque slot 3 for both.
def atlas_quadrant(tri,col,row):
 return [(v,b.ui((col*.5+b.uv[u][0]/512,row*.5+b.uv[u][1]/512))) for v,u in tri]
assert len(b.t[30])>100 and len(b.t[0])>100
b.t[3]=[atlas_quadrant(tri,0,0) for tri in b.t[3]]+[atlas_quadrant(tri,1,0) for tri in b.t[30]]+[atlas_quadrant(tri,0,1) for tri in b.t[0]]+[atlas_quadrant(tri,1,1) for tri in magic_tris]
b.t[30]=[];b.t[0]=[]
# Exact native castle table asset, using native table texture in its own room slot.
assert not b.t[20], 'table material slot must be unused by existing architecture'
tex(20,'MPTABLE0',0)
# Glass gets its own ordinary room material, never changes any existing
# texture slot used by a wall/placed model/generated geometry.
native_pieces,missing=roomworld.assemble(source,before,'TOWN000.SRF');assert not missing
native_slots={slot for piece in native_pieces for slot,tris in piece.tris if len(tris)}
free=[slot for slot in range(30) if not b.t[slot] and slot not in native_slots]
assert free,(native_slots,[i for i in range(30) if b.t[i]])
glass_slot=free[0]
tex(glass_slot,'LITEKZGL',F['ALPHATRANS']|F['NOHEIGHT']|F['NOLINE']|F['NOSHADOW'])
assert len(glass_faces)==2
for face in glass_faces:
 uv=[(.02,.98),(.98,.98),(.98,.02),(.02,.02)]
 b.quad(glass_slot,*face,uv);b.quad(glass_slot,*face[::-1],uv[::-1])
print('Native translucent glass slot',glass_slot)
# Dedicated room-only approved two-sign texture; no stock texture overwritten.
assert len(inn_sign_faces)==2 and len(arena_sign_faces)==1
sign_slot=next(i for i in range(32) if i not in native_slots and i not in (20,glass_slot) and not b.t[i])
tex(sign_slot,'KZINNSGN',F['NOHEIGHT']|F['NOLINE']|F['NOSHADOW'])
for index,face in inn_sign_faces:
 lo=index*.25+.003;hi=(index+1)*.25-.003
 uv=[(.497,hi),(.003,hi),(.003,lo),(.497,lo)]
 b.quad(sign_slot,*face,uv);b.quad(sign_slot,*face[::-1],uv[::-1])
for face in arena_sign_faces:
 uv=[(.503,.247),(.997,.247),(.997,.003),(.503,.003)]
 b.quad(sign_slot,*face,uv);b.quad(sign_slot,*face[::-1],uv[::-1])
# Native original stone-paving texture is visible as the entire square;
# no decorative flat overlay.
print('Native standalone inn/arena signs',sign_slot)
# Add two pure display characters at the end, stable existing indices.
# Explicit raised shelf at 1.20 feet and same orientation, not NPC routes.
for group in room.groups:
 for n,X in [('CNKMANL.RUN',24.2),('CNKMANC.RUN',35.8)]:
  assert n in source and n[:-4]+'.SRC' in source
  assert not any(obj.name==n for obj in group)
  group.append(srf.Thing(n.encode().ljust(13,b'\0'),0xF8,0,0,(round(X*256),round(-36.82*256),round(1.20*256))))
# Stable service records appended after the two existing armor mannequins.
# Original four shops, NPCs, crates and all earlier object indexes remain exact.
petroom=srf.decode(source.read('CELLR008.SRF'),'CELLR008.SRF')
table=next(t for g in petroom.groups for t in g if t.name=='TABLE00.DDD')
assert table.kind=='model'
for group in room.groups:
 for X in (3.5,-17.5):
  group.append(srf.Thing(b'KZINTABL.DDD'.ljust(13,b'\0'),0x44,0x44,128,(round(X*256),round(57.20*256),round(.94*256))))
 # Original real mount actor, at a native-water spawn near the pier.
 group.append(srf.Thing(b'CROWBOAT.RUN'.ljust(13,b'\0'),0xf0,2,0,(round(-48*256),round(64.0*256),round(-.98*256))))
 # Recruitment marker is ground-level, original item/menu proximity route.
 # Native pet shop uses its standard elevated collision trigger.
 for typ,X,Z in [(14,5.1,.94),(15,-19.1,9.24)]:
  group.append(srf.Thing(b'PSHOP.RUN'.ljust(13,b'\0'),0xf0|typ,2,128,(round(X*256),round(43.0*256),round(Z*256))))
room.verts=np.array(b.v,np.int16);room.uvs=np.array(b.uv,np.int16);room.tris=[np.array(t,np.uint16).reshape(-1,3,2) for t in b.t]
# Keep existing waypoints/links but relocate central routes around fountain and widen roads.
# New links avoid lake and buildings; door 03/07 still at same offsets.
ways=[(45,38),(43,13),(-39,-15),(-40,17),(-10,35),(14,15),(17,-26),(-16,-31),(-48,46),(46,-24),(51,48)]
room.waypoints=np.rint(np.array(ways)*256).astype(np.int16)
room.links=[(0,1),(1,5),(2,3),(2,7),(3,4),(3,8),(4,5),(4,8),(5,6),(6,7),(6,9),(9,1),(0,10),(1,10)]
room.routes=srf.build_routes(room.waypoints,room.links)
room.minimap=srf.build_minimap(room)
srf.check(room,'TOWN000.SRF',before)
new=srf.encode(room)
# Export custom slot textures. Deterministic low-poly neutral shades, no new texture use elsewhere.
A=P/'art';A.mkdir(exist_ok=True)
def tile(name,c1,c2,w=64):
 yy,xx=np.mgrid[0:w,0:w];v=(.5+.5*np.sin(xx*.14+yy*.21))*0.16
 v+=yy/(w-1)*.45
 rgb=np.asarray(c1)[None,None,:]*(1-v[:,:,None])+np.asarray(c2)[None,None,:]*v[:,:,None]
 Image.fromarray(np.uint8(rgb)).save(A/(name+'.png'))
tile('KZTREE',(50,82,39),(123,157,79));tile('KZTRUNK',(78,53,33),(149,106,56))
tile('KZWINDOW',(25,44,51),(96,139,139));tile('KZPOND',(52,110,124),(117,185,178))
# Recolor original tile pattern (not just a different texture on the same building):
# new varied slate roof, preserving iconic curved shingle details.
tile('KZPLAST',(178,155,120),(218,202,172));tile('KZBANNER',(139,34,36),(207,90,50));tile('KZLEAF',(56,96,46),(126,158,67))
tile('KZCAP',(112,103,91),(162,148,128))
tile('KZPATH',(138,117,85),(174,151,117))
# Hand-painted staggered slate/tile courses, no stretched billboard texture.
def shingles(name,col):
 im=Image.new('RGB',(128,128));d=ImageDraw.Draw(im)
 for j in range(8):
  for i in range(-1,9):
   x=i*16+(8 if j%2 else 0);y=j*16
   m=((i*17+j*31)%7)-3;cc=tuple(max(0,min(255,c+m*4)) for c in col)
   d.rectangle((x,y,x+15,y+15),fill=tuple(max(0,c-24) for c in cc))
   d.rounded_rectangle((x+1,y+1,x+14,y+13),radius=2,fill=cc)
   d.line((x+3,y+2,x+12,y+2),fill=tuple(min(255,c+19) for c in cc))
 im.save(A/(name+'.png'))
orig=textures.decode(source.read('MPROOF00.JPG'),'MPROOF00.JPG').rgb.astype(float)
Image.fromarray(np.uint8(orig)).save(A/'KZROOF1.png')
# Use native highlights and shadows, shifting only palette to cool slate.
lum=(orig[:,:,0]*.30+orig[:,:,1]*.59+orig[:,:,2]*.11)
t=np.clip((lum-lum.min())/(lum.max()-lum.min()),0,1)
slate=np.array([21,34,61])*(1-t[:,:,None])+np.array([139,193,220])*t[:,:,None]
Image.fromarray(np.uint8(slate)).save(A/'KZROOF2.png')
# old source no longer used
roof=textures.decode(source.read('MPROOF00.JPG'),'MPROOF00.JPG').rgb.astype(float)
lum=roof.mean(2);t=(lum-lum.min())/max(1.,lum.max()-lum.min());rgb=np.array([39,49,59])*(1-t[:,:,None])+np.array([115,141,151])*t[:,:,None];pass
(P/'town-new.SRF').write_bytes(new)
print('Room geometry:',len(b.v),len(b.uv),'triangles',sum(map(len,b.t)),'original area',abs(area([tuple(before.verts[v,:2]/256) for v,_ in before.walls])),'new outline',area(boundary),'objects',len(objects),'minimap',len(room.minimap))
print('Shops',shop_centers,'NPCs',npcpos)
