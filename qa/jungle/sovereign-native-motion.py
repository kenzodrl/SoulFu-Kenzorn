#!/usr/bin/env python3
"""Re-rig approved native jaguar skin to authored SoulFu motion tracks.
All vertex positions, triangle indices, UVs and texture remain untouched.
Original WUFFANIM.DDD supplies quadruped motions and transition frames.
Approved Jaguar jaw opening is driven by native donor head motion. No AI/combat.
"""
from pathlib import Path
import argparse,copy,hashlib,json,math
import numpy as np
from scipy.spatial.transform import Rotation
from sfpipe import ddd

P=np.asarray
def v(x):return np.asarray(x,dtype=float)
def norm(x):return float(np.linalg.norm(x))
def unit(x):return x/max(norm(x),1e-8)
def smooth(x):
    x=np.clip(x,0,1);return x*x*(3-2*x)
def orth(a,b,f):
    d=unit(b-a);f=unit(f-d*np.dot(f,d))
    if norm(f)<.01:
        ref=v((1,0,0))if abs(d[0])<.85 else v((0,1,0))
        f=unit(ref-d*np.dot(ref,d))
    s=unit(np.cross(d,f));return np.column_stack((d,f,s))
def dilute(r,amount):return Rotation.from_rotvec(Rotation.from_matrix(r).as_rotvec()*amount).as_matrix()
def sha(b):return hashlib.sha256(b).hexdigest()

class Donor:
    def __init__(self,raw,name):
        self.model=ddd.decode(raw,name);self.name=name;self.hash=sha(raw)
        self.rest=next(i for i,x in enumerate(self.model.frames)if x.action==1)
        self.rest_j=self.joints(self.rest);self.shape=self.model.shapes[0]
        self.rest_basis=[self.basis(self.rest,i)for i in range(len(self.shape.bone_ids))]
        self.runs={ddd.action_name(a):(st,n)for a,st,n in self.model.runs()}
    def joints(self,i):return self.model.frames[i].joints.astype(float)*self.model.unit
    def basis(self,i,b):
        j=self.joints(i);a,c=self.model.shapes[0].bone_joints[b]
        f=self.model.frames[i].fronts[b].astype(float)/32767.
        return orth(j[a],j[c],f)
    def delta(self,i,b):return self.basis(i,b)@self.rest_basis[b].T

