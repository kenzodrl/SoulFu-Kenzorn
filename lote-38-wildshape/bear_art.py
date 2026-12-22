"""Bind Kenzo's retro bear mesh to a quadruped skeleton and write native DDD/PCX."""
from pathlib import Path
from struct import pack, pack_into, unpack_from
import json
import runpy
import sys

data=Path(sys.argv[1])
motion=runpy.run_path(str(Path(__file__).with_name("motion_art.py")))
parts,pose=motion["model_parts"],motion["pose"]
asset=json.loads(Path(__file__).with_name("bear_mesh.json").read_text())
verts,faces,colors=asset["v"],asset["f"],asset["c"]
assert 400<len(verts)<4000 and 500<len(faces)<4500 and 1<=len(colors)<=16

def signed_six_volume(face):
    a,b,c=map(verts.__getitem__,face[:3])
    return (a[0]*(b[1]*c[2]-b[2]*c[1])
           -a[1]*(b[0]*c[2]-b[2]*c[0])
           +a[2]*(b[0]*c[1]-b[1]*c[0]))
assert sum(signed_six_volume(f) for f in faces if f[4]==0)>0

# DDD's first frame doubles as bind pose. Same joint indices and two-weight
# encoding as the shipped quadruped, refit to the new mesh's feet and muzzle.
bind=[
(0,-1600,3790),(0,-1550,5370),
(1720,1710,140),(-1780,1700,140),(1630,1510,920),(-1680,1500,920),
(1670,1340,2370),(-1720,1330,2370),(1500,1150,3750),(-1550,1140,3750),
(1440,-4290,980),(-1360,-4240,980),(1510,-3530,2260),(-1440,-3500,2260),
(1340,-3250,3350),(-1300,-3210,3350),(0,-4380,3430),(0,-4870,3220),
(0,-5450,2440),(0,-5230,2890),(0,-5360,2690),(0,-3480,3650),
(0,-1150,3950),(0,1410,4070),(0,3630,3470),(0,5240,2340),
(0,3150,2160),(0,4060,1490),(1430,-4005,133),(-1320,-3920,143)]
assert len(bind)==30

def rig():
    header,base,frames,shapes=parts((data/"KZDWOLF.DDD").read_bytes())
    assert shapes==[(30,22)]
    stock=lambda action:[f for f in frames if f[0]==action]
    still=stock(1)[0]
    frames=stock(1)+[f for f in frames if f[0]!=1]
    assert frames[0]==still
    lift=stock(10)[5]
    crouch=stock(17)[-1]
    # Preserve the swing / windup / recovery timings already tested with the old pilot.
    swipe=[pose(still,lift,t,10,.018) for t in (.08,.18,.33,.48,.59,.70,.77,.80)]
    swipe += [pose(swipe[-1],still,t,10,0) for t in (.25,.55,.82,1)]
    slam=[pose(still,lift,t,11,0) for t in (.08,.16,.23,.34,.46,.58,.69,.79,.90,1,1)]
    slam += [pose(slam[-1],crouch,t,11,0) for t in (.38,.75,1)]
    slam += [pose(crouch,still,t,11,0) for t in (.18,.40,.66,.88,1)]
    frames=[f for f in frames if f[0] not in (10,11)]+swipe+slam
    first=7+22*6
    old=[unpack_from(">hhh",still,first+6*i) for i in range(30)]
    out=[]
    for f in frames:
        b=bytearray(f)
        for i,target in enumerate(bind):
            v=unpack_from(">hhh",f,first+6*i)
            # Dampen the old, long-limbed strides and head swing to suit a tank.
            weights=(.68,.73,.80) if 2<=i<=15 or i>=28 else (.62,.65,.77)
            p=[round(target[k]+(v[k]-old[i][k])*weights[k]) for k in range(3)]
            pack_into(">hhh",b,first+6*i,*p)
        out.append(b)
    pack_into(">H",header,6,len(out))
    joints_bones=base[-(30+22*5):]
    return header,out,joints_bones

def attach(p):
    x,y,z=p; right=x>=0
    # Use the trunk across the centreline and pass only leg regions to limb bones.
    spine=4 if y < -1500 else 3 if y < 1150 else 2 if y < 3500 else 1
    if y>3650 or abs(x)<660 or z>3850:
        return (spine,spine,127)
    if y>260 and z<3450:
        lower=10 if right else 13
        if z<920:return (lower,lower+1,round(78+49*(1-z/920)))
        if z<2400:return (lower+1,lower+2,round(127-83*((z-920)/1480)))
        return (lower+2,spine,round(114-73*((z-2400)/1050)))
    if y < -1820 and z<3250:
        lower=16 if right else 19
        if z<980:return (lower,lower+1,round(127-49*z/980))
        if z<2220:return (lower+1,lower+2,round(125-75*((z-980)/1240)))
        return (lower+2,spine,round(121-74*((z-2220)/1030)))
    return (spine,spine,127)

def atlas():
    # 64 x 64 indexed PCX. UVs use a point safely inside each 16 x 16 swatch.
    h=bytearray(128);h[:4]=bytes([10,5,1,8]);pack_into("<HHHHHH",h,4,0,0,63,63,64,64)
    h[65]=1;pack_into("<HH",h,66,64,1)
    p=bytearray(771);p[0]=12
    for i,c in enumerate(colors):
        assert all(0<=a<=255 for a in c)
        p[1+3*i:4+3*i]=bytes(c)
    rle=bytearray()
    for y in range(64):
        for x in range(4):rle.extend((192+16,min(len(colors)-1,4*(y//16)+x)))
    return h+rle+p[:769]

head,frames,bone_table=rig()
base=bytearray(pack(">4H",len(verts),len(colors),30,22))
for v in verts:
    base.extend(pack(">hhhBBB",*v,*attach(v)))
for i in range(len(colors)):
    base.extend(pack(">hh",i%4*64+32,i//4*64+32))
for group,flags in ((0,16),(1,64|16|4)):
    layer=[f for f in faces if f[4]==group]
    assert layer and len(layer)<65536
    base.extend(pack(">BBBH",1,flags,255,len(layer)))
    for a,b,c,m,g in layer:
        assert len({a,b,c})==3 and min(a,b,c)>=0 and max(a,b,c)<len(verts) and 0<=m<len(colors)
        # Source Wuff geometry encloses positive signed volume in native
        # coordinates. The two-axis rotation in extract_bear_mesh preserves that
        # order; reversing it would put the black expanded backfaces in front.
        base.extend(pack(">6H",a,m,b,m,c,m))
base.extend(b"\0\0")
base.extend(bone_table)
new=head+base+b"".join(frames)
h,_,test,shapes=parts(new)
assert len(test)==len(frames) and shapes==[(30,22)]
assert all(any(f[0]==a for f in test) for a in (1,2,10,11,20,21,22))
(data/"KZDBEAR.DDD").write_bytes(new)
(data/"=KZBEAR.PCX").write_bytes(atlas())
print(f"BEAR: supplied retro mesh, {len(verts)} vertices, {len(faces)} triangles, {len(frames)} native rig frames")
