"""Author the two attack animations from the approved native Bear model.

Run with sfpipe from the map/asset tool on PYTHONPATH. Build-time application
uses only the version-locked, exact frame splice generated here.
"""
from pathlib import Path
import json, hashlib, base64, zlib
from copy import deepcopy
import numpy as np
from sfpipe import ddd, rig
P=Path(__file__).parent
asset=P/'KZDBEAR.DDD'
raw=asset.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='5c36572dda1c6ff6d873a76dab34f3fd86d18243eeeea120def727c2236bbdec'
m=ddd.decode(raw,'KZDBEAR'); assert ddd.encode(m)==raw
assert m.runs()[-6:]==[(2,224,36),(10,260,31),(11,291,20),(20,311,5),(21,316,4),(22,320,7)]
s=m.shapes[0]; bind=m.frames[0]
assert len(s.verts)==576 and len(s.joint_sizes)==30 and len(s.bone_ids)==22

def unit(v):
    n=np.linalg.norm(v)
    return v/max(n,1.e-12)

def front_update(frame,new,old):
    # Transport the native front orientation with each joint axis by the
    # shortest arc, then ensure the basis remains orthogonal to that axis.
    src=old.joints.astype(float)
    for k,(a,b) in enumerate(s.bone_joints):
        A=unit(src[b]-src[a]); B=unit(new[b]-new[a]); n=unit(old.fronts[k].astype(float))
        v=np.cross(A,B); den=1+np.dot(A,B)
        if den>.005 and np.linalg.norm(v)>1e-9:
            n=n+np.cross(v,n)+np.cross(v,np.cross(v,n))/den
        n=n-np.dot(n,B)*B
        if np.linalg.norm(n)<.001:
            n=np.cross(B,[1.,0.,0.])
            if np.linalg.norm(n)<.001:n=np.cross(B,[0.,0.,1.])
        frame.fronts[k]=np.rint(32767*unit(n)).astype(np.int16)
    frame.joints=np.rint(new).astype(np.int16)

def solve_leg(P,indices,target,base_lengths,stretch):
    # FABRIK, with a planted shoulder and a small controlled body/paw
    # extension. Never detach or alter the bind pose.
    chain=P[indices].copy()
    root=chain[0].copy()
    target=np.array(target,float)
    lengths=np.array(base_lengths,float)*stretch
    direction=target-root
    dist=np.linalg.norm(direction)
    if dist>=sum(lengths)-5:
        t=root+unit(direction)*(sum(lengths)-5)
    else:t=target
    # seed an elbow bend; original poses sometimes have a nearly flat limb
    if np.linalg.norm(chain[-1]-chain[0])>sum(lengths)*.99:
        chain[1,2]+=70
    for i in range(40):
        chain[-1]=t
        for j in range(len(indices)-2,-1,-1):
            chain[j]=chain[j+1]+unit(chain[j]-chain[j+1])*lengths[j]
        chain[0]=root
        for j in range(1,len(indices)):
            chain[j]=chain[j-1]+unit(chain[j]-chain[j-1])*lengths[j-1]
        if np.linalg.norm(chain[-1]-t)<1.:break
    P[indices]=chain

old_l=m.frames[260:291]
# Poses progress from outside side -> forward/centre -> inward across chest,
# unlike the old inside-to-outside attack. Peak reach at tick 14.
keys=[
 (0,2305,2189,183,0),(3,3590,2100,850,.12),(6,5110,2900,1560,.30),
 (8,6270,3950,2530,.50),(10,6550,5150,3210,.73),
 (12,5100,7240,3420,.94),(14,1950,8550,3070,1.0),
 (16,-690,8100,2760,.95),(18,-1830,6630,2370,.76),
 (20,-1270,4600,1850,.50),(24,1360,3050,670,.15),
 (27,2130,2360,310,.035),(30,2305,2189,183,0)]
