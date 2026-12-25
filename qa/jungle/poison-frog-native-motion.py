#!/usr/bin/env python3
"""Native frog animation authored against the approved hybrid mesh.
Rerig only: vertices, UVs, materials, indices and image bytes unchanged.
The classic SLIME native hop supplies its airborne timing and displacement
envelope; the TRANCH attack and GRUBBUG damage/fall supply native pacing
references. Frog's articulated webbed limbs are independently hand posed.
No scripts, AI, poison effects, attacks, placements or campaign are changed.
"""
from pathlib import Path
import argparse, copy, hashlib, json, math
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation
from sfpipe import ddd
def V(x): return np.asarray(x,float)
def norm(x): return float(np.linalg.norm(x))
def unit(x): return x/max(norm(x),1e-9)
def smooth(t): t=np.clip(t,0,1);return t*t*(3-2*t)
def rot(axis,a):return Rotation.from_rotvec(V(axis)*np.deg2rad(a)).as_matrix()
def orth(a,b,f):
    d=unit(b-a);f=unit(f-d*np.dot(f,d))
    if norm(f)<.001:
        r=V((1,0,0)) if abs(d[0])<.8 else V((0,1,0));f=unit(r-d*np.dot(r,d))
    return np.column_stack((d,f,unit(np.cross(d,f))))
def sha(x):return hashlib.sha256(x).hexdigest()
def solve(a,c,p,L1,L2):
    v=c-a;d=norm(v);n=unit(v);q=np.clip(d,abs(L1-L2)+.0001,L1+L2-.0001);c=a+n*q
    x=(L1*L1-L2*L2+q*q)/(2*q);h=math.sqrt(max(0,L1*L1-x*x))
    z=p-a-n*np.dot(p-a,n)
    if norm(z)<1e-5:z=V((0,0,1))-n*n[2]
    return a+n*x+unit(z)*h,c
