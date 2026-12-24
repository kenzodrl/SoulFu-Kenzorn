#!/usr/bin/env python3
"""Preserve preferred original capuchin KO pose, relax hind legs onto floor.
Only KO tracks change; all attack/locomotion/hurt data from ac0c60 are preserved.
"""
from pathlib import Path
import argparse,copy,hashlib,json,runpy
import numpy as np
from scipy.spatial.transform import Rotation,Slerp
from sfpipe import ddd
lib=runpy.run_path(str(Path(__file__).with_name("capuchin-native-motion.py")))
Rig,v,norm,unit,orth,smooth,solve_two,make_frame,sha=[lib[x]for x in ("Rig","v","norm","unit","orth","smooth","solve_two","make_frame","sha")]
def action(m,name):
    a=ddd.ACTIONS.index(name);st,n=next((st,n)for q,st,n in m.runs()if q==a);return list(range(st,st+n))
def xyz(m,f):return f.joints.astype(float)*m.unit
def fr(m,f):return f.fronts.astype(float)/32767.
def pose(m,act,t=0):
    f=m.frames[action(m,act)[t]];return xyz(m,f),fr(m,f)
def blend_basis(a,b,t):
    return Slerp([0,1],Rotation.from_matrix(np.array([a,b])))([t]).as_matrix()[0]
def target_pose(rig,orig):
    j,f=pose(orig,"ko")
    # Preserve preferred original body/head/arm /tail placement. Both
    # rear legs extend away from belly, towards +Y, independent sides.
    for sign in (-1,1):
        js,bs=rig.chain["H"+str(sign)];r=rig.rest[js].copy();length=np.linalg.norm(np.diff(r,axis=0),axis=1)
        hip=j[js[0]].copy()
        # Keep the high pelvis of original supine pose, extend upper and
        # lower leg as far as anatomically possible to the ground.
        down=hip[2]-.26
        horizontal=np.sqrt(max(.04,(length[0]+length[1]-.018)**2-down**2))
        vec=unit(v((sign*.52,1.,0.)))
        ankle=hip+vec*horizontal;ankle[2]=.26
        knee,ankle=solve_two(hip,ankle,length[0],length[1],hip+v((sign*.4,.5,-.65)))
        # A relaxed foot is aligned with the extended leg. The mesh's
        # sole rests on the floor rather than pointing vertically up.
        toe=ankle+unit(v((sign*.20,1.,-.24)))*length[2]
        j[js]=[hip,knee,ankle,toe]
        for k,b in enumerate(bs):
            # Anatomical front is +Y for rest, but as the leg extends
            # backwards away from the head its knees/toes face upward.
            # A transported reference avoids twisting the foot skin.
            d=j[js[k+1]]-j[js[k]]
            hint=v((0,0,1))
            if k<2:hint=v((sign*.4,0,1))
            f[b]=orth(j[js[k]],j[js[k+1]],hint)[:,1]
    # Correct whole model only for global floor. Original points, head
    # and hands remain exact relative to the body.
    lo=rig.pose(j,f)[:,2].min();j[:,2]-=lo+.01
    return j,f
def interpolate(rig,start,finish,t):
    j0,f0=start;j1,f1=finish
    bj,bb=rig.chain["body"];b=bb[0]
    M0=orth(*j0[bj],f0[b]);M1=orth(*j1[bj],f1[b])
    R=blend_basis(M0,M1,t);p=(1-t)*j0[bj[0]]+t*j1[bj[0]]
    j=j0.copy();f=f0.copy()
    L=(1-t)*norm(j0[bj[1]]-j0[bj[0]])+t*norm(j1[bj[1]]-j1[bj[0]])
    j[bj]=[p,p+R[:,0]*L];f[b]=R[:,1]
    for name,(js,bs) in rig.chain.items():
        if name=="body":continue
        root0=M0.T@(j0[js[0]]-j0[bj[0]]);root1=M1.T@(j1[js[0]]-j1[bj[0]])
        q=p+R@((1-t)*root0+t*root1);j[js[0]]=q
        for k,b in enumerate(bs):
            a,c=js[k:k+2]
            B0=M0.T@orth(j0[a],j0[c],f0[b]);B1=M1.T@orth(j1[a],j1[c],f1[b])
            B=R@blend_basis(B0,B1,t)
            L=(1-t)*norm(j0[c]-j0[a])+t*norm(j1[c]-j1[a])
            j[c]=j[a]+B[:,0]*L;f[b]=B[:,1]
    lo=rig.pose(j,f)[:,2].min();j[:,2]-=lo+.01
    return j,f
