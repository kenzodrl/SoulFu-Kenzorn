"""Bind Kenzo's retro bear mesh to a quadruped skeleton and write native DDD/PCX."""
from pathlib import Path
from struct import pack, pack_into, unpack_from
import json
from math import sin, cos, sqrt, pi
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

def sculpt(x,y,z,neck_y=None):
    # The tank is visibly bigger at the normal play camera, with a much larger
    # head. Blend the change over the neck; do not stretch the face or the legs.
    neck=max(0.,min(1.,((y if neck_y is None else neck_y)-1850)/1650))
    neck=neck*neck*(3.-2.*neck)
    return (round(x*(1.34+.32*neck)),
            round(y*1.28+neck*(270+.19*(y-3400))),
            round(z*1.31+neck*(.30*(z-3000)+220)))

def shadow_layer():
    # Stock soft circle, stretched to a broad contact oval under the feet.
    return pack(">B8h",178,-3200,-6800,3200,-6800,3200,6800,-3200,6800)+bytes(3)


def rig():
    header,base,frames,shapes=parts((data/"KZDWOLF.DDD").read_bytes())
    assert shapes==[(30,22)]
    stock=lambda action:[f for f in frames if f[0]==action]
    still=stock(1)[0]
    frames=stock(1)+[f for f in frames if f[0]!=1]
    assert frames[0]==still
    frames=[f for f in frames if f[0] not in (2,10,11,20,21,22)]
    # Deliberate silhouette key poses with a planted opposite front paw for
    # the sweep, two raised paws for the impact, and separate jump poses.
    weights=(.45,.48,1.,0.,.85,.15,.55,.28,.32,.32,.06,.06,
             .14,.14,.26,.26,.32,.38,.47,.48,.35,.54,.70,1.,1.,1.,1.,1.,0.,0.)
    def rotate(i,yaw,pitch,sink,shift,pivot,weight=None):
        x,y,z=bind[i]
        q,r=y-pivot[0],z-pivot[1]
        w=weights[i] if weight is None else weight; t,u=pitch*w,yaw*w
        fwd=q*cos(t)-r*sin(t)
        up=q*sin(t)+r*cos(t)
        return (x*cos(u)-fwd*sin(u)+shift*w-x,
                x*sin(u)+fwd*cos(u)+pivot[0]-y,
                up+pivot[1]+sink*w-z)
    def sw(t,side,raise_paw,drive):
        # Rotate the whole trunk around the planted hind feet; one forepaw
        # folds back and then sweeps across the front with the chest.
        yaw=side*.00030; pitch=raise_paw*.00014
        d={i:rotate(i,yaw,pitch,-abs(side)*.47,side*.31,(-2100,3200))
           for i in range(30)}
        for j,k in ((2,1.),(4,.76),(6,.42),(8,.12)):
            dx,dy,dz=d[j]
            d[j]=(dx-side*k*1.62,dy+drive*k*1.92,dz+raise_paw*k*2.10)
        return (10,t,d)
    def pairs(action,lift,stretch,trunk,rear=0):
        d={}
        if action==11:
            # Rear up on hind feet and slam both paws with the whole chest.
            pitch=lift*.00026
            for i in range(30):
                w={3:1.,5:.85,7:.55,9:.32}.get(i,weights[i])
                d[i]=rotate(i,0.,pitch,trunk*.39,0.,(-4100,250),w)
            for j,k in ((2,1.),(3,1.),(4,.8),(5,.8),(6,.45),(7,.45),(8,.16),(9,.16)):
                dx,dy,dz=d[j]
                d[j]=(dx,dy+stretch*k*1.35,max(-bind[j][2]+30,dz+lift*k*.34))
            return (11,0,d)
        for a,b,c,e in ((2,4,6,8),(3,5,7,9)):
            for j,k in ((a,1.),(b,.83),(c,.52),(e,.35)):
                d[j]=(0,stretch*k,lift*k+trunk*.20)
        for j,k in ((22,.82),(23,1.),(24,.94),(25,.88)):
            d[j]=(0,stretch*.36,trunk*k)
        for j in (28,29):
            d[j]=(0,-stretch*.21,rear)
        for j in (10,11,12,13):
            d[j]=(0,-stretch*.13,rear*.58)
        return (action,0,d)
    # A four-beat walking cycle: each paw is planted for most of the
    # stride, lifts briefly and swings forward. The original root speed
    # is retained, but there is no Wuff gait or below-floor paw motion.
    chains=((2,4,6,8),(3,5,7,9),(28,10,12,14),(29,11,13,15))
    def gait(frame):
        t=frame/36.
        d={}
        sway=220*sin(t*2*pi)
        bob=150*cos(t*4*pi)-90
        for i,w in ((0,.7),(1,.6),(16,.55),(17,.6),(18,.6),(19,.6),(20,.6),
                    (21,.7),(22,.9),(23,1.),(24,1.),(25,1.),(26,1.),(27,1.)):
            d[i]=(sway*w,110*sin(t*2*pi)*w,bob*w+165*sin(t*4*pi)*w)
        for leg,chain in enumerate(chains):
            phase=(t+(0.,.5,.25,.75)[leg])%1.
            if phase<.68:
                forward=2000.-4000.*phase/.68
                lift=0.
                out=0.
            else:
                u=(phase-.68)/.32
                forward=-2000.+4000.*(.5-.5*cos(pi*u))
                lift=1320.*sin(pi*u)
                out=140.*sin(pi*u)*(1 if leg%2==0 else -1)
            for index,j in enumerate(chain):
                k=(1.,.83,.48,.15)[index]
                d[j]=(out*k+sway*(1.-k),forward*k,
                      lift*k+bob*(1.-k))
        return (2,t,d)
    def jump_pose(action,front_y,front_z,rear_y,rear_z,chest,hips):
        d={}
        for leg,chain in enumerate(chains):
            fore=leg<2
            dy,dz,body= (front_y,front_z,chest) if fore else (rear_y,rear_z,hips)
            for j,k in zip(chain,(1.,.75,.45,.15)):
                # Paws at contact remain above their neutral floor height.
                d[j]=(0,dy*k,max(-bind[j][2]+20,dz*k+body*(1.-k)))
        for j,k in ((0,.45),(1,.45),(16,.2),(17,.23),(18,.18),(19,.23),(20,.20),
                    (21,.25),(22,.60),(23,.95),(24,1.),(25,1.),(26,.9),(27,.85)):
            d[j]=(0,(front_y*.14+rear_y*.09)*k,(chest*k+hips*(1.-k)))
        return (action,0,d)
    # Heavy swipe has a long anticipation and recovery; hit at tick 14.
    # Keep the slam at tick 13 and the 34 tick cooldown.
    swipe_keys=[
      (0,0,0),(450,310,-190),(1050,850,-520),(1400,1320,-640),
      (1420,1560,-340),(870,1610,420),(-220,1380,1230),
      (-1480,1030,1660),(-2050,900,1480),(-2210,730,1130),
      (-1910,580,700),(-1340,410,430),(-840,250,250),(-420,130,140),(-160,60,60),(0,0,0)]
    sway=[]
    for k in range(len(swipe_keys)-1):
        left,right=swipe_keys[k:k+2]
        sway.extend(sw(0,*(a+(b-a)*t for a,b in zip(left,right))) for t in (0.,.5))
    sway.append(sw(0,*swipe_keys[-1]))
    assert len(sway)==31
    slam=[pairs(11,*v) for v in [
      (0,0,0),(10,0,-120),(25,-50,-250),(180,-80,-180),
      (440,0,-40),(860,90,230),(1240,210,530),(1620,330,820),
      (2030,440,1110),(2430,530,1430),(2580,600,1570),(2440,740,1410),
      (1260,910,610),(0,490,-430),(0,350,-590),(0,260,-490),
      (0,170,-360),(0,90,-215),(0,35,-100),(0,0,0)]]
    walk=[gait(i) for i in range(36)]
    takeoff=[jump_pose(20,*v) for v in [
        (0,0,0,0,-200,-160),(0,0,0,0,-660,-440),
        (120,0,-120,0,-890,-640),(650,750,-280,180,350,-110),
        (1250,1400,-700,900,920,550)]]
    flight=[jump_pose(21,*v) for v in [
        (1250,1700,-850,1500,950,720),(950,1980,-560,1870,1000,780),
        (720,1770,-320,1960,960,800),(980,1550,-600,1690,910,740)]]
    land=[jump_pose(22,*v) for v in [
        (500,0,-400,550,-780,-330),(410,0,-280,0,-1170,-780),
        (300,0,-170,0,-1080,-680),(180,0,-90,0,-780,-440),
        (85,0,-40,0,-440,-240),(20,0,-15,0,-180,-90),(0,0,0,0,0,0)]]
    custom=walk+sway+slam+takeoff+flight+land
    custom_start=len(frames)
    frames=frames+[pose(still,still,0,action,60./256. if action==2 else .050 if action==21 else 0)
                   for action,_,_ in custom]
    first=7+22*6
    old=[unpack_from(">hhh",still,first+6*i) for i in range(30)]
    # Skinning basis tracks the actual bones instead of the old Wuff pose.
    links=[unpack_from(">BHH",base,len(base)-110+5*i)[1:] for i in range(22)]
    def norm(vec):
        length=sqrt(sum(v*v for v in vec))
        return tuple(v/max(length,1.) for v in vec)
    def diff(a,b):return tuple(x-y for x,y in zip(a,b))
    def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    out=[]
    for ix,f in enumerate(frames):
        b=bytearray(f)
        offsets=custom[ix-custom_start][2] if ix>=custom_start else {}
        for i,target in enumerate(bind):
            v=unpack_from(">hhh",f,first+6*i)
            # Dampen the old, long-limbed strides and head swing to suit a tank.
            weights=(.68,.73,.80) if 2<=i<=15 or i>=28 else (.62,.65,.77)
            p=[round(target[k]+(v[k]-old[i][k])*weights[k]) for k in range(3)]
            delta=offsets.get(i,(0,0,0))
            pack_into(">hhh",b,first+6*i,*sculpt(*(p[k]+delta[k] for k in range(3)),neck_y=target[1]))
        joints=[unpack_from(">hhh",b,first+6*i) for i in range(30)]
        for k,(lo,hi) in enumerate(links):
            src=norm(diff(old[hi],old[lo]))
            dst=norm(diff(joints[hi],joints[lo]))
            v=cross(src,dst)
            denom=1.+sum(a*c for a,c in zip(src,dst))
            off=7+6*k
            n=unpack_from(">hhh",still,off)
            if denom>.05 and any(v):
                u=cross(v,n); vv=cross(v,u)
                n=tuple(max(-32768,min(32767,round(a+c+d/denom))) for a,c,d in zip(n,u,vv))
                pack_into(">hhh",b,off,*n)
        # All poses have a stable custom contact footprint, not the old Wuff shadow lobes.
        out.append(b[:first+30*6]+shadow_layer())
    # One simple circular texture (SHADCIR at index 0), parsed by both graphics modes.
    header[8:12]=bytes(4)
    pack_into(">H",header,6,len(out))
    joints_bones=base[-(30+22*5):]
    return header,out,joints_bones

