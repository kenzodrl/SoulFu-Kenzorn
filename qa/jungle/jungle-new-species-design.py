#!/usr/bin/env python3
"""Original visual-only dragonfly and armadillo in SoulFu native DDD format."""
from pathlib import Path
import argparse, hashlib, json, runpy
import math
import numpy as np
from sfpipe import ddd

lib=runpy.run_path(str(Path(__file__).with_name("jungle-mob-design.py")))
Creature,V,normal,TAU=lib["Creature"],lib["V"],lib["normal"],lib["TAU"]

class SmoothCreature(Creature):
    """Transport the ring frame continuously along bent anatomy."""
    def tube(self,points,radii,col,b=0,n=7,detail=False,paint=None):
        pts=[V(p)for p in points];rings=[];u=None
        for i,p in enumerate(pts):
            t=normal(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)])
            if u is None:
                q=V((1,0,0)) if abs(t[0])<.85 else V((0,1,0))
                u=normal(q-t*np.dot(q,t))
            else:
                u=normal(u-t*np.dot(u,t))
            v=normal(np.cross(t,u))
            rad=radii[i];rx,ry=(rad,rad) if np.isscalar(rad)else rad
            rings.append([p+rx*math.cos(TAU*j/n)*u+ry*math.sin(TAU*j/n)*v for j in range(n)])
        self.face(rings[0],col,b,pts[1],detail)
        self.face(rings[-1],col,b,pts[-2],detail)
        for i in range(len(rings)-1):
            center=(pts[i]+pts[i+1])*.5
            for j in range(n):
                k=(j+1)%n
                self.face([rings[i][j],rings[i][k],rings[i+1][k],rings[i+1][j]],paint(j,i) if paint else col,b,center,detail)

class Dragonfly(SmoothCreature):
    def __init__(self,*a,**k):
        super().__init__(*a,**k);self.wing_faces=[]
    def membrane(self,poly,col,b,center):
        start=len(self.layers[1])
        self.face(poly,col,b,center,True)
        self.wing_faces.extend(self.layers[1][start:]);del self.layers[1][start:]
    def build(self):
        m=super().build()
        m.shapes[0].layers[2]=ddd.Layer(1,ddd.NO_LINE|ddd.NOCULL,206,np.asarray(self.wing_faces,np.uint16).reshape(-1,3,2))
        ddd.check(m,self.name);return m

def dragonfly():
    C=Dragonfly("JGDRAGON",[
        (30,114,90),(37,149,112),(17,69,72),(91,186,122),(198,184,64),
        (22,50,54),(29,102,119),(63,167,195),(124,222,203),(235,249,197),
        (154,215,212),(204,240,233),(105,183,190),(234,208,117),(34,99,109)],style="rooted")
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
    C.ell((0,-.90,1.60),(.48,.43,.41),0,head,14,6)
    for k in (-1,1):
        C.ell((k*.35,-.99,1.73),(.32,.37,.35),6,head,12,6,
              paint=lambda j,i:7 if i in (2,3,4) and j in (7,8,9,10,11) else (6 if (j+i*2)%7 else 14),detail=True)
        C.ell((k*.38,-1.28,1.81),(.11,.056,.14),8,head,10,5,detail=True)
        C.tube([(k*.15,-1.16,1.81),(k*.15,-1.37,1.90),(k*.20,-1.44,1.88)],
               [.03,.025,.012],5,head,6,True)
        C.tube([(k*.13,-1.23,1.46),(k*.14,-1.43,1.42),(k*.049,-1.46,1.37)],
               [.073,.060,.028],2,head,7,True)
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
            # Low-density pale opalescent faceted panels; thin veins are
            # real lines with native shading and outlines, not flat cards.
            for i in range(4):
                for edge,cc in [(edge_a,10 if i%2 else 11),(edge_b,11 if i%2 else 12)]:
                    C.membrane([edge[i],edge[i+1],ridge[i+1],ridge[i]],cc,b,anchor-V((0,0,.4)))
            C.tube(edge_a,[.031,.027,.025,.020,.012],14,b,5,True)
            C.tube(edge_b,[.031,.027,.025,.020,.012],14,b,5,True)
            C.tube(ridge,[.038,.030,.025,.019,.010],14,b,6,True)
            for i in range(1,4):
                C.tube([edge_a[i],ridge[i],edge_b[i]],[.012,.015,.011],7,b,5,True)
                if i<3:
                    C.tube([edge_a[i],ridge[i+1]],[.012,.010],12,b,5,True)
            C.ell(anchor,(.16,.12,.10),4,b,8,4)
    return C

