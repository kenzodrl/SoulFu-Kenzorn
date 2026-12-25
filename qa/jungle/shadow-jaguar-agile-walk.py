"""Repair only Shadow Jaguar's 20 walk frames. Keep original model and all
other actions bit-for-bit. Use stock quadruped gait as timing reference,
then solve anatomically directed knees and plant the actual paw sole."""
from pathlib import Path
import sys,math,hashlib,json,copy
import numpy as np
from sfpipe import ddd
OLD='6811117903d44b2cbb804d337f05ff70ada296459bd7273271264bb9a67a9f5d'
def norm(a):return a/max(1e-12,np.linalg.norm(a))
def rx(a):
 c,s=math.cos(a),math.sin(a);return np.array([[1.,0.,0.],[0.,c,-s],[0.,s,c]])
def rz(a):
 c,s=math.cos(a),math.sin(a);return np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])
def align(a,b):
 a,b=norm(a),norm(b);v=np.cross(a,b);c=float(a@b)
 if c<-.999:return -np.eye(3)+2*np.outer(norm(np.cross(a,[1,0,0])),norm(np.cross(a,[1,0,0])))
 K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]])
 return np.eye(3)+K+K@K/(1+c)
def front(a,b,f):
 d=norm(b-a);return norm(f-d*(f@d))
def smooth(x):return x*x*(3-2*x)
def build(raw):
 assert hashlib.sha256(raw).hexdigest()==OLD
 m=ddd.decode(raw,'approved common Jaguar motion');s=m.shapes[0];old=copy.deepcopy(m.frames);u=m.unit
 V=s.verts.astype(float)*u;J=old[0].joints.astype(float)*u;F=old[0].fronts.astype(float)/32767
 E=s.bone_joints.astype(int);legs=[2,4,3,5];assert len(E)==11
 # Sole/paw vertices: use exact original distal mesh. Each is already bound rigidly.
 paws=[np.flatnonzero((s.binds[:,0]==7+i)&(s.binds[:,1]==7+i)&(V[:,2]<.4))for i in range(4)]
 assert all(len(x)>9 for x in paws)
 rest_sole=[float(V[x,2].min())for x in paws]
 rest_y=[float(V[x,1].mean())for x in paws]
 stride=.72;stance=24/36;distance=stride/stance;phases=[0,.5,.75,.25]
 report=[];walk=[]
 for k in range(20):
  t=k/20;root=np.array([0.,0.,-.105+.018*math.sin(4*math.pi*t)])
  pivot=np.array([0,0,1.4]);G=rx(.025*math.sin(4*math.pi*t));P=(J-pivot)@G.T+pivot+root
  T=[G.copy()for _ in E]
  for b,L in [(1,rx(-.018*math.sin(4*math.pi*t))),(6,rz(.12*math.sin(2*math.pi*t)))]:
   a,c=E[b];T[b]=G@L;P[c]=P[a]+T[b]@(J[c]-J[a])
  facts=[]
  for i,b in enumerate(legs):
   a,knee=E[b];_,c=E[7+i]
   q=(t+phases[i])%1
   if q<stance:
    shift=stride*(.5-q/stance);lift=0.
   else:
    f=(q-stance)/(1-stance);shift=stride*(-.5+smooth(f));lift=(.23 if i<2 else .19)*math.sin(math.pi*f)**2
   target_y=rest_y[i]+shift;target_z=.012+lift
   ankle=J[c].copy();ankle[1]+=shift;ankle[2]+=(target_z-rest_sole[i])
   A=np.linalg.norm(J[knee]-J[a]);B=np.linalg.norm(J[c]-J[knee])
   # Stable sagittal bend plane: fore knee bends backward, hind stifle forward.
   benddir=np.array([0.,-1. if i<2 else 1.,0.])
   # Fit both sole height and paw center Y, not ankle alone, so stance sticks.
   for iteration in range(18):
    h=P[a];D=ankle-h;axis=norm(D);L=float(np.clip(np.linalg.norm(D),abs(A-B)+.002,A+B-.003))
    foot=h+axis*L;mid=(A*A-B*B+L*L)/(2*L)
    N=norm(benddir-axis*(axis@benddir))
    kn=h+axis*mid+N*math.sqrt(max(0.,A*A-mid*mid))
    R=align(J[c]-J[knee],foot-kn)
    v=(V[paws[i]]-J[knee])@R.T+kn
    dy=target_y-float(v[:,1].mean());dz=target_z-float(v[:,2].min())
    if abs(dy)+abs(dz)<.0002:break
    ankle[1]+=dy*.75;ankle[2]+=dz*.75
   P[knee]=kn;P[c]=foot
   T[b]=align(J[knee]-J[a],kn-P[a]);T[7+i]=R
   facts.append(dict(paw=i,stance=q<stance,phase=q,sole=float(v[:,2].min()),target_z=target_z,world_y=float(v[:,1].mean()+distance*t),target_world_y=target_y+distance*t,knee=float(kn[1]),contact_error=abs(dy)+abs(dz)))
  fronts=np.array([front(P[a],P[c],T[b]@F[b])for b,(a,c)in enumerate(E)])
  index=21+k;f=old[index];walk.append(ddd.Frame(f.action,f.events,f.base,f.offset.copy(),np.rint(fronts*32767).astype(np.int16),np.rint(P/u).astype(np.int16),copy.deepcopy(f.shadows)))
  report.append(facts)
 m.frames=old[:21]+walk+old[57:]
 for a,b in zip(old[:21]+old[57:],m.frames[:21]+m.frames[41:]):
  assert np.array_equal(a.fronts,b.fronts) and np.array_equal(a.joints,b.joints) and a.events==b.events and np.array_equal(a.offset,b.offset)
 ddd.check(m,'four paw corrected walk');data=ddd.encode(m)
 print('max target error',max(f["contact_error"]for row in report for f in row),file=sys.stderr)
 return data,report
if __name__=='__main__':
 data,report=build(Path(sys.argv[1]).read_bytes());Path(sys.argv[2]).write_bytes(data)
 print(hashlib.sha256(data).hexdigest())
