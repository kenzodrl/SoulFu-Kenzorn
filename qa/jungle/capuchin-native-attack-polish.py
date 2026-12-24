#!/usr/bin/env python3
"""Targeted capuchin attack and lateral KO retarget.
Uses approved Bear swipe trajectory (lot 65) and actual native Porc
shoulder-axis rotation for the strike; original Wuff lunge timings.
Only attack / KO clips change. Mesh, rig and all other action frames
are kept byte-exact. No combat behavior.
"""
from pathlib import Path
import argparse,copy,hashlib,json,math,runpy
import numpy as np
from scipy.spatial.transform import Rotation,Slerp
from sfpipe import ddd
lib=runpy.run_path(str(Path(__file__).with_name("capuchin-native-motion.py")))
Rig,Donor,v,norm,unit,orth,smooth,solve_two,make_frame,sha=[lib[x]for x in ("Rig","Donor","v","norm","unit","orth","smooth","solve_two","make_frame","sha")]

# Exact trajectory of the user's approved Bear outside-to-inside swipe
# from lote-65-bear-strike/author.py at bccd99cede47dce063f0c11f4e522a970d6db7e0.
# It is proportionally retargeted to the actual capuchin joint lengths.
BEAR=np.array([
 (0,2305,2189,183,0),(3,3590,2100,850,.12),(6,5110,2900,1560,.30),
 (8,6270,3950,2530,.50),(10,6550,5150,3210,.73),(12,5100,7240,3420,.94),
 (14,1950,8550,3070,1.0),(16,-690,8100,2760,.95),(18,-1830,6630,2370,.76),
 (20,-1270,4600,1850,.50),(24,1360,3050,670,.15),(27,2130,2360,310,.035),
 (30,2305,2189,183,0)],float)

def xyz(m,f):return f.joints.astype(float)*m.unit
def fr(m,f):return f.fronts.astype(float)/32767.
def action(m,name):
    a=ddd.ACTIONS.index(name);st,n=next((st,n)for q,st,n in m.runs()if q==a);return list(range(st,st+n))
def rot(axis,deg):return Rotation.from_rotvec(v(axis)*math.radians(deg)).as_matrix()
def shoulder_yaw(porc,i):
    j=porc.joints(i);r=j[11]-j[10]
    return math.degrees(math.atan2(r[1],r[0]))
def orient(front,oldv,newv):
    a,b=unit(oldv),unit(newv);cross=np.cross(a,b);dot=float(np.clip(np.dot(a,b),-1,1))
    if norm(cross)>.0001:
        R=Rotation.from_rotvec(unit(cross)*math.acos(dot)).as_matrix();front=R@front
    return orth(v((0,0,0)),newv,front)[:,1]

def solve_chain(rig,name,j,f,root,target,last,pole,front_hint=None,ground=False):
    js,bs=rig.chain[name];r=rig.rest[js];length=np.linalg.norm(np.diff(r,axis=0),axis=1)
    wrist=target-last
    # Exact support foot registration; modest native squash/stretch
    # only when needed as the body leans, never detaching an arm.
    needed=norm(wrist-root)/(length[0]+length[1]-.005)
    stretch=min(1.12,max(1.,needed)) if ground else 1.
    q1,q2=solve_two(root,wrist,length[0]*stretch,length[1]*stretch,pole)
    j[js]=[root,q1,q2,q2+last]
    for k,b in enumerate(bs):
        hint=rig.front[b]if front_hint is None else front_hint[k]
        f[b]=orient(hint,r[k+1]-r[k],j[js[k+1]]-j[js[k]])
    return norm(j[js[-1]]-target)

def ground_register(rig,j,f,clearance=0):
    skin=rig.pose(j,f);low=float(skin[:,2].min())
    if low<-.025:j[:,2]+=-low-.01
    if clearance is not None and clearance>=0:
        low=float(rig.pose(j,f)[:,2].min())
        if low>clearance+.045:j[:,2]-=low-clearance
    return j,f

