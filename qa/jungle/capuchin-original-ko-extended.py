#!/usr/bin/env python3
"""Recover complete original capuchin fall, settling with horizontal hind legs.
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
def relaxed(rig,j0,f0,amount):
    # To preserve the original fall, retain original frames exactly
    # until the final settling phase. Flatten the original supine body
    # as a rigid assembly so pelvis and shoulders share a ground plane.
    # This is essential: original hips were 1.6 world units above floor,
    # which made a purely leg-only downward edit look like kneeling.
    if amount<=0:return j0.copy(),f0.copy()
    rot=Rotation.from_euler("x",-32*amount,degrees=True).as_matrix()
    center=j0[rig.chain["body"][0][0]]
    j=(j0-center)@rot.T+center;f=f0@rot.T
    # Ground register against body, not the old curled legs.
    hind=rig.chain["H1"][1]+rig.chain["H-1"][1]
    nonleg=~np.isin(rig.old.binds[:,0],hind)
    lo=rig.pose(j,f)[nonleg,2].min();j[:,2]-=amount*(lo+.01)
    for sign in (-1,1):
        js,bs=rig.chain["H"+str(sign)];r=rig.rest[js];length=np.linalg.norm(np.diff(r,axis=0),axis=1)
        hip=j[js[0]].copy();down=hip[2]-.255
        horizontal=np.sqrt(max(.04,(length[0]+length[1]-.035)**2-down**2))
        direction=unit(v((sign*.18,1,0)))
        ankle=hip+direction*horizontal;ankle[2]=.255
        # Slight, anatomically natural bend; nearly horizontal hip-knee
        # ankle progression, not descending into a kneeling silhouette.
        knee,ankle=solve_two(hip,ankle,length[0],length[1],hip+v((sign*.22,.6,.12)))
        toe=ankle+unit(v((sign*.08,1.,-.20)))*length[2]
        target=np.array([hip,knee,ankle,toe])
        # Interpolate original leg directions into the settled extension
        # using per-bone rotation and reconstruction, keeping lengths.
        q=[hip]
        for k,b in enumerate(bs):
            a,c=js[k:k+2];B0=orth(j[a],j[c],f[b])
            B1=orth(target[k],target[k+1],v((sign*.15,0,1)))
            B=blend_basis(B0,B1,amount)
            q.append(q[-1]+B[:,0]*length[k]);f[b]=B[:,1]
        j[js]=q
    lo=rig.pose(j,f)[:,2].min()
    if lo<-.01:j[:,2]-=lo+.01
    return j,f
def equal(a,b):
    return a.action==b.action and a.events==b.events and a.base==b.base and np.array_equal(a.joints,b.joints)and np.array_equal(a.fronts,b.fronts)and np.array_equal(a.offset,b.offset)
def generate(raw,original,skin):
    cur=ddd.decode(raw,"current");orig=ddd.decode(original,"original KO");rig=Rig(ddd.decode(skin,"approved"))
    repl={};orig_exact=0
    for name in ("ko_begin","ko","ko_stun","ko_end"):
        ac=ddd.ACTIONS.index(name);ids=action(orig,name);frames=[]
        for i,idx in enumerate(ids):
            f0=orig.frames[idx]
            if name=="ko_begin":amount=smooth((i-(len(ids)-15))/14.)
            elif name=="ko_end":amount=1-smooth(i/13.)
            else:amount=1.
            if amount<=0:
                frames.append(copy.deepcopy(f0));orig_exact+=1
            else:
                j,f=relaxed(rig,xyz(orig,f0),fr(orig,f0),amount)
                frames.append(make_frame(rig,j,f,ac,f0.events,f0.offset))
        repl[ac]=frames
    # KO/STUN use the same final original pose and stay at rest.
    final=repl[ddd.ACTIONS.index("ko")][0]
    repl[ddd.ACTIONS.index("ko_stun")]=[make_frame(rig,xyz(orig,final),fr(orig,final),ddd.ACTIONS.index("ko_stun")) for _ in action(orig,"ko_stun")]
    m=copy.deepcopy(cur);m.frames=[];saved=0
    for a,st,n in cur.runs():
        if a in repl:m.frames+=repl[a]
        else:m.frames+=cur.frames[st:st+n];saved+=n
    data=ddd.encode(m);q=ddd.decode(data,"relaxed KO");ddd.check(q,"relaxed KO")
    assert all(equal(x,y)for x,y in zip([f for f in cur.frames if f.action not in repl],[f for f in q.frames if f.action not in repl]))
    for act in ("ko_begin","ko","ko_stun","ko_end"):
        skinposes=[rig.pose(*pose(q,act,i))for i in range(len(action(q,act)))]
        assert min(x[:,2].min()for x in skinposes)>-.15
        assert all(np.isfinite(x).all()for x in skinposes)
    j,f=pose(q,"ko");p=rig.pose(j,f);rear={}
    for sign in (-1,1):
        name="H"+str(sign);js,bs=rig.chain[name];mask=np.isin(rig.old.binds[:,0],bs[-1:]);fp=p[mask]
        rear[name]={"joints":np.round(j[js],3).tolist(),"toe_mesh_min_z":float(fp[:,2].min()),"toe_mesh_max_z":float(fp[:,2].max()),"extension_ratio":norm(j[js[-1]]-j[js[0]])/sum(np.linalg.norm(np.diff(rig.rest[js],axis=0),axis=1))}
    report={"original_KO_frames_unchanged":orig_exact,"unchanged_non_KO_frames":saved,"frames":len(q.frames),"source_sha256":sha(raw),"result_sha256":sha(data),"final_bounds":[p.min(0).tolist(),p.max(0).tolist()],"rear":rear,"visual_only":True}
    return data,report
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--current",type=Path,required=True);ap.add_argument("--original",type=Path,required=True);ap.add_argument("--skin",type=Path,required=True);ap.add_argument("--out",type=Path,required=True);a=ap.parse_args()
    data,report=generate(a.current.read_bytes(),a.original.read_bytes(),a.skin.read_bytes());a.out.mkdir(parents=True,exist_ok=True);(a.out/"JGMONKEY.DDD").write_bytes(data);(a.out/"relaxed-ko-report.json").write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=="__main__":main()
