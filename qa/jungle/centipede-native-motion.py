#!/usr/bin/env python3
"""Native centipede DDD rig; exact approved hybrid geometry and UVs.
32-frame Tranch gait is phased along eight pairs of articulated legs.
Snake authored attack drives recoil/lunge; Tranch stun and Grub Bug KO
envelopes drive reaction/collapse, with centipede-specific retargeting.
No gameplay, AI, events besides visual contact byte; no map changes.
"""
from pathlib import Path
import argparse,copy,json,math,runpy
import numpy as np
from scipy.spatial.transform import Rotation
from sfpipe import ddd
def v(a):return np.asarray(a,float)
def norm(x):return float(np.linalg.norm(x))
def unit(x):return x/max(norm(x),1e-9)
def smooth(x):
    z=np.clip(x,0,1);return z*z*(3-2*z)
def orth(a,b,f):
    d=unit(b-a);g=unit(f-d*np.dot(f,d))
    if norm(g)<.01:
        h=v((0,0,1))if abs(d[2])<.8 else v((1,0,0));g=unit(h-d*np.dot(h,d))
    return np.column_stack((d,g,unit(np.cross(d,g))))
def rot(axis,a):return Rotation.from_rotvec(v(axis)*np.deg2rad(a)).as_matrix()
def sha(b):
    import hashlib
    return hashlib.sha256(b).hexdigest()
class Donor:
    def __init__(self,raw,n):
        self.m=ddd.decode(raw,n);self.rest=self.m.frames[1].joints*self.m.unit;self.runs={ddd.action_name(a):(st,c)for a,st,c in self.m.runs()}
    def j(self,name,t):
        a,n=self.runs[name];return self.m.frames[a+int(t)%n].joints*self.m.unit
    def f(self,name,t):
        a,n=self.runs[name];return self.m.frames[a+int(t)%n]
class Rig:
    def __init__(self,m):
        self.m=m;s=m.shapes[0];self.s=s;self.v=s.verts*m.unit
        oldbind=s.binds[:,0].copy();j=m.frames[0].joints*m.unit;g=m.frames[0].fronts/32767.
        self.rest=[];self.front=[];self.bones=[];self.body=[];self.legs={};self.face={}
        self.add(j[s.bone_joints[0]],g[0]);bind=np.zeros((len(self.v),2),np.uint8);w=np.full(len(self.v),127,np.uint8)
        for i in range(8):
            k=1+i*3;bs=self.add(j[s.bone_joints[k]],g[k]);self.body.append(bs[0])
            ids=np.flatnonzero(oldbind==k);bind[ids]=bs[0]
            y=-2.06+i*.73;x=.13*math.sin(i*.72-.35);ww=[.79,.90,.91,.86,.80,.74,.66,.54][i];reach=1.02-.045*i
            for sign,k0 in [(1,k+1),(-1,k+2)]:
                a,d=j[s.bone_joints[k0]]
                # Exact original authored leg bend points, coordinate
                # conversion from design (native +Y forward).
                fore=.10*math.sin(i*.9+sign*.8)
                b=v((x+sign*(ww+reach*.38),-(y-.14+fore),.65+.07*math.sin(i*.65)))
                c=v((x+sign*(ww+reach*.68),-(y+.19+fore),.30))
                bs=self.add([a,b,c,d],g[k0]);self.legs[(i,sign)]=bs
                for idx in np.flatnonzero(oldbind==k0):
                    p=self.v[idx];r=np.array([a,b,c,d]);lens=np.linalg.norm(np.diff(r,axis=0),axis=1);cum=np.r_[0,np.cumsum(lens)]
                    near=[]
                    for h in range(3):
                        delta=r[h+1]-r[h];q=np.clip(np.dot(p-r[h],delta)/np.dot(delta,delta),0,1);near.append((norm(p-r[h]-q*delta),h,q))
                    _,h,q=min(near);along=cum[h]+q*lens[h];done=False
                    for a0 in (1,2):
                        width=.42*min(lens[a0-1],lens[a0])
                        if abs(along-cum[a0])<width:
                            blend=smooth((along-cum[a0]+width)/(2*width));bind[idx]=[bs[a0-1],bs[a0]];w[idx]=round(127*(1-blend));done=True;break
                    if not done:bind[idx]=bs[h]
        # Exact disconnected tube components of original head, verified
        # from approved mesh vertex topology. No edits to vertex/UV data.
        for name,sign,a,b in [("mand",1,1084,1112),("ant",1,1112,1136),("mand",-1,1136,1164),("ant",-1,1164,1188)]:
            assert np.all(oldbind[a:b]==1)
            if name=="mand":pts=[(sign*.38,3.24,.68),(sign*.24,3.86,.53)]
            else:pts=[(sign*.40,3.02,1.03),(sign*1.10,3.84,1.24)]
            bs=self.add(pts,v((0,0,1)));self.face[(name,sign)]=bs[0];bind[a:b]=bs[0]
        self.rest=np.array(self.rest);self.front=np.array(self.front);self.bones=np.array(self.bones,np.uint16)
        s.binds=bind;s.weights=w;s.bone_joints=self.bones;s.joint_sizes=np.full(len(self.rest),4,np.uint8);s.bone_ids=np.zeros(len(self.bones),np.uint8)
        self.B=[orth(self.rest[a],self.rest[b],f)for (a,b),f in zip(self.bones,self.front)]
    def add(self,pts,front):
        ids=[]
        for a,b in zip(pts[:-1],pts[1:]):
            a,b=v(a),v(b);idx=len(self.rest);self.rest.extend([a,b]);ids.append(len(self.bones));self.bones.append((idx,idx+1));self.front.append(orth(a,b,front)[:,1])
        return ids
    def chain(self,bs):
        return np.array([self.rest[self.bones[b,0]]for b in bs]+[self.rest[self.bones[bs[-1],1]]])
    def pose(self,j,g):
        result=np.zeros_like(self.v)
        for k in (0,1):
            weight=self.s.weights/127. if k==0 else 1-self.s.weights/127.
            for b,(a,c) in enumerate(self.bones):
                mask=self.s.binds[:,k]==b
                if not np.any(mask):continue
                B=orth(j[a],j[c],g[b]);p=(self.v[mask]-self.rest[a])@self.B[b];p[:,0]*=norm(j[c]-j[a])/max(norm(self.rest[c]-self.rest[a]),1e-8)
                result[mask]+=(j[a]+p@B.T)*weight[mask,None]
        return result
    def frame(self,j,g,act,event=0):
        return ddd.Frame(ddd.ACTIONS.index(act),event,0,np.zeros(2,np.int16),np.rint(np.clip(g,-1,1)*32767).astype(np.int16),np.rint(j/self.m.unit).astype(np.int16),[(0,None)]*4)
