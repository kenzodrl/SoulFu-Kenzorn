#!/usr/bin/env python3
"""Armadillo motion for approved hybrid skin. Native Kitten foot cadence;
Wuff defensive crouch and recovered turn timing inspire a true armored
roll attack. All rest vertices/UV/layers unchanged. Visual only."""
from pathlib import Path
import argparse,copy,hashlib,json,math
import numpy as np
from scipy.spatial.transform import Rotation
from sfpipe import ddd
def v(x):return np.asarray(x,float)
def norm(x):return float(np.linalg.norm(x))
def unit(x):return x/max(norm(x),1e-8)
def smooth(x):
    x=np.clip(x,0,1);return x*x*(3-2*x)
def rot(axis,a):return Rotation.from_rotvec(v(axis)*np.deg2rad(a)).as_matrix()
def orth(a,b,f):
    d=unit(b-a);g=unit(f-d*np.dot(d,f))
    if norm(g)<.01:
        h=v((0,1,0))if abs(d[1])<.8 else v((1,0,0));g=unit(h-d*np.dot(d,h))
    return np.column_stack((d,g,unit(np.cross(d,g))))
def orient(h,old,new):
    a,b=unit(old),unit(new);cross=np.cross(a,b);dot=float(np.clip(np.dot(a,b),-1,1))
    if norm(cross)>.00001:h=Rotation.from_rotvec(unit(cross)*np.arccos(dot)).as_matrix()@h
    return orth(v((0,0,0)),new,h)[:,1]
def solve2(a,c,L1,L2,pole):
    d=unit(c-a);dist=np.clip(norm(c-a),abs(L1-L2)+.004,L1+L2-.004);c=a+d*dist
    x=(L1*L1-L2*L2+dist*dist)/(2*dist);z=np.sqrt(max(0,L1*L1-x*x));b=pole-a;b=b-d*np.dot(b,d)
    if norm(b)<.01:b=v((0,1,0))-d*d[1]
    return a+d*x+unit(b)*z,c
def sha(b):return hashlib.sha256(b).hexdigest()
class Donor:
    def __init__(self,raw,n):
        self.m=ddd.decode(raw,n);self.rest=next(f for f in self.m.frames if f.action==1).joints*self.m.unit;self.runs={ddd.action_name(a):(st,n)for a,st,n in self.m.runs()}
    def j(self,a,t):
        st,n=self.runs[a];t=float(np.clip(t,0,n-1));i=int(t);h=min(i+1,n-1)
        return ((1-(t-i))*self.m.frames[st+i].joints+(t-i)*self.m.frames[st+h].joints)*self.m.unit