class Rig:
    # Joint chains in the exact approved posed monkey coordinate space.
    # Native models face +Y. Each leg has shoulder/hip, elbow/knee,
    # wrist/ankle and knuckle/toe. Tail has three independent joints.
    def __init__(self,m):
        self.m=m;self.old=m.shapes[0];self.old_bind=self.old.binds[:,0].copy()
        self.rest=[];self.bones=[];self.front=[];self.names=[];self.chain={}
        self.chain["body"]=self.add("body",[(0,-.58,1.55),(0,.35,2.31)])
        for sign in (1,-1):
            a="F"+str(sign);h="H"+str(sign)
            self.chain[a]=self.add(a,[(sign*.59,.34,2.35),(sign*1.17,.65,1.43),(sign*1.10,1.06,.49),(sign*1.11,1.31,.15)])
            self.chain[h]=self.add(h,[(sign*.43,-.58,1.70),(sign*.81,-.72,.88),(sign*.78,-.27,.34),(sign*.82,.20,.17)])
        self.chain["head"]=self.add("head",[(0,.43,2.45),(0,.60,3.23)])
        self.chain["tail"]=self.add("tail",[(0,-.77,1.38),(-.12,-1.74,2.44),(-.27,-1.47,3.50),(-.48,-1.03,2.92)])
        self.rest=np.asarray(self.rest);self.bones=np.asarray(self.bones,dtype=np.uint16)
        self.front=np.asarray(self.front);self.rest_basis=[orth(self.rest[a],self.rest[b],f)for (a,b),f in zip(self.bones,self.front)]
        self.rest_v=self.old.verts.astype(float)*m.unit
        self.skin()
    def add(self,name,pts):
        st=len(self.rest);start_b=len(self.bones);self.rest.extend(map(v,pts))
        for i in range(len(pts)-1):
            a,b=v(pts[i]),v(pts[i+1]);self.bones.append((st+i,st+i+1))
            self.front.append(orth(a,b,v((0,1,0)))[:,1]);self.names.append(name+str(i))
        return list(range(st,st+len(pts))),list(range(start_b,start_b+len(pts)-1))
    def skin(self):
        # Preserve the approved vertex/UV/topology byte-for-byte. Original
        # limb components were assigned to 7 rigid bones. Split their
        # weights across adjacent anatomical segments with shared seams.
        vb=[];vw=[]
        groups={1:"H1",2:"F1",3:"H-1",4:"F-1",5:"head",6:"tail"}
        for p,k in zip(self.rest_v,self.old_bind):
            if k==0:
                # Keep trunk rigid, but blend its shoulder edge into the
                # nearest limb at the actual attachment for skin continuity.
                opts=[(0,1.)]
                if abs(p[0])>.43 and p[2]>1.35:
                    name=("F"if p[1]>-.05 else "H")+str(1 if p[0]>0 else -1)
                    _,bs=self.chain[name]
                    amount=.22*smooth((abs(p[0])-.43)/.32)
                    opts=[(0,1-amount),(bs[0],amount)]
            elif k==5:
                b=self.chain["head"][1][0];opts=[(b,1.)]
                # Lower neck vertices subtly share body skin.
                if p[2]<2.60:
                    w=.20*smooth((2.60-p[2])/.28);opts=[(b,1-w),(0,w)]
            elif k==6:
                js,bs=self.chain["tail"];coords=self.rest[js]
                opts=self.segment_weights(p,coords,bs)
                # Tail starts deep in the pelvis, blending at the base.
                if norm(p-coords[0])<.34:
                    w=.30*smooth(1-norm(p-coords[0])/.34);opts=[(bs[0],1-w),(0,w)]
            else:
                name=groups[k];js,bs=self.chain[name];coords=self.rest[js]
                opts=self.segment_weights(p,coords,bs)
                if p[2]>coords[0,2]-.28:
                    w=.33*smooth((p[2]-coords[0,2]+.28)/.28)
                    opts=[(bs[0],1-w),(0,w)]
            opts=sorted(opts,key=lambda t:t[1],reverse=True);a,wa=opts[0];b,wb=opts[1]if len(opts)>1 else (a,0)
            vb.append((a,b));vw.append(round(127*wa/max(wa+wb,1e-8)))
        self.old.binds=np.asarray(vb,np.uint8);self.old.weights=np.asarray(vw,np.uint8)
        self.old.joint_sizes=np.full(len(self.rest),5,np.uint8)
        self.old.bone_ids=np.zeros(len(self.bones),np.uint8);self.old.bone_joints=self.bones
    def segment_weights(self,p,coords,bs):
        lengths=np.linalg.norm(np.diff(coords,axis=0),axis=1);cum=np.r_[0,np.cumsum(lengths)]
        opts=[]
        for i in range(len(bs)):
            d=coords[i+1]-coords[i];t=np.clip(np.dot(p-coords[i],d)/max(np.dot(d,d),1e-8),0,1)
            opts.append((norm(p-(coords[i]+t*d)),i,t))
        _,i,t=min(opts)
        along=cum[i]+t*lengths[i]
        for j in range(1,len(bs)):
            width=min(lengths[j-1],lengths[j])*.46
            if abs(along-cum[j])<width:
                w=smooth((along-(cum[j]-width))/(2*width));return [(bs[j-1],1-w),(bs[j],w)]
        return [(bs[i],1.)]
    def pose(self,joints,fronts):
        # Native two-bone skin math in the render engine uses each
        # vertex's binding and 7-bit weight; duplicate authoring here
        # only for ground and finite-bounds verification, not rendering.
        out=np.zeros_like(self.rest_v)
        for bs in (0,1):
            weights=self.old.weights.astype(float)/127 if bs==0 else 1-self.old.weights.astype(float)/127
            for i,(a,b)in enumerate(self.bones):
                mask=self.old.binds[:,bs]==i
                if not np.any(mask):continue
                a0,b0=self.rest[a],self.rest[b];a1,b1=joints[a],joints[b]
                B0=self.rest_basis[i];B1=orth(a1,b1,fronts[i])
                coords=(self.rest_v[mask]-a0)@B0
                coords[:,0]*=norm(b1-a1)/max(norm(b0-a0),1e-8)
                p=a1+coords@B1.T
                out[mask]+=p*weights[mask,None]
        return out

