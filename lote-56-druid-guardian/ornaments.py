"""Dedicated Wildshape jewellery, retaining approved mesh, rig and action data."""
from pathlib import Path
from dataclasses import replace
from math import sin,cos,pi
import numpy as np
from sfpipe import ddd,rig,textures,sdf,assembly,preview
SRC=Path('druid-lote56/variant'); DST=Path('druid-lote57/art');DST.mkdir(exist_ok=True)
# Slate, moss-green ruff, tawny highlights and creamy muzzle, readable at native size.
bear_palette=np.array([(83,98,95),(109,130,119),(45,57,58),(61,76,74),(196,182,145),(27,34,35),(66,91,78),(64,88,48),(133,164,88),(33,42,40),(157,144,87),(20,29,28),(238,220,169)],np.uint8)
jewels=np.array([(76,54,33),(148,105,55),(234,192,108),(35,94,65),(75,173,108),(177,225,137)],np.uint8)
def atlas(texname, bear=False):
 t=textures.decode((SRC/texname).read_bytes(),texname)
 pal=t.palette.copy();idx=t.indices.copy()
 if bear:
    for i in range(13):
     y,x=divmod(i,4);pix=idx[y*16+8,x*16+8];pal[pix]=bear_palette[i]
 used=set(np.unique(idx).tolist());free=[i for i in range(255,-1,-1) if i not in used][:len(jewels)]
 out=np.zeros((64,128),np.uint8);out[:,:64]=idx
 for k,i in enumerate(free):
    pal[i]=jewels[k]; y=k//2; x=k%2
    out[y*20:(y+1)*20,64+x*32:64+(x+1)*32]=i
 out[60:,64:]=free[-1]
 (DST/texname).write_bytes(textures.encode_pcx(out,pal))
 chk=textures.decode((DST/texname).read_bytes(),texname)
 if not bear: assert np.array_equal(chk.rgb[:,:64],t.rgb)
 return [(160+64*(i%2),40+80*(i//2)) for i in range(6)]

def ray_hit(v,tris,origin,direction):
 # Ray intersections from outside, across opaque surface; use closest hit.
 a,b,c=v[tris[:,0]],v[tris[:,1]],v[tris[:,2]]
 e1=b-a;e2=c-a;p=np.cross(direction,e2);det=(e1*p).sum(1);ok=abs(det)>1e-7
 inv=np.divide(1,det,out=np.zeros_like(det),where=ok)
 tv=origin-a;u=(tv*p).sum(1)*inv;q=np.cross(tv,e1);w=(q*direction).sum(1)*inv;t=(e2*q).sum(1)*inv
 mask=ok&(u>=-1e-5)&(w>=-1e-5)&(u+w<=1.00001)&(t>=0)
 if not mask.any():return None
 i=np.where(mask)[0][np.argmin(t[mask])]
 return origin+t[i]*direction,i,np.array([1-u[i]-w[i],u[i],w[i]])
def modify(form,name,texname,patches,bear=False):
 src=sdf.open_source(SRC);c=assembly.character(assembly.open_world(src),'CPLAYER',class_=8,byte_218=form)
 parts={p['part']:p for p in c['pieces']};base=ddd.decode(src.read(parts['base']['model']));f=base.frames[preview.rest_frame(base)];body=base.shapes[f.base]
 m=ddd.decode((SRC/name).read_bytes(),name);bf=m.frames[0];s=m.shapes[bf.base];oldvert=len(s.verts)
 f=replace(f,joints=f.joints.astype(float)*base.unit/m.unit)
 pos=rig.pose(s,bf,f,body)*m.unit
 tris=np.concatenate([l.tris[:,:,0] for l in s.layers[:2]])
 swatches=atlas(texname,bear)
 # Preserve every non-jewellery source texel and UV on the other layers.
 uv=s.uvs.tolist()
 for li in ([0,1] if bear else [0]):
    l=s.layers[li];mapuv={}
    for ix in np.unique(l.tris[:,:,1]):
     u,v=uv[ix];mapuv[ix]=len(uv);uv.append([round(u/2),v])
    l.tris[:,:,1]=np.vectorize(mapuv.__getitem__)(l.tris[:,:,1])
 colors=[]
 for pt in swatches:colors.append(len(uv));uv.append(list(pt))
 s.uvs=np.array(uv,s.uvs.dtype)
 newvert=[];newbind=[];newweight=[];faces=[]
 def add(p,b,w):
    i=oldvert+len(newvert);newvert.append(p);newbind.append(b);newweight.append(w);return i
 def tri(i,j,k,clr):faces.append([[i,colors[clr]],[j,colors[clr]],[k,colors[clr]]])
 for point,norm,rx,ry in patches:
    point=np.array(point,float);n=np.array(norm,float);norm=n/np.linalg.norm(n)
    axis=np.array([0,0,1.]) if abs(norm[2])<.9 else np.array([0,1.,0])
    tangent=rig.normalise(np.cross(axis,norm));vertical=np.cross(norm,tangent)
    def hit(off):
      return ray_hit(pos,tris,point+off+norm*20,-norm)
    h=hit(np.zeros(3));assert h is not None,(name,point)
    center,ix,bary=h;ids=tris[ix]
    weights={}
    for v,bw in zip(ids,bary):
     for b,w in zip(s.binds[v],rig.weights_of(s)[v]):weights[b]=weights.get(b,0)+bw*w
    rank=sorted(weights,key=weights.get,reverse=True);bones=[rank[0],rank[1] if len(rank)>1 else rank[0]];weight=round(127*weights[bones[0]]/max(weights[bones[0]]+weights[bones[1]],1e-9)) if bones[0]!=bones[1] else 127
    test=replace(s,verts=np.array([[0,0,0],[1000,0,0],[0,1000,0],[0,0,1000]],np.int16),binds=np.tile(bones,(4,1)).astype(np.uint8),weights=np.full(4,weight,np.uint8))
    q=rig.pose(test,bf,f,body);A=((q[1:]-q[0])/1000).T
    def vertex(off,height):
      hitp=hit(off); p=(hitp[0] if hitp is not None else center+off)+norm*height
      bind=np.linalg.solve(A,p/m.unit-q[0]);assert np.max(abs(bind))<32767
      return add(np.rint(bind),bones,weight)
    # Eight vertices form a stylised pointed leaf/bronze setting, then inset
    # narrow rim, jade facets and a high centre. Follow underlying skin surface.
    ring=[]
    for factor,height in [(1,.045),(.74,.10),(.51,.13)]:
      row=[]
      for k in range(8):
       t=2*pi*k/8;off=(tangent*rx*cos(t)+vertical*ry*sin(t))*factor
       row.append(vertex(off,height))
      ring.append(row)
    centerid=vertex(np.zeros(3),.20)
    for k in range(8):
      kk=(k+1)%8
      for r,color in [(0,0),(1,1 if k in [3,4,5,6] else 2)]:
       a,b,c,d=ring[r][k],ring[r][kk],ring[r+1][k],ring[r+1][kk]
       tri(a,b,c,color);tri(b,d,c,color)
      tri(ring[-1][k],ring[-1][kk],centerid,3+(k%3))
    print(name,'ornament',np.round(center,2),'bone',bones,'weights',weight)
 s.verts=np.vstack((s.verts,np.asarray(newvert,np.int16)));s.binds=np.vstack((s.binds,np.array(newbind,np.uint8)));s.weights=np.concatenate((s.weights,np.array(newweight,np.uint8)))
 s.layers[0].tris=np.concatenate((s.layers[0].tris,np.array(faces,np.uint16)))
 raw=ddd.encode(m);chk=ddd.decode(raw,name);ddd.check(chk,name)
 assert ddd.encode(chk)==raw and m.runs()==chk.runs()
 (DST/name).write_bytes(raw)
 print(name,'vertices',oldvert,'->',len(s.verts))
modify(1,'KZDWFBOD.DDD','KZWLFUR.PCX',[((0,0,2.85),(0,1,0),.24,.29)])
modify(2,'KZDSPID.DDD','KZSPBARK.PCX',[((.025,-.98,0),(0,0,1),.39,.54)])
modify(3,'KZDBEAR.DDD','KZBEAR.PCX',[((0,1.24,3.3),(1,.28,.36),.40,.54),((0,1.24,3.3),(-1,.28,.36),.40,.54)],True)
modify(4,'KZDBTBOD.DDD','KZBTSLAT.PCX',[((0,0,1.57),(0,1,.1),.23,.27)])
modify(5,'KZDDRACO.DDD','KZDRJADE.PCX',[((.045,0,3.05),(0,1,.25),.33,.41)])