class Rig:
    def __init__(self,m):
        self.m=m;s=m.shapes[0];self.s=s;self.v=s.verts*m.unit;ob=s.binds[:,0].copy()
        self.rest=[];self.front=[];self.bones=[];self.body=[];self.legs={};self.ears={}
        self.bind=np.zeros((len(self.v),2),np.uint8);self.weights=np.full(len(self.v),127,np.uint8)
        self.centers=np.array([-1.16,-.58,0,.58,1.16])
        for y in self.centers:self.body.append(self.add((0,y-.30,.85),(0,y+.30,.85)))
        # Smoothly bind the continuous approved carapace along its real
        # longitudinal bands (including belly and attached edge scutes).
        for i in np.flatnonzero(ob==0):
            self.assign_axis(i,self.body,self.centers,self.v[i,1])
        self.head=self.add((0,1.0,1.04),(0,1.78,.75));self.bind[529:655]=self.head
        for sign,a,b in [(1,655,716),(-1,716,777)]:
            self.ears[sign]=self.add((sign*.33,1.23,1.40),(sign*.40,1.15,1.87));self.bind[a:b]=self.ears[sign]
        for sign,front,group in [(1,True,2),(1,False,3),(-1,True,4),(-1,False,5)]:
            y=.86 if front else -.95
            r=[(sign*.63,y,.78),(sign*.84,y,.57),(sign*.85,y+.12,.25),(sign*.85,y+.62,.08)]
            bs=[self.add(a,b)for a,b in zip(r[:-1],r[1:])];self.legs[(sign,front)]=bs
            ids=np.flatnonzero(ob==group)
            for i in ids:
                p=self.v[i]
                # Foot and individual claws stay together, upper limb
                # gets two overlapping weights around its bend.
                if p[2]<.255 or p[1]>y+.25:self.bind[i]=bs[2]
                else:
                    w=smooth((p[2]-.42)/.26);self.bind[i]=[bs[0],bs[1]];self.weights[i]=round(127*w)
        pts=[(0,-1.22,.76),(-.035,-1.76,.48),(-.17,-2.24,.23),(-.31,-2.66,.17)]
        self.tail=[self.add(a,b)for a,b in zip(pts[:-1],pts[1:])]
        for i in np.flatnonzero(ob==6):self.assign_axis(i,self.tail,np.array([1.49,2.0,2.45]),-self.v[i,1])
        self.rest=np.asarray(self.rest);self.front=np.asarray(self.front);self.bones=np.asarray(self.bones,np.uint16)
        s.binds=self.bind;s.weights=self.weights;s.bone_joints=self.bones;s.bone_ids=np.zeros(len(self.bones),np.uint8);s.joint_sizes=np.full(len(self.rest),4,np.uint8)
        self.B=[orth(self.rest[a],self.rest[b],f)for (a,b),f in zip(self.bones,self.front)]
    def add(self,a,b):
        a,b=v(a),v(b);i=len(self.bones);k=len(self.rest);self.rest.extend([a,b]);self.bones.append((k,k+1));self.front.append(orth(a,b,v((0,0,1)))[:,1]);return i
    def assign_axis(self,i,ids,centers,x):
        if x<=centers[0]:self.bind[i]=ids[0];return
        if x>=centers[-1]:self.bind[i]=ids[-1];return
        k=int(np.searchsorted(centers,x)-1);w=float((x-centers[k])/(centers[k+1]-centers[k]));self.bind[i]=[ids[k],ids[k+1]];self.weights[i]=round(127*(1-w))
    def chain(self,bs):return np.array([self.rest[self.bones[b,0]]for b in bs]+[self.rest[self.bones[bs[-1],1]]])
    def pose(self,j,g):
        out=np.zeros_like(self.v)
        for k in (0,1):
            w=self.weights/127. if k==0 else 1-self.weights/127.
            for b,(a,c) in enumerate(self.bones):
                mask=self.bind[:,k]==b
                if not np.any(mask):continue
                B=orth(j[a],j[c],g[b]);p=(self.v[mask]-self.rest[a])@self.B[b];p[:,0]*=norm(j[c]-j[a])/max(norm(self.rest[c]-self.rest[a]),1e-8)
                out[mask]+=(j[a]+p@B.T)*w[mask,None]
        return out
    def frame(self,j,g,act,event=0):
        return ddd.Frame(ddd.ACTIONS.index(act),event,0,np.zeros(2,np.int16),np.rint(np.clip(g,-1,1)*32767).astype(np.int16),np.rint(j/self.m.unit).astype(np.int16),[(0,None)]*4)
def bone(rig,b,j,g,R,root,newroot):
    a,c=rig.bones[b];j[[a,c]]=(rig.rest[[a,c]]-root)@R.T+newroot;g[b]=R@rig.front[b]
def body_map(q,k):
    y=q[1];center=v((0,y,.85))
    if abs(k)<1e-7:return q.copy(),np.eye(3)
    ang=-k*y;R=rot((1,0,0),np.rad2deg(ang))
    cur=v((0,math.sin(k*y)/k,.85+(math.cos(k*y)-1)/k))
    return cur+R@(q-center),R
