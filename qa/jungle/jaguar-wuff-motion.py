"""Retarget original SoulFu WUFFANIM to the approved Sovereign Jaguar skin.

Keep every original visible frame, action/event and movement-offset entry,
22 original bones/30 joints, and original WUFFBODY vertex bindings wherever
the approved mesh contains their posed vertices. No AI, effects or attacks.
The DDD bind frame is replaced by the source standing pose so the existing
approved geometry remains exactly the rest skin (not a new mesh).
"""
from pathlib import Path
import sys,json,math,hashlib,copy
import numpy as np
from sfpipe import ddd

def norm(x):
    x=np.asarray(x,float);return x/max(float(np.linalg.norm(x)),1e-12)
def basis(j,f,edge):
    a,b=edge;up=norm(j[b]-j[a]);front=norm(f-up*np.dot(f,up))
    if np.linalg.norm(front)<.9:
        v=np.array([0.,1.,0.]) if abs(up[1])<.8 else np.array([0.,0.,1.])
        front=norm(v-up*np.dot(v,up))
    side=norm(np.cross(front,up))
    return np.column_stack((side,front,up))
def map_wuff(p):
    x,y,z=np.asarray(p,float);x*=1.26;y*=1.42;z*=1.15
    front=np.clip((y-1.4)/2.3,0,1)
    return np.array([x*(1-.08*front),y*1.075,z*(1-.10*front)])*1.16
def map_tail(p):
    x,y,z=np.asarray(p,float)
    # exact approved tail construction (pre-model-flip coordinates)
    return np.array([-x,-y*1.075,z])*1.16
def source_q(v,unit):
    # Match exact two quantizations of approved native Wuff mesh authoring.
    p=np.rint(np.array([-v[0]*1.26,-v[1]*1.42,v[2]*1.15])/unit)*unit
    f=np.clip((-p[1]-1.4)/2.3,0,1)
    a=np.rint(np.array([p[0]*(1-.08*f),p[1]*1.075,p[2]*(1-.10*f)])*1.16/unit).astype(np.int16)
    a[:2]*=-1;return a
def closest_segment(p,a,b):
    t=float(np.clip(np.dot(p-a,b-a)/max(np.dot(b-a,b-a),1e-10),0,1))
    return float(np.linalg.norm(p-a-t*(b-a))),t