def swipe_pose(rig,porc,sign,t):
    # Map 51 authored Porc poses onto the approved 31-tick Bear sweep,
    # preserving native shoulder rotation and the donor impact phase.
    # Wind-up twists out, then the whole chest turns as paw crosses.
    pidx=int(round(np.interp(t,[0,8,10,14,18,24,30],[0,15,26,33,40,45,50])))+porc.runs["slash_right"][0]
    yaw0=shoulder_yaw(porc,porc.runs["slash_right"][0])
    yaw=(shoulder_yaw(porc,pidx)-yaw0)*(-sign)*.92
    # The end of the donor clip has a small residual shoulder turn:
    # finish at the exact approved standing pose.
    if t>24:yaw*= (30-t)/6
    bx,by,bz,strength=[float(np.interp(t,BEAR[:,0],BEAR[:,i]))for i in range(1,5)]
    load=smooth(min(t/10.,1.))*(1-smooth((t-10)/5.))
    pitch=8*load-13*strength
    # Pelvis stays over the support polygon, shoulders visibly shift
    # forward during impact, opposite paw and both feet stay fixed.
    body_js,bb=rig.chain["body"];pel=rig.rest[body_js[0]]
    pos=pel+v((-sign*.055*load+sign*.06*strength,-.105*load+.18*strength,-.04*load-.10*strength))
    R=rot((0,0,1),yaw)@rot((1,0,0),pitch)
    def body(p):return pos+R@(p-pel)
    j=rig.rest.copy();f=rig.front.copy();j[body_js]=[body(q)for q in rig.rest[body_js]];f[bb[0]]=R@rig.front[bb[0]]
    max_support=0.
    for name in ("F1","F-1","H1","H-1"):
        js,bs=rig.chain[name];r=rig.rest[js];root=body(r[0]);pole=body(r[1]);last=r[3]-r[2]
        target=r[3].copy()
        if name=="F"+str(sign):
            # Lateral load, fast forward extension on tick 14, cross
            # the midline and follow through on ticks 16-18.
            target+=v((sign*(bx-2305)*.00034,(by-2189)*.000255,(bz-183)*.00037))
            tangent=v((sign*(np.interp(min(30,t+1),BEAR[:,0],BEAR[:,1])-np.interp(max(0,t-1),BEAR[:,0],BEAR[:,1]))*.00034,
              (np.interp(min(30,t+1),BEAR[:,0],BEAR[:,2])-np.interp(max(0,t-1),BEAR[:,0],BEAR[:,2]))*.000255,0))
            hand=unit(v((0,.54,-.38))+.60*tangent)*norm(last)
            last=unit((1-strength)*last+strength*hand)*norm(last)
            pole+=v((sign*(.24+.18*load),-.10*load,.20*load))
            err=solve_chain(rig,name,j,f,root,target,last,pole,[R@rig.front[b]for b in bs])
        else:
            # All three support limbs remain registered to the floor.
            err=solve_chain(rig,name,j,f,root,target,last,pole,[R@rig.front[b]for b in bs],ground=True)
            max_support=max(max_support,err)
    # Gaze follows the strike without losing the capuchin identity.
    js,bs=rig.chain["head"];rr=rig.rest[js];a=body(rr[0]);D=rot((0,0,1),yaw*.55)@rot((1,0,0),pitch*.46)
    j[js]=[a,a+D@(rr[1]-rr[0])];f[bs[0]]=orth(*j[js],D@rig.front[bs[0]])[:,1]
    js,bs=rig.chain["tail"];rr=rig.rest[js];q=[body(rr[0])]
    # The prehensile tail counterbalances the same native torso turn.
    D=rot((0,0,1),-yaw*.38)@rot((1,0,0),pitch*.32)
    for k,b in enumerate(bs):
        q.append(q[-1]+D@(rr[k+1]-rr[k]));f[b]=orth(q[-2],q[-1],D@rig.front[b])[:,1]
    j[js]=q
    # Maintain ground contact and preserve the exact boundary poses.
    if t in (0,30):return rig.rest.copy(),rig.front.copy(),0.
    j,f=ground_register(rig,j,f,clearance=0)
    return j,f,max_support

