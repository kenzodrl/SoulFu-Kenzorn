"""Native medieval NPC silhouettes; source meshes kept read-only, gameplay unchanged."""
from pathlib import Path
import json,base64,zlib,hashlib,math
import numpy as np
from PIL import Image
from sfpipe import sdf,ddd,textures
P=Path(__file__).parent
src=sdf.open_source(P/'smoke/datafile.sdf')
out=P/'rev4-art';out.mkdir(exist_ok=True)
p=json.loads((P/'payload-rev2.json').read_text())
if 'art' not in p: raise RuntimeError('expected complete payload')
palette=[(43,44,45),(85,48,43),(130,65,49),(170,103,70),(122,92,54),(187,141,87),(225,196,141),(68,54,43),(93,74,53),(150,113,74),(75,94,67),(109,130,85),(146,155,103),(61,81,93),(87,120,141),(126,151,162),(100,81,94),(148,101,113),(183,140,141),(84,84,86),(147,153,155),(200,200,187),(225,222,202),(54,44,36),(72,43,36),(111,75,54),(159,129,99),(202,176,135),(54,66,54),(68,75,69),(93,108,96),(183,167,114)]
pal=np.zeros((256,3),np.uint8)
ix=np.zeros((64,64),np.uint8)
for i,col in enumerate(palette):
 for j in range(8):
  pal[i*8+j]=np.clip(np.asarray(col)*(.78+.065*j),0,255).astype(np.uint8)
 for y in range(16):
  ix[(i//8)*16+y,(i%8)*8:(i%8+1)*8]=i*8+min(7,(15-y)//2)
atlas='KZTOWN.PCX';(out/atlas).write_bytes(textures.encode_pcx(ix,pal))
uvs=np.array([((i%8)*32+16,(i//8)*64+32) for i in range(32)],np.int16)
class Mesh:
 def __init__(self):self.v=[];self.t=[]
 def vert(self,xyz):self.v.append(tuple(xyz));return len(self.v)-1
 def tri(self,a,b,c,col):self.t.append([(a,col),(b,col),(c,col)])
 def quad(self,a,b,c,d,col):self.tri(a,b,c,col);self.tri(a,c,d,col)
 def ring(self,z,x,y,dy=0,n=8,start=0,end=2*math.pi,close=True):
  return [self.vert((x*math.sin(a),dy+y*math.cos(a),z)) for a in np.linspace(start,end,n,endpoint=not close)]
 def link(self,a,b,cols,closed=True):
  for i in range(len(a) if closed else len(a)-1):
   j=(i+1)%len(a);self.quad(a[i],a[j],b[j],b[i],cols[i%len(cols)] if isinstance(cols,list) else cols)
 def cap(self,a,z,c): 
  v=self.vert((0,0,z))
  for i in range(len(a)):self.tri(a[i],a[(i+1)%len(a)],v,c)
 def plate(self,y,points,col):
  ids=[self.vert((x,y,z)) for x,z in points]
  for i in range(1,len(ids)-1):self.tri(ids[0],ids[i],ids[i+1],col)
 def save(self,name,bone=0):
  m=ddd.decode(src.read('PLRTUNI0.DDD'));s=m.shapes[0];s.verts=np.rint(np.asarray(self.v)/m.unit).astype(np.int16)
  s.binds=np.full((len(self.v),2),bone,np.uint8);s.weights=np.full(len(self.v),127,np.uint8)
  # Real fixed UVs, not the animated eye flag. Each triangle interpolates its
  # texture colour swatch, adding soft top-light to the low-poly material.
  verts=np.asarray(self.v); lo=verts[:,2].min(); span=max(.001,np.ptp(verts[:,2]))
  uvlist=[];tris=[]
  for tri in self.t:
   ids=[]
   for v,col in tri:
    z=(verts[v,2]-lo)/span
    x=(col%8)*32+8+int((.5+.5*math.sin(verts[v,0]*3))*16)
    y=(col//8)*64+8+int((1-z)*48)
    ids.append((v,len(uvlist)));uvlist.append((x,y))
   tris.append(ids)
  s.uvs=np.asarray(uvlist,np.int16)
  s.layers=[ddd.Layer(1,4,255,np.array(tris,np.uint16)),ddd.Layer(),ddd.Layer(),ddd.Layer()]
  ddd.check(m,name);raw=ddd.encode(m);assert ddd.encode(ddd.decode(raw,name))==raw;(out/name).write_bytes(raw)
# Each tunic is a complete original torso piece, with varied shoulders, waist, hems,
# belts, collars and visible geometry instead of original selectable player armour.
# ring z, halfwidth, front-back depth. Arms use original rig; avoid shoulder intersection.
configs={
 'KZGUARDT':([(2.71,.27,.20),(2.59,.54,.31),(2.23,.49,.32),(2.03,.41,.29),(1.92,.43,.31),(1.35,.54,.30)], [19,20,1,7,1],4,6),
 'KZSMITHT':([(2.70,.25,.19),(2.57,.56,.30),(2.27,.61,.34),(2.02,.58,.33),(1.92,.57,.34),(1.72,.59,.30)], [7,8,25,23,8],4,9),
 'KZMARKT': ([(2.70,.23,.18),(2.59,.47,.28),(2.28,.52,.34),(2.02,.40,.27),(1.88,.49,.32),(1.15,.74,.47)], [6,17,17,7,16],26,6),
 'KZELFT':  ([(2.70,.22,.17),(2.57,.49,.27),(2.28,.39,.28),(2.02,.35,.24),(1.91,.38,.25),(1.35,.55,.29)], [12,11,10,7,10],5,12),
 'KZELDERT':([(2.70,.27,.20),(2.58,.52,.33),(2.21,.47,.37),(2.02,.51,.37),(1.89,.51,.36),(1.23,.67,.40)], [21,29,30,7,29],6,21),
 'KZFARMT': ([(2.70,.26,.19),(2.57,.50,.28),(2.26,.62,.37),(2.04,.56,.34),(1.92,.56,.36),(1.64,.61,.36)], [6,9,9,7,8],4,6),
 'KZWANDT': ([(2.70,.24,.20),(2.58,.58,.31),(2.25,.46,.30),(2.04,.44,.29),(1.92,.46,.30),(1.40,.63,.35)], [14,13,13,23,13],5,15)}
for name,(spec,cols,buckle,trim) in configs.items():
 m=Mesh();rs=[m.ring(*r) for r in spec]
 for i,c in enumerate(cols):m.link(rs[i],rs[i+1],[c,c,c,max(0,c-1),max(0,c-1),c,c,c])
 m.cap(rs[-1],spec[-1][0],cols[-1]);m.cap(rs[0],spec[0][0],trim)
 # front belt buckle and neckline triangle
 y=spec[3][2]+.035
 m.plate(y,[(-.10,1.98),(.10,1.98),(.10,2.07),(-.10,2.07)],buckle)
 m.plate(spec[1][2]+.025,[(-.22,2.62),(0,2.38),(.22,2.62),(0,2.55)],trim)
 if name=='KZGUARDT':
  # small embroidered castle badge, not player armour
  m.plate(.36,[(-.18,2.30),(.18,2.30),(.18,2.46),(.07,2.46),(.07,2.53),(-.07,2.53),(-.07,2.46),(-.18,2.46)],6)
 if name=='KZFARMT':
  for x in (-.23,.23):m.plate(.395,[(x-.07,2.54),(x+.07,2.54),(x+.07,2.12),(x-.07,2.12)],7)
  m.plate(.40,[(-.21,2.10),(.21,2.10),(.21,2.35),(-.21,2.35)],25)
 if name=='KZMARKT':
  m.plate(.38,[(-.29,2.00),(.29,2.00),(.39,1.47),(-.39,1.47)],22)
 if name=='KZWANDT':
  m.plate(.34,[(-.30,2.57),(-.21,2.59),(.32,1.91),(.23,1.89)],9)
  m.plate(.365,[(.10,1.80),(.43,1.80),(.43,2.07),(.10,2.07)],8)
 m.save(name+'.DDD')
# Hood/cap geometry around the head, with unoccluded front face. The native head bone
# matches the base skeleton, so the garments accompany all original animations.
def hood(name,col,edge,wide=1):
 m=Mesh()
 # open sector +/- 62 degrees at the face. Place rear shell outside stock hair.
 a=math.radians(62); angles=np.linspace(a,2*math.pi-a,9)
 specs=[(5.62,.83*wide,.90,-.09),(6.24,.91*wide,1.02,-.08),(6.87,.90*wide,1.02,-.08),(7.23,.67*wide,.79,-.12),(7.40,.25,.28,-.18)]
 rs=[]
 for z,x,y,dy in specs:rs.append([m.vert((x*math.sin(t),dy+y*math.cos(t),z)) for t in angles])
 for i in range(len(rs)-1):m.link(rs[i],rs[i+1],[col,edge,col,col,col,col,col,edge],closed=False)
 # roof above eyes, close only top
 m.quad(rs[3][0],rs[3][-1],rs[4][-1],rs[4][0],edge)
 # Narrow turned-back edge around hood opening, dark inside, visible light seam.
 for end in (0,-1):
  innen=[]
  for rr in rs:
   x,y,z=m.v[rr[end]]
   innen.append(m.vert((x*.90,y+.025,z-.045)))
  for i in range(len(innen)-1):
   m.quad(rs[i][end],innen[i],innen[i+1],rs[i+1][end],23)
 # Close the opening at the very top but keep face clear.
 m.quad(rs[-1][0],rs[-1][-1],innen[-1],m.vert((0,.12,7.31)),23)
 m.save(name+'.DDD',bone=1)
hood('KZELDHD',29,21,.98);hood('KZWANDHD',13,14,1.08);hood('KZMARKHD',16,22,1.08)
# Medieval kettle hat with distinctive wide brim and iron cone rather than hero's helm.
m=Mesh()
rs=[m.ring(6.68,1.17,1.09,-.14),m.ring(6.78,1.19,1.11,-.14),m.ring(6.85,.85,.78,-.14),m.ring(7.12,.81,.70,-.14),m.ring(7.41,.54,.48,-.15),m.ring(7.60,.11,.11,-.15)]
for i,c in enumerate([0,19,20,20,21]):m.link(rs[i],rs[i+1],c)
m.cap(rs[-1],7.60,21); m.cap(rs[0],6.68,0);m.save('KZGUARDH.DDD',bone=1)
# Original face topology becomes genuine role-specific geometry. Transform each
# part together to maintain eye and ear alignment, then vary eye size subtly.
roles=json.loads((P/'native-evidence/verify.json').read_text())
maps={}
for role in (1,2,3,4,5,6):
 cfg={1:(1.15,.91,1.02,.88),2:(1.10,.91,1.00,.86),3:(.90,1.08,.95,.90),
      4:(.93,1.05,.95,.77),5:(1.10,.91,1.02,.84),6:(.98,1.04,1.0,.88)}[role]
 w,h,d,e=cfg;maps[role]={}
 for x in roles[str(role)]['pieces']:
  part=x['part']
  if part not in ('head','eyes','mouth','hair'):continue
  if part=='hair' and role in (2,4,6):continue
  # Unique model, native skeleton and UVs preserved
  key='KZV'+str(role)+{'head':'FACE','eyes':'EYE','mouth':'EAR','hair':'HAT'}[part]
  m=ddd.decode(src.read(x['model']));s=m.shapes[0];xyz=s.verts.astype(float)*m.unit
  xyz[:,0]*=w;xyz[:,1]*=d;xyz[:,2]=6.25+(xyz[:,2]-6.25)*h
  if part=='eyes':
   xyz[:,0]*=e;xyz[:,2]=6.12+(xyz[:,2]-6.12)*e
  if part=='mouth' and role==4:xyz[:,2]=6.0+(xyz[:,2]-6.0)*1.15
  s.verts=np.rint(xyz/m.unit).astype(np.int16);ddd.check(m,key+'.DDD');(out/(key+'.DDD')).write_bytes(ddd.encode(m));maps[role][part]=key
# Assure no original bytes changed, and namespace references safely.
for f in out.iterdir():
 raw=f.read_bytes();p['art'][f.name]={'sha256':hashlib.sha256(raw).hexdigest(),'zlib':base64.b64encode(zlib.compress(raw,9)).decode()}
(P/'payload-rev4.json').write_text(json.dumps(p,indent=2)+'\n')
(P/'role-models.json').write_text(json.dumps(maps,indent=2))
print('New',len(list(out.glob('*.DDD'))),'models',len(list(out.iterdir())),'assets; bytes',sum(f.stat().st_size for f in out.iterdir()))
