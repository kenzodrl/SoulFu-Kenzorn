"""Make player animation variants of the stock Wuff and Tranch resources."""
from pathlib import Path
from struct import pack_into, unpack_from
import sys

data = Path(sys.argv[1])
STAND,WALK,BASH_L,BASH_R,BLOCK_BEGIN,JUMP_UP,JUMP_AIR,JUMP_LAND=1,2,10,11,17,20,21,22

def model_parts(raw):
    header = bytearray(raw[:12])
    shapes=[]
    offset=12
    for _ in range(raw[5]):
        verts,uv,joints,bones=unpack_from(">4H",raw,offset)
        shapes.append((joints,bones))
        offset+=8+9*verts+4*uv
        for _ in range(4):
            mode=raw[offset];offset+=1
            if mode:
                c=unpack_from(">H",raw,offset+2)[0]
                offset+=4+12*c
        offset+=joints+bones*5
    model=raw[12:offset]
    frames=[]
    for _ in range(unpack_from(">H",raw,6)[0]):
        start=offset
        joints,bones=shapes[raw[offset+2]]
        offset+=7+6*(joints+bones)
        for _ in range(4):
            offset+=1+16*bool(raw[offset])
        frames.append(raw[start:offset])
    assert offset==len(raw)
    return header, model, frames, shapes

def pose(left,right,t,action,forward=None):
    assert left[2]==right[2]
    joints,bones=shapes[left[2]]
    out=bytearray(left)
    out[0]=action;out[1]=0
    for offset in range(7,7+6*(joints+bones),2):
        a=unpack_from(">h",left,offset)[0]; b=unpack_from(">h",right,offset)[0]
        pack_into(">h",out,offset,round(a+(b-a)*t))
    if forward is not None:
        pack_into(">hh",out,3,0,round(forward*256))
    return out

