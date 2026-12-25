#!/usr/bin/env python3
"""Visual rolling locomotion for the approved armadillo.
Dedicated curl and release actions plus seamless 360-degree walk loop.
No AI / gameplay changes and no edits to approved attack, hurt or KO.
"""
from pathlib import Path
import argparse,copy,json,runpy
import numpy as np
from sfpipe import ddd
lib=runpy.run_path(str(Path(__file__).with_name("armadillo-native-motion.py")))
Rig,Donor,v,norm,unit,smooth,rot,orth,orient,solve2,sha,bone,body_map=[lib[x]for x in ("Rig","Donor","v","norm","unit","smooth","rot","orth","orient","solve2","sha","bone","body_map")]
def fold_pose(rig,amount):
    if amount<=0:return rig.rest.copy(),rig.front.copy()
    j=rig.rest.copy();g=rig.front.copy();k=1.30*amount
    # More tightly curved longitudinal shell than the attack, with
    # exact approved surface. Tuck inner appendages away from contact.
    for b,y in zip(rig.body,rig.centers):
        root=v((0,y,.85));pos,R=body_map(root,k);bone(rig,b,j,g,R,root,pos)
    b=rig.head;a,c=rig.bones[b];root=rig.rest[a];pos,R=body_map(root,k)
    H=R@rot((1,0,0),-95*amount);bone(rig,b,j,g,H,root,pos)
    for sign,ear in rig.ears.items():
        a,c=rig.bones[ear];p=rig.rest[a];root2=pos+H@(p-root)
        E=H@rot((1,0,0),110*amount);bone(rig,ear,j,g,E,p,root2)
    r=rig.chain(rig.tail);pos,R=body_map(r[0],k);q=[pos]
    for i,b in enumerate(rig.tail):
        D=R@rot((1,0,0),[45,85,115][i]*amount)
        q.append(q[-1]+D@(r[i+1]-r[i]));a,c=rig.bones[b];j[a],j[c]=q[-2:];g[b]=orth(j[a],j[c],D@rig.front[b])[:,1]
    for (sign,front),bs in rig.legs.items():
        r=rig.chain(bs);root,R=body_map(r[0],k);L=np.linalg.norm(np.diff(r,axis=0),axis=1)
        tucked=root+v((-sign*.40,-.25 if front else .25,.16))
        target=(1-amount)*r[-1]+amount*tucked;footR=R@rot((1,0,0),-115*amount if front else 90*amount)@rot((0,0,1),sign*28*amount)
        pole=root+R@(r[1]-r[0])+v((sign*.08,-.20*amount if front else .15*amount,-.04))
        last=footR@(r[-1]-r[-2]);e,a=solve2(root,target-last,L[0],L[1],pole);q=[root,e,a,a+last]
        for i,b in enumerate(bs):
            x,y=rig.bones[b];j[x],j[y]=q[i:i+2];g[b]=footR@rig.front[b]if i==2 else orient(R@rig.front[b],R@(r[i+1]-r[i]),j[y]-j[x])
    # The actual skin contact dictates vertical position, not a fixed
    # guessed sphere radius. Soles/head/ears never go below floor.
    low=rig.pose(j,g)[:,2].min();j[:,2]-=low+.005
    return j,g
def equal(a,b):
    return a.action==b.action and a.events==b.events and a.base==b.base and np.array_equal(a.joints,b.joints)and np.array_equal(a.fronts,b.fronts)and np.array_equal(a.offset,b.offset)
def generate(raw,skin,wuff):
    old=ddd.decode(raw,"approved motions");m=copy.deepcopy(old);rig=Rig(ddd.decode(skin,"approved hybrid"));w=Donor(wuff,"Wuff donor")
    assert np.array_equal(rig.bones,m.shapes[0].bone_joints)and np.array_equal(rig.bind,m.shapes[0].binds)
    tuck=[]
    for i in range(19):
        d=w.j("block_begin",i)-w.rest
        a=float(smooth(np.clip(-d[23,2]/.84,0,1)))
        if i==0:a=0.
        if i==18:a=1.
        tuck.append(fold_pose(rig,a))
    j0,g0=tuck[-1];p0=rig.pose(j0,g0);center=(p0.min(0)+p0.max(0))*.5
    # 36 equal angular steps. Shape is exactly the tightly folded pose
    # rotated rigidly, so no changing shell silhouette while rolling.
    poses=[];radii=[];contact=[];skin_low=[]
    for i in range(36):
        M=rot((1,0,0),-360*i/36);j=(j0-center)@M.T+center;g=g0@M.T;p=rig.pose(j,g)
        low=float(p[:,2].min());radii.append(float(center[2]-low));contact.append(int(p[:,2].argmin()));j[:,2]-=low+.005
        poses.append((j,g));skin_low.append(float(rig.pose(j,g)[:,2].min()))
    # Rotation zero pose matches the last curl frame, and reverse
    # opening starts from the exact same orientation.
    poses[0]=tuck[-1]
    walk=[rig.frame(j,g,"walk")for j,g in poses]
    begin=[rig.frame(j,g,"special_0")for j,g in tuck]
    end=[rig.frame(j,g,"special_1")for j,g in tuck[::-1]]
    actions={ddd.ACTIONS.index("walk"):walk}
    m.frames=[];n0=0
    for a,st,n in old.runs():
        if a in actions:m.frames+=actions[a]
        else:m.frames+=old.frames[st:st+n];n0+=n
    m.frames+=begin+end
    data=ddd.encode(m);q=ddd.decode(data,"rolling locomotion");ddd.check(q,"rolling locomotion")
    exempt={ddd.ACTIONS.index(a)for a in ("walk","special_0","special_1")}
    aa=[f for f in old.frames if f.action not in exempt];bb=[f for f in q.frames if f.action not in exempt]
    assert len(aa)==len(bb)==n0 and all(equal(a,b)for a,b in zip(aa,bb))
    for key in ("verts","uvs","binds","weights","bone_joints","bone_ids","joint_sizes"):assert np.array_equal(getattr(old.shapes[0],key),getattr(q.shapes[0],key))
    for a,b in zip(old.shapes[0].layers,q.shapes[0].layers):assert np.array_equal(a.tris,b.tris)and a.mode==b.mode and a.flags==b.flags and a.alpha==b.alpha
    # No-slip rolling distance calculated from exact support radius per
    # equal angular step; used only by disposable visual staging.
    steps=[float((radii[i]+radii[(i+1)%36])*.5*(2*np.pi/36))for i in range(36)]
    report={"source_sha256":sha(raw),"result_sha256":sha(data),"frames":len(q.frames),"unchanged_non_locomotion_frames":n0,"folded_size":np.ptp(p0,axis=0).tolist(),"walk_cycle_degrees":360,"walk_frames":36,"curl_frames":19,"open_frames":19,"radii":radii,"rolling_step_distances":steps,"total_distance":sum(steps),"shell_support_frames":sum(134<=i<529 for i in contact),"head_support_frames":sum(529<=i<777 for i in contact),"tail_support_frames":sum(i>=1229 for i in contact),"skin_min_z":min(skin_low),"visual_only":True}
    return data,report
def main():
    p=argparse.ArgumentParser();p.add_argument("--current",type=Path,required=True);p.add_argument("--skin",type=Path,required=True);p.add_argument("--wuff",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    data,report=generate(a.current.read_bytes(),a.skin.read_bytes(),a.wuff.read_bytes());a.out.mkdir(parents=True,exist_ok=True);(a.out/"JGTATU.DDD").write_bytes(data);(a.out/"armadillo-roll-report.json").write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=="__main__":main()