class Rig:
    def __init__(self,m):
        self.m=m;self.s=m.shapes[0];self.xyz=self.s.verts.astype(float)*m.unit
        self.old_bind=self.s.binds[:,0].copy()
        self.rest=[];self.bs=[];self.front=[];self.chains={}
        self.add("body",[(0,0,1),(0,0,0)])
        for k in (1,-1):
            self.add("H"+str(k),[(k*.78,-.61,.97),(k*1.48,-.82,.50),(k*1.28,-.08,.225),(k*1.28,.25,.12)])
            self.add("F"+str(k),[(k*.81,.47,1.02),(k*1.10,.79,.49),(k*.98,1.13,.225),(k*.98,1.43,.12)])
        self.rest=V(self.rest);self.bs=np.asarray(self.bs,np.uint16);self.front=V(self.front)
        self.bases=[orth(self.rest[a],self.rest[b],f)for (a,b),f in zip(self.bs,self.front)]
        self.skin()
    def add(self,name,pts):
        st=len(self.rest);bt=len(self.bs);self.rest.extend(map(V,pts))
        for i in range(len(pts)-1):
            a,b=map(V,(pts[i],pts[i+1]));self.bs.append((st+i,st+i+1));self.front.append(orth(a,b,V((0,-1,0)))[:,1])
        self.chains[name]=(list(range(st,st+len(pts))),list(range(bt,bt+len(pts)-1)))
    def skin(self):
        groups={1:"H1",2:"F1",3:"H-1",4:"F-1"};bind=[];weights=[]
        for p,k in zip(self.xyz,self.old_bind):
            z=p[2]
            if k==0:
                opts=[(0,1.)]
                # Attach only the flanks around each limb root, not the face.
                if abs(p[0])>.77 and z<1.24 and -.84<p[1]<.83:
                    nam=("F" if p[1]>.02 else "H")+str(1 if p[0]>0 else -1)
                    js,bs=self.chains[nam];q=self.rest[js[0]]
                    w=.26*smooth(1-norm(p-q)/.53);opts=[(0,1-w),(bs[0],w)]
            else:
                js,bs=self.chains[groups[k]];a,b,c,d=self.rest[js]
                # Original frog leg was a contiguous ring mesh. Its bands
                # follow height monotonically; avoid nearest-bone crossover
                # at the folded hind knee by binding each band deliberately.
                if z<.31:
                    w=smooth((z-.175)/.115);opts=[(bs[2],1-w),(bs[1],w)]
                elif z<.70:
                    w=smooth((z-.365)/.285);opts=[(bs[1],1-w),(bs[0],w)]
                else:
                    w=.40*smooth((z-.76)/.22);opts=[(bs[0],1-w),(0,w)]
            opts=sorted(opts,key=lambda t:t[1],reverse=True);a,wa=opts[0];b,wb=opts[1] if len(opts)>1 else (a,0.)
            bind.append([a,b]);weights.append(round(127*wa/max(wa+wb,1e-8)))
        self.s.binds=np.asarray(bind,np.uint8);self.s.weights=np.asarray(weights,np.uint8)
        self.s.bone_joints=self.bs;self.s.joint_sizes=np.full(len(self.rest),5,np.uint8);self.s.bone_ids=np.zeros(len(self.bs),np.uint8)
    def pose(self,j,f):
        p=np.zeros_like(self.xyz)
        for k in (0,1):
            w=self.s.weights.astype(float)/127
            if k:w=1-w
            for i,(a,b)in enumerate(self.bs):
                mask=self.s.binds[:,k]==i
                if not np.any(mask):continue
                B=orth(j[a],j[b],f[i]);v=(self.xyz[mask]-self.rest[a])@self.bases[i]
                v[:,0]*=norm(j[b]-j[a])/norm(self.rest[b]-self.rest[a])
                p[mask]+=(j[a]+v@B.T)*w[mask,None]
        return p
    def frame(self,j,f,a,evt=0,off=0):
        return ddd.Frame(a,evt,0,np.array([0,off],np.int16),np.rint(np.clip(f,-1,1)*32767).astype(np.int16),np.rint(j/self.m.unit).astype(np.int16),[(0,None)]*4)
    def art(self,x):
        # Height of body relative to contact plane; body y, pitch, roll;
        # fore/hind tip y, z, lateral splay and foot pitch; whole hop height.
        z,y,pitch,roll,fy,fz,fx,fa,hy,hz,hx,ha,air=x
        R=rot((0,1,0),roll)@rot((1,0,0),pitch)
        j=self.rest.copy();f=self.front.copy();st,bb=self.chains["body"];center=V((0,0,.94))
        T=lambda p:center+R@(p-center)+V((0,y,z+air))
        j[st]=[T(q)for q in self.rest[st]];f[bb[0]]=R@self.front[bb[0]]
        for name,(ids,bs) in self.chains.items():
            if name=="body":continue
            fore=name[0]=="F";k=int(name[1:]);rest=self.rest[ids];a=T(rest[0])
            dy,dz,dx,fa0=(fy,fz,fx,fa) if fore else (hy,hz,hx,ha)
            tip=rest[-1]+V((k*dx,dy,dz+air))
            F=rot((1,0,0),fa0)
            last=F@(rest[-1]-rest[-2]);c=tip-last
            pole=T(rest[1])+V((k*.13*max(0,-z),-.10*max(0,-z) if not fore else .05*max(0,-z),0))
            b,c=solve(a,c,pole,norm(rest[1]-rest[0]),norm(rest[2]-rest[1]))
            q=np.array([a,b,c,c+last]);j[ids]=q
            for i,bid in enumerate(bs):
                # Parallel transport of rest front to the articulated axis.
                d0=unit(rest[i+1]-rest[i]);d1=unit(q[i+1]-q[i]);axis=np.cross(d0,d1)
                ang=math.atan2(norm(axis),np.dot(d0,d1))
                O=Rotation.from_rotvec(unit(axis)*ang).as_matrix() if norm(axis)>1e-7 else np.eye(3)
                f[bid]=orth(q[i],q[i+1],O@self.front[bid])[:,1]
        low=float(self.pose(j,f)[:,2].min())
        # Preserve genuine airborne duration. Ground states register the
        # lowest sole surface on the same 0.045 rest plane.
        if air<.001:j[:,2]+=.045-low
        elif low<.045+air*.7:j[:,2]+=.045+air*.7-low
        return j,f
# Columns: bodyZ,bodyY,pitch,roll,foreY,foreZ,foreSplay,forePitch,
#          hindY,hindZ,hindSplay,hindPitch,air. Values are game-world units.
zero=[0.]*13
def pose(z=0,y=0,p=0,r=0,fy=0,fz=0,fx=0,fa=0,hy=0,hz=0,hx=0,ha=0,air=0):
    return [z,y,p,r,fy,fz,fx,fa,hy,hz,hx,ha,air]
def track(keys,n):
    times=np.array([k for k,v in keys]);data=V([v for k,v in keys])
    return PchipInterpolator(times,data,axis=0)(np.arange(n))
def run(m,a):
    return [f for f in m.frames if f.action==ddd.action_number(a)]
