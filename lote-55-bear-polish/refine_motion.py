"""Length-constrained retarget of heavy-bear walk, swipe, slam and jump clips.
Run with PYTHONPATH=tools/asset-pipeline. Edits native frames through sfpipe.ddd,
then they are exported and reimported through the pipeline as an independent
round-trip check. Preserve original hit ticks, events, action counts, offsets,
bone table, texture layers and shadows. No changes to game physics.
"""
from pathlib import Path
import numpy as np
from sfpipe import ddd,rig
import sys
src,dest=map(Path,sys.argv[1:3])
m=ddd.decode(src.read_bytes(),src.name)
s=m.shapes[0]; bind=m.frames[0].joints.astype(float)
LEGS=((8,6,4,2),(9,7,5,3),(14,12,10,28),(15,13,11,29))
lengths=[np.linalg.norm(np.diff(bind[list(l)],axis=0),axis=1) for l in LEGS]
def unit(v):
    return v/max(np.linalg.norm(v),1.e-9)
def solve(pts, lengths, target):
    """FABRIK seeded by the original joint pose, keeping shoulder fixed."""
    root=pts[0].copy(); q=pts.copy(); diff=target-root; reach=sum(lengths)
    if np.linalg.norm(diff)>reach*.999:
        target=root+unit(diff)*reach*.999
    for _ in range(64):
        q[-1]=target
        for k in range(2,-1,-1): q[k]=q[k+1]+unit(q[k]-q[k+1])*lengths[k]
        q[0]=root
        for k in range(3): q[k+1]=q[k]+unit(q[k+1]-q[k])*lengths[k]
        if np.linalg.norm(q[-1]-target)<.25: break
    return q
def rotate(old,new,v):
    a,b=unit(old),unit(new); cross=np.cross(a,b); dot=np.dot(a,b)
    if dot<-.98: return v
    return v+np.cross(cross,v)+np.cross(cross,np.cross(cross,v))/(1+dot)
motion={2,10,11,20,21,22}; ratio=[]
old=ddd.decode(src.read_bytes(),src.name)
for act,start,count in m.runs():
    if act not in motion: continue
    for tick in range(count):
        fr=m.frames[start+tick]; before=fr.joints.astype(float); j=before.copy()
        # Never change neutral endpoint poses. Walk is a cyclic pose, rather
        # than a neutral pose at either end.
        if act in (10,11) and tick in (0,count-1) or act==22 and tick==count-1: continue
        for n,leg in enumerate(LEGS):
            idx=list(leg); points=j[idx]; target=points[-1].copy()
            base=bind[idx[-1]]
            # Less overlong stride; preserve hoof contact and give the gait
            # recognizable, alternating lift. The existing torso sway stays.
            if act==2:
                target[1]=base[1]+.64*(target[1]-base[1])
                target[2]=base[2]+1.12*(target[2]-base[2])
            # The striking limb must not look elastic. Retain the arc of the
            # torso and move its striking paw through its attainable reach.
            if act==10 and n==0:
                target[:2]=base[:2]+.84*(target[:2]-base[:2])
            # Slam: paws lift in a broad, forward, non-collapsed pose;
            # impact is still tick 13. Rear paws stay anchored.
            if act==11 and n<2:
                wave=np.sin(np.pi*min(tick,13)/13)**2 if tick<13 else 0
                target[1]+=wave*1250
                target[2]-=wave*320
            if act in (2,10,11,20,22): target[2]=max(base[2],target[2])
            q=solve(points,lengths[n],target)
            # Maintain foot contact: for an unreachable planted end with a
            # high shoulder, reduce forward/back excursion before trying
            # to lower the shoulder. Avoid lifting all four feet.
            if act!=21 and target[2]<=base[2]+.01 and q[-1,2]>base[2]+140:
                dy=target[:2]-points[0,:2]
                maxxy=np.sqrt(max(0.,(sum(lengths[n])*.998)**2-(points[0,2]-base[2])**2))
                target[:2]=points[0,:2]+unit(dy)*min(np.linalg.norm(dy),maxxy)
                q=solve(points,lengths[n],target)
            j[idx]=q
            ratio.extend(np.linalg.norm(np.diff(q,axis=0),axis=1)/lengths[n])
        for k,(a,b) in enumerate(s.bone_joints):
            oldvec=before[b]-before[a]; newvec=j[b]-j[a]
            if np.linalg.norm(newvec-oldvec)>.01:
                fr.fronts[k]=np.clip(np.rint(rotate(oldvec,newvec,fr.fronts[k].astype(float))),-32767,32767).astype(np.int16)
        fr.joints=np.rint(j).astype(np.int16)
        # The engine applies skin weights, not just joint positions. Contact
        # is corrected on the posed mesh to avoid submerged toes and forelegs.
        floor=rig.pose(s,m.frames[0],fr)[:,2].min()
        if floor<0 and act!=21:
            fr.joints[:,2]+=int(np.ceil(-floor))+1
ddd.check(m,dest.name,old)
assert len(m.frames)==len(old.frames) and m.runs()==old.runs()
for f,g in zip(m.frames,old.frames):
    assert f.events==g.events and np.array_equal(f.offset,g.offset)
assert .999<min(ratio) and max(ratio)<1.001
dest.parent.mkdir(parents=True,exist_ok=True)
dest.write_bytes(ddd.encode(m))
print('MOTION', sorted(motion), 'limb lengths preserved', round(min(ratio),5),round(max(ratio),5))
print(ddd.compare(old,m))