def armadillo():
    C=SmoothCreature("JGTATU",[
      (120,86,51),(88,61,44),(159,117,70),(182,144,92),
      (79,50,36),(204,164,104),(64,43,33),(225,187,121),(238,223,179),
      (34,27,23),(105,67,47),(147,94,58),(185,128,76),(95,74,51)],style="rooted")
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
            # Narrow seam along each longitudinal band, then rounded
            # hard section with a broken hexagonal patch pattern.
            color=2 if i in (1,2,7,8) else (3 if i%2 else 0)
            C.face([a,b,c,d],color,r,cen)
        for j in range(N):
            a=shell_point(i,j,N,.016);b=shell_point(i,j+1,N,.016)
            # Deep dark crease following actual shell curvature.
            off=V((0,.036,0))
            C.face([a-off,b-off,b+off,a+off],4,r,cen,True)
    # Small articulated side plates along the bottom edge; shape emerges
    # from the body and the crest shadows follow the sculpted facets.
    for k in (-1,1):
        for i in range(1,9):
            y=P[i][0]
            C.ell((k*(P[i][2]*.94),y,P[i][1]-.18),(.15,.20,.23),2,r,8,4,detail=True)
        for i in (2,3,6,7):
            j=3 if k<0 else 10
            cen=shell_point(i,j,N,.033)
            # Polygonal dark scute medallions across the shell:
            # subtle, close-sitting and alternating rather than noisy.
            C.ell(cen,(.125,.110,.055),13,r,7,3,detail=True)
    # Long tapered downward-sniffing muzzle, broad forehead and tiny eyes.
    h=C.bone("head",(0,-1.00,1.04),(0,-1.78,.75),0,(1,0,0),0)
    C.tube([(0,-1.01,1.08),(0,-1.27,1.14),(0,-1.53,1.09),(0,-1.78,.95),
            (0,-2.00,.83),(0,-2.10,.82)],
           [(.50,.46),(.53,.48),(.40,.35),(.27,.25),(.18,.16),(.10,.09)],2,h,12,
           paint=lambda j,i:1 if j in (5,6,7,8) else (3 if i<2 else 5))
    C.ell((0,-2.09,.84),(.17,.12,.11),9,h,10,5)
    for k in (-1,1):
        C.ell((k*.112,-2.15,.87),(.039,.028,.025),6,h,7,4,detail=True)
        C.ell((k*.34,-1.57,1.20),(.135,.094,.10),6,h,10,5,detail=True)
        C.ell((k*.37,-1.62,1.21),(.075,.056,.067),9,h,9,5,detail=True)
        C.ell((k*.37,-1.66,1.235),(.022,.015,.022),8,h,7,4,detail=True)
        # Prominent leaf-shaped ears rising above the shell front.
        C.tube([(k*.33,-1.23,1.40),(k*.45,-1.25,1.63),(k*.48,-1.20,1.93),
                (k*.39,-1.15,2.12)],[(.15,.12),(.21,.11),(.19,.075),(.035,.025)],0,h,10)
        C.tube([(k*.44,-1.36,1.59),(k*.49,-1.32,1.81),(k*.43,-1.22,2.01)],
                [(.10,.039),(.10,.035),(.02,.014)],12,h,7,True)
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
