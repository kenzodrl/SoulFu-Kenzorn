"""A new deliberately low-poly bear sculpt using Kenzorn's existing 22-bone rig.
Native units and two bone weights from the approved DDD pipeline; no imported
Meshy mesh. Strong silhouette, huge cartoon face, contrasting nose/eyes, four
broad paws. All animations, gameplay and original shadow remain separate.
"""
from pathlib import Path
from math import sin,cos,pi
import sys
import numpy as np
from sfpipe import ddd,rig

src,dest=map(Path,sys.argv[1:3])
m=ddd.decode(src.read_bytes(),src.name)
old=ddd.decode(src.read_bytes(),src.name)
s=m.shapes[0]
u=m.unit
# Rear leg roots follow the pelvis, not the forward waist. Translate the
# two upper hip joints in the torso's animated local frame, retaining
# knees, hocks and paw contacts and all event/clip timing.
for frame in m.frames:
    v=frame.joints.astype(float)
    forward=v[22]-v[21]; forward/=max(np.linalg.norm(forward),1e-9)
    up=v[1]-v[0];up-=forward*np.dot(up,forward);up/=max(np.linalg.norm(up),1e-9)
    delta=(-.67*forward+.48*up)/u
    frame.joints[[14,15]]=np.rint(v[[14,15]]+delta).astype(np.int16)
j=m.frames[0].joints.astype(float)*u
verts=[]; binds=[];weights=[];layers=[[],[]]
def vertex(p,b):
    n=len(verts);verts.append(tuple(round(v/u) for v in p));binds.append(b[:2]);weights.append(b[2]);return n
def tri(a,b,c,color,detail=0):
    assert len({a,b,c})==3
    layers[detail].append(((a,color),(b,color),(c,color)))
def ring_mesh(rings,n,axis,col,bind,detail=0):
    # Each ring is (center, lateral radius, vertical/depth radius). The axis
    # is Y for body parts and Z for paws/legs, preserving positive winding.
    rows=[]
    for i,(c,rx,rz) in enumerate(rings):
        row=[]
        for k in range(n):
            t=2*pi*k/n
            if axis=='y': p=(c[0]+rx*cos(t),c[1],c[2]+rz*sin(t))
            else: p=(c[0]+rx*cos(t),c[1]+rz*sin(t),c[2])
            row.append(vertex(p,bind(i,p)))
        rows.append(row)
    def face(a,b,c,color):
        if axis=='z': tri(a,c,b,color,detail)
        else: tri(a,b,c,color,detail)
    for i in range(len(rows)-1):
        for k in range(n):
            q=(k+1)%n;a=rows[i][k];b=rows[i][q];c=rows[i+1][k];d=rows[i+1][q]
            clr=col(i,k,n)
            face(a,c,b,clr);face(b,c,d,clr)
    for i in [0,len(rows)-1]:
        center=vertex(rings[i][0],bind(i,rings[i][0]))
        for k in range(n):
            a,b=rows[i][k],rows[i][(k+1)%n]
            clr=col(max(0,min(i,len(rows)-2)),k,n)
            if i==0: face(center,a,b,clr)
            else: face(center,b,a,clr)
def solid(k):return lambda *_:k
def fixed(b):return lambda *_:(b,b,127)
def sphere(center,rad,n,rings,colors,b,detail=0):
    # The ring caps retain a compact, intentionally angular silhouette.
    data=[]
    for t in rings:
        rad_y=rad[1]*t
        q=max(.08,(1-t*t)**.5)
        data.append(((center[0],center[1]+rad_y,center[2]),rad[0]*q,rad[2]*q))
    ring_mesh(data,n,'y',colors,fixed(b),detail)
def spine(_,p):
    y=p[1]
    for low,high,c in [(-1.20,-.55,4),(.45,1.00,3),(1.45,1.95,2)]:
        if low<=y<high:return (c,c-1,round(127*(high-y)/(high-low)))
    b=4 if y<-1.20 else 3 if y<.45 else 2 if y<1.45 else 1
    return (b,b,127)
def body_color(i,k,n):
    angle=2*pi*(k+.5)/n
    return 1 if sin(angle)>.58 else 3 if sin(angle)<-.40 else (6 if (i+k)%5==0 else 0)