def animate(rig,kit,wuff,name,t,n):
    if name=="stand"or(name=="bash_left"and t in(0,n-1))or(name=="ko_begin"and t==0)or(name in("stun_end","ko_end")and t==n-1):return rig.rest.copy(),rig.front.copy(),0.
    j=rig.rest.copy();g=rig.front.copy();curl=0.;roll=0.;dead=0.;hurt=0.;bob=0.;pitch=0.;dp=None
    if name=="walk":
        dp=kit.j("walk",t)-kit.rest;bob=float(dp[9,2])*.43-.035;pitch=float(dp[8,1])*12
    elif name in ("block_begin","block","block_end","bash_left"):
        if name=="block_begin":
            crouch=wuff.j("block_begin",t*18/max(n-1,1))-wuff.rest
            curl=smooth(min(1.,max(0.,-crouch[23,2]/.84)))
        elif name=="block":curl=1.
        elif name=="block_end":curl=1-smooth(t/max(n-1,1))
        else:
            # Actual native Wuff crouch drives anticipation; a single
            # continuous full turn occurs only while limbs are tucked.
            if t<13:
                w=wuff.j("block_begin",t*18/12)-wuff.rest;curl=smooth(min(1.,max(0.,-w[23,2]/.84)))
            elif t<=31:curl=1.
            else:curl=1-smooth((t-31)/10.)
            roll=-360*smooth((t-13)/18.)
    elif name.startswith("stun"):
        if name=="stun_begin":
            d=kit.j("stun_begin",t)-kit.rest;hurt=min(1.,max(0.,d[3,2]/.64))
        elif name=="stun":hurt=1.
        else:hurt=1-smooth(t/max(n-1,1))
        bob=-.09*hurt;pitch=9*hurt
    elif name.startswith("ko"):
        if name=="ko_begin":
            # Original kitten's authored body tilt is an envelope for
            # a grounded side fall rather than its raised flip.
            r=kit.rest;angles=[]
            for i in range(19):
                q=kit.j("ko_begin",i)
                angles.append(np.degrees(np.arccos(np.clip(np.dot(unit(q[9]-q[10]),unit(r[9]-r[10])),-1,1))))
            q=np.maximum.accumulate(angles);q=(q-q[0])/max(1.,q[-1]-q[0])
            dead=.25*smooth(float(q[t]))+.75*smooth(t/max(1,n-2));dead=min(1.,dead)
        elif name in ("ko","ko_stun"):dead=1.
        else:dead=1-smooth(t/max(n-1,1))
    k=.84*curl;shift=v((0,0,bob))
    # Five independently articulated shell bands bend together on a
    # continuous sagittal arc; unchanged mesh/UV skin at rest.
    for b,y in zip(rig.body,rig.centers):
        root=v((0,y,.85));pos,R=body_map(root,k);bone(rig,b,j,g,R,root,pos+shift)
    # Head retracts under the front of the shell, ears fold backwards
    # with exact existing ear geometry rather than disappearing.
    b=rig.head;a,c=rig.bones[b];root=rig.rest[a];pos,R=body_map(root,k)
    H=R@rot((1,0,0),-67*curl+pitch-11*dead)
    bone(rig,b,j,g,H,root,pos+shift)
    for sign,ear in rig.ears.items():
        a,c=rig.bones[ear];p=rig.rest[a];root2=pos+H@(p-root)+shift;E=H@rot((1,0,0),-24*curl+5*hurt)
        bone(rig,ear,j,g,E,p,root2)
    # Tail articulates in three bones, curled under rump on roll.
    bs=rig.tail;r=rig.chain(bs);pos,R=body_map(r[0],k);q=[pos+shift]
    for i,b in enumerate(bs):
        D=R@rot((1,0,0),[24,48,67][i]*curl+pitch*.4)
        q.append(q[-1]+D@(r[i+1]-r[i]));a,c=rig.bones[b];j[a],j[c]=q[-2:];g[b]=orth(j[a],j[c],D@rig.front[b])[:,1]
    error=0.
    for (sign,front),bs in rig.legs.items():
        r=rig.chain(bs);pos,R=body_map(r[0],k);root=pos+shift;L=np.linalg.norm(np.diff(r,axis=0),axis=1)
        target=r[-1].copy();footR=np.eye(3);pole=root+R@(r[1]-r[0])
        if dp is not None:
            idx=(3 if sign>0 else 2)if front else (7 if sign>0 else 6)
            d=dp[idx];target+=v((d[0]*.25,d[1]*.65,max(0,d[2]-.015)*.74))
            footR=rot((1,0,0),-8*max(0,d[2]))
        if curl>0:
            # Fold foot under and slightly inward; the two limb joints
            # retain exact lengths, toes point inward not through shell.
            tucked=root+v((-sign*.17,-.17 if front else .17,-.27))
            target=(1-curl)*target+curl*tucked
            footR=R@rot((1,0,0),-55*curl if front else 65*curl)@rot((0,0,1),sign*28*curl)
            pole+=v((sign*.08,-.20*curl if front else .15*curl,-.04))
        if hurt>0:target[1]+=.08*hurt*(1 if front else -.6)
        if dead>0:target+=v((sign*.16*dead,.10*dead if front else -.09*dead,-.03*dead))
        last=footR@(r[-1]-r[-2]);ankle=target-last
        e,a=solve2(root,ankle,L[0],L[1],pole);q=[root,e,a,a+last]
        error=max(error,norm(q[-1]-target))
        for i,b in enumerate(bs):
            x,y=rig.bones[b];j[x],j[y]=q[i:i+2];g[b]=footR@rig.front[b]if i==2 else orient(R@rig.front[b],R@(r[i+1]-r[i]),j[y]-j[x])
    if dead>0:
        center=v((0,0,.85));M=rot((0,1,0),84*dead)@rot((1,0,0),-7*dead)
        j=(j-center)@M.T+center;g=g@M.T
    if abs(roll)>1e-7:
        center=v((0,0,.53));M=rot((1,0,0),roll);j=(j-center)@M.T+center;g=g@M.T
    lo=float(rig.pose(j,g)[:,2].min())
    if name in ("bash_left","block_begin","block","block_end")or name.startswith("ko")or lo<-.012:
        j[:,2]-=lo+.01
    return j,g,error
