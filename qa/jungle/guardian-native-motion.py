#!/usr/bin/env python3
"""Articulate the approved jade stone guardian without editing its art.
Native original GOLEM is a one-frame statue, OGREBOD0 has no gait track;
the original Porc's 24 authored gait poses and Skulton's heavy overhead
strike are adapted to this large stone humanoid. Each chiseled rock stays
rigid under its own joint rather than rubber-skin interpolation.
"""
from pathlib import Path
import argparse,copy,json,hashlib
import numpy as np
from scipy.spatial.transform import Rotation,Slerp
from sfpipe import ddd
def v(a):return np.asarray(a,float)
def norm(a):return float(np.linalg.norm(a))
def unit(a):return a/max(norm(a),1e-8)
def smooth(x):
    x=np.clip(x,0,1);return x*x*(3-2*x)
def orth(a,b,f):
    d=unit(b-a);g=unit(f-d*np.dot(f,d))
    if norm(g)<.01:
        h=v((0,1,0))if abs(d[1])<.8 else v((1,0,0));g=unit(h-d*np.dot(h,d))
    return np.column_stack((d,g,unit(np.cross(d,g))))
def rot(axis,a):return Rotation.from_rotvec(v(axis)*np.deg2rad(a)).as_matrix()
def dil(R,t):return Rotation.from_rotvec(Rotation.from_matrix(R).as_rotvec()*t).as_matrix()
def orient(h,old,new):
    a,b=unit(old),unit(new);cross=np.cross(a,b);dot=float(np.clip(np.dot(a,b),-1,1))
    if norm(cross)>.00001:h=Rotation.from_rotvec(unit(cross)*np.arccos(dot)).as_matrix()@h
    return orth(v((0,0,0)),new,h)[:,1]
def solve2(a,c,L1,L2,pole):
    d=unit(c-a);dist=np.clip(norm(c-a),abs(L1-L2)+.004,L1+L2-.004);c=a+d*dist
    x=(L1*L1-L2*L2+dist*dist)/(2*dist);height=np.sqrt(max(0,L1*L1-x*x));bend=pole-a;g=bend-d*np.dot(bend,d)
    if norm(g)<.01:g=v((0,1,0))-d*d[1]
    return a+d*x+unit(g)*height,c
def sha(b):return hashlib.sha256(b).hexdigest()
class Donor:
    def __init__(self,raw,name):
        self.m=ddd.decode(raw,name);self.rest=next(f for f in self.m.frames if f.action==1).joints*self.m.unit;self.runs={ddd.action_name(a):(st,n)for a,st,n in self.m.runs()}
    def j(self,a,t):
        st,n=self.runs[a];t=float(np.clip(t,0,n-1));i=int(t);k=min(i+1,n-1);return ((1-(t-i))*self.m.frames[st+i].joints+(t-i)*self.m.frames[st+k].joints)*self.m.unit
    def delta(self,a,t,b):
        st,n=self.runs[a];i=st+int(np.clip(round(t),0,n-1));f=self.m.frames[i];r=next(q for q in self.m.frames if q.action==1);x,y=self.m.shapes[0].bone_joints[b]
        return orth(*f.joints[[x,y]].astype(float),f.fronts[b]/32767.)@orth(*r.joints[[x,y]].astype(float),r.fronts[b]/32767.).T
