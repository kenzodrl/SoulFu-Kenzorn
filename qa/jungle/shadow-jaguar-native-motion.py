"""Native common Shadow Jaguar movement; use stock Wuff footstep and strike
timing with restrained cat-specific poses. Preserve every approved vertex,
UV, triangle and material. Add four lower-leg bones with blended knees.
Visual asset only: no actor/attack events or root movement."""
from pathlib import Path
import numpy as np
import math,hashlib,copy,sys,json
from sfpipe import ddd
APPROVED='eae087f61094622a8e9671e194e2aadb68e272efd8e3269cb00473ae573c3733'
def refs(raw):
 m=ddd.decode(raw,'original Wuff animation')
 assert len(m.frames)==302 and len(m.shapes[0].bone_ids)==22
 return np.array([f.joints.astype(float)*m.unit for f in m.frames])[:,[24,22,25,2,3,28,29,16,18],:]
def norm(a):return a/max(np.linalg.norm(a),1e-9)
def rx(a):
 c,s=math.cos(a),math.sin(a);return np.array([[1.,0.,0.],[0.,c,-s],[0.,s,c]])
def ry(a):
 c,s=math.cos(a),math.sin(a);return np.array([[c,0.,s],[0.,1.,0.],[-s,0.,c]])
def rz(a):
 c,s=math.cos(a),math.sin(a);return np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])
def smooth(q):
 q=float(np.clip(q,0,1));return q*q*(3-2*q)
def align(a,b):
 a,b=norm(a),norm(b);v=np.cross(a,b);c=float(a@b)
 if c<-.999:return -np.eye(3)+2*np.outer(norm(np.cross(a,[1,0,0])),norm(np.cross(a,[1,0,0])))
 K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]])
 return np.eye(3)+K+K@K/(1+c)
def front(a,b,f):
 d=norm(b-a);return norm(f-d*(f@d))
