"""SoulFu-native dragonfly motion. Keep the approved hybrid mesh, UVs, skin and rig.
Reference action cadence and body curves from original Roachie; wing stroke
from original BATANIM, mapped to four independent dragonfly wing bones.
No actor, combat effects, AI, damage events, or room/campaign edits."""
from pathlib import Path
import math,sys,hashlib,copy,json
import numpy as np
from sfpipe import ddd

APPROVED_SHA='2d8422326fd17cad0a51bcd8a391809974a80009fcc2ae6243a7977822b994c0'
ROACH_SHA='c3ffc2a35423ada5d503aab6c5326a020828d6bccee9841163084fe3b8219ad8'
BAT_SHA='22ec80b3798dd7666f6316fcf6accd2911c1aae616629589de8b05291ce1a6af'

def refs(roach_raw,bat_raw):
    assert hashlib.sha256(roach_raw).hexdigest()==ROACH_SHA
    assert hashlib.sha256(bat_raw).hexdigest()==BAT_SHA
    m=ddd.decode(roach_raw,'native Roachie');r={}
    for a,st,n in m.runs():
        name=ddd.action_name(a)
        if name=='boning':continue
        rows=[]
        for f in m.frames[st:st+n]:
            j=f.joints.astype(float)*m.unit;d=j[0]-j[1]
            rows.append([float(j[1,1]),float(j[1,2]),math.atan2(float(d[2]),float(d[1])),f.events])
        r[name]=rows
    bat=ddd.decode(bat_raw,'native Bat')
    r['bat_wing']=[float(((f.joints[7,2]-f.joints[3,2])+(f.joints[8,2]-f.joints[4,2]))*.5*bat.unit)for f in bat.frames[1:29]]
    assert [len(r[x])for x in ('stand','walk','slash_right','stun_begin','ko_begin','ko')]==[32,16,38,25,40,1]
    assert [i for i,row in enumerate(r['slash_right'])if row[3]&8]==[12]
    return r

def rx(a):
    c,s=math.cos(a),math.sin(a);return np.array([[1.,0.,0.],[0.,c,-s],[0.,s,c]])
def ry(a):
    c,s=math.cos(a),math.sin(a);return np.array([[c,0.,s],[0.,1.,0.],[-s,0.,c]])
def rz(a):
    c,s=math.cos(a),math.sin(a);return np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])
def norm(v):return v/max(np.linalg.norm(v),1e-9)
def ease(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)