def fabrik(r,root,target,seed):
    L=np.linalg.norm(np.diff(r,axis=0),axis=1);q=seed.copy();q[0]=root
    if norm(target-root)>sum(L)-.006:target=root+unit(target-root)*(sum(L)-.006)
    for _ in range(40):
        q[-1]=target
        for k in (2,1,0):q[k]=q[k+1]+unit(q[k]-q[k+1])*L[k]
        q[0]=root
        for k in (0,1,2):q[k+1]=q[k]+unit(q[k+1]-q[k])*L[k]
        if norm(q[-1]-target)<.001:break
    return q
def motion(rig,spider,snake,grub,kind,t,n):
    j=rig.rest.copy();g=rig.front.copy();R=[];P=[];old=[]
    # Centre and orientation of each original overlapping shell plate.
    for b in rig.body:old.append(rig.rest[rig.bones[b]].mean(0))
    old=np.array(old);cent=old.copy();pitches=np.zeros(8);yaws=np.zeros(8)
    pinch=0.;ant=6*math.sin(2*math.pi*t/max(n,1));dead=0.;hurt=0.;lunge=0.;wind=0.
    if kind=="walk":
        for i in range(8):
            phase=(t-4*i)%32
            q=(snake.j("walk",int(phase*15/32))[0]-snake.rest[0])[1]
            cent[i,0]+=.045*math.sin(2*math.pi*phase/32);cent[i,1]+=.085*q
            cent[i,2]+=.025*math.cos(2*math.pi*phase/32)
        yaws=np.gradient(cent[:,0]-old[:,0])*-75
    elif kind=="bash_left":
        d=snake.j("bash_left",t)-snake.rest
        wind=max(0,-float(d[0,1]))/.86;lunge=max(0,float(d[0,1]))/.49
        for i in range(8):
            w=max(0.,1-i/5.)
            cent[i,1]+=float(d[0,1])*(.28+.18*w);cent[i,2]+=(.22*wind-.035*lunge)*w
            pitches[i]=(12*wind-10*lunge)*w
        pinch=24*wind-17*lunge;ant=12*wind-8*lunge
    elif kind.startswith("stun"):
        if kind=="stun_begin":hurt=min(1.,abs(float((spider.j("stun_begin",t)-spider.rest)[9,0]))/.91)
        elif kind=="stun":hurt=1.
        else:hurt=1-smooth(t/max(n-1,1))
        for i in range(8):
            w=1-i/10;cent[i,1]-=.12*hurt*w;cent[i,2]-=.10*hurt
            cent[i,0]+=.10*hurt*math.sin(i*.7+.4);pitches[i]=-7*hurt*w
        pinch=-8*hurt;ant=-12*hurt
    elif kind.startswith("ko"):
        if kind=="ko_begin":
            phase=int(t*15/max(n-1,1));d=grub.j("ko_begin",phase)-grub.rest;dead=smooth(min(1.,max(0.,float(d[18,2])/2.09)))
        elif kind in ("ko","ko_stun"):dead=1.
        else:dead=1-smooth(t/max(n-1,1))
        for i in range(8):
            cent[i,2]-=.39*dead;cent[i,0]+=.09*dead*math.sin(i*.6);yaws[i]=2*dead*math.sin(i*.7)
        pinch=9*dead;ant=-14*dead
    for i,b in enumerate(rig.body):
        T=rot((0,0,1),yaws[i])@rot((1,0,0),pitches[i]);R.append(T)
        local=lambda q:cent[i]+T@(q-old[i]);a,c=rig.bones[b];j[a]=local(rig.rest[a]);j[c]=local(rig.rest[c]);g[b]=T@rig.front[b]
    for (i,sign),bs in rig.legs.items():
        r=rig.chain(bs);T=R[i];transform=lambda q:cent[i]+T@(q-old[i])
        root=transform(r[0]);seed=np.array([transform(q)for q in r]);target=r[-1].copy()
        if kind=="walk":
            # Same original Tranch stride, phase-shifted along body;
            # alternate feet and successive pairs, no synchronized gait.
            phase=(t-4*i+(0 if sign==1 else 16))%32
            d=spider.j("walk",phase)-spider.rest;delta=d[21 if sign<0 else 22]
            # Center around authored track. Ground stance remains low;
            # swing lifts rather than translating on the same plane.
            target+=v((delta[0]*.25,delta[1]*.64,.52*max(0.,delta[2]-.025)))
        elif kind=="bash_left":
            target[1]+=.10*lunge*(1-i/8);target[2]+=.21*wind*max(0,1-i/2)
        elif kind.startswith("stun"):target[0]+=sign*.07*hurt;target[1]-=.05*hurt
        elif kind.startswith("ko"):target[0]+=sign*.23*dead;target[1]-=.08*dead;seed[1:3,2]-=.12*dead
        q=fabrik(r,root,target,seed)
        for k,b in enumerate(bs):
            a,c=rig.bones[b];j[a],j[c]=q[k:k+2]
            g[b]=orth(j[a],j[c],T@rig.front[b])[:,1]
    for (name,sign),b in rig.face.items():
        a,c=rig.bones[b];T=R[0];j[a]=cent[0]+T@(rig.rest[a]-old[0]);D=rot((0,0,1),-sign*pinch)if name=="mand"else rot((0,0,1),sign*ant)@rot((1,0,0),ant*.33)
        j[c]=j[a]+T@D@(rig.rest[c]-rig.rest[a]);g[b]=orth(j[a],j[c],T@D@rig.front[b])[:,1]
    # Do not shift entire body on tiny foot ripples during walk. Floor
    # correction only when actual geometry would penetrate substantially.
    lo=float(rig.pose(j,g)[:,2].min())
    if lo<-.015:j[:,2]-=lo+.01
    return j,g