def attach(p):
    x,y,z=p; right=x>=0
    # Use the trunk across the centreline and pass only leg regions to limb bones.
    spine=4 if y < -1500 else 3 if y < 1150 else 2 if y < 3500 else 1
    # Crossfade across the trunk instead of discontinuously flipping bone at
    # each slice. Smooth shoulders and flanks reduce sawtooth shadow edges.
    blend=(spine,spine,127)
    for point,left,right_spine in ((-1500,4,3),(1150,3,2),(3500,2,1)):
        if abs(y-point)<430:
            blend=(left,right_spine,round(127*(point+430-y)/860))
            break
    if y>3650 or abs(x)<660 or z>3850:
        return blend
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
    return blend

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
    base.extend(pack(">hhhBBB",*sculpt(*v),*attach(v)))
for i in range(len(colors)):
    base.extend(pack(">hh",i%4*64+32,i//4*64+32))
# Ink the body only; the attached eye/muzzle/leaf detail does not need an
# expanded shell. The atlas is opaque so all brown body swatches remain solid.
for group,flags in ((0,16|4),(1,64|16|4)):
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
# Measure the actual in-game bones rather than only checking frame names.
def span(action,joint,axis):
    values=[unpack_from(">hhh",f,7+22*6+6*joint)[axis] for f in test if f[0]==action]
    return max(values)-min(values)
assert len([f for f in test if f[0]==10])==31
assert span(10,2,0)>8800 and span(10,23,0)>2700
assert span(10,2,2)>4800
assert span(11,2,2)>5500 and span(11,3,2)>5500
assert span(11,28,2)==span(11,29,2)==0
walk_frames=[f for f in test if f[0]==2]
assert len(walk_frames)==36 and all(unpack_from(">hh",f,3)==(0,60) for f in walk_frames)
assert all(min(unpack_from(">hhh",f,7+22*6+6*joint)[2] for f in walk_frames)>0 for joint in (2,3,28,29))
assert all(span(2,joint,2)>1350 for joint in (2,3,28,29))
assert len([f for f in test if f[0]==21])==4
for joint in (2,3,28,29):
    assert min(unpack_from(">hhh",f,7+22*6+6*joint)[2] for f in test if f[0]==21)>1600
assert span(22,23,2)>1300
(data/"KZDBEAR.DDD").write_bytes(new)
# "=" is the native keyed-sprite prefix. It turns the top-left fur color
# into transparent black, which leaves angular holes across the solid mesh.
(data/"KZBEAR.PCX").write_bytes(atlas())
print(f"BEAR: supplied retro mesh, {len(verts)} vertices, {len(faces)} triangles, {len(frames)} native rig frames")