def build(raw,r):
    assert hashlib.sha256(raw).hexdigest()==APPROVED_SHA
    m=ddd.decode(raw,'approved hybrid dragonfly');s=m.shapes[0];bind=m.frames[0];unit=m.unit
    assert len(s.verts)==1448 and len(s.bone_ids)==12 and len(bind.joints)==24
    assert np.all(s.binds[:,0]==s.binds[:,1]) and np.all(s.weights==63)
    J0=bind.joints.astype(float)*unit;F0=bind.fronts.astype(float)/32767;V=s.verts.astype(float)*unit
    assert np.array_equal(s.bone_joints,np.arange(24).reshape(12,2))
    pivot=np.array([0.,-.05,1.55])
    wave=np.array(r['bat_wing']);wave=2*(wave-wave.min())/(wave.max()-wave.min())-1
    def flap(phase):
        q=(phase%1)*len(wave);i=int(q);u=q-i
        return float(wave[i]*(1-u)+wave[(i+1)%len(wave)]*u)
    home=np.array(r['stand'][0][:3])
    runs=[('stand',1,32),('walk',2,16),('slash_right',15,38),('stun_begin',3,25),('ko_begin',6,40),('ko',7,1)]
    allframes=[copy.deepcopy(bind)];report={'source_sha256':APPROVED_SHA,'source_roachie_sha256':ROACH_SHA,'source_bat_sha256':BAT_SHA,'actions':[], 'native_contact_reference':12}
    def pose(kind,t):
        row=np.array(r[kind][t][:3]);delta=row-home
        phase=t/8;amplitude=math.radians(32);pitch=0.;roll=0.;yaw=0.
        y=0.;z=.05*math.sin(t*math.pi/8);head=0.;leg=-.20;spread=0.;sweep=0.
        ground=None;dead=0.
        if kind=='stand':
            pitch=.45*delta[2];y=.25*delta[0];z+=.42*delta[1]
        elif kind=='walk':
            # Flight posture: forward lean, faster strokes, legs tucked.
            pitch=-.16+.45*delta[2];y=.30*delta[0];z+=.40*delta[1]
            head=.035;leg=-.48;phase=t/4;amplitude=math.radians(38);sweep=.045
        elif kind=='slash_right':
            # Original Roachie 38f cadence, visually register its contact at 12.
            # Retract before driving the head/body forward, claws splay to seize.
            anticipate=math.sin(math.pi*min(t,12)/12) if t<12 else 0
            impact=math.exp(-((t-12)/4.5)**2)
            pitch=.78*delta[2]+.16*anticipate-.045*impact
            y=.63*delta[0]-.32*anticipate+.18*impact;z=.28*delta[1]+.09*anticipate-.10*impact
            head=.13*anticipate-.25*impact;leg=-.23+.52*impact;spread=.12*impact
            phase=t/5;amplitude=math.radians(36+5*impact);sweep=.035*impact
        elif kind=='stun_begin':
            pitch=.42*delta[2];roll=.18*math.sin(t*.52)*math.sin(math.pi*t/24)
            y=.30*delta[0];z=.24*delta[1];head=.08*math.sin(t*.37)
            leg=-.12+.25*math.sin(math.pi*t/24);spread=.15*math.sin(math.pi*t/24)
            phase=t/7;amplitude=math.radians(25+8*math.sin(t*.6))
        else:
            # Use the original Roachie 40-frame tumble timing and arch.
            # Dragonfly falls on its side instead of folding into Roachie's long body.
            q=(t/39 if kind=='ko_begin' else 1.)
            dead=ease(q);roll=math.radians(74)*ease(min(1,q*1.42))+.10*math.sin(math.pi*q)
            pitch=.16*math.sin(math.pi*q)-.10*dead
            y=-.22*dead;z=0.;head=-.09*dead;leg=-.20+.15*dead;spread=.70*dead
            phase=t/7;amplitude=math.radians(31)*(1-dead);sweep=-.13*dead
            ground=.025+.38*(1-ease(q))+.43*math.sin(math.pi*q)**2
        G=ry(roll)@rx(pitch)@rz(yaw);delta_global=np.array([0.,y,z])
        J=np.zeros_like(J0);F=np.zeros_like(F0);posed=np.zeros_like(V)
        for b,(a,c) in enumerate(s.bone_joints):
            base=J0[a];L=np.eye(3)
            if b==1:L=ry(-.35*roll*dead)@rx(head)
            elif 2<=b<=7:
                side=1 if b<=4 else -1;j=(b-2)%3
                flutter=.035*math.sin(2*math.pi*phase+j*.7)
                L=ry((side if ground is not None else -side)*spread)@rx(leg+flutter)
            elif b>=8:
                side=1 if b<=9 else -1;j=(b-8)%2
                angle=amplitude*flap(phase+j*.22+(.04 if side<0 else 0))
                # At rest on the ground, the wings lose beat and lie asymmetrically.
                correction=-roll*dead
                L=ry(correction-side*(angle+math.radians(5)*dead))@rz(side*(sweep+.025*math.sin(2*math.pi*phase+j)))
            T=G@L
            p0=G@(base-pivot)+pivot+delta_global
            J[a]=p0;J[c]=p0+T@(J0[c]-base)
            F[b]=norm(T@F0[b])
            ids=np.flatnonzero(s.binds[:,0]==b);posed[ids]=(V[ids]-base)@T.T+p0
        if ground is not None:
            adjust=ground-posed[:,2].min();J[:,2]+=adjust;posed[:,2]+=adjust
        elif posed[:,2].min()<.10:
            adjust=.10-posed[:,2].min();J[:,2]+=adjust;posed[:,2]+=adjust
        return J,F,posed
    for name,action,n in runs:
        start=len(allframes);bounds=[];body=[]
        for t in range(n):
            J,F,P=pose(name,t)
            assert np.all(np.isfinite(P)) and np.max(np.abs(J/unit))<32767
            # Pose-only: no damage event markers, no root-motion gameplay offsets.
            allframes.append(ddd.Frame(action,0,bind.base,np.zeros_like(bind.offset),
                np.rint(F*32767).astype(np.int16),np.rint(J/unit).astype(np.int16),copy.deepcopy(bind.shadows)))
            bounds.append([float(P[:,2].min()),float(P[:,2].max())])
            body.append(float(P[s.binds[:,0]==0,2].min()))
        report['actions'].append(dict(name=name,start=start,count=n,minimum_z=min(x[0]for x in bounds),maximum_z=max(x[1]for x in bounds),final_min_z=bounds[-1][0],final_body_min_z=body[-1]))
    m.frames=allframes;ddd.check(m,'dragonfly native motion')
    assert np.array_equal(m.frames[0].joints,bind.joints)
    assert len(m.frames)==153
    data=ddd.encode(m);report['sha256']=hashlib.sha256(data).hexdigest()
    return data,report
if __name__=='__main__':
    raw=Path(sys.argv[1]).read_bytes();r=refs(Path('datadir/ROACHIE.DDD').read_bytes(),Path('datadir/BATANIM.DDD').read_bytes())
    data,report=build(raw,r);Path(sys.argv[2]).write_bytes(data)
    print(json.dumps(report,indent=2))