def generate(raw,spider,snake,grub):
    m=ddd.decode(raw,"approved centipede");original=copy.deepcopy(m);rig=Rig(m)
    spider=Donor(spider,"TRANCH");snake=Donor(snake,"SNAKE");grub=Donor(grub,"GRUBBUG")
    m.frames=[rig.frame(rig.rest,rig.front,"boning")]
    spec=[("stand",40),("walk",32),("stun_begin",5),("stun",1),("stun_end",7),("ko_begin",23),("ko",1),("ko_stun",6),("ko_end",25),("bash_left",18)]
    report={}
    for name,n in spec:
        coords=[];prev=None;maxstep=0.;low=1e6
        for t in range(n):
            j,g=motion(rig,spider,snake,grub,name,t,n);p=rig.pose(j,g);assert np.isfinite(p).all();low=min(low,float(p[:,2].min()))
            if prev is not None:maxstep=max(maxstep,float(np.linalg.norm(p-prev,axis=1).max()))
            prev=p;coords.append(p);event=8 if name=="bash_left" and t==10 else 0
            m.frames.append(rig.frame(j,g,name,event))
        report[name]={"frames":n,"min_skin_z":low,"max_consecutive_vertex_step":maxstep,"loop_boundary_max":float(np.linalg.norm(coords[-1]-coords[0],axis=1).max()) if name in ("stand","walk") else None}
    data=ddd.encode(m);check=ddd.decode(data,"centipede motion");ddd.check(check,"centipede motion")
    for k in ("verts","uvs"):assert np.array_equal(getattr(original.shapes[0],k),getattr(check.shapes[0],k))
    for x,y in zip(original.shapes[0].layers,check.shapes[0].layers):assert np.array_equal(x.tris,y.tris)and x.flags==y.flags and x.mode==y.mode and x.alpha==y.alpha
    result={"source_sha256":sha(raw),"result_sha256":sha(data),"vertices":len(rig.v),"bones":len(rig.bones),"joints":len(rig.rest),"frames":len(check.frames),"mesh_and_uv_unchanged":True,"report":report,"visual_only":True}
    return data,result
def main():
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    data,report=generate(*[(a.data/(n+".DDD")).read_bytes()for n in ("JGCENTI","TRANCH","SNAKE","GRUBBUG")]);a.out.mkdir(parents=True,exist_ok=True);(a.out/"JGCENTI.DDD").write_bytes(data);(a.out/"centipede-motion-report.json").write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=="__main__":main()