ticks=np.array([k[0] for k in keys],float)
values=np.array([k[1:] for k in keys],float)
left_chain=[8,6,4,2];right_chain=[9,7,5]
bind_j=bind.joints.astype(float)
left_len=np.linalg.norm(np.diff(bind_j[left_chain],axis=0),axis=1)
right_len=np.linalg.norm(np.diff(bind_j[right_chain],axis=0),axis=1)
left=[]
for t in range(31):
    if t in (0,30):
        left.append(deepcopy(old_l[t]));continue
    # Reverse the chest loading motion. Re-aim only the attacking paw using IK.
    # Retain the original planted-hind-leg motion on both sides.
    old=old_l[30-t]
    pose=deepcopy(old_l[t]); J=old.joints.astype(float).copy()
    target=np.array([np.interp(t,ticks,values[:,i]) for i in range(3)])
    if t<6:target[2]+=1280*np.sin(np.pi*t/6)
    strength=np.interp(t,ticks,values[:,3])
    # The body leans into the strike: chest and front shoulders move forward,
    # with planted hips unchanged. This transfers power rather than stretching a limb.
    # Keep the opposite paw's contact at its normal ground position.
    for i in [8,6,4,2,9,7,5,3,22,23,24,25,26,27]:
        blend=.40 if i==22 else .88 if i in (23,8,9) else 1.
        J[i,1]+=2300*strength*blend
        J[i,2]-=1450*strength*blend
    # For the attacking shoulder, keep a little outside chest rotation but
    # preserve anatomy and draw the paw farther in front at the hit.
    solve_leg(J,left_chain,target,left_len,1.+.09*strength)
    solve_leg(J,right_chain,bind_j[5],right_len,1.+.20*strength)
    J[5]=bind_j[5]; J[3]=bind_j[3]
    front_update(pose,J,old)
    pose.fronts[13]=bind.fronts[13]
    left.append(pose)
# Lengthen slam anticipation and heavy landing. Original apex=10–11,
# old frame index 13=impact. New index 23 is original impact; recovery extends.
old_r=m.frames[291:311]
tkeys=[0,19,23,34]; oldkeys=[0,11,13,19]
right=[]
# nearest new frame for each old event, not repeated by interpolation
mapped={i:min(range(35),key=lambda j:abs(np.interp(j,tkeys,oldkeys)-i)) for i in range(20)}
for t in range(35):
    q=np.interp(t,tkeys,oldkeys)
    i=int(q); j=min(19,i+1); u=q-i
    a,b=old_r[i],old_r[j]
    if t in (0,23,34):
        pose=deepcopy(old_r[int(q)])
    else:
        pose=deepcopy(a)
        J=a.joints*(1-u)+b.joints*u
        # Blend front vectors gently, transport onto the blended bone axes.
        src=deepcopy(a)
        src.fronts=np.rint(a.fronts*(1-u)+b.fronts*u).astype(np.int16)
        front_update(pose,J,src)
    pose.events=0
    for k,new in mapped.items():
        if new==t:pose.events|=old_r[k].events
    right.append(pose)
m.frames=m.frames[:260]+left+right+m.frames[311:]
m.header_frames=len(m.frames)
new=ddd.encode(m); checked=ddd.decode(new)
assert len(checked.frames)==342 and len(checked.shapes[0].verts)==576
assert checked.runs()[-6:]==[(2,224,36),(10,260,31),(11,291,35),(20,326,5),(21,331,4),(22,335,7)]
assert ddd.encode(checked)==new
ddd.check(checked,"KZDBEAR")
assert all(rig.pose(s,bind,f)[:,2].min()>-10 for f in left)
# DDD's shape and all frame records have identical sizes in this model.
# Exact prefix 16804, frame length 339: 327 frames *339 +16804 =127657.
F=339; offset=16804; at=offset+260*F; oldend=offset+311*F
newend=offset+326*F
assert len(raw)==offset+327*F and len(new)==offset+342*F
assert raw[:6]==new[:6] and raw[8:at]==new[8:at]
assert raw[oldend:]==new[newend:], 'Other animations changed'
assert all(f.action==10 for f in checked.frames[260:291])
assert all(f.action==11 for f in checked.frames[291:326])
def H(x):return hashlib.sha256(x).hexdigest()
payload={'before':H(raw),'after':H(new),'before_frames':327,'after_frames':342,
         'shape_prefix_size':offset,'offset':at,'old_end':oldend,'new_end':newend,
         'old_segment_sha256':H(raw[at:oldend]),'new_segment_sha256':H(new[at:newend]),
         'zlib':base64.b64encode(zlib.compress(new[at:newend],9)).decode(),
         'reverse_zlib':base64.b64encode(zlib.compress(raw[at:oldend],9)).decode()}
(P/'payload.json').write_text(json.dumps(payload,indent=2)+'\n')
(P/'KZDBEAR-STRIKE.DDD').write_bytes(new)
print('new length',len(new),'new SHA',payload['after'])
for i in (0,6,8,10,12,14,16,18,20,24,30):
    f=left[i];j=f.joints[2]; shoulder=f.joints[8]
    v=rig.pose(s,bind,f); print('SWIPE',i,'paw=',j.tolist(),'shoulder=',shoulder.tolist(),'bounds',v.min(0).round().tolist(),v.max(0).round().tolist())
for i in (0,10,19,23,34):
    print('SLAM',i,'paw=',right[i].joints[[2,3]].tolist())