def equal(a,b):
    return a.action==b.action and a.events==b.events and a.base==b.base and np.array_equal(a.joints,b.joints)and np.array_equal(a.fronts,b.fronts)and np.array_equal(a.offset,b.offset)
def generate(raw,original,skin):
    cur=ddd.decode(raw,"current");orig=ddd.decode(original,"original KO");rig=Rig(ddd.decode(skin,"approved"))
    final=target_pose(rig,orig);start=pose(cur,"ko_begin")
    n=len(action(cur,"ko_begin"));poses=[]
    for i in range(n):
        # Controlled direct fall onto the back, using exact endpoint
        # orientations rather than repeating the original rolling arc.
        t=smooth((i-1)/(n-5))
        poses.append(start if i==0 else final if i>=n-4 else interpolate(rig,start,final,t))
    repl={}
    for name,path in [("ko_begin",poses),("ko",[final]),("ko_stun",[final]*len(action(cur,"ko_stun")))]:
        a=ddd.ACTIONS.index(name);repl[a]=[make_frame(rig,j,f,a)for j,f in path]
    a=ddd.ACTIONS.index("ko_end");nrec=len(action(cur,"ko_end"));repl[a]=[make_frame(rig,*interpolate(rig,final,(rig.rest,rig.front),smooth(i/(nrec-1))),a)for i in range(nrec)]
    m=copy.deepcopy(cur);m.frames=[];saved=0
    for a,st,n in cur.runs():
        if a in repl:m.frames+=repl[a]
        else:m.frames+=cur.frames[st:st+n];saved+=n
    data=ddd.encode(m);q=ddd.decode(data,"relaxed KO");ddd.check(q,"relaxed KO")
    assert all(equal(x,y)for x,y in zip(cur.frames,q.frames)if x.action not in repl)
    for act in ("ko_begin","ko","ko_stun","ko_end"):
        skinposes=[rig.pose(*pose(q,act,i))for i in range(len(action(q,act)))]
        assert min(x[:,2].min()for x in skinposes)>-.06
        assert all(np.isfinite(x).all()for x in skinposes)
    j,f=pose(q,"ko");p=rig.pose(j,f);rear={}
    for sign in (-1,1):
        name="H"+str(sign);js,bs=rig.chain[name];mask=np.isin(rig.old.binds[:,0],bs[-1:]);fp=p[mask]
        rear[name]={"joints":np.round(j[js],3).tolist(),"toe_mesh_min_z":float(fp[:,2].min()),"toe_mesh_max_z":float(fp[:,2].max()),"extension_ratio":norm(j[js[-1]]-j[js[0]])/sum(np.linalg.norm(np.diff(rig.rest[js],axis=0),axis=1))}
    report={"unchanged_non_KO_frames":saved,"frames":len(q.frames),"source_sha256":sha(raw),"result_sha256":sha(data),"final_bounds":[p.min(0).tolist(),p.max(0).tolist()],"rear":rear,"visual_only":True}
    return data,report
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--current",type=Path,required=True);ap.add_argument("--original",type=Path,required=True);ap.add_argument("--skin",type=Path,required=True);ap.add_argument("--out",type=Path,required=True);a=ap.parse_args()
    data,report=generate(a.current.read_bytes(),a.original.read_bytes(),a.skin.read_bytes());a.out.mkdir(parents=True,exist_ok=True);(a.out/"JGMONKEY.DDD").write_bytes(data);(a.out/"relaxed-ko-report.json").write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=="__main__":main()
