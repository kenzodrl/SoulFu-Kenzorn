#!/usr/bin/env python3
"""Capuchin alternative overhead strike. Only slash actions are replaced;
approved death and all remaining native actions preserved verbatim.
"""
from pathlib import Path
import argparse,copy,json,runpy
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.interpolate import PchipInterpolator
from sfpipe import ddd
lib=runpy.run_path(str(Path(__file__).with_name("capuchin-native-motion.py")))
Rig,v,norm,unit,orth,smooth,solve_two,make_frame,sha=[lib[x]for x in ("Rig","v","norm","unit","orth","smooth","solve_two","make_frame","sha")]
def action(m,name):
    a=ddd.ACTIONS.index(name);st,n=next((st,n)for q,st,n in m.runs()if q==a);return list(range(st,st+n))
def rot(axis,deg):return Rotation.from_rotvec(v(axis)*np.deg2rad(deg)).as_matrix()
def orient(h,old,new):
    a,b=unit(old),unit(new);cross=np.cross(a,b);dot=float(np.clip(np.dot(a,b),-1,1))
    if norm(cross)>.0001:h=Rotation.from_rotvec(unit(cross)*np.arccos(dot)).as_matrix()@h
    return orth(v((0,0,0)),new,h)[:,1]
def solve_chain(rig,name,j,f,root,target,last,pole,R,stretch=False):
    js,bs=rig.chain[name];r=rig.rest[js];L=np.linalg.norm(np.diff(r,axis=0),axis=1);wrist=target-last
    k=min(1.10,max(1.,norm(wrist-root)/(L[0]+L[1]-.004)))if stretch else 1.
    e,w=solve_two(root,wrist,L[0]*k,L[1]*k,pole);j[js]=[root,e,w,w+last]
    for i,b in enumerate(bs):
        f[b]=orient(R@rig.front[b],R@(r[i+1]-r[i]),j[js[i+1]]-j[js[i]])
    return norm(j[js[-1]]-target)
# Timing inspired by approved Bear heavy strike: distinct anticipation,
# swift downward impact, held contact and relaxed recovery. One planted
# hand, two planted feet. Values in capuchin native model units.
# t, hand x,y,z, body y,z,pitch,yaw
KEY=np.array([
(0,1.11,1.31,.15,0,0,0,0),
(4,1.24,1.20,.70,-.025,.015,4,5),
(8,1.46,.87,2.02,-.06,.045,10,12),
(12,1.36,.49,3.25,-.10,.075,14,15),
(16,1.24,.58,3.80,-.12,.08,15,14),
(18,1.23,1.02,3.65,-.07,.02,11,10),
(20,1.13,1.81,2.75,.08,-.04,-5,-4),
(22,.95,2.64,.95,.22,-.15,-19,-12),
(23,.89,2.83,.23,.27,-.20,-23,-16),
(25,.89,2.77,.19,.26,-.21,-22,-14),
(27,1.00,2.48,.45,.19,-.14,-15,-8),
(30,1.06,1.88,.37,.09,-.06,-6,-3),
(34,1.11,1.31,.15,0,0,0,0)],float)
interp=PchipInterpolator(KEY[:,0],KEY[:,1:],axis=0)
def slam(rig,t,sign):
    if t in (0,34):return rig.rest.copy(),rig.front.copy(),0
    x,y,z,dy,dz,pitch,yaw=interp(t)
    j=rig.rest.copy();f=rig.front.copy();bj,bb=rig.chain["body"];pel=rig.rest[bj[0]]
    R=rot((0,0,1),sign*yaw)@rot((1,0,0),pitch)
    pos=pel+v((-sign*.08*smooth(t/16)*(1-smooth((t-16)/7)),dy,dz))
    body=lambda p:pos+R@(p-pel)
    j[bj]=[body(q)for q in rig.rest[bj]];f[bb[0]]=R@rig.front[bb[0]]
    error=0.
    for name in ("F1","F-1","H1","H-1"):
        js,bs=rig.chain[name];r=rig.rest[js];root=body(r[0]);last=r[-1]-r[-2]
        target=r[-1].copy();pole=body(r[1])
        if name=="F"+str(sign):
            target=v((sign*x,y,z))
            # Direction follows the strike tangent, with knuckles
            # pointing downward at ground contact, not a twisted wrist.
            raise_=smooth(t/10.)*(1-smooth((t-16)/4.))
            hit=smooth((t-17)/6.)*(1-smooth((t-25)/7.))
            hand=unit(v((sign*.12,.42,.9))*raise_+v((sign*.04,.52,-.85))*hit+unit(last)*(1-raise_)*(1-hit))
            last=hand*norm(last)
            pole+=v((sign*(.46*raise_+.14*hit),-.26*raise_+.07*hit,.70*raise_+.24*hit))
            solve_chain(rig,name,j,f,root,target,last,pole,R,False)
        else:
            error=max(error,solve_chain(rig,name,j,f,root,target,last,pole,R,True))
    js,bs=rig.chain["head"];r=rig.rest[js];a=body(r[0]);D=rot((0,0,1),sign*yaw*.35)@rot((1,0,0),pitch*.52)
    j[js]=[a,a+D@(r[1]-r[0])];f[bs[0]]=orth(*j[js],D@rig.front[bs[0]])[:,1]
    js,bs=rig.chain["tail"];r=rig.rest[js];q=[body(r[0])];D=rot((0,0,1),-sign*yaw*.45)@rot((1,0,0),pitch*.40)
    for k,b in enumerate(bs):
        q.append(q[-1]+D@(r[k+1]-r[k]));f[b]=orth(q[-2],q[-1],D@rig.front[b])[:,1]
    j[js]=q
    # Do not sink below floor: place the whole animal on the registered
    # support plane. A small body tuck keeps all support limbs natural.
    lo=rig.pose(j,f)[:,2].min()
    if lo<-.015:j[:,2]-=lo+.01
    elif lo>.02:j[:,2]-=lo-.01
    return j,f,error