def donor_report(m):
    return {ddd.action_name(a):n for a,st,n in m.runs()}
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--src",type=Path,required=True);ap.add_argument("--data",type=Path,default=Path("datadir"));ap.add_argument("--out",type=Path,required=True);a=ap.parse_args()
    raw=a.src.read_bytes();old=ddd.decode(raw,"approved frog");m=copy.deepcopy(old);rig=Rig(m)
    slime=ddd.decode((a.data/"SLIME.DDD").read_bytes(),"SLIME")
    tranch=ddd.decode((a.data/"TRANCH.DDD").read_bytes(),"TRANCH")
    grub=ddd.decode((a.data/"GRUBBUG.DDD").read_bytes(),"GRUBBUG")
    # Actual Slime has a grounded anticipation, genuine hop and landing.
    # Its vertical ground joint and offset provide native hop cadence.
    sw=run(slime,"walk");jump=np.array([f.joints[2,2]*slime.unit for f in sw])
    impulse=np.array([max(0,int(f.offset[1])) for f in sw],float)
    assert len(sw)==72 and max(jump)>1 and len(run(tranch,"bash_left"))==28
    # Compress only the anticipation pause, not the attack/flight silhouette.
    idle=track([(0,zero),(9,pose(z=.04,p=2)),(18,zero),(27,pose(z=-.025,p=-1)),(36,zero)],37)
    hop=track([(0,zero),(5,pose(z=-.17,y=-.08,p=-6,fx=.04,hx=.08)),(10,pose(z=-.25,y=-.10,p=-8,fx=.06,hx=.12)),
      (14,pose(z=.02,y=.05,p=10,fy=.05,fz=.12,fa=15,hy=-.15,ha=-12)),
      (18,pose(z=.10,y=.05,p=16,fy=.24,fz=.06,fa=17,hy=-.44,hz=.02,ha=-24)),
      (22,pose(z=.04,y=.06,p=6,fy=.33,fz=.04,fa=7,hy=-.38,hz=.12,ha=-18)),
      (26,pose(z=-.04,y=.10,p=-14,fy=.26,fa=-8,hy=-.05,hz=.21,ha=12)),
      (29,pose(z=-.12,y=.13,p=-11,fy=.12,hy=.02,hz=.09,ha=6)),
      (32,pose(z=-.22,y=.07,p=-5,fx=.08,hx=.09)),(37,zero)],38)
    # Sample actual positive donor ground-height trajectory, normalised to
    # the much shorter frog; retain exact zero on frog takeoff/landing.
    airborne=np.maximum(jump[38:62],0);airborne/=max(airborne)
    u=np.interp(np.linspace(0,len(airborne)-1,15),np.arange(len(airborne)),airborne)
    u[0]=u[-1]=0
    hop[14:29,12]=u*.70
    # Pounce: deliberate squat, hind push, front paws reach and land;
    # gesture stronger than ordinary hop, no invented mouth geometry.
    strike=track([(0,zero),(6,pose(z=-.19,y=-.14,p=-8,fx=.06,hx=.09)),
      (10,pose(z=-.26,y=-.15,p=-10,fx=.08,hx=.15)),(13,pose(z=.01,y=.06,p=14,fy=.14,fz=.13,fa=12,hy=-.23,ha=-18,air=.09)),
      (17,pose(z=.09,y=.12,p=18,fy=.40,fz=.15,fa=18,hy=-.50,ha=-28,air=.60)),
      (21,pose(z=.03,y=.22,p=-4,fy=.57,fz=.02,fa=-4,hy=-.35,ha=-16,air=.42)),
      (24,pose(z=-.13,y=.27,p=-15,fy=.40,hy=.08,hz=.15,ha=8,air=.04)),
      (26,pose(z=-.22,y=.12,p=-8,fy=.20,fx=.06,hx=.10)),
      (30,pose(z=-.08,y=.04,p=-2,fy=.08)),(35,zero)],36)
    # Second attack pose: recoil and sharply pitch the head/torso forward
    # from planted hind limbs. Future venom VFX can use the release marker.
    spit=track([(0,zero),(6,pose(z=-.12,y=-.13,p=-5,fx=.12,hx=.08)),
      (11,pose(z=.04,y=-.13,p=18,fy=-.06,fz=.03,fa=6,hx=.10)),
      (15,pose(z=.09,y=-.13,p=25,fy=-.12,fz=.12,fa=10,hx=.12)),
      (18,pose(z=-.03,y=.20,p=-9,fy=.10,fx=.04,hy=-.08)),
      (20,pose(z=-.09,y=.20,p=-12,fy=.12,hy=-.07)),(25,pose(z=-.05,y=.07,p=-4)),(31,zero)],32)
    stun=track([(0,zero),(3,pose(z=.015,y=-.12,p=13,r=7,fy=-.08,fz=.06)),
      (7,pose(z=-.13,y=-.08,p=-7,r=-5,fx=.07,hx=.08)),(10,pose(z=-.08,p=2)),(14,zero)],15)
    dead=pose(z=-.41,y=.10,p=-10,r=4,fy=.38,fz=-.08,fx=.33,fa=-4,hy=-.30,hz=-.08,hx=.36,ha=-1)
    fall=track([(0,zero),(4,pose(z=.02,y=-.13,p=12,r=8,fy=-.08,fz=.12)),
      (8,pose(z=-.04,y=-.09,p=8,r=12,fx=.14,hx=.15)),
      (13,pose(z=-.25,y=.04,p=-13,r=9,fy=.23,fx=.23,hy=-.14,hx=.25)),
      (18,dead),(25,dead)],26)
    clips={"boning":np.array([zero]),"stand":idle,"walk":hop,"bash_right":strike,
      "magic":spit,"stun_begin":stun[:9],"stun":stun[8:9],"stun_end":stun[8:],
      "ko_begin":fall,"ko":np.array([dead]),"ko_stun":np.array([dead])}
    frames=[];metrics={};actions={}
    for name,arr in clips.items():
        ac=ddd.action_number(name);start=len(frames);pmin=[];pmax=[];delta=[];prev=None;ev=[]
        for i,x in enumerate(arr):
            j,f=rig.art(x)
            q=rig.pose(j,f)
            pmin.append(q.min(0));pmax.append(q.max(0))
            if prev is not None:delta.append(norm(np.max(np.abs(q-prev),axis=0)))
            assert np.isfinite(q).all() and q[:,2].min()>-.01 and max(q.max(0)-q.min(0))<7
            evt=8 if (name=="bash_right" and i==24) or (name=="magic" and i==18) else (1 if name=="walk" and i==29 else 0)
            if evt:ev.append([i,evt])
            # DDD locomotion uses displacement on the propulsion instead
            # of artificial mesh translation. 1 world unit = 256 offset.
            ofs=0
            if name=="walk" and 14<=i<29:
                ofs=round(impulse[38+i-14]*.83)
            frames.append(rig.frame(j,f,ac,evt,ofs));prev=q
        metrics[name]={"frames":len(arr),"min_floor":round(float(min(z[2]for z in pmin)),4),
            "max_floor":round(float(max(z[2]for z in pmin)),4),"max_height":round(float(max(z[2]for z in pmax)),4),
            "max_step":round(float(max(delta,default=0)),4),"events":ev}
        actions[name]=[start,len(arr)]
    # Native boning must reproduce the approved rest exactly. No pose
    # displacement or skin retopology.
    m.frames=frames;ddd.check(m,"frog");out=ddd.encode(m);b=ddd.decode(out)
    for k in ("verts","uvs"):assert np.array_equal(getattr(old.shapes[0],k),getattr(b.shapes[0],k))
    for x,y in zip(old.shapes[0].layers,b.shapes[0].layers):
        assert x.mode==y.mode and x.flags==y.flags and x.alpha==y.alpha and np.array_equal(x.tris,y.tris)
    # Native rest coordinates remain unchanged; first frame is the bind.
    assert np.array_equal(frames[0].joints,np.rint(rig.rest/m.unit).astype(np.int16)) or np.max(np.abs(frames[0].joints-np.rint(rig.rest/m.unit)))<3
    assert metrics["walk"]["max_floor"]>.30 and metrics["bash_right"]["max_floor"]>.30
    assert metrics["ko"]["min_floor"]<.06
    # All four feet remain supported at the final death pose; not only
    # the lowest part of the body. Verify after native frame quantisation.
    last=b.frames[-1]
    qp=rig.pose(last.joints.astype(float)*m.unit,last.fronts.astype(float)/32767)
    soles=[round(float(qp[rig.old_bind==i,2].min()),4)for i in range(1,5)]
    assert max(soles)-min(soles)<.025 and max(soles)<.075,soles
    result={"source_sha256":sha(raw),"candidate_sha256":sha(out),
      "texture_sha256":sha((a.data/"JGFROGT.JPG").read_bytes()),"mesh_uv_materials_unchanged":True,
      "vertices":len(rig.s.verts),"triangles":rig.s.triangles,"bones":len(rig.bs),"joints":len(rig.rest),"frames":len(frames),
      "original_action_counts":{"SLIME":donor_report(slime),"TRANCH":donor_report(tranch),"GRUBBUG":donor_report(grub)},
      "native_actions":actions,"metrics":metrics,"final_ko_sole_heights":soles,"visual_only":True}
    a.out.mkdir(parents=True,exist_ok=True);(a.out/"JGFROG.DDD").write_bytes(out);(a.out/"frog-motion-report.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=="__main__":main()
