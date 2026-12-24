#!/usr/bin/env python3
"""Original visual-only dragonfly and armadillo in SoulFu native DDD format."""
from pathlib import Path
import argparse, hashlib, json, runpy
import math
import numpy as np
from sfpipe import ddd

lib=runpy.run_path(str(Path(__file__).with_name("jungle-soulfu-paint.py")))
PaintedCreature,V,normal,TAU=lib["PaintedCreature"],lib["V"],lib["normal"],lib["TAU"]

class Dragonfly(PaintedCreature):
    def __init__(self,*a,**k):
        super().__init__(*a,**k);self.wing_faces=[]
    def membrane(self,poly,uv,b,center):
        start=len(self.layers[1]);self.face_tex(poly,16,uv,b,center,True)
        self.wing_faces.extend(self.layers[1][start:]);del self.layers[1][start:]
    def build(self):
        m=super().build()
        m.shapes[0].layers[2]=ddd.Layer(1,ddd.NO_LINE|ddd.NOCULL,206,np.asarray(self.wing_faces,np.uint16).reshape(-1,3,2))
        ddd.check(m,self.name);return m

def dragonfly():
    C=Dragonfly("JGDRAGON",[
        (29,105,60),(47,151,68),(23,62,48),(113,193,77),(238,193,46),
        (21,33,29),(36,105,75),(43,105,93),(146,225,179),(235,249,197),
        (154,215,212),(204,240,233),(105,183,190),(234,208,117),(26,56,52)],style="rooted")
    C.paintkind="dragonfly";C.special={15:lib["dragonfly_hybrid_skin"](),16:lib["wing_skin"]()}
    r=C.root
    # Thorax and long slender cylindrical abdomen: silhouette not a wasp.
    C.ell((0,-.24,1.55),(.48,.65,.46),0,r,12,6)
    C.ell((0,-.12,1.74),(.40,.50,.28),1,r,12,5,detail=True)
    # Continuous tapering abdomen with bands painted on its surface.
    pts=[(0,.21,1.59),(0,.58,1.60),(0,.91,1.64),(0,1.22,1.62),
         (0,1.57,1.57),(0,1.90,1.49),(0,2.18,1.40),(0,2.44,1.30),
         (0,2.68,1.21),(0,2.88,1.09),(0,3.04,1.08)]
    radii=[(.34,.31),(.28,.25),(.245,.22),(.225,.20),(.20,.18),(.18,.16),
           (.153,.145),(.132,.12),(.107,.105),(.083,.078),(.047,.045)]
    C.tube(pts,radii,1,r,10,paint=lambda j,i:2 if i in (1,4,7,9) and j in (0,1,2,3,4,5,6,7,8,9) else (3 if j in (1,2,3) else 1))
    for k in (-1,1):
        C.tube([(k*.055,2.94,1.10),(k*.14,3.15,1.05),(k*.14,3.22,1.02)],[.045,.035,.019],5,r,6)
    # Giant contiguous ocular head with distinct compound-eye facet pattern,
    # broad yellow-green forehead and small dark mouth.
    head=C.bone("head",(0,-.63,1.63),(0,-1.0,1.65),0,(0,0,1),0)
    def shape_head(p,q):
        if q[1]<0:
            # Broad paired compound-eye lobes sculpted into the one head.
            z=p[2];x=abs(p[0])
            p[1]-=.34*math.exp(-((x-.40)/.22)**2-((z-1.72)/.29)**2)*(-q[1])
            p[1]+=.19*math.exp(-(x/.18)**2-((z-1.70)/.25)**2)*(-q[1])
            p[0]*=1+.12*math.exp(-((x-.48)/.20)**2-((z-1.73)/.27)**2)*(-q[1])
            p[2]+=.045*math.exp(-((x-.40)/.20)**2-((z-1.72)/.22)**2)*(-q[1])
            p[1]-=.31*math.exp(-((x-.16)/.14)**2-((z-1.43)/.19)**2)*(-q[1])
            p[2]-=.08*math.exp(-((x-.17)/.16)**2-((z-1.43)/.18)**2)*(-q[1])
        return p
    lib["sculpted_head"](C,(0,-.93,1.61),(.69,.43,.42),15,head,shape_head,n=24,bands=12,fallback=0)
    # Natural antennae remain physical insect appendages; mouth and
    # compound-eye pigment are part of the single head surface.
    for k in (-1,1):
        C.tube([(k*.16,-1.16,1.84),(k*.17,-1.43,1.99),(k*.24,-1.55,2.00)],
               [.038,.03,.014],5,head,6,True)
    # Exactly six articulated legs, each with angular femur, shin, tarsus.
    for k in (-1,1):
        for j in range(3):
            y=-.52+j*.34
            b=C.bone("leg%d_%d"%(k,j),(k*.25,y,1.38),(k*.54,y+.12,.48),j*.5,(1,0,0),0)
            C.tube([(k*.25,y,1.39),(k*.53,y-.10,1.23),(k*.70,y+.04,.98),
               (k*.49,y+.22,.66),(k*.39,y+.17,.49),(k*.48,y+.13,.40)],
               [.085,.077,.061,.050,.037,.018],5,b,7)
    # Four real wing surfaces (two near-horizontal pairs). Unlike a
    # butterfly, wings are long and narrow with an independent fore/hind shape.
    for k in (-1,1):
        for j in range(2):
            anchor=V((k*.28,-.50+j*.48,1.91))
            tip=V((k*(2.88 if j==0 else 2.65),-.44 if j==0 else .71,2.18 if j==0 else 2.08))
            b=C.bone("wing%d_%d"%(k,j),anchor,tip,j*.5,(0,1,0),.0)
            d=tip-anchor;w=V((0,1,0))
            edge_a=[anchor,anchor+d*.15-w*.20,anchor+d*.42-w*(.38 if j==0 else .36),anchor+d*.75-w*.28,tip]
            edge_b=[anchor,anchor+d*.17+w*.19,anchor+d*.45+w*(.37 if j==0 else .51),anchor+d*.76+w*.29,tip]
            ridge=[anchor]+[anchor+d*t+V((0,0,.032))for t in (.18,.44,.76)]+[tip]
            # One continuous painted membrane per wing. Real geometry
            # is still a thin wing surface, not a solid crystalline slab.
            fractions=[0,.18,.44,.76,1.]
            for i in range(4):
                for edge,v in [(edge_a,0),(edge_b,1)]:
                    C.membrane([edge[i],edge[i+1],ridge[i+1],ridge[i]],
                        [(fractions[i],v),(fractions[i+1],v),(fractions[i+1],.5),(fractions[i],.5)],b,anchor-V((0,0,.4)))
            C.tube(edge_a,[.045,.040,.033,.025,.012],5,b,5,True)
            C.tube(edge_b,[.045,.040,.033,.025,.012],5,b,5,True)
            C.tube(ridge,[.042,.035,.025,.015,.009],14,b,6,True)
            for i in range(1,4):
                C.tube([edge_a[i],ridge[i],edge_b[i]],[.016,.018,.012],14,b,5,True)
            C.ell(anchor,(.16,.12,.10),4,b,8,4)
    return C