def build(raw,R):
 assert hashlib.sha256(raw).hexdigest()==APPROVED
 m=ddd.decode(raw,'approved hybrid Shadow Jaguar');s=m.shapes[0];old=copy.deepcopy(m.frames[0]);u=m.unit;V=s.verts*u;Jold=old.joints*u;F0=old.fronts/32767.
 assert len(s.verts)==628 and len(s.bone_ids)==7 and np.all(s.binds[:,0]==s.binds[:,1])
 # Native leg IDs fore(+,-), hind(+,-). The visible knee rings already exist.
 legs=[2,4,3,5];knees=[(.60,.82,.98),(-.60,.82,.98),(.66,-.79,.90),(-.66,-.79,.90)]
 J=Jold.copy();edges=s.bone_joints.copy().tolist();F=list(F0);binds=s.binds.copy();w=s.weights.copy();sizes=list(s.joint_sizes)
 for n,b in enumerate(legs):
  a,c=edges[b];k=np.array(knees[n]);i=len(J);J=np.vstack([J,k]);sizes.append(7)
  edges[b]=[a,i];edges.append([i,c]);F[b]=front(J[a],k,F0[b]);F.append(front(k,J[c],F0[b]))
  ids=np.flatnonzero(binds[:,0]==b)
  for idx in ids:
   z=V[idx,2]
   # Full foot rigid to the lower bone; continuous blended ring around knee.
   t=smooth((z-(k[2]-.24))/.48)
   if t<.001:binds[idx]=[7+n,7+n];w[idx]=63
   elif t>.999:binds[idx]=[b,b];w[idx]=63
   else:binds[idx]=[b,7+n];w[idx]=round(127*t)
 edges=np.array(edges,np.uint16);F=np.array(F);s.binds=binds;s.weights=w;s.bone_joints=edges;s.bone_ids=np.zeros(11,dtype=np.uint8);s.joint_sizes=np.array(sizes,np.uint8)
 pivot=np.array([0.,0.,1.43])
 J0=J.copy();Fr=F.copy()
 def frame(action,J,F):
  return ddd.Frame(action,0,0,np.zeros_like(old.offset),np.rint(F*32767).astype(np.int16),np.rint(J/u).astype(np.int16),copy.deepcopy(old.shadows))
 frames=[frame(0,J0,Fr)]
 def pose(kind,t,n):
  q=t/max(n-1,1);pitch=roll=y=z=head=tail=0.;foot=np.zeros((4,3));death=0.
  if kind=='stand':
   breath=math.sin(2*math.pi*q);z=.022*breath;head=.026*breath;tail=.11*math.sin(2*math.pi*q)
  elif kind=='walk':
   d=R[2+t]-R[1];z=.13*d[0,2];pitch=.05*math.sin(4*math.pi*q)
   for i in range(4):
    foot[i]=d[3+i]*np.array([.22,.50,.49])
    foot[i,2]=max(0.,foot[i,2]);foot[i,1]=np.clip(foot[i,1],-.58,.58)
   head=.035*math.sin(4*math.pi*q);tail=.17*math.sin(2*math.pi*q)
  elif kind=='bash_right':
   # Original short native Wuff strike with visible crouch and head drive.
   x=q*6;i=min(5,int(x));v=x-i;d=((1-v)*R[101+i]+v*R[102+i])-R[1]
   wind=math.sin(math.pi*min(q/.45,1)) if q<.45 else 0.
   hit=math.exp(-((q-.54)/.14)**2)
   pitch=.16*wind-.18*hit;y=-.16*wind+.32*hit
   z=-.09*wind-.05*hit;head=.16*wind-.18*hit;tail=.15*wind
   # Lead front paw reaches while other three bear its weight.
   foot[0,1]=.36*hit;foot[0,2]=.13*hit
  elif kind=='stun_begin':
   d=R[116+round(q*10)]-R[1];arch=math.sin(math.pi*q)
   pitch=.10*arch;roll=.105*arch*math.cos(q*9);y=-.18*arch;z=.035*arch
   head=.12*arch;tail=-.16*arch
  else:
   death=smooth(q if kind=='ko_begin' else 1)
   roll=math.radians(79)*death;pitch=.08*math.sin(math.pi*q);y=-.12*death
   head=-.10*death;tail=.15*death
  G=ry(roll)@rx(pitch);tr=np.array([0,y,z])
  P=(J0-pivot)@G.T+pivot+tr;T=np.array([G.copy()for _ in edges])
  # Head rotates at its native hinge, tail sways around root.
  for b,L in [(1,rx(head)),(6,rz(tail))]:
   a,c=edges[b];T[b]=G@L;P[c]=P[a]+T[b]@(J0[c]-J0[a])
  for i,b in enumerate(legs):
   a,k=edges[b];_,c=edges[7+i]
   if death:
    # Folding limbs approach the torso, retaining curves and paws.
    P[k]=P[a]+G@rx((-.40 if i<2 else .48)*death)@(J0[k]-J0[a])
    P[c]=P[k]+G@rx((.37 if i<2 else -.50)*death)@(J0[c]-J0[k])
   else:
    P[c]=J0[c]+foot[i]
    # Knee lies on intersection of two bone-length spheres, in original bend plane.
    h=P[a];f=P[c];A=np.linalg.norm(J0[k]-J0[a]);B=np.linalg.norm(J0[c]-J0[k]);D=f-h
    length=np.linalg.norm(D);axis=norm(D)
    L=float(np.clip(length,abs(A-B)+.001,A+B-.001));f=h+axis*L;P[c]=f
    mid=(A*A-B*B+L*L)/(2*L);bend=math.sqrt(max(0,A*A-mid*mid))
    ref=G@(J0[k]-J0[a]);perp=norm(ref-axis*(ref@axis));P[k]=h+axis*mid+perp*bend
   for j in (b,7+i):
    aa,cc=edges[j];T[j]=align(J0[cc]-J0[aa],P[cc]-P[aa])
  F=np.array([front(P[a],P[c],T[b]@Fr[b])for b,(a,c) in enumerate(edges)])
  # Estimate actual skin bounds without altering mesh, native renderer verifies.
  X=np.zeros_like(V)
  for idx,(b,c) in enumerate(binds):
   a=edges[b,0];d=edges[c,0]
   v0=P[a]+T[b]@(V[idx]-J0[a]);v1=P[d]+T[c]@(V[idx]-J0[d]);t=float(w[idx]&127)/127
   X[idx]=v0*t+v1*(1-t)
  minz=X[:,2].min()
  if death: P[:,2]+=.025-minz
  elif minz<-.025:P[:,2]+=-.025-minz
  return P,F
 runs=[('stand',1,20),('walk',2,36),('bash_right',11,18),('stun_begin',3,20),('ko_begin',6,40),('ko',7,1)]
 for name,a,n in runs:
  for t in range(n):
   if name=='stand' and t==0:P,F=J0,Fr
   else:P,F=pose(name,t,n)
   frames.append(frame(a,P,F))
 m.frames=frames;ddd.check(m,'common Jaguar native motion')
 return ddd.encode(m)
if __name__=='__main__':
 data=build(Path(sys.argv[1]).read_bytes(),refs(Path('datadir/WUFFANIM.DDD').read_bytes()))
 Path(sys.argv[2]).write_bytes(data);print(hashlib.sha256(data).hexdigest())