def pounce_pose(rig,m,f,t,n):
    j=xyz(m,f);front=fr(m,f)
    # Preserve native Wuff-derived crouch, body lift, leg drive and
    # landing. Redirect only the forelimbs at the airborne contact.
    launch=smooth((t-7)/6)*(1-smooth((t-24)/9.))
    if launch<.001:return j,front
    for sign in (-1,1):
        name="F"+str(sign);js,bs=rig.chain[name];r=rig.rest[js]
        root=j[js[0]];last=j[js[3]]-j[js[2]]
        # Forward-project both paws in the middle of the real Wuff
        # airborne interval, then return to its native planted feet.
        desired=root+v((sign*.25,1.65,-.97-.28*smooth((t-17)/7)))
        target=(1-launch)*j[js[-1]]+launch*desired
        last=unit((1-launch)*last+launch*v((sign*.05,.65,-.36)))*norm(r[3]-r[2])
        pole=j[js[1]]+v((sign*.08,.18*launch,.19*launch))
        solve_chain(rig,name,j,front,root,target,last,pole,front[bs].copy())
    j,front=ground_register(rig,j,front,clearance=None)
    return j,front

def side_fall_pose(rig,porc,old_m,old_first,t,n):
    # Porc's authored KO has a straightforward loss of balance rather
    # than Wuff's rolling tumble. Map the actual torso tilt to a single
    # lateral collapse; maintain native action duration 27 frames.
    st=porc.runs["ko_begin"][0];idx=st+t;pj=porc.joints(idx);p0=porc.rest_j
    tilt=math.degrees(math.acos(float(np.clip(np.dot(unit(pj[3]-pj[2]),unit(p0[3]-p0[2])),-1,1))))
    # Use native measured torso angle to drive the fall, including
    # recoil timing, but cap it to a 90-degree side rest.
    native_peaks=[]
    for k in range(t+1):
        z=porc.joints(st+k);native_peaks.append(math.degrees(math.acos(float(np.clip(np.dot(unit(z[3]-z[2]),unit(p0[3]-p0[2])),-1,1)))))
    progress=float(smooth(max(native_peaks)/139.6))
    # Original Porc first pivots in place; shift body weight and let
    # knees/forelimbs give way before resting on its side.
    buckle=smooth((t-1)/6)*(1-smooth((t-8)/10))
    roll=90*progress
    if t==n-1:roll=90;progress=1.
    body_js,bb=rig.chain["body"];pel=rig.rest[body_js[0]]
    pos=pel+v((.58*progress,-.10*progress,-.35*buckle-.70*progress))
    R=rot((0,1,0),roll)@rot((1,0,0),-8*buckle+5*progress)
    def body(p):return pos+R@(p-pel)
    j=rig.rest.copy();f=rig.front.copy();j[body_js]=[body(q)for q in rig.rest[body_js]];f[bb[0]]=R@rig.front[bb[0]]
    for name in ("F1","F-1","H1","H-1"):
        js,bs=rig.chain[name];r=rig.rest[js];sign=1 if name.endswith("1")and not name.endswith("-1")else -1
        q=[body(r[0])]
        # Legs naturally bend under the body, then unfurl. Native Porc
        # limb changes provide direction; avoid the cramped Wuff roll.
        isfront=name.startswith("F")
        didx=[11,13,15]if sign>0 else [10,12,14]
        if not isfront:didx=[5,7,9]if sign>0 else [4,6,8]
        for k,b in enumerate(bs):
            base=r[k+1]-r[k];L=norm(base)
            if k<2:delta=(pj[didx[min(k+1,2)]]-pj[didx[k]])-(p0[didx[min(k+1,2)]]-p0[didx[k]])
            else:delta=v((0,0,0))
            # Modest flex during collapse, long relaxed limbs at rest.
            bend=base+v((0,.20*buckle, .27*buckle))+delta*.16*buckle
            final=v((sign*.12,.22 if isfront else -.18,-1.0 if k<2 else -.42))
            if k==2:final+=v((0,.38,0))
            direct=unit((1-progress)*unit(bend)+progress*unit(final))
            q.append(q[-1]+R@(direct*L))
            f[b]=orth(q[-2],q[-1],R@rig.front[b])[:,1]
        j[js]=q
    js,bs=rig.chain["head"];r=rig.rest[js];a=body(r[0]);D=R@rot((1,0,0),-13*progress)
    j[js]=[a,a+D@(r[1]-r[0])];f[bs[0]]=orth(*j[js],D@rig.front[bs[0]])[:,1]
    js,bs=rig.chain["tail"];r=rig.rest[js];q=[body(r[0])]
    # Relax the curled tail lengthwise across the ground instead of
    # winding it around the body in a "ball".
    end_directions=[v((.02,-1.,-.08)),v((-.18,-.93,-.05)),v((-.28,-.92,.05))]
    for k,b in enumerate(bs):
        original=R@(r[k+1]-r[k]);direct=unit((1-progress)*unit(original)+progress*unit(end_directions[k]))
        q.append(q[-1]+direct*norm(r[k+1]-r[k]));f[b]=orth(q[-2],q[-1],R@rig.front[b])[:,1]
    j[js]=q
    # Begin at the original Wuff-derived recoil state, blending only
    # across four source ticks; this avoids a visible transition pop
    # from the unchanged stun action.
    blend=smooth(t/4.)
    if t<4:
        j0=xyz(old_m,old_first);f0=fr(old_m,old_first);j=(1-blend)*j0+blend*j
        f=np.array([orth(j[a],j[b],(1-blend)*f0[i]+blend*f[i])[:,1]for i,(a,b)in enumerate(rig.bones)])
    if t==0:return xyz(old_m,old_first),fr(old_m,old_first)
    j, f=ground_register(rig,j,f,clearance=0.02*(1-progress))
    return j,f

