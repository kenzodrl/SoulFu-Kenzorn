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
    return 1 if sin(angle)>.58 else 3 if sin(angle)<-.40 else 0
# Massive barrel-shaped body, pronounced grizzly shoulder hump, tapering rump.
ring_mesh([
 ((0,-3.10,2.46),.48,.68),((0,-2.64,2.60),1.32,1.07),
 ((0,-1.68,2.82),1.62,1.31),
 ((0,.56,3.00),1.85,1.59),
 ((0,1.80,3.08),1.24,1.10),((0,2.10,3.05),.82,.80)
 ],8,'y',body_color,spine)
# Tail nub; not a canine tail.
sphere((0,-3.12,2.65),(.34,.38,.30),5,[-.75,.75],solid(3),4)
# A visibly broad head with round ears and low short snout. Dark eyebrows,
# graphic eyes and big nose, not dozens of tiny fur triangles.
sphere((0,2.30,3.18),(1.43,1.10,1.07),8,[-.90,-.30,.48,.94],body_color,1)
sphere((0,3.02,2.68),(.96,.62,.57),6,[-.75,.20,.90],solid(4),1)
# Strong dark nose silhouette and a small upper-left glint.
sphere((0,3.58,2.82),(.43,.18,.27),5,[-.70,.80],solid(5),1,1)

# Mouth: narrow dark lower lip, small separate cream teeth rather than noise.
sphere((0,3.36,2.40),(.47,.20,.09),4,[-.70,.70],solid(9),1,1)
for sign in [-1,1]:
    # Rounded but chunky ears, their inner surface clearly darker.
    sphere((sign*1.04,1.94,4.04),(.44,.36,.52),7,[-.8,.1,.9],solid(0),1)
    sphere((sign*1.05,2.22,4.11),(.29,.12,.31),6,[-.70,.75],solid(2),1,1)
    # Black eye patch on large stylized forehead; eye and pupil read at distance.
    sphere((sign*.79,3.01,3.46),(.45,.23,.37),6,[-.75,.75],solid(5),1,1)
    sphere((sign*.80,3.20,3.45),(.22,.10,.235),5,[-.70,.75],solid(12),1,1)
    sphere((sign*.76,3.285,3.46),(.115,.049,.145),5,[-.65,.65],solid(11),1,1)
    # Angular brow hoods, dark like Wuff's. Tilt the inner side slightly down.
    points=[(sign*.36,3.10,3.70),(sign*.97,3.04,3.86),(sign*1.19,2.89,3.73),
            (sign*.99,3.24,3.61),(sign*.45,3.30,3.52)]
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
    rs=[((paw[0],paw[1]+.16,.038),.63 if front else .57,.65 if front else .55),
        ((paw[0],paw[1]+.15,.29),.65 if front else .59,.64 if front else .57),
        ((wrist[0],wrist[1],max(.38,wrist[2])),.48,.48),
        ((elbow[0],elbow[1],elbow[2]),.55,.54),
        ((shoulder[0],shoulder[1],shoulder[2]+.23),.65,.61)]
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
            pts=[(paw[0]+x-.085,paw[1]+.63,.18),(paw[0]+x+.085,paw[1]+.63,.18),
                  (paw[0]+x,paw[1]+.85,.10)]
            q=[vertex(v,(low,low,127)) for v in pts]
            tri(q[0],q[1],q[2],9,1)
# Green druid leaf behind the head, simplified into a little angular emblem.
for k in [-1,1]:
    pts=[(0,.90,4.50),(k*.30,1.49,4.42),(k*.46,1.18,4.41),(k*.18,.79,4.53)]
    q=[vertex(v,(2,2,127)) for v in pts]
    tri(q[0],q[1],q[2],8,1);tri(q[0],q[2],q[3],7,1)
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
print("COUNTS",len(verts),sum(len(l) for l in layers));assert len(verts)<600 and sum(len(l) for l in layers)<1100
assert m.runs()==old.runs()
assert np.array_equal(s.bone_joints,old.shapes[0].bone_joints)
for a,b in zip(m.frames,old.frames):
    assert a.events==b.events and np.array_equal(a.offset,b.offset)
dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(ddd.encode(m))
print('REBUILT BEAR',len(verts),'vertices',sum(len(l) for l in layers),'tris',floor)
