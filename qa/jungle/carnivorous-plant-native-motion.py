#!/usr/bin/env python3
"""Rooted carnivorous plant motion in SoulFu DDD format.
Approved vertices, UVs, triangle topology, textures and silhouettes at rest
are unchanged. Three native stalk segments drive the hinge; jaw lobes and
their teeth remain rigid. Each of nine existing leaf+vein components has
an independent joint, maintaining connected bases. No game logic.
"""
from pathlib import Path
import argparse, copy, hashlib, math, json
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation
from sfpipe import ddd
def V(p): return np.asarray(p,float)
def norm(p):return float(np.linalg.norm(p))
def unit(p):return p/max(norm(p),1e-9)
def rot(axis,a):return Rotation.from_rotvec(unit(V(axis))*np.deg2rad(a)).as_matrix()
def smooth(t):t=np.clip(t,0,1);return t*t*(3-2*t)
def orth(a,b,f):
    d=unit(b-a);f=unit(f-d*np.dot(f,d))
    if norm(f)<.001:
        q=V((1,0,0)) if abs(d[0])<.8 else V((0,1,0));f=unit(q-d*np.dot(q,d))
    return np.column_stack((d,f,unit(np.cross(d,f))))
def sha(x):return hashlib.sha256(x).hexdigest()
def native(p):return V((-p[0],-p[1],p[2]))
def run(m,name):return [f for f in m.frames if f.action==ddd.action_number(name)]
class Rig:
    def __init__(self,m):
        self.m=m;self.s=m.shapes[0];self.xyz=self.s.verts.astype(float)*m.unit
        self.old=self.s.binds[:,0].copy()
        assert len(self.xyz)==767 and list(np.bincount(self.old))==[284,131,176,176]
        self.rest=[];self.bs=[];self.front=[];self.leaves=[]
        self.root=self.chain([(0,0,1),(0,0,0)])
        self.stem=self.chain([(0,0,.31),(-.16,-.12,1.01),(.04,-.12,1.72),(-.05,-.12,2.35)])
        hinge=self.stem[0][-1]
        # Exact original jaw axis and hinge from approved native boning.
        oldj=m.frames[0].joints.astype(float)*m.unit
        self.jaw=[]
        for end in (oldj[5],oldj[7]):
            jid=len(self.rest);self.rest.append(end);b=self.addbone(hinge,jid)
            self.jaw.append((hinge,jid,b))
        # Component ranges are the original generator's native vertex
        # order (each leaf surface+vein is 6+15 vertices).
        angles=[-.26,.82,2.07,3.47,4.64,5.46];lengths=[1.16,1.30,1.09,1.43,1.18,1.34]
        for k,(a,R) in enumerate(zip(angles,lengths)):
            d=V((math.cos(a),math.sin(a),0));p=V((-d[1],d[0],0))
            start=native(d*.28+V((0,0,.38)))
            tip=native(d*(R+.30)+p*.20+V((0,0,.35+.24*(k%3))))
            self.leaf(start,tip,None,53+k*42,74+k*42)
        for k,(a,b) in enumerate([((.12,.10,.91),(-.95,.40,1.18)),((.01,.14,1.35),(1.12,.23,1.59)),((-.03,.12,1.83),(-.68,.67,2.18))]):
            self.leaf(native(a),native(b),k,329+k*21,350+k*21)
        self.rest=V(self.rest);self.bs=np.asarray(self.bs,np.uint16);self.front=V(self.front)
        self.bases=[orth(self.rest[a],self.rest[b],f)for (a,b),f in zip(self.bs,self.front)]
        self.skin()
        assert np.max(np.abs(self.pose(self.rest,self.front)-self.xyz))<1e-7
    def addbone(self,a,b):
        idx=len(self.bs);self.bs.append((a,b));self.front.append(orth(V(self.rest[a]),V(self.rest[b]),V((0,-1,0)))[:,1]);return idx
    def chain(self,points):
        st=len(self.rest);self.rest.extend(map(V,points));bs=[self.addbone(st+k,st+k+1)for k in range(len(points)-1)]
        return list(range(st,st+len(points))),bs
    def leaf(self,base,tip,parent,lo,hi):
        ids,bs=self.chain([base,tip]);assert len(bs)==1
        d=unit(V((tip[0]-base[0],tip[1]-base[1],0)))
        axis=unit(np.cross(d,V((0,0,1))))
        self.leaves.append((ids,bs[0],parent,lo,hi,axis))
    def skin(self):
        s=self.s;bind=np.zeros((len(self.xyz),2),np.uint8);weights=np.full(len(self.xyz),127,np.uint8)
        st=self.stem[1]
        for i,(p,k)in enumerate(zip(self.xyz,self.old)):
            if k==0:b=0;opts=[(b,1.)]
            elif k==1:
                z=p[2]
                if i>=392:opts=[(st[-1],1.)] # organic hinge cup
                elif z<.81:opts=[(st[0],1.)]
                elif z<1.21:
                    w=smooth((z-.81)/.4);opts=[(st[0],1-w),(st[1],w)]
                elif z<1.48:opts=[(st[1],1.)]
                elif z<1.92:
                    w=smooth((z-1.48)/.44);opts=[(st[1],1-w),(st[2],w)]
                else:opts=[(st[2],1.)]
            else:opts=[(self.jaw[k-2][2],1.)]
            opts=sorted(opts,key=lambda t:t[1],reverse=True);a,wa=opts[0];b,wb=opts[1]if len(opts)>1 else (a,0)
            bind[i]=[a,b];weights[i]=round(127*wa/max(wa+wb,1e-8))
        for ids,b,parent,lo,hi,axis in self.leaves:
            assert all(self.old[lo:hi]==(0 if parent is None else 1))
            bind[lo:hi]=[b,b];weights[lo:hi]=127
        self.s.binds=bind;self.s.weights=weights;self.s.bone_joints=self.bs
        self.s.joint_sizes=np.full(len(self.rest),5,np.uint8);self.s.bone_ids=np.zeros(len(self.bs),np.uint8)
    def pose(self,j,f):
        p=np.zeros_like(self.xyz)
        for k in (0,1):
            w=self.s.weights.astype(float)/127
            if k:w=1-w
            for b,(a,c)in enumerate(self.bs):
                mask=self.s.binds[:,k]==b
                if not np.any(mask):continue
                B=orth(j[a],j[c],f[b]);v=(self.xyz[mask]-self.rest[a])@self.bases[b]
                v[:,0]*=norm(j[c]-j[a])/norm(self.rest[c]-self.rest[a])
                p[mask]+=(j[a]+v@B.T)*w[mask,None]
        return p
    def art_raw(self,p,k=1):
        a,b,c,side,twist,head,upper,lower,leaf,wilt=p
        # The anchored stem, not the root pad, bends into the bite.
        ang=[a*k,b*k,c*k]
        j=self.rest.copy();f=self.front.copy();js,bs=self.stem;R=[]
        for i,bone in enumerate(bs):
            r=rot((0,0,1),twist*(i+1)/3)@rot((0,1,0),side*(i+1)/3)@rot((1,0,0),ang[i])
            R.append(r);j[js[i+1]]=j[js[i]]+r@(self.rest[js[i+1]]-self.rest[js[i]])
            f[bone]=r@self.front[bone]
        hinge=j[js[-1]]
        head_R=rot((0,0,1),twist)@rot((0,1,0),side*.5)@rot((1,0,0),head)
        for i,(h,tip,bone) in enumerate(self.jaw):
            r=head_R@rot((1,0,0),upper if i==0 else lower)
            j[tip]=hinge+r@(self.rest[tip]-self.rest[h])
            f[bone]=r@self.front[bone]
        # Leaf blades and their painted veins move together with their
        # own root. During a fall, fold the leaves toward the floor.
        for i,(ids,bone,parent,lo,hi,axis) in enumerate(self.leaves):
            base,tip=self.rest[ids]
            if parent is None:
                Rp=np.eye(3);now=base
                span=max(.01,norm((tip-base)[:2]))
                droop=(math.degrees(math.atan2(.11-base[2],span))-math.degrees(math.atan2(tip[2]-base[2],span)))*wilt
            else:
                Rp=R[parent];now=j[js[parent]]+Rp@(base-self.rest[js[parent]])
                droop=-23*wilt
            angle=leaf*(.75+.16*(i%3))*(1 if i%2==0 else -.65)+droop
            # Native leaf collapse must not clip through the fixed ground.
            # Adjust only individual leaf angular droop, never its origin.
            for retry in range(29):
                rr=Rp@rot(axis,angle)
                vv=now+(self.xyz[lo:hi]-base)@rr.T
                if vv[:,2].min()>-.015 or retry==28:break
                angle+=2.
            j[ids]=[now,now+rr@(tip-base)];f[bone]=rr@self.front[bone]
        return j,f
    def art(self,p):
        # Death bends until the cup touches the floor. Root never shifts,
        # stalk segment length always remains constant; no squash or resize.
        for i in range(45):
            factor=1-.012*i
            j,f=self.art_raw(p,factor)
            q=self.pose(j,f)
            if q[:,2].min()>-.018:return j,f,q,factor
        raise ValueError(("plant ground contact failed",p,q.min(0)))
    def frame(self,j,f,a,evt=0):
        return ddd.Frame(a,evt,0,np.array([0,0],np.int16),np.rint(np.clip(f,-1,1)*32767).astype(np.int16),np.rint(j/self.m.unit).astype(np.int16),[(0,None)]*4)
    def gape(self,j):
        u,l=[unit(j[tip]-j[h])for h,tip,b in self.jaw]
        return math.degrees(math.acos(np.clip(np.dot(u,l),-1,1)))