class Rig:
    def __init__(self,m):
        self.m=m;self.s=m.shapes[0];s=self.s;self.v=s.verts*m.unit;self.rest=[];self.front=[];self.bones=[];self.bind=np.zeros((len(self.v),2),np.uint8)
        self.pel=v((0,0,2.95));self.neck=v((0,0,5.43))
        self.pelvis=self.add(self.pel,(0,0,3.45),[(32,64)])
        self.chest=self.add((0,0,3.38),self.neck,[(0,32),(64,76)])
        self.head=self.add(self.neck,(0,.03,6.933),[(524,744)])
        self.legs={};self.arms={};self.pads={}
        for sign,legstart,armstart in [(1,76,172),(-1,300,396)]:
            H=v((sign*.675,-.015,2.943));K=v((sign*.79,.075,1.58));A=v((sign*.88,.04,.60));F=v((sign*.89,.58,.31))
            self.legs[sign]=[self.add(a,b,[(legstart+32*i,legstart+32*(i+1))])for i,(a,b)in enumerate(zip([H,K,A],[K,A,F]))]
            S=v((sign*1.53,0,5.148));E=v((sign*2.18,-.025,3.83));W=v((sign*2.25,.02,2.72));F=v((sign*2.30,.11,2.19))
            self.pads[sign]=self.add(S,(sign*2.10,0,5.12),[(armstart,armstart+32)])
            self.arms[sign]=[self.add(a,b,[(armstart+32*(i+1),armstart+32*(i+2))])for i,(a,b)in enumerate(zip([S,E,W],[E,W,F]))]
        self.rest=np.asarray(self.rest);self.front=np.asarray(self.front);self.bones=np.asarray(self.bones,np.uint16);s.binds=self.bind;s.weights=np.full(len(self.v),127,np.uint8)
        s.bone_joints=self.bones;s.bone_ids=np.zeros(len(self.bones),np.uint8);s.joint_sizes=np.full(len(self.rest),5,np.uint8)
        self.B=[orth(self.rest[a],self.rest[b],f)for (a,b),f in zip(self.bones,self.front)]
    def add(self,a,b,ranges):
        a,b=v(a),v(b);ix=len(self.rest);i=len(self.bones);self.rest.extend([a,b]);self.bones.append((ix,ix+1));self.front.append(orth(a,b,v((0,1,0)))[:,1])
        for lo,hi in ranges:self.bind[lo:hi]=i
        return i
    def chain(self,bs):return np.array([self.rest[self.bones[b,0]]for b in bs]+[self.rest[self.bones[bs[-1],1]]])
    def pose(self,j,f):
        result=np.zeros_like(self.v)
        for b,(a,c) in enumerate(self.bones):
            mask=self.bind[:,0]==b;B=orth(j[a],j[c],f[b]);p=(self.v[mask]-self.rest[a])@self.B[b];p[:,0]*=norm(j[c]-j[a])/max(norm(self.rest[c]-self.rest[a]),1e-8)
            result[mask]=j[a]+p@B.T
        return result
    def frame(self,j,f,act,event=0):
        return ddd.Frame(ddd.ACTIONS.index(act),event,0,np.zeros(2,np.int16),np.rint(np.clip(f,-1,1)*32767).astype(np.int16),np.rint(j/self.m.unit).astype(np.int16),[(0,None)]*4)
def transform_bone(rig,b,j,f,R,origin,target):
    a,c=rig.bones[b];j[[a,c]]=(rig.rest[[a,c]]-origin)@R.T+target;f[b]=R@rig.front[b]
def leg(rig,j,f,sign,root,target,bodyR,footR):
    bs=rig.legs[sign];r=rig.chain(bs);L=np.linalg.norm(np.diff(r,axis=0),axis=1);a=target-footR@(r[-1]-r[-2])
    # Natural knee forward, two rigid rocks meet at joint; foot pitch
    # based on authored swing. No rubber deformation or stretch.
    pole=root+bodyR@(r[1]-r[0])+v((sign*.02,.50,0))
    k,a=solve2(root,a,L[0],L[1],pole);q=[root,k,a,a+footR@(r[-1]-r[-2])]
    for i,b in enumerate(bs):
        x,y=rig.bones[b];j[x],j[y]=q[i:i+2]
        f[b]=footR@rig.front[b]if i==2 else orient(bodyR@rig.front[b],bodyR@(r[i+1]-r[i]),j[y]-j[x])
    return norm(q[-1]-target)
def arm(rig,j,f,sign,root,target,bodyR,handR,pole_extra):
    bs=rig.arms[sign];r=rig.chain(bs);L=np.linalg.norm(np.diff(r,axis=0),axis=1);w=target-handR@(r[-1]-r[-2])
    pole=root+bodyR@(r[1]-r[0])+pole_extra;e,w=solve2(root,w,L[0],L[1],pole);q=[root,e,w,w+handR@(r[-1]-r[-2])]
    for i,b in enumerate(bs):
        x,y=rig.bones[b];j[x],j[y]=q[i:i+2];f[b]=handR@rig.front[b]if i==2 else orient(bodyR@rig.front[b],bodyR@(r[i+1]-r[i]),j[y]-j[x])
    # The huge shoulder rock follows only part of upper-arm rotation.
    U=orth(j[rig.bones[bs[0],0]],j[rig.bones[bs[0],1]],f[bs[0]])@rig.B[bs[0]].T
    padR=bodyR@dil(bodyR.T@U,.45)
    transform_bone(rig,rig.pads[sign],j,f,padR,r[0],root)
    return q[-1]