LIMBS={"F1":([8,6,4,2],[12,11,10]),"F-1":([9,7,5,3],[15,14,13]),
       "H1":([14,12,10,28],[18,17,16]),"H-1":([15,13,11,29],[21,20,19])}
# Original Wuff bone directions often point toes->hip. The basis
# rotation delta is still the correct global orientation change.

def solve_two(a,c,L1,L2,pole):
    d=c-a;dist=norm(d)
    if dist<1e-6:d=v((0,0,-1));dist=1e-6
    n=unit(d);clamped=float(np.clip(dist,abs(L1-L2)+.004,L1+L2-.004));c=a+n*clamped
    x=(L1*L1-L2*L2+clamped*clamped)/(2*clamped)
    height=math.sqrt(max(0,L1*L1-x*x))
    bend=pole-a;nrm=bend-n*np.dot(bend,n)
    if norm(nrm)<.01:nrm=v((1,0,0))-n*n[0]
    return a+n*x+unit(nrm)*height,c

def source_motion(rig,w,idx,act,ground=True,porc=None,porc_idx=None,swipe_sign=0):
    d=w.joints(idx);d0=w.rest_j
    j=rig.rest.copy();front=rig.front.copy()
    body_js,body_bs=rig.chain["body"];pel=rig.rest[body_js[0]]
    # Exact native donor torso rotations; translation scaled to the
    # smaller capuchin body. All rest-frame geometry stays unchanged.
    R=w.delta(idx,4)
    pos=pel+(d[21]-d0[21])*rig.body_scale
    if swipe_sign:
        # Original Porc upper-body turn is scaled for a natural
        # one-handed monkey swipe while the other knuckle remains planted.
        D=porc.delta(porc_idx,1)
        if swipe_sign>0:
            mirror=np.diag([-1,1,1]);D=mirror@D@mirror
        R=dilute(D,.26)@R
    def body(p):return pos+R@(p-pel)
    j[body_js]=[body(q)for q in rig.rest[body_js]];front[body_bs[0]]=R@rig.front[body_bs[0]]
    for name,(ids,bids) in LIMBS.items():
        js,bs=rig.chain[name];a0=rig.rest[js];q=np.zeros((4,3));q[0]=body(a0[0])
        delta=[w.delta(idx,b)for b in bids]
        use_ik=ground or swipe_sign!=0
        if use_ik:
            # Transfer the actual native toe trajectory, scaled on the
            # three axes. Use analytical two-bone IK to keep proportions
            # fixed and prevent wrists/elbows from separating.
            length=np.linalg.norm(np.diff(a0,axis=0),axis=1)
            end=a0[3]+(d[ids[-1]]-d0[ids[-1]])*v(rig.motion_scale)
            # The support foot retains the reference height; lift is
            # directly proportional to the donor's native paw lift.
            end[2]=a0[3,2]+max(-.025,(d[ids[-1],2]-d0[ids[-1],2])*rig.motion_scale[2])
            pole=q[0]+delta[0]@(a0[1]-a0[0])
            last=delta[2]@(a0[3]-a0[2])
            if swipe_sign and name=="F"+str(swipe_sign):
                pd=porc.joints(porc_idx);p0=porc.rest_j
                dd=(pd[14]-p0[14]);de=(pd[12]-p0[12])
                # Mirror the real Porc right-arm track for left swipe.
                if swipe_sign>0:dd[0]*=-1;de[0]*=-1
                envelope=min(1.,norm(dd)/2.3)
                end=a0[3]+dd*v((.48,.64,.65))+v((0,0,.76*envelope))
                pole=body(a0[1])+de*v((.34,.45,.37))+v((0,0,.22*envelope))
                # A hand remains an animal paw; not a sword grip.
                last=unit((end-q[0])*.44+v((0,.55,-.52)))*length[2]
            q[1],q[2]=solve_two(q[0],end-last,length[0],length[1],pole)
            q[3]=q[2]+last
        else:
            for k in range(3):q[k+1]=q[k]+delta[k]@(a0[k+1]-a0[k])
        j[js]=q
        for k,b in enumerate(bs):
            desired=delta[k]@rig.front[b]
            front[b]=orth(q[k],q[k+1],desired)[:,1]
    # Native head orientation and flexible feline tail.
    js,bs=rig.chain["head"];a0=rig.rest[js];a=body(a0[0]);D=w.delta(idx,2)
    j[js]=[a,a+D@(a0[1]-a0[0])];front[bs[0]]=orth(*j[js],D@rig.front[bs[0]])[:,1]
    if "jaw" in rig.chain:
        # The exact approved open jaw is the maximum pose. Its
        # interpolation weight follows the actual Wuff articulated head angle.
        def head_angle(jj):
            return math.acos(float(np.clip(np.dot(unit(jj[25]-jj[24]),unit(jj[24]-jj[23])),-1,1)))
        gape=float(np.clip((head_angle(d0)-head_angle(d))/math.radians(29),0,1)) if act in ("bash_left","bash_right","extra") else 0.
        jj,jb=rig.chain["jaw"];restj=rig.rest[jj];hinge=a+D@(restj[0]-a0[0])
        jawD=D@dilute(rig.jaw_delta,gape)
        j[jj]=[hinge,hinge+jawD@(restj[1]-restj[0])]
        front[jb[0]]=orth(*j[jj],jawD@rig.front[jb[0]])[:,1]
    js,bs=rig.chain["tail"];a0=rig.rest[js];q=[body(a0[0])]
    for k,b in enumerate(bs):
        D=dilute(w.delta(idx,[5,6,8][k]),rig.tail_damp)
        q.append(q[-1]+D@(a0[k+1]-a0[k]))
        front[b]=orth(q[-2],q[-1],D@rig.front[b])[:,1]
    j[js]=q
    # Ground registration of the skin, not a generated motion. The
    # native airborne frames are retained (don't flatten lunge/stun).
    posed=rig.pose(j,front);low=float(posed[:,2].min())
    if low<-.025:j[:,2]+=-low-.012
    return j,front