def armadillo():
    C=PaintedCreature("JGTATU",[
      (119,77,42),(83,51,34),(159,103,55),(193,133,73),
      (79,50,36),(204,164,104),(64,43,33),(225,187,121),(238,223,179),
      (34,27,23),(105,67,47),(147,94,58),(185,128,76),(95,74,51)],style="rooted")
    C.paintkind="armadillo";C.special={17:lib["shell_skin"](),18:lib["armadillo_hybrid_skin"]()}
    r=C.root
    # Low dense animal with shoulder–pelvic shell arch. Skin under the carapace.
    C.ell((0,.10,.81),(.89,1.35,.66),1,r,14,6)
    C.ell((0,-.93,.91),(.56,.66,.40),10,r,12,6)
    # Sculpted hemishell, from neck to rounded rump. The longitudinal
    # rings are the actual armor, not disconnected rectangular slabs.
    P=[(-1.27,.86,.30,.38),(-1.13,.87,.58,.62),(-.84,.83,.81,.79),
       (-.47,.80,.94,.89),(-.10,.78,.98,.93),(.28,.78,.98,.92),
       (.65,.77,.93,.85),(.98,.76,.83,.75),(1.27,.72,.60,.59),
       (1.44,.67,.34,.37),(1.49,.63,.14,.16)]
    def shell_point(i,j,n=14,extra=0):
        y,zc,rx,rz=P[i];th=-math.pi*.62+(math.pi*1.24)*j/n
        return V(((rx+extra)*math.sin(th),y,zc+(rz+extra)*math.cos(th)))
    N=14
    for i in range(len(P)-1):
        cen=(0,(P[i][0]+P[i+1][0])*.5,.70)
        for j in range(N):
            a,b,c,d=shell_point(i,j),shell_point(i,j+1),shell_point(i+1,j+1),shell_point(i+1,j)
            # Entire shell uses continuous painted, irregular armor
            # bands and scutes across one curved UV surface.
            C.face_tex([a,b,c,d],17,[(j/N,i/(len(P)-1)),((j+1)/N,i/(len(P)-1)),
                ((j+1)/N,(i+1)/(len(P)-1)),(j/N,(i+1)/(len(P)-1))],r,cen)
    # A few attached lower shell scales terminate the armor organically.
    for k in (-1,1):
        for i in (1,3,5,7,8):
            y=P[i][0]
            C.ell((k*(P[i][2]*.95),y,P[i][1]-.18),(.15,.18,.20),0,r,8,4,detail=True)
    # Long tapered downward-sniffing muzzle, broad forehead and tiny eyes.
    h=C.bone("head",(0,-1.00,1.04),(0,-1.78,.75),0,(1,0,0),0)
    def cheek_shape(p,i,theta):
        # The brow and cheek are part of the head skin, subtly raised.
        if i in (1,2):
            p[0]*=1+.075*math.exp(-((math.sin(theta)-.50)/.35)**2)
            p[2]+=.032*math.exp(-((math.sin(theta)-.60)/.30)**2)
        return p
    lib["face_tube"](C,[(0,-1.01,1.08),(0,-1.27,1.14),(0,-1.53,1.09),(0,-1.78,.95),
            (0,-1.99,.85),(0,-2.09,.83),(0,-2.19,.82)],
           [(.50,.46),(.53,.48),(.42,.36),(.27,.25),(.19,.16),(.165,.13),(.11,.085)],18,h,n=18,shape=cheek_shape)
    # Eyes, dark outlined nose and mouth entirely texture-painted on
    # the continuous head. Only true anatomical ears are separate.
    for k in (-1,1):
        # Short forward-facing leaf-shaped ears rising above the shell front.
        C.tube([(k*.33,-1.23,1.40),(k*.44,-1.25,1.56),(k*.47,-1.20,1.72),
                (k*.40,-1.15,1.87)],[(.14,.11),(.17,.10),(.13,.065),(.032,.025)],0,h,10)
        C.tube([(k*.43,-1.34,1.54),(k*.47,-1.30,1.68),(k*.42,-1.22,1.79)],
                [(.08,.039),(.075,.035),(.02,.014)],12,h,7,True)
    # Four squat feet with long curved digging claws. Claws are rooted
    # into distinct toes, not floating white triangles.
    for k in (-1,1):
        for i,y in enumerate((-.86,.95)):
            b=C.bone("leg%d_%d"%(k,i),(k*.63,y,.78),(k*.81,y-.02,.19),i*.5,(1,0,0),0)
            C.tube([(k*.60,y,.86),(k*.84,y,.57),(k*.85,y-.08,.27)],
                   [.28,.25,.20],1,b,9)
            C.ell((k*.85,y-.20,.18),(.24,.35,.18),10,b,10,5)
            for j in range(3):
                x=k*(.68+.17*j)
                C.tube([(x,y-.28,.16),(x,y-.46,.13),(x,y-.65-.035*(1-(j-1)**2),.07)],
                       [.091,.078,.025],8,b,7,True)
    # Armored tapered trailing tail, organically curved into the ground.
    tail=C.bone("tail",(0,1.22,.76),(0,2.0,.28),0,(1,0,0),0)
    pts=[(0,1.20,.73),(0,1.49,.65),(.035,1.76,.48),(.09,2.00,.31),
      (.17,2.24,.23),(.24,2.48,.18),(.31,2.66,.17)]
    C.tube(pts,[.27,.25,.22,.17,.13,.092,.033],0,tail,10,
           paint=lambda j,i:4 if i%2 else 2)
    return C

def main():
    p=argparse.ArgumentParser();p.add_argument("out");a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    report=[]
    for c,tex in [(dragonfly(),"JGDRAGT"),(armadillo(),"JGTATUT")]:
        m=c.build();raw=ddd.encode(m);t=c.texture();(out/(c.name+".DDD")).write_bytes(raw);(out/(tex+".JPG")).write_bytes(t)
        report.append(dict(model=c.name+".DDD",texture=tex+".JPG",vertices=len(m.shapes[0].verts),triangles=m.shapes[0].triangles,bones=len(m.shapes[0].bone_ids),frames=len(m.frames),bounds=[list(np.round(m.shapes[0].verts.min(0)*m.unit,3)),list(np.round(m.shapes[0].verts.max(0)*m.unit,3))],sha256=hashlib.sha256(raw).hexdigest(),texture_sha256=hashlib.sha256(t).hexdigest(),visual_only=True))
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