def generate(raw,kitten,wuff):
    m=ddd.decode(raw,"approved hybrid armadillo");old=copy.deepcopy(m);rig=Rig(m);kit=Donor(kitten,"KITTANIM");wuff=Donor(wuff,"WUFFANIM")
    m.frames=[rig.frame(rig.rest,rig.front,"boning")]
    specs=[("stand",1),("walk",24),("block_begin",19),("block",1),("block_end",9),("stun_begin",7),("stun",1),("stun_end",7),("ko_begin",19),("ko",1),("ko_stun",6),("ko_end",22),("bash_left",42)]
    report={}
    for name,n in specs:
        poses=[];low=1e6;maxstep=0.;errors=[]
        for t in range(n):
            j,g,e=animate(rig,kit,wuff,name,t,n);p=rig.pose(j,g);assert np.isfinite(p).all();low=min(low,float(p[:,2].min()));errors.append(e)
            if poses:maxstep=max(maxstep,float(np.linalg.norm(p-poses[-1],axis=1).max()))
            poses.append(p);m.frames.append(rig.frame(j,g,name,8 if name=="bash_left" and t==22 else 0))
        report[name]={"frames":n,"min_skin_z":low,"max_step":maxstep,"loop_delta":float(np.linalg.norm(poses[-1]-poses[0],axis=1).max())if name=="walk"else None,"max_leg_target_error":max(errors),"final_bounds":[poses[-1].min(0).tolist(),poses[-1].max(0).tolist()]}
    data=ddd.encode(m);q=ddd.decode(data,"armadillo motion");ddd.check(q,"armadillo motion")
    for k in ("verts","uvs"):assert np.array_equal(getattr(old.shapes[0],k),getattr(q.shapes[0],k))
    for x,y in zip(old.shapes[0].layers,q.shapes[0].layers):assert np.array_equal(x.tris,y.tris)and x.flags==y.flags and x.mode==y.mode and x.alpha==y.alpha
    return data,{"source_sha256":sha(raw),"result_sha256":sha(data),"vertices":len(rig.v),"triangles":old.shapes[0].triangles,"bones":len(rig.bones),"joints":len(rig.rest),"frames":len(q.frames),"mesh_uv_layers_unchanged":True,"report":report,"visual_only":True}
def main():
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    data,report=generate(*[(a.data/(n+".DDD")).read_bytes()for n in ("JGTATU","KITTANIM","WUFFANIM")]);a.out.mkdir(parents=True,exist_ok=True);(a.out/"JGTATU.DDD").write_bytes(data);(a.out/"armadillo-motion-report.json").write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=="__main__":main()