def equal(a,b):
    return a.action==b.action and a.events==b.events and a.base==b.base and np.array_equal(a.joints,b.joints)and np.array_equal(a.fronts,b.fronts)and np.array_equal(a.offset,b.offset)
def generate(raw,skin):
    m=ddd.decode(raw,"approved KO");rig=Rig(ddd.decode(skin,"V1"));q=copy.deepcopy(m);repl={};report={}
    for name,sign in [("slash_right",-1),("slash_left",1)]:
        a=ddd.ACTIONS.index(name);fs=[];errors=[];paws=[];bounds=[]
        for t in range(35):
            j,f,e=slam(rig,t,sign);errors.append(e);paws.append(j[rig.chain["F"+str(sign)][0][-1]].tolist())
            pp=rig.pose(j,f);bounds.append(pp.min(0).tolist())
            fs.append(make_frame(rig,j,f,a,8 if t==23 else 0,(0,0)))
        repl[a]=fs;report[name]={"contact_tick":23,"frame_count":35,"paw_at_raise":paws[16],"paw_at_impact":paws[23],"max_support_error":max(errors),"min_skin_z":min(x[2]for x in bounds)}
    q.frames=[];saved=0
    for a,st,n in m.runs():
        if a in repl:q.frames+=repl[a]
        else:q.frames+=m.frames[st:st+n];saved+=n
    data=ddd.encode(q);c=ddd.decode(data,"overhead");ddd.check(c,"overhead")
    aa=[f for f in m.frames if f.action not in repl];bb=[f for f in c.frames if f.action not in repl]
    assert len(aa)==len(bb)==saved and all(equal(x,y)for x,y in zip(aa,bb))
    for k in ("verts","uvs","binds","weights","bone_joints","joint_sizes","bone_ids"):assert np.array_equal(getattr(m.shapes[0],k),getattr(c.shapes[0],k))
    for x,y in zip(m.shapes[0].layers,c.shapes[0].layers):assert np.array_equal(x.tris,y.tris)and x.flags==y.flags and x.mode==y.mode and x.alpha==y.alpha
    result={"source_sha256":sha(raw),"result_sha256":sha(data),"frames":len(c.frames),"unchanged_non_slash_frames":saved,"report":report,"visual_only":True}
    return data,result
def main():
    p=argparse.ArgumentParser();p.add_argument("--current",type=Path,required=True);p.add_argument("--skin",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    data,report=generate(a.current.read_bytes(),a.skin.read_bytes());a.out.mkdir(parents=True,exist_ok=True);(a.out/"JGMONKEY.DDD").write_bytes(data);(a.out/"overhead-report.json").write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=="__main__":main()