def frame_equal(a,b):
    return a.action==b.action and a.events==b.events and a.base==b.base and np.array_equal(a.joints,b.joints)and np.array_equal(a.fronts,b.fronts)and np.array_equal(a.offset,b.offset)

def main():
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    raw=(a.data/"JGMONKEY.DDD").read_bytes();old=ddd.decode(raw,"JGMONKEY");m=copy.deepcopy(old)
    source=ddd.decode((a.data/"JGMONOLD.DDD").read_bytes(),"approved V1");rig=Rig(source)
    assert np.array_equal(rig.old.binds,m.shapes[0].binds) and np.array_equal(rig.bones,m.shapes[0].bone_joints)
    porc=Donor((a.data/"PORCANIM.DDD").read_bytes(),"PORCANIM")
    replace={};report={}
    for name,sign in [("slash_right",-1),("slash_left",1)]:
        ac=ddd.ACTIONS.index(name);frames=[];support=[]
        for t in range(31):
            j,f,err=swipe_pose(rig,porc,sign,t);support.append(err)
            frames.append(make_frame(rig,j,f,ac,8 if t==14 else 0,(0,0)))
        replace[ac]=frames;report[name]=dict(frames=31,contact_tick=14,max_support_target_error=max(support))
    ac=ddd.ACTIONS.index("bash_left");fs=action(old,"bash_left");frames=[]
    for t,i in enumerate(fs):
        j,f=pounce_pose(rig,old,old.frames[i],t,len(fs))
        frames.append(make_frame(rig,j,f,ac,old.frames[i].events,old.frames[i].offset))
    replace[ac]=frames;report["pounce"]=dict(frames=len(fs),native_launch=True,forward_paw_contact_range=[13,23])
    ko_ids=action(old,"ko_begin");n=porc.runs["ko_begin"][1];poses=[]
    for t in range(n):poses.append(side_fall_pose(rig,porc,old,old.frames[ko_ids[0]],t,n))
    ac=ddd.ACTIONS.index("ko_begin");replace[ac]=[make_frame(rig,j,f,ac)for j,f in poses]
    j,f=poses[-1];ac=ddd.ACTIONS.index("ko");replace[ac]=[make_frame(rig,j,f,ac)]
    # Exact final side-rest pose remains down during KO-stun, too.
    ac=ddd.ACTIONS.index("ko_stun");replace[ac]=[make_frame(rig,j,f,ac)for _ in action(old,"ko_stun")]
    # A separate native recovery action is still available; its
    # get-up timing follows the original 28 frames, no automatic revival.
    ac=ddd.ACTIONS.index("ko_end");recover=[]
    for t in range(len(action(old,"ko_end"))):
        idx=int(round((n-1)*(1-t/(len(action(old,"ko_end"))-1))))
        q,g=poses[idx]
        if t==len(action(old,"ko_end"))-1:q=rig.rest.copy();g=rig.front.copy()
        recover.append(make_frame(rig,q,g,ac))
    replace[ac]=recover
    report["death"]=dict(frames=n,source="PORCANIM native KO timing and torso tilt",lateral_roll_limit_degrees=90,final_hold=True,recovery_frames=len(recover))
    # Reuse every non-target frame unchanged, even their native events.
    new=[];saved=0
    for act,st,num in old.runs():
        if act in replace:new+=replace[act]
        else:new+=old.frames[st:st+num];saved+=num
    m.frames=new;data=ddd.encode(m);q=ddd.decode(data,"JGMONKEY");ddd.check(q,"JGMONKEY")
    for ac,_,_ in old.runs():
        if ac in replace:continue
        aa=[f for f in old.frames if f.action==ac];bb=[f for f in q.frames if f.action==ac]
        assert len(aa)==len(bb)and all(frame_equal(x,y)for x,y in zip(aa,bb))
    s0=old.shapes[0];s=q.shapes[0]
    for k in ("verts","uvs","binds","weights","bone_joints","joint_sizes","bone_ids"):assert np.array_equal(getattr(s0,k),getattr(s,k))
    for x,y in zip(s0.layers,s.layers):assert np.array_equal(x.tris,y.tris)and x.flags==y.flags and x.mode==y.mode and x.alpha==y.alpha
    # Actual native-space skin bounds and support contact consistency
    # check for new actions, not a substitute for native screenshots.
    metrics={}
    for ac,changed in replace.items():
        fs=[x for x in q.frames if x.action==ac];minz=1e9;maxz=-1e9;max_step=0;prev=None
        for f in fs:
            pp=rig.pose(xyz(q,f),fr(q,f));assert np.isfinite(pp).all()
            minz=min(minz,float(pp[:,2].min()));maxz=max(maxz,float(pp[:,2].max()))
            if prev is not None:max_step=max(max_step,float(np.max(np.linalg.norm(pp-prev,axis=1))))
            prev=pp
        metrics[ddd.action_name(ac)]=dict(min_z=minz,max_z=maxz,max_consecutive_vertex_step=max_step)
        assert minz>-.12 and max_step<2.5,(ddd.action_name(ac),minz,max_step)
    end=rig.pose(*[xyz(q,q.frames[action(q,"ko")[0]]),fr(q,q.frames[action(q,"ko")[0]])])
    assert end[:,2].min()>-.10 and end[:,2].max()<2.8
    result=dict(source_sha256=sha(raw),result_sha256=sha(data),texture_sha256=sha((a.data/"JGMONKT.JPG").read_bytes()),frames=len(q.frames),
        unchanged_non_target_frames=saved,rig_and_mesh_unchanged=True,report=report,metrics=metrics,ko_final_skin_bounds=[end.min(0).tolist(),end.max(0).tolist()],visual_only=True)
    a.out.mkdir(parents=True,exist_ok=True);(a.out/"JGMONKEY.DDD").write_bytes(data);(a.out/"attack-polish-report.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=="__main__":main()
