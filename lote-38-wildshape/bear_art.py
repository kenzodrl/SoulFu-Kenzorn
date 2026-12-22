"""Derive a stock-compatible bear from the Wuff rig; no other models change."""
from pathlib import Path
from struct import pack_into, unpack_from
import runpy
import sys

data = Path(sys.argv[1])
# Reuse the validated DDD layout reader and the two existing jump variants.
motion = runpy.run_path(str(Path(__file__).with_name("motion_art.py")))
parts, pose = motion["model_parts"], motion["pose"]

def unpack_xyz(blob, offset):
    return unpack_from(">hhh", blob, offset)

def write_xyz(blob, offset, values):
    pack_into(">hhh", blob, offset, *(max(-32768, min(32767, round(v))) for v in values))

def rig():
    header, mesh, frames, shapes = parts((data/"KZDWOLF.DDD").read_bytes())
    def stock(action):
        return [f for f in frames if f[0] == action]
    still = stock(1)[0]
    rise = stock(10)[5]
    crouch = stock(17)[-1]
    # Short heavy paw sweep; a visibly longer rise and two-paw landing for slam.
    swipe = [pose(still, rise, t, 10, .018) for t in (.08,.18,.33,.48,.59,.70,.77,.80)]
    swipe += [pose(swipe[-1],still,t,10,0) for t in (.25,.55,.82,1)]
    blast = [pose(still, rise, t, 11, 0) for t in (.08,.16,.23,.34,.46,.58,.69,.79,.90,1,1)]
    blast += [pose(blast[-1],crouch,t,11,0) for t in (.38,.75,1)]
    blast += [pose(crouch,still,t,11,0) for t in (.18,.40,.66,.88,1)]
    frames = [f for f in frames if f[0] not in (10,11)] + swipe + blast
    updated = []
    for f in frames:
        b=bytearray(f)
        joints,bones=shapes[f[2]]
        assert joints == 30 and bones == 22
        first=7+6*bones
        pts=[unpack_xyz(f,first+6*i) for i in range(30)]
        for i,(x,y,z) in enumerate(pts):
            if 16 <= i <= 20: # tuck the long tail toward the pelvis
                rx,ry,rz=pts[21]
                x,y,z=(rx+(x-rx)*.52, ry+(y-ry)*.42, rz+(z-rz)*.50)
            if i in (24,25): # short, broad muzzle
                rx,ry,rz=pts[23]
                y=ry+(y-ry)*(.78 if i==24 else .64)
                z=rz+(z-rz)*.88
            z=z*1.10+(190 if i in (22,23,24) else 0)
            write_xyz(b,first+6*i,(x*1.30,y*.98,z))
        updated.append(b)
    pack_into(">H",header,6,len(updated))
    return bytes(header)+mesh+b"".join(updated)

def reshaped(name, head=False):
    raw=bytearray((data/(name+".DDD")).read_bytes())
    _,_,_,shapes=parts(raw)
    assert len(shapes)==1
    verts=unpack_from(">H",raw,12)[0]
    for n in range(verts):
        i=20+n*9
        x,y,z=unpack_xyz(raw,i)
        if head:
            # Make the nose less pointed and wider.
            x*=1.24
            y=4500+(y-4500)*.88
        else:
            x*=1.06 if abs(x)>6000 else 1.12
            if y>3700 and z>5300: # round the tallest points of the ears
                z=5300+(z-5300)*.60
        write_xyz(raw,i,(x,y,z))
    parts(raw)
    return raw

def fur(src, dest, red, green, blue):
    raw=bytearray((data/(src+".PCX")).read_bytes())
    assert raw[0]==10 and raw[-769]==12
    for n in range(256):
        j=len(raw)-768+3*n
        r,g,b=raw[j:j+3]
        if (r,g,b)==(255,0,255):
            continue
        tone=(r*3+g*6+b)*.1/255
        raw[j:j+3]=bytes(round(ch*(.36+.64*tone)) for ch in (red,green,blue))
    (data/(dest+".PCX")).write_bytes(raw)

(data/"KZDBEAR.DDD").write_bytes(rig())
(data/"KZDBODY.DDD").write_bytes(reshaped("WUFFBODY"))
(data/"KZDNOSE.DDD").write_bytes(reshaped("WUFFNOSE",head=True))
fur("DORANGE","KZDBRWN",130,82,50)
fur("DORANGE","KZDFUR",219,156,92)
print("BEAR: stock skeleton retained, shortened muzzle and tail, broad body and two strike animations")