# Massive barrel-shaped body, pronounced grizzly shoulder hump, tapering rump.
ring_mesh([
 ((0,-3.10,2.46),.48,.68),((0,-2.64,2.67),1.25,1.05),
 ((0,-1.55,2.91),1.08,.91),((0,-.58,2.96),1.24,1.02),
 ((0,.56,3.07),2.02,1.66),
 ((0,1.80,3.17),1.47,1.21),((0,2.10,3.05),.82,.80)
 ],8,'y',body_color,spine)
# Tail nub; not a canine tail.
sphere((0,-3.12,2.65),(.34,.38,.30),5,[-.75,.75],solid(3),4)
# A visibly broad head with round ears and low short snout. Dark eyebrows,
# graphic eyes and big nose, not dozens of tiny fur triangles.
sphere((0,2.38,3.24),(1.43,1.12,1.07),8,[-.90,-.30,.48,.94],body_color,1)
sphere((0,3.07,2.76),(.91,.72,.55),6,[-.75,.20,.90],solid(4),1)
# Strong dark nose silhouette and a small upper-left glint.
sphere((0,3.71,2.87),(.38,.17,.23),5,[-.70,.80],solid(5),1,1)

# Mouth: narrow dark lower lip, small separate cream teeth rather than noise.
sphere((0,3.47,2.48),(.42,.18,.075),4,[-.70,.70],solid(9),1,1)
for sign in [-1,1]:
    # Rounded but chunky ears, their inner surface clearly darker.
    sphere((sign*.98,1.97,4.08),(.36,.31,.43),7,[-.8,.1,.9],solid(0),1)
    sphere((sign*.99,2.20,4.13),(.235,.10,.25),6,[-.70,.75],solid(2),1,1)
    # Black eye patch on large stylized forehead; eye and pupil read at distance.
    sphere((sign*.76,3.06,3.52),(.395,.13,.23),5,[-.82,.82],solid(5),1,1)
    sphere((sign*.76,3.19,3.49),(.12,.045,.105),5,[-.70,.75],solid(12),1,1)
    sphere((sign*.72,3.23,3.48),(.055,.020,.060),5,[-.65,.65],solid(9),1,1)
    # Angular brow hoods, dark like Wuff's. Tilt the inner side slightly down.
    points=[(sign*.30,3.22,3.64),(sign*.89,3.09,3.84),(sign*1.15,2.90,3.68),
            (sign*.93,3.19,3.50),(sign*.40,3.29,3.49)]
    q=[vertex(v,(1,1,127)) for v in points]
    for a,b,c in [(0,1,4),(1,2,3),(1,3,4)]:tri(q[a],q[b],q[c],5,1)
# Four compact stocky legs; one continuous closed ring mesh per leg, weighted
# to its real joint chain, with wide block feet and dark toe caps.
chains=[(8,6,4,2,12,11,10),(9,7,5,3,15,14,13),(14,12,10,28,18,17,16),(15,13,11,29,21,20,19)]
for leg,(a,b,c,d,upper,mid,low) in enumerate(chains):
    # ring along Z, low -> high. Larger paws: bear distinct from Wuff.
    paw=j[d]; wrist=j[c]; elbow=j[b]; shoulder=j[a]
    sign=1 if paw[0]>0 else -1
    front=leg<2
    rs=[((paw[0]+sign*.10*front,paw[1]+.16,.038),.78 if front else .57,.78 if front else .55),
        ((paw[0]+sign*.10*front,paw[1]+.15,.29),.76 if front else .59,.75 if front else .57),
        ((wrist[0]-sign*.10*front,wrist[1],max(.38,wrist[2])),.60 if front else .48,.59 if front else .48),
        ((elbow[0]+sign*.26*front,elbow[1]-.08*front,elbow[2]),.77 if front else .55,.69 if front else .54),
        ((shoulder[0]+sign*.13*front,shoulder[1],shoulder[2]+.23),.84 if front else .76,.76 if front else .78)]
    def leg_col(i,k,n):
        if i==0:return 2
        return 3 if i==1 else (0 if k in (0,1,6,7) else 1 if k in (2,3) else 3)
    def leg_bind(i,_):
        return [(low,low,127),(low,low,127),(low,mid,64),(mid,upper,64),(upper,upper,127)][i]
    ring_mesh(rs,6,'z',leg_col,leg_bind)
    # Three small claws in bone-local forefoot, nearer the ground, visible
    # in the action but still compact compared with the Wuff fangs.
    if front:
        for x in [-.24,0,.24]:
            pts=[(paw[0]+sign*.10+x-.085,paw[1]+.72,.18),(paw[0]+sign*.10+x+.085,paw[1]+.72,.18),
                  (paw[0]+sign*.10+x,paw[1]+.97,.10)]
            q=[vertex(v,(low,low,127)) for v in pts]
            tri(q[0],q[1],q[2],9,1)

