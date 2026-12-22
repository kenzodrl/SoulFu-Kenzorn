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
        def forepaw(dx,dy,lift,lean,dip,turn):
            f=pose(still,still,0,BASH_R,0)
            joints,bones=shapes[still[2]]
            assert (joints,bones)==(30,22)
            # Pose in DDD model space; the motion header stays frozen so
            # collision, travel and the player's aim are not affected.
            def offset_joint(i,delta):
                off=7+6*bones+i*6
                xyz=unpack_from(">hhh",f,off)
                pack_into(">hhh",f,off,*(round(x+d) for x,d in zip(xyz,delta)))
            # Bend and rotate through the shoulders into the swipe. Leave
            # the three supporting feet alone, but soften the bracing elbow.
            for i,w in ((7,.33),(9,.74),(22,.28),(23,.76)):
                offset_joint(i,(w*lean,0,w*dip))
            # Turn the whole head/jaw together, so this never reads as a bite.
            for i,w in ((24,.5),(25,1.),(26,.5),(27,1.)):
                offset_joint(i,(.7*lean+w*turn,0,.65*dip))
            # Lead with the shoulder and elbow, tuck the wrist in windup
            # and let the paw trace the broadest part of the arc.
            for i,w in ((2,1.),(4,.86),(6,.59),(8,.23)):
                offset_joint(i,(w*dx+(1-w)*lean,w*dy,w*lift+(1-w)*dip))
            return f
        # Load to the right and back; snap forward through center at frame 3,
        # then follow through left and down before planting the paw again.
        # Keep the stock ten-frame duration and the same contact frame.
        swipe=[forepaw(*p) for p in [
          (680,-540,940,360,-190,230), (1560,-1170,2360,725,-430,510),
          (1940,130,3180,520,-240,330), (-1090,2590,2840,-525,220,-680),
          (-3270,1660,1910,-780,-190,-840), (-2830,760,1140,-620,-340,-560),
          (-1830,170,650,-360,-220,-260), (-900,-110,410,-160,-115,-90),
          (-250,-65,155,-45,-35,-20), (0,0,0,0,0,0)]]
        first=7+6*22
        assert len(swipe)==10 and swipe[-1][7:]==still[7:]
        assert all(f[3:7]==b"\x00"*4 for f in swipe)
        paw_x=[unpack_from(">h",f,first+2*6)[0] for f in swipe]
        assert paw_x[2]-paw_x[3]>2800 and max(paw_x)-min(paw_x)>5000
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
