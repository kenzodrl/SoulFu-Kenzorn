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
        def forepaw(dx,dy,lift):
            f=pose(still,still,.0,BASH_R,0)
            joints,bones=shapes[still[2]]
            assert (joints,bones)==(30,22)
            # Right forelimb chain: paw, wrist, elbow, shoulder. No jaw or
            # head joints move, and the other three feet stay planted.
            for i,weight in ((2,1.),(4,.76),(6,.46),(8,.16)):
                off=7+6*bones+i*6
                x,y,z=unpack_from(">hhh",still,off)
                pack_into(">hhh",f,off,round(x+weight*dx),round(y+weight*dy),round(z+weight*lift))
            return f
        # A brief windup, a clear sweep across the body and a quick recovery.
        # The apex crosses the muzzle line at the actual damage frame.
        swipe=[forepaw(*p) for p in [(340,-240,690),(790,-550,1760),
          (850,440,2390),(-1460,1690,2210),(-2420,1080,1820),(-2060,540,1320),
          (-1280,200,910),(-560,100,600),(-180,0,220),(0,0,0)]]
        assert swipe[3][7+6*22+6*2:7+6*22+6*3]!=still[7+6*22+6*2:7+6*22+6*3]
        frames=[f for f in frames if f[0]!=BASH_R]+swipe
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