def motion(rig,porc,skul,name,t,n):
    j=rig.rest.copy();f=rig.front.copy()
    if name=="stand" or (name=="bash_right" and t in (0,n-1)) or (name=="ko_begin" and t==0) or (name in ("stun_end","ko_end") and t==n-1):
        # Rock is solid: almost still, slight weight shift only.
        return j,f
    pos=rig.pel.copy();pitch=0.;yaw=0.;roll=0.;lift=0.;hit=0.;hurt=0.;dead=0.;p=None
    if name=="walk":
        phase=t*24/n;i=int(phase)%24
        p=porc.j("walk",phase%24)-porc.rest
        yaw=float((p[11,1]-p[10,1]))*12
        pos[0]+=(p[2,0]-.045)*.60
        pos[2]+=-.18+p[2,2]*.42
        pitch=1.7
    elif name=="bash_right":
        # Native Skulton overhead bash: the negative-X hand rises, then
        # sweeps forward/down at authored event 17. Make the bulky
        # guardian's actual stone fist the striking part.
        phase=t*(48/(n-1));p=(skul.j("bash_right",phase)-skul.rest)*smooth(t/5.)*smooth((n-1-t)/5.)
        lift=smooth(phase/6.)*(1-smooth((phase-9)/10.))
        hit=smooth((phase-9)/8.)*(1-smooth((phase-24)/20.))
        yaw=21*lift-22*hit;pitch= -6*lift-13*hit
        pos[1]+=.12*lift+.46*hit;pos[2]+=-.13-.15*hit
    elif name.startswith("stun"):
        if name=="stun_begin":p=porc.j("stun_begin",t)-porc.rest;hurt=min(1.,abs(p[2,1])/.42)
        elif name=="stun":hurt=1.
        else:hurt=1-smooth(t/max(1,n-1))
        pos[1]-=.27*hurt;pos[2]-=.10*hurt;pitch=11*hurt;yaw=-6*hurt
    elif name.startswith("ko"):
        if name=="ko_begin":
            r=skul.rest;angles=[]
            for i in range(36):
                q=skul.j("ko_begin",i)
                angles.append(np.degrees(np.arccos(np.clip(np.dot(unit(q[22]-q[24]),unit(r[22]-r[24])),-1,1))))
            # Preserve actual donor's gradual torso turn, removing the
            # large reversal/airborne roll from the original skeleton.
            q=np.maximum.accumulate(angles);q=(q-q[0])/max(1.,q[-1]-q[0])
            native=float(np.interp(t*35/max(n-1,1),np.arange(36),q))
            dead=.22*smooth(native)+.78*smooth((t-2)/max(1,n-6))
            if t>=n-4:dead=1.
        elif name in ("ko","ko_stun"):dead=1.
        else:dead=1-smooth(t/max(1,n-1))
        pos[1]-=.65*dead;pos[2]-=.20*dead
    bodyR=rot((0,0,1),yaw)@rot((1,0,0),pitch)@rot((0,1,0),roll)
    body=lambda q:pos+bodyR@(q-rig.pel)
    transform_bone(rig,rig.pelvis,j,f,rot((0,0,1),yaw*.45),rig.pel,pos)
    transform_bone(rig,rig.chest,j,f,bodyR,rig.pel,pos)
    H=body(rig.neck);headR=rot((0,0,1),yaw*.52)@rot((1,0,0),pitch*.45)
    transform_bone(rig,rig.head,j,f,headR,rig.neck,H)
    for sign in (-1,1):
        r=rig.chain(rig.legs[sign]);root=pos+rot((0,0,1),yaw*.45)@(r[0]-rig.pel)
        target=r[-1].copy();footR=np.eye(3)
        if name=="walk":
            d=p[8 if sign<0 else 9]
            target+=v((d[0]*.16,d[1]*.90,max(0,d[2]-.025)*.70))
            footR=rot((1,0,0),-7*max(0,d[2]))
        elif name=="bash_right":target+=v((sign*.08*lift,.12*hit if sign<0 else -.06*hit,0))
        elif name.startswith("ko"):target+=v((sign*.18*dead,.18*dead,0))
        leg(rig,j,f,sign,root,target,bodyR,footR)
        r=rig.chain(rig.arms[sign]);root=body(r[0]);target=body(r[-1]);handR=bodyR;pole=v((sign*.22,0,0))
        if name=="walk":
            d=p[14 if sign<0 else 15];target+=v((d[0]*.13,d[1]*.62,d[2]*.35));handR=bodyR@rot((1,0,0),-9*d[1])
        elif name=="bash_right":
            if sign<0:
                d=p[4]
                # Preserve native windup/contact cadence; retarget
                # measured vertical projection to the golem's long arm.
                target=body(r[-1])+v((-.20*lift+.25*hit,d[1]*.68+1.18*hit,d[2]*.98+.22*lift))
                handR=bodyR@rot((1,0,0),-85*lift-55*hit);pole+=v((-.35*lift,.12*hit,.50*lift))
            else:
                target+=v((.18*lift,-.45*hit,.32*lift));handR=bodyR@rot((1,0,0),17*hit)
        elif name.startswith("stun"):
            target+=v((sign*.30*hurt,.24*hurt,.25*hurt));handR=bodyR@rot((1,0,0),-10*hurt)
        elif name.startswith("ko"):
            target+=v((sign*.90*dead,-.22*dead,.18*dead));pole+=v((sign*.45*dead,0,.12*dead))
            handR=bodyR@rot((0,1,0),-sign*15*dead)
        arm(rig,j,f,sign,root,target,bodyR,handR,pole)
    if name.startswith("ko"):
        # One continuous torso collapse about a fixed pelvis; solid
        # connected stones land supine, limbs splay naturally. No flight,
        # fragmentation or changing the approved model.
        M=rot((1,0,0),90*dead)@rot((0,1,0),-5*dead)
        j=(j-pos)@M.T+pos;f=f@M.T
    low=rig.pose(j,f)[:,2].min()
    if name.startswith("ko") or low<-.012:j[:,2]-=low+.01
    return j,f