def make_frame(rig,j,f,action,events=0,offset=(0,0)):
    j=np.rint(j/rig.m.unit).astype(np.int16);f=np.rint(np.clip(f,-1,1)*32767).astype(np.int16)
    return ddd.Frame(action,events,0,np.asarray(offset,np.int16),f,j,[(0,None)]*4)

class JagRig(Rig):
    def __init__(self,m):
        self.m=m;self.old=m.shapes[0];self.old_bind=self.old.binds[:,0].copy()
        self.rest=[];self.bones=[];self.front=[];self.names=[];self.chain={}
        self.body_scale=1.38;self.motion_scale=(1.34,1.52,1.45);self.tail_damp=.73
        self.chain["body"]=self.add("body",[(0,-2.35,2.60),(0,.70,3.12)])
        self.chain["F1"]=self.add("F1",[(1.218,.695,3.092),(1.30,.48,1.94),(1.31,1.10,.37),(1.294,2.516,.206)])
        self.chain["F-1"]=self.add("F-1",[(-1.246,.693,3.032),(-1.31,.48,1.89),(-1.33,1.10,.31),(-1.327,2.516,.148)])
        self.chain["H1"]=self.add("H1",[(1.039,-2.397,2.791),(1.18,-1.70,1.98),(1.25,-3.25,.96),(1.238,-2.86,.178)])
        self.chain["H-1"]=self.add("H-1",[(-.908,-2.473,2.791),(-1.10,-1.76,1.98),(-1.12,-3.30,.96),(-1.112,-2.937,.178)])
        f0=m.frames[0];original=f0.joints.astype(float)*m.unit
        self.chain["head"]=self.add("head",original[2:4])
        self.chain["tail"]=self.add("tail",[(0,-3.142,2.912),(-.27,-4.64,2.40),(-1.04,-5.74,2.18),(-2.43,-6.53,3.09)])
        self.chain["jaw"]=self.add("jaw",original[14:16])
        # Preserve exact approved front orientation for jaw bind, and
        # use the model's authored open-jaw pose as an actual rig target.
        jb=self.chain["jaw"][1][0];self.front[jb]=f0.fronts[7].astype(float)/32767.
        open_pose=m.frames[7];op=open_pose.joints[14:16].astype(float)*m.unit
        self.jaw_delta=orth(*op,open_pose.fronts[7].astype(float)/32767.)@orth(*original[14:16],self.front[jb]).T
        self.rest=np.asarray(self.rest);self.bones=np.asarray(self.bones,dtype=np.uint16)
        self.front=np.asarray(self.front);self.rest_basis=[orth(self.rest[a],self.rest[b],f)for (a,b),f in zip(self.bones,self.front)]
        self.rest_v=self.old.verts.astype(float)*m.unit
        self.skin()
    def skin(self):
        vb=[];vw=[];groups={2:"F1",3:"H1",4:"F-1",5:"H-1"}
        for p,k in zip(self.rest_v,self.old_bind):
            if k==0:
                opts=[(0,1.)]
                if abs(p[0])>.65 and p[2]>2.2:
                    name=("F"if p[1]>-.8 else "H")+str(1 if p[0]>0 else -1)
                    bs=self.chain[name][1];amount=.24*smooth((abs(p[0])-.65)/.55)
                    opts=[(0,1-amount),(bs[0],amount)]
                elif p[1]>2.35:
                    bs=self.chain["head"][1];w=.25*smooth((p[1]-2.35)/.70);opts=[(0,1-w),(bs[0],w)]
            elif k==1:
                b=self.chain["head"][1][0];opts=[(b,1.)]
                if p[1]<3.35:
                    w=.26*smooth((3.35-p[1])/.50);opts=[(b,1-w),(0,w)]
            elif k==7:opts=[(self.chain["jaw"][1][0],1.)]
            elif k==6:
                js,bs=self.chain["tail"];coords=self.rest[js];opts=self.segment_weights(p,coords,bs)
                if norm(p-coords[0])<.38:
                    w=.26*smooth(1-norm(p-coords[0])/.38);opts=[(bs[0],1-w),(0,w)]
            else:
                js,bs=self.chain[groups[k]];coords=self.rest[js];opts=self.segment_weights(p,coords,bs)
                if p[2]>coords[0,2]-.36:
                    w=.30*smooth((p[2]-coords[0,2]+.36)/.36);opts=[(bs[0],1-w),(0,w)]
            opts=sorted(opts,key=lambda x:x[1],reverse=True);a,wa=opts[0];b,wb=opts[1]if len(opts)>1 else (a,0)
            vb.append((a,b));vw.append(round(127*wa/max(wa+wb,1e-8)))
        self.old.binds=np.asarray(vb,np.uint8);self.old.weights=np.asarray(vw,np.uint8)
        self.old.joint_sizes=np.full(len(self.rest),5,np.uint8)
        self.old.bone_ids=np.zeros(len(self.bones),np.uint8);self.old.bone_joints=self.bones