for name,out_name in (("WUFFANIM","KZDWOLF"),("TRANCH","KZDSPID")):
    h,body,frames,shapes=model_parts((data/(name+".DDD")).read_bytes())
    groups={a:[f for f in frames if f[0]==a] for a in {f[0] for f in frames}}
    still=groups[STAND][0]
    if name=="WUFFANIM":
        crouch=groups[BLOCK_BEGIN][-1]
        stretch=groups[BASH_L][5]
        # Wuff bind: +Y points forward, joints 3/28/29 are the planted feet.
        # Aim lives on the actor; this windup/strike twist is visual only.
        from math import cos, sin, sqrt
        first=7+6*22
        rest=[unpack_from(">hhh",still,first+6*i) for i in range(30)]
        links=[unpack_from(">BHH",body,len(body)-110+5*i)[1:] for i in range(22)]
        weights=(.54,.68,1,0,.90,.11,.91,.55,.95,.95,.11,.11,
                 .26,.26,.37,.37,.42,.49,.59,.54,.57,.48,.64,1,1,1,1,1,0,0)
        def difference(a,b): return tuple(x-y for x,y in zip(a,b))
        def cross(a,b):
            return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
        def norm(v):
            length=sqrt(sum(x*x for x in v))
            return tuple(x/max(length,1.) for x in v)
        def forepaw(yaw,pitch,sink,shift,paw_x,paw_y,paw_z):
            f=pose(still,still,0,BASH_R,0)
            assert shapes[still[2]]==(30,22)
            joints=[]
            for i,(x,y,z) in enumerate(rest):
                w=weights[i]; q,r=y+2200,z-4300
                t,u=pitch*w,yaw*w
                fwd=q*cos(t)-r*sin(t)
                up=q*sin(t)+r*cos(t)
                p=(x*cos(u)-fwd*sin(u)+shift*w,
                   x*sin(u)+fwd*cos(u)-2200,
                   up+4300+sink*w)
                # The paw moves furthest; the elbow folds rather than
                # sliding the entire leg sideways like a stiff rod.
                k={2:1.,4:.73,6:.35,8:.05}.get(i,0.)
                p=tuple(round(v+k*d) for v,d in zip(p,(paw_x,paw_y,paw_z)))
                joints.append(p)
                pack_into(">hhh",f,first+6*i,*p)
            for i,(a,b) in enumerate(links):
                src=norm(difference(rest[b],rest[a]))
                dst=norm(difference(joints[b],joints[a]))
                v=cross(src,dst)
                denom=1.+sum(x*y for x,y in zip(src,dst))
                off=7+6*i
                n=unpack_from(">hhh",still,off)
                if denom>.05 and any(v):
                    u=cross(v,n); vv=cross(v,u)
                    n=tuple(max(-32768,min(32767,round(x+y+z/denom))) for x,y,z in zip(n,u,vv))
                    pack_into(">hhh",f,off,*n)
            return f
        # Coil low to camera-right, snap through the front at frame three,
        # overshoot to the other shoulder, and replant in ten native frames.
        swipe=[forepaw(*p) for p in (
          (-.20,-.13,-380,190,470,-770,870),
          (-.41,-.19,-575,420,1010,-1290,2160),
          (-.52,-.09,-440,355,1260,-290,3110),
          (.19,.13,85,-380,-760,2490,3180),
          (.53,.09,-175,-560,-1330,1550,1730),
          (.40,-.03,-430,-475,-1330,860,1030),
          (.23,-.08,-345,-290,-940,390,680),
          (.10,-.06,-210,-120,-480,120,420),
          (.04,-.02,-105,-35,-165,20,160),
          (0,0,0,0,0,0,0))]
        at=lambda frame,i:unpack_from(">hhh",frame,first+6*i)
        span=lambda i:max(at(f,i)[0] for f in swipe)-min(at(f,i)[0] for f in swipe)
        assert len(swipe)==10 and swipe[-1][7:]==still[7:]
        assert all(f[3:7]==bytes(4) for f in swipe)
        assert all(at(f,i)==rest[i] for f in swipe for i in (3,28,29))
        assert span(2)>6800 and span(23)>3400 and at(swipe[3],2)[1]>5400
        # Retain the approved arc but interpolate between key poses: 19 frames.
        slow=[]
        for index in range(len(swipe)-1):
            slow.extend((swipe[index],pose(swipe[index],swipe[index+1],.50,BASH_R,0)))
        slow.append(swipe[-1])
        assert len(slow)==19 and slow[-1][7:]==still[7:]
        frames=[f for f in frames if f[0]!=BASH_R]+slow
    else:
        crouch=groups[BASH_L][2]
        stretch=groups[BASH_L][10]
        # Front legs lift, pause, then strike and settle. It is deliberately
        # longer than the wolf snap, but has a wider strike cone.
        peak=bytearray(stretch)
        joints,bones=shapes[peak[2]]
        p0=7+6*bones
        all_y=[unpack_from(">h",peak,p0+6*j+2)[0] for j in range(joints)]
        # The source faces along the forward axis; raise front limbs only.
        yr=max(all_y)-min(all_y) or 1
        for j,y in enumerate(all_y):
            weight=max(0.,(y-min(all_y))/yr-.43)
            z=unpack_from(">h",peak,p0+6*j+4)[0]
            pack_into(">h",peak,p0+6*j+4,min(32767,z+round(weight*550)))
        frames.extend(pose(still,peak,t,BASH_R) for t in (.16,.34,.55,.72,.9,1.,1.))
        frames.extend(pose(peak,crouch,t,BASH_R) for t in (.37,.77,1.))
        frames.extend(pose(crouch,still,t,BASH_R) for t in (.35,.70,1.))
    assert not ({JUMP_UP,JUMP_AIR,JUMP_LAND}&groups.keys())
    frames.extend(pose(crouch,stretch,t,JUMP_UP,.04) for t in (.15,.50,.85))
    frames.append(pose(stretch,stretch,0,JUMP_AIR,.082 if name=="WUFFANIM" else .068))
    frames.extend(pose(stretch,still,t,JUMP_LAND,0) for t in (.20,.52,.78,1.))
    pack_into(">H",h,6,len(frames))
    (data/(out_name+".DDD")).write_bytes(h+body+b"".join(frames))
    print(f"{out_name}: {len(frames)} frames; separate attack, takeoff, airborne and landing")