def generate(raw,porc,skul):
    m=ddd.decode(raw,"approved guardian");old=copy.deepcopy(m);rig=Rig(m);porc=Donor(porc,"PORCANIM");skul=Donor(skul,"SKULANIM")
    assert len(rig.v)==744 and old.shapes[0].triangles==1376
    m.frames=[rig.frame(rig.rest,rig.front,"boning")]
    specs=[("stand",1),("walk",36),("stun_begin",8),("stun",1),("stun_end",9),("ko_begin",36),("ko",1),("ko_stun",11),("ko_end",27),("bash_right",49)]
    report={}
    for name,n in specs:
        poses=[];low=1e6;max_step=0.
        for t in range(n):
            j,f=motion(rig,porc,skul,name,t,n);p=rig.pose(j,f);assert np.isfinite(p).all();low=min(low,float(p[:,2].min()))
            if poses:max_step=max(max_step,float(np.linalg.norm(p-poses[-1],axis=1).max()))
            poses.append(p);m.frames.append(rig.frame(j,f,name,8 if name=="bash_right" and t==17 else 0))
        report[name]={"frames":n,"min_skin_z":low,"max_consecutive_vertex_step":max_step,"loop_delta":float(np.linalg.norm(poses[-1]-poses[0],axis=1).max())if name=="walk"else None,"final_bounds":[poses[-1].min(0).tolist(),poses[-1].max(0).tolist()]}
    data=ddd.encode(m);c=ddd.decode(data,"guardian motion");ddd.check(c,"guardian motion")
    for k in ("verts","uvs"):assert np.array_equal(getattr(old.shapes[0],k),getattr(c.shapes[0],k))
    for x,y in zip(old.shapes[0].layers,c.shapes[0].layers):assert np.array_equal(x.tris,y.tris)and x.flags==y.flags and x.mode==y.mode and x.alpha==y.alpha
    result={"source_sha256":sha(raw),"result_sha256":sha(data),"vertices":len(rig.v),"triangles":old.shapes[0].triangles,"bones":len(rig.bones),"joints":len(rig.rest),"frames":len(c.frames),"rest_height":float(np.ptp(rig.v[:,2])),"mesh_uv_layers_unchanged":True,"report":report,"visual_only":True}
    return data,result
def main():
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    data,report=generate(*[(a.data/(x+".DDD")).read_bytes()for x in ("JGGOLEM","PORCANIM","SKULANIM")]);a.out.mkdir(parents=True,exist_ok=True);(a.out/"JGGOLEM.DDD").write_bytes(data);(a.out/"guardian-motion-report.json").write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=="__main__":main()