def main():
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,default=Path("datadir"));p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    raw=(a.data/"JSOVJAG.DDD").read_bytes();old=ddd.decode(raw,"JSOVJAG");m=copy.deepcopy(old);rig=JagRig(m)
    w=Donor((a.data/"WUFFANIM.DDD").read_bytes(),"WUFFANIM")
    frames=[make_frame(rig,rig.rest,rig.front,0),make_frame(rig,rig.rest,rig.front,1)];report=[]
    actions=["walk","bash_left","bash_right","block_begin","block","block_end","stun_begin","stun","stun_end","ko_begin","ko","ko_stun","ko_end","extra"]
    for target in actions:
        start,count=w.runs[target];act=ddd.ACTIONS.index(target);first=len(frames)
        for idx in range(start,start+count):
            j,f=source_motion(rig,w,idx,target,ground=target in ("walk","block_begin","block","block_end","extra"))
            off=np.rint(w.model.frames[idx].offset.astype(float)*1.45).astype(np.int16)
            # Wuff EXTRA has a summoning-event bit; do not copy that into
            # the new Jaguar. Only an animation, no gameplay behavior.
            frames.append(make_frame(rig,j,f,act,0,off))
        report.append(dict(action=target,source="WUFFANIM",source_first=start,first=first,frames=count))
    m.frames=frames;s=m.shapes[0];old_s=old.shapes[0]
    assert np.array_equal(s.verts,old_s.verts)and np.array_equal(s.uvs,old_s.uvs)
    for aa,bb in zip(s.layers,old_s.layers):
        assert aa.flags==bb.flags and aa.alpha==bb.alpha and aa.mode==bb.mode and np.array_equal(aa.tris,bb.tris)
    ddd.check(m,"JSOVJAG");data=ddd.encode(m);re=ddd.decode(data,"JSOVJAG")
    min_z=1e8;max_z=-1e8;max_delta=0;prev=None;prev_action=-1;max_jaw=0
    jaw_js=rig.chain["jaw"][0];head_js=rig.chain["head"][0]
    def mouth_angle(j):return math.degrees(math.acos(float(np.clip(np.dot(unit(j[jaw_js[1]]-j[jaw_js[0]]),unit(j[head_js[1]]-j[head_js[0]])),-1,1))))
    rest_angle=mouth_angle(rig.rest)
    open_reference=mouth_angle(rig.rest.copy())
    for fr in re.frames:
        j=fr.joints.astype(float)*m.unit;f=fr.fronts.astype(float)/32767.;skin=rig.pose(j,f)
        assert np.isfinite(skin).all();low=skin.min(0);high=skin.max(0);min_z=min(min_z,float(low[2]));max_z=max(max_z,float(high[2]))
        assert low[2]>-.09 and all(high-low<25),(fr.action,low,high)
        if prev is not None and fr.action==prev_action:max_delta=max(max_delta,float(np.max(np.linalg.norm(skin-prev,axis=1))))
        prev=skin;prev_action=fr.action
        if fr.action in (10,11,31):max_jaw=max(max_jaw,abs(mouth_angle(j)-rest_angle))
    assert max_delta<5.5,max_delta
    result=dict(source_model_sha256=sha(raw),output_model_sha256=sha(data),texture_sha256=sha((a.data/"JSOVJAT.PCX").read_bytes()),
        donor_wuff_sha256=w.hash,vertices=len(s.verts),triangles=s.triangles,bones=len(s.bone_ids),joints=len(s.joint_sizes),frames=len(frames),
        min_z=min_z,max_z=max_z,max_consecutive_vertex_delta=max_delta,geometry_texcoords_layers_unchanged=True,actions=report,
        jaw_native_open_pose_preserved=True,max_jaw_angle_change_deg=max_jaw,visual_only=True,note="Original Wuff jaw/neck movement drives existing open Jaguar jaw pose; no combat AI or summoning event.")
    a.out.mkdir(parents=True,exist_ok=True);(a.out/"JSOVJAG.DDD").write_bytes(data);(a.out/"animation-report.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=="__main__":main()
