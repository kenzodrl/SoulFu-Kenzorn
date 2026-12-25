"""Author a 28-tick native Jaguar bite, preserving all 302 Wuff frames.
Only an unused local action is appended; geometry, bindings and texture unchanged."""
from pathlib import Path
import sys,copy,math,hashlib,json
import numpy as np
from sfpipe import ddd
def norm(x):
 return np.asarray(x,float)/max(np.linalg.norm(x),1e-9)
def rx(a):
 c,s=math.cos(a),math.sin(a)
 return np.array([[1.,0.,0.],[0.,c,-s],[0.,s,c]])
def smooth(t):return t*t*(3-2*t)
def interp(keys,t):
 for a,b in zip(keys,keys[1:]):
  if a[0]<=t<=b[0]:
   u=smooth((t-a[0])/(b[0]-a[0]));return np.array(a[1:])*(1-u)+np.array(b[1:])*u
 return np.array(keys[-1][1:])
def build(raw):
 m=ddd.decode(raw,'approved-jaguar');s=m.shapes[0]
 assert len(m.frames)==302 and len(s.bone_ids)==22
 assert hashlib.sha256(raw).hexdigest()=='fc5d8ceed04341934a9e29fb8a91c22a830a19ba1114ac55509539f6e42f41b5'
 assert not any(a==14 for a,_,_ in m.runs())
 rest=m.frames[1];braced=m.frames[48];unit=m.unit
 R=rest.joints.astype(float)*unit;B=braced.joints.astype(float)*unit
 RF=rest.fronts.astype(float)/32767;BF=braced.fronts.astype(float)/32767
 edges=s.bone_joints.astype(int)
 # t, Wuff native crouch blend, neck Y (withdraw/advance), neck Z,
 # skull pitch (degrees), lower jaw opening (degrees). Contact occurs at 14.
 keys=[(0,0,0,0,0,0),(4,.16,-.20,.05,5,-18),(10,.25,-.42,.14,12,-38),
       (12,.16,-.10,.06,7,-29),(13,.07,.31,-.03,0,-13),(14,.035,.54,-.08,-4,0),
       (17,.08,.31,-.14,-7,-2),(21,.12,.05,-.05,-3,-2),(27,0,0,0,0,0)]
 frames=[]
 for t in range(28):
  w,y,z,tilt,openjaw=interp(keys,t);pitch=math.radians(tilt);angle=math.radians(openjaw)
  J=R*(1-w)+B*w;front=RF*(1-w)+BF*w
  # All original limb/root joints come only from restrained native crouch.
  # Explicit head translation makes the snap read without moving actor origin.
  head=J[24].copy();J[24]+=np.array([0,y,z])
  # Use bind-relative skull/jaw vectors, rotated coherently around real joints.
  J[25]=J[24]+rx(pitch)@(R[25]-R[24])
  J[26]=J[24]+rx(pitch)@(R[26]-R[24])
  J[27]=J[26]+rx(pitch+angle)@(R[27]-R[26])
  front[1]=rx(pitch)@RF[1];front[9]=rx(pitch+angle)@RF[9]
  for i,(a,b) in enumerate(edges):
   axis=norm(J[b]-J[a]);f=front[i];f=norm(f-axis*np.dot(f,axis))
   assert np.linalg.norm(f)>.95,(t,i)
   front[i]=f
  # Endpoints match existing native standing pose exactly, no artificial drift.
  if t in (0,27):
   joints=rest.joints.copy();fronts=rest.fronts.copy()
  else:
   joints=np.rint(J/unit).astype(np.int16);fronts=np.rint(front*32767).astype(np.int16)
  frames.append(ddd.Frame(14,0,rest.base,np.zeros_like(rest.offset),fronts,joints,copy.deepcopy(rest.shadows)))
 old=m.frames.copy();m.frames.extend(frames)
 ddd.check(m,'Sovereign bite')
 assert m.runs()[-1]==(14,302,28)
 assert all(np.array_equal(a.joints,b.joints) and np.array_equal(a.fronts,b.fronts) and np.array_equal(a.offset,b.offset) and a.events==b.events and a.action==b.action for a,b in zip(old,m.frames))
 return ddd.encode(m)
if __name__=='__main__':
 raw=build(Path(sys.argv[1]).read_bytes());Path(sys.argv[2]).write_bytes(raw)
 print('Appended 28 frames at 302–329, identical 302 original frames:',hashlib.sha256(raw).hexdigest())