# Stem absolute segment pitch, side sway, twirl, head pitch, upper/lower
# jaw rotations, leaf flutter and wilt. Positive pitch bends stem BACK.
def P(a=0,b=0,c=0,side=0,twist=0,head=0,u=0,l=0,leaf=0,wilt=0):
    return [a,b,c,side,twist,head,u,l,leaf,wilt]
def track(keys,n):
    return PchipInterpolator([k for k,p in keys],V([p for k,p in keys]),axis=0)(np.arange(n))
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--src",type=Path,required=True);ap.add_argument("--data",type=Path,default=Path("datadir"));ap.add_argument("--out",type=Path,required=True);a=ap.parse_args()
    raw=a.src.read_bytes();old=ddd.decode(raw,"approved plant");m=copy.deepcopy(old);rig=Rig(m)
    refs={name:ddd.decode((a.data/(name+".DDD")).read_bytes(),name)for name in ("SNAKE","MUSHI","LUMPANIM")}
    snake=run(refs["SNAKE"],"bash_left");events=[i for i,f in enumerate(snake) if f.events&8]
    assert len(snake)==18 and events==[11]
    assert len(run(refs["MUSHI"],"stun_begin"))==10 and len(run(refs["LUMPANIM"],"ko_begin"))==34
    donormotion=V([f.joints[0,1]*refs["SNAKE"].unit for f in snake])
    # Use the original Snake's slow draw-back/fast lunge timing; substantial
    # plant-specific reach from anchored stem instead of snake body slide.
    assert int(np.argmin(donormotion))==5 and int(np.argmax(donormotion)) in (10,11)
    contact=events[0]*2
    idle=track([(0,P()),(12,P(1,2,3,side=3,twist=2,head=1,u=2,l=-1,leaf=2)),(24,P(-2,-3,-2,side=-2,twist=-2,head=-1,u=-1,l=1,leaf=-2)),(36,P(1,2,1,side=2,twist=1,u=1,l=-1,leaf=2)),(48,P())],49)
    bite=track([(0,P()),(5,P(4,8,12,side=-2,head=3,u=5,l=-3,leaf=3)),
        (10,P(10,18,25,side=-3,head=10,u=14,l=-7,leaf=5)),
        (14,P(13,24,29,side=-3,head=11,u=20,l=-10,leaf=6)),
        (17,P(2,-8,-16,head=-1,u=22,l=-11,leaf=-2)),
        (20,P(-17,-35,-44,head=-9,u=9,l=-3,leaf=-6)),
        (22,P(-21,-43,-51,head=-8,u=-24,l=15,leaf=-6)),
        (24,P(-20,-41,-48,head=-7,u=-24,l=15,leaf=-5)),
        (28,P(-11,-23,-29,head=-3,u=-12,l=7,leaf=-2)),
        (32,P(4,6,9,head=2,u=-3,l=3,leaf=3)),(36,P())],37)
    hurt=track([(0,P()),(3,P(5,12,20,side=9,twist=-5,head=5,u=10,l=-4,leaf=6)),
        (6,P(8,13,17,side=-7,twist=4,head=7,u=5,l=-3,leaf=-5)),
        (10,P(3,6,10,side=3,twist=1,head=4,u=-3,l=3,leaf=2)),
        (14,P(-2,-3,-2,side=-2,head=-1,leaf=-2)),(21,P())],22)
    dead=P(-52,-91,-111,side=5,twist=4,head=0,u=-25,l=17,leaf=0,wilt=1)
    fall=track([(0,P()),(4,P(5,15,20,side=5,head=10,u=8,l=-5,leaf=6)),
        (8,P(5,8,5,side=7,head=3,u=3,l=-2,leaf=-4,wilt=.12)),
        (13,P(-14,-26,-36,side=5,twist=4,head=-8,u=-9,l=5,leaf=-4,wilt=.33)),
        (19,P(-32,-60,-76,side=5,twist=5,head=-4,u=-20,l=13,leaf=-3,wilt=.70)),
        (26,dead),(33,dead)],34)
    clips={"boning":np.array([P()]),"stand":idle,"bash_left":bite,
        "stun_begin":hurt[:11],"stun":hurt[10:11],"stun_end":hurt[10:],
        "ko_begin":fall,"ko":np.array([dead]),"ko_stun":np.array([dead])}
    frames=[];metrics={};report={}
    fixed=np.where((rig.old==0)&(rig.s.binds[:,0]==0))[0]
    for name,arr in clips.items():
        start=len(frames);act=ddd.action_number(name);mins=[];maxs=[];gapes=[];factor=[];prev=None;maxstep=0;roots=[];hinge=[]
        for i,p in enumerate(arr):
            j,f,q,k=rig.art(p);mins.append(q.min(0));maxs.append(q.max(0));gapes.append(rig.gape(j));factor.append(k)
            assert np.isfinite(q).all() and q[:,2].min()>-.019 and max(q.max(0)-q.min(0))<8
            roots.append(float(np.max(np.abs(q[fixed]-rig.xyz[fixed]))))
            assert roots[-1]<1e-7
            hinge.append(j[rig.stem[0][-1]].tolist())
            if prev is not None:maxstep=max(maxstep,float(np.max(np.linalg.norm(q-prev,axis=1))))
            prev=q
            frames.append(rig.frame(j,f,act,8 if name=="bash_left" and i==contact else 0))
        report[name]=[start,len(arr)]
        metrics[name]={"frames":len(arr),"min_z":round(float(min(x[2]for x in mins)),4),"max_z":round(float(max(x[2]for x in maxs)),4),
            "max_reach_y":round(float(max(x[1]for x in maxs)),4),"gape_min":round(min(gapes),2),"gape_max":round(max(gapes),2),"max_vertex_step":round(maxstep,4),"max_root_delta":max(roots),"min_ground_adjust_factor":min(factor),"final_hinge":hinge[-1]}
        if name=="bash_left":
            metrics[name]["contact_gape"]=round(gapes[contact],3)
            metrics[name]["contact_reach"]=round(float(maxs[contact][1]),4)
            metrics[name]["contact_tick"]=contact
            assert gapes[contact]<24 and max(gapes)>82 and maxs[contact][1]>2.4
        if name=="ko":
            metrics[name]["head_low_z"]=round(float(q[rig.old>=2,2].min()),4)
            assert metrics[name]["head_low_z"]<.10 and j[rig.stem[0][-1],2]<1.1
    m.frames=frames;ddd.check(m,"native carnivorous plant")
    out=ddd.encode(m);decoded=ddd.decode(out)
    for k in ("verts","uvs"):assert np.array_equal(getattr(old.shapes[0],k),getattr(decoded.shapes[0],k))
    for x,y in zip(old.shapes[0].layers,decoded.shapes[0].layers):
        assert x.mode==y.mode and x.flags==y.flags and x.alpha==y.alpha and np.array_equal(x.tris,y.tris)
    # Both lobes/teeth always use one rigid native bone (no stretching).
    L=np.linalg.norm(rig.rest[rig.bs[:,1]]-rig.rest[rig.bs[:,0]],axis=1)
    lengths=[]
    for f in decoded.frames:
        j=f.joints.astype(float)*m.unit;l=np.linalg.norm(j[rig.bs[:,1]]-j[rig.bs[:,0]],axis=1);lengths.append(float(np.max(np.abs(l-L))))
        assert np.all(f.offset==0)
    assert max(lengths)<.001
    result={"source_sha256":sha(raw),"candidate_sha256":sha(out),"texture_sha256":sha((a.data/"JGPLANTT.JPG").read_bytes()),
        "vertices":len(rig.s.verts),"triangles":rig.s.triangles,"bones":len(rig.bs),"joints":len(rig.rest),"frames":len(frames),
        "geometry_uv_material_indices_preserved":True,"rooted_no_walk_action":True,"max_bone_length_delta_quantized":max(lengths),
        "donor_action_counts":{k:{ddd.action_name(a):n for a,st,n in v.runs()}for k,v in refs.items()},"native_actions":report,"metrics":metrics,"visual_only":True}
    a.out.mkdir(parents=True,exist_ok=True);(a.out/"JGPLANT.DDD").write_bytes(out);(a.out/"plant-motion-report.json").write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=="__main__":main()