# Angular grizzly neck ruff. This is pelage geometry, not an accessory.
# A jagged trailing edge flows from ear line over the shoulders and chest.
rows=[]
n=14
for ring in range(3):
    row=[]
    for k in range(n):
        t=2*pi*k/n;cs=cos(t);sn=sin(t)
        if ring==0: y, rx, rz, zc=2.10,1.20,1.07,3.19
        elif ring==1: y,rx,rz,zc=1.40,1.86,1.58,3.14
        else:
            # alternating layered fur points, with long points at the sides
            y=.84-(.60 if k%2==0 else .16)*(1 if sn>-.5 else .5)
            rx=2.04 if k%2==0 else 1.79
            rz=1.58 if k%2==0 else 1.36
            zc=3.08
        row.append(vertex((rx*cs,y,zc+rz*sn),(2,2,127)))
    rows.append(row)
for i in range(2):
    for k in range(n):
        q=(k+1)%n;a,b,c,d=rows[i][k],rows[i][q],rows[i+1][k],rows[i+1][q]
        shade=1 if sin(2*pi*(k+.5)/n)>.05 else 10 if (k%3==0) else 0
        tri(a,c,b,shade);tri(b,c,d,1 if k%3 else 0)
# Broad pointed cheek tufts under the ears, angled back onto the shoulder.
# Each is a low-poly wedge with a raised "ridge", not a detached billboard.
def tuft(points,bone,col):
    ids=[vertex(x,(bone,bone,127)) for x in points]
    for a,b,c,shade in [(0,1,3,col),(1,2,3,col),(2,0,3,0),(0,2,1,6)]:
        tri(ids[a],ids[b],ids[c],shade)
for sign in (-1,1):
    for points in [
      [(sign*1.04,2.53,3.99),(sign*1.10,2.70,3.47),(sign*1.63,1.59,3.38),(sign*1.42,2.03,3.72)],
      [(sign*1.11,2.34,3.52),(sign*1.05,2.47,2.99),(sign*1.75,1.15,2.91),(sign*1.46,1.96,3.25)],
      [(sign*.89,2.28,2.99),(sign*.56,2.32,2.75),(sign*1.37,1.36,2.21),(sign*1.08,1.94,2.67)],
      [(sign*.44,1.75,4.42),(sign*1.02,1.35,4.40),(sign*.56,.24,4.66),(sign*.64,1.11,4.72)]
    ]:tuft(points,2,1)
# Central crest and two short angular highlights on the back silhouette.
tuft([(-.36,1.20,4.59),(.36,1.20,4.59),(0,-.10,4.72),(0,.75,4.90)],2,1)
s.verts=np.asarray(verts,dtype=np.int16)
s.binds=np.asarray(binds,dtype=np.uint8)
s.weights=np.asarray(weights,dtype=np.uint8)
for i in range(2):
    s.layers[i].tris=np.asarray(layers[i],dtype=np.uint16)
# Keep existing 13 opaque swatches, all flags, metadata and action timing.
floor={}
for act,start,count in m.runs():
    if act not in {2,10,11,20,21,22}: continue
    for f in m.frames[start:start+count]:
        z=rig.pose(s,m.frames[0],f)[:,2].min()
        if act!=21 and z<0: f.joints[:,2]+=int(np.ceil(-z))+1
    floor[ddd.action_name(act)]=min(rig.pose(s,m.frames[0],f)[:,2].min()*u for f in m.frames[start:start+count])
ddd.check(m,dest.name)
print("COUNTS",len(verts),sum(len(l) for l in layers));assert len(verts)<700 and sum(len(l) for l in layers)<1200
assert m.runs()==old.runs()
assert np.array_equal(s.bone_joints,old.shapes[0].bone_joints)
for a,b in zip(m.frames,old.frames):
    assert a.events==b.events and np.array_equal(a.offset,b.offset)
dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(ddd.encode(m))
print('REBUILT BEAR',len(verts),'vertices',sum(len(l) for l in layers),'tris',floor)