def build(old_path,out_dir):
    old=ddd.decode(Path(old_path).read_bytes(),'approved-jaguar')
    wuff=ddd.decode(Path('datadir/WUFFANIM.DDD').read_bytes(),'WUFFANIM')
    wbody=ddd.decode(Path('datadir/WUFFBODY.DDD').read_bytes(),'WUFFBODY')
    ws=wuff.shapes[0];bs=wbody.shapes[0];old_s=old.shapes[0]
    assert len(ws.bone_ids)==22 and len(ws.joint_sizes)==30 and len(wuff.frames)==302
    assert len(old_s.verts)==856 and old_s.triangles==1609 and len(old.frames)==8
    assert hashlib.sha256(Path(old_path).read_bytes()).hexdigest()=='1bd45c4effef52e6583389aa3f6353a1f34f58e301bedd3708a4f7fb182f9d77'
    src=json.loads(Path('qa/jungle/wuff-native-pose.json').read_text())
    assert src['source_sha256']==hashlib.sha256(Path('datadir/WUFFBODY.DDD').read_bytes()).hexdigest()
    P=np.array(src['vertices'],float)
    for i in range(249,259):P[i][2]-=.38;P[i][0]*=.88;P[i][1]-=.045
    valid=[i for i in range(len(P)) if P[i,1]<=1.82 and not any(5<=int(x)<=9 for x in bs.binds[i])]
    Q=np.array([source_q(P[i],old.unit)for i in valid],np.float64)
    old_rest=old.frames[0].joints.astype(float)*old.unit
    ref=wuff.frames[src['frame']];SJ=ref.joints.astype(float)*wuff.unit
    SF=ref.fronts.astype(float)/32767
    edges=ws.bone_joints.astype(int)
    R0=[basis(SJ,SF[k],edge)for k,edge in enumerate(edges)]
    direct_rest=np.array([map_wuff(p)for p in SJ])
    TJ=direct_rest.copy()
    # Existing approved exact head anchor and short muzzle bone; no model edit.
    TJ[24]=old_rest[2];TJ[25]=old_rest[3]
    # Existing approved closed jaw local hinge and tip, retarget independently.
    TJ[26]=old_rest[14];TJ[27]=old_rest[15]
    # Four native Wuff tail bones retargeted along the existing curved feline tail.
    tail_ids=[16,17,19,20,18]
    tail_points=np.array([map_tail(p) for p in [(0,2.60,2.52),(.17,3.42,2.15),(.58,4.23,1.78),(1.40,5.21,1.90),(1.98,5.23,2.49)]])
    for i,p in zip(tail_ids,tail_points):TJ[i]=p
    # Build target reference fronts from source fronts transformed by the same
    # native proportion map, reprojecting perpendicular to each adapted axis.
    TF=[]
    for k,(i,j) in enumerate(edges):
        axis=norm(TJ[j]-TJ[i]);f=np.array([SF[k,0]*1.26,SF[k,1]*1.42*1.075,SF[k,2]*1.15])
        if k==9:f=np.array([0.,0.,1.])
        if k in (5,6,7,8):f=np.array([0.,0.,1.])
        f=norm(f-axis*np.dot(f,axis));TF.append(f)
    TF=np.array(TF)
    bindings=[];weights=[];exact=0;near=0;fallback=0
    body_map={0:[1,2,3,4],2:[10,11,12],3:[16,17,18],4:[13,14,15],5:[19,20,21]}
    for v,ob in zip(old_s.verts,old_s.binds[:,0]):
        p=v.astype(float)*old.unit;ob=int(ob)
        if ob in body_map:
            dist=np.linalg.norm(Q-v.astype(float),axis=1)
            # Favor exact source coordinate and original source bone family.
            ids=np.argsort(dist)[:6]
            def score(k):
                i=valid[k];fam=body_map[ob]
                penalty=0 if any(int(b)in fam for b in bs.binds[i])else .4
                return dist[k]+penalty
            k=min(ids,key=score);i=valid[k]
            if dist[k]<1.5:
                ba=tuple(map(int,bs.binds[i]));w=int(bs.weights[i])&127;exact+=1
            elif dist[k]*old.unit<.24:
                ba=tuple(map(int,bs.binds[i]));w=int(bs.weights[i])&127;near+=1
            else:
                # Only clipped hidden neck cap or newly painted tiny toe claw.
                if ob==0:ba=(1,2);w=64
                else:ba=(body_map[ob][0],)*2;w=127
                fallback+=1
        elif ob==1:
            # Head plates, articulated nose and rounded ears are rigid to head.
            # Only the rear neck strip blends to the adjacent real Wuff neck.
            factor=float(np.clip((p[1]-2.80)/.67,0,1))
            ba=(1,2);w=int(round(127*factor))
            if factor>=.999:ba=(1,1);w=127
        elif ob==6:
            options=[closest_segment(p,tail_points[k],tail_points[k+1])for k in range(4)]
            k=min(range(4),key=lambda x:options[x][0]);t=options[k][1];bone=5+k
            ba=(bone,bone);w=127
            if t<.25 and k>0:ba=(bone,bone-1);w=int(round(64+63*t/.25))
            elif t>.75 and k<3:ba=(bone,bone+1);w=int(round(64+63*(1-t)/.25))
        elif ob==7:ba=(9,9);w=127
        else:raise ValueError(('unexpected old bone',ob))
        bindings.append(ba);weights.append(w)
    report={'skin_vertices':len(old_s.verts),'source_wuff_vertices_exact':exact,'source_wuff_vertices_near':near,'fallback_hidden_or_claw':fallback}
    # Retarget the native frames at exact source cadence. For actual body
    # and legs, use the direct source pose under the approved proportion map;
    # for the differently shaped head/jaw/tail, transfer the source bone's
    # orientation delta to the target reference bone vector and anchor.
    frames=[]
    for fi,source in enumerate(wuff.frames):
        sf=ref if fi==0 else source
        J=sf.joints.astype(float)*wuff.unit;F=sf.fronts.astype(float)/32767
        R=[basis(J,F[k],edge)for k,edge in enumerate(edges)]
        delta=[R[k]@R0[k].T for k in range(len(edges))]
        target=np.array([map_wuff(p)for p in J])
        target[24]+=delta[2]@(TJ[24]-direct_rest[24])
        target[25]=target[24]+delta[1]@(TJ[25]-TJ[24])
        target[26]=target[24]+delta[1]@(TJ[26]-TJ[24])
        target[27]=target[26]+delta[9]@(TJ[27]-TJ[26])
        target[tail_ids[0]]+=delta[4]@(TJ[tail_ids[0]]-direct_rest[tail_ids[0]])
        for k in range(4):
            a,b=tail_ids[k:k+2]
            target[b]=target[a]+delta[5+k]@(TJ[b]-TJ[a])
        fronts=[]
        for k,(a,b) in enumerate(edges):
            direction=norm(target[b]-target[a]);front=delta[k]@TF[k]
            front=norm(front-direction*np.dot(front,direction))
            assert np.linalg.norm(front)>.95,(fi,k)
            fronts.append(front)
        joints=np.rint(target/old.unit).astype(np.int64);assert np.max(np.abs(joints))<32767
        # No new frame, event, pause, or speed; original native offset retained.
        frames.append(ddd.Frame(source.action,source.events,0,source.offset.copy(),
           np.rint(np.array(fronts)*32767).astype(np.int16),joints.astype(np.int16),
           [(0,None)]*4))
    assert np.array_equal(frames[0].joints,frames[1].joints) and np.array_equal(frames[0].fronts,frames[1].fronts)
    shape=ddd.Shape(old_s.verts.copy(),np.array(bindings,np.uint8),np.array(weights,np.uint8),old_s.uvs.copy(),
                    copy.deepcopy(old_s.layers),ws.joint_sizes.copy(),ws.bone_ids.copy(),ws.bone_joints.copy())
    m=ddd.Model(old.scale,old.flags,old.pad,b'\0'*4,b'', [shape], frames)
    ddd.check(m,'JaguarWuff')
    assert m.runs()==wuff.runs() and all(a.events==b.events and np.array_equal(a.offset,b.offset)for a,b in zip(m.frames,wuff.frames))
    out=Path(out_dir);out.mkdir(exist_ok=True,parents=True)
    raw=ddd.encode(m);(out/'JSOVJAG.DDD').write_bytes(raw)
    report.update(sha256=hashlib.sha256(raw).hexdigest(),native_actions=[(ddd.action_name(a),s,n)for a,s,n in m.runs()],
       exact_mesh=True,vertices=len(shape.verts),triangles=shape.triangles,bones=len(shape.bone_ids),joints=len(shape.joint_sizes),frames=len(m.frames),
       source_wuff_animation_sha256=hashlib.sha256(Path('datadir/WUFFANIM.DDD').read_bytes()).hexdigest())
    (out/'retarget-report.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))

if __name__=='__main__':build(sys.argv[1],sys.argv[2])
