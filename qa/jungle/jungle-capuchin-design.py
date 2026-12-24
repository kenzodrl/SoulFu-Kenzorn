#!/usr/bin/env python3
"""Native jungle capuchin visual concept. Component idle rig only."""
from pathlib import Path
import argparse, hashlib, json, runpy
import numpy as np
from sfpipe import ddd

lib=runpy.run_path(str(Path(__file__).with_name("jungle-soulfu-paint.py")))
PaintedCreature,V,normal,TAU=lib["PaintedCreature"],lib["V"],lib["normal"],lib["TAU"]
import math

def monkey():
    C=PaintedCreature("JGMONKEY",[
      (111,62,35),(69,39,28),(171,107,56),(214,159,84),
      (232,183,104),(170,103,55),(64,38,30),(38,25,23),
      (248,207,127),(27,20,20),(248,242,204),(143,83,52),
      (218,151,93),(134,76,43),(194,137,83)],style="rooted")
    C.paintkind="monkey";C.special={15:lib["monkey_face"](),16:lib["muzzle_face"](),19:lib["fur_bib"]()}
    r=C.root
    # A low, forward-leaning canopy capuchin: thick rounded haunches,
    # compact chest, longer front arms. Short neck merges head into shoulders.
    C.tube([(0,.69,1.17),(0,.59,1.42),(0,.31,1.76),(0,-.19,2.10),
            (0,-.40,2.40),(0,-.48,2.60)],
           [(.29,.32),(.68,.61),(.73,.63),(.81,.57),(.66,.47),(.33,.31)],
           0,r,12,paint=lambda j,k: 2 if j in (3,4,5,6) and k in (2,3,4) else 0)
    # A chest bib follows the sloping breast, blending into the shoulder fur.
    C.patch_ell((0,-.66,1.97),(.46,.25,.57),19,r,12,6,detail=True)
    # Hunched legs, heel raised, toe pads planted and splayed outward.
    for k in (-1,1):
        leg=C.bone("haunch"+str(k),(k*.43,.58,1.70),(k*.75,.25,.30),k*.6,(1,0,0),0)
        C.tube([(k*.39,.58,1.58),(k*.68,.78,1.25),(k*.82,.72,.88),
                (k*.82,.44,.63),(k*.78,.27,.34)],
               [(.46,.46),(.41,.39),(.33,.33),(.26,.25),(.17,.18)],0,leg,10,
               paint=lambda j,i:1 if i>=3 else 0)
        C.ell((k*.82,.07,.20),(.32,.43,.19),5,leg,10,5,angle=k*.25)
        for j in range(3):
            x=k*(.63+.16*j)
            C.tube([(x,.02,.18),(x+k*.035,-.24-.025*(2-j),.15),(x+k*.055,-.37-.035*(2-j),.12)],
                   [.105,.099,.069],5,leg,6,detail=True)
        C.tube([(k*.59,.13,.20),(k*.44,-.03,.15),(k*.40,-.16,.13)],[.10,.085,.06],5,leg,6,detail=True)
        # Long monkey forearms follow a continuous shoulder/elbow/wrist silhouette.
        arm=C.bone("long_arm"+str(k),(k*.60,-.35,2.36),(k*1.03,-1.02,.44),k*.6,(1,0,0),0)
        C.tube([(k*.52,-.34,2.33),(k*.91,-.42,2.23),(k*1.09,-.55,1.83),
                (k*1.19,-.65,1.42),(k*1.16,-.93,.96),(k*1.10,-1.06,.49)],
               [(.39,.39),(.36,.35),(.29,.30),(.30,.29),(.25,.24),(.19,.19)],0,arm,11,
               paint=lambda j,i:1 if i>=3 else 0)
        C.ell((k*1.11,-1.15,.29),(.27,.29,.26),5,arm,11,5)
        # Curled fingers and a distinct opposing thumb. Dark pads are
        # integrated short closed forms; the outline is only at the hand edge.
        for j in range(3):
            x=k*(.91+.19*j)
            C.tube([(x,-1.20,.32),(x,-1.37,.23),(x,-1.38,.09),(x,-1.29,.06)],
                   [.10,.10,.087,.055],5,arm,7,detail=True)
        C.tube([(k*.90,-1.08,.30),(k*.79,-1.20,.21),(k*.82,-1.29,.13)],
                [.113,.098,.065],5,arm,7,detail=True)
    # Oversize expressive primate head, dark cap and light cheek mask.
    head=C.bone("head",(0,-.43,2.45),(0,-.60,3.23),0,(0,0,1),0)
    C.ell((0,-.62,2.91),(.72,.61,.70),1,head,15,7,
          paint=lambda j,i:0 if i in (1,2,3) else 1)
    # Facial mask uses one rounded continuous surface from chin through brow.
    # The cap remains visible around the perimeter, with taper at the temples.
    C.patch_ell((0,-1.02,2.88),(.565,.33,.54),15,head,16,7,detail=True)
    # Rounded primate muzzle with painted lip, two fangs and nostrils.
    C.patch_ell((0,-1.29,2.61),(.375,.235,.235),16,head,14,6,detail=True)
    C.ell((0,-1.47,2.76),(.19,.09,.085),6,head,11,5,detail=True)
    for k in (-1,1):
        C.ell((k*.092,-1.523,2.78),(.043,.021,.031),9,head,7,4,detail=True)
        # The face's expressive eyes and dark brow are painted on one
        # continuous UV patch, matching the old SoulFu mob texture logic.
        # Large round ears have a defined rim and recessed inner skin.
        ec=V((k*.705,-.68,2.97));n=normal((k*.64,-.77,.03));u=normal(np.cross(n,(0,0,1)));v=normal(np.cross(u,n))
        rings=[];N=14
        for depth,w,h in [(-.09,.15,.21),(.02,.242,.286),(.081,.208,.253),(.018,.141,.181)]:
            rings.append([ec+n*depth+u*w*math.cos(TAU*j/N)+v*h*math.sin(TAU*j/N) for j in range(N)])
        for j in range(N):
            a=(j+1)%N
            C.tri([rings[0][j],rings[0][a],ec-n*.13],0,head,ec,False)
            for i in range(3):
                C.face([rings[i][j],rings[i][a],rings[i+1][a],rings[i+1][j]],0 if i==0 else (3 if i==1 else 5),head,ec-n*.15,i>0)
            C.tri([rings[-1][j],rings[-1][a],ec+n*.003],11,head,ec-n*.15,True)
        # Two small cheek-fur tips add silhouette rather than extra clutter.
        C.spike((k*.49,-.72,2.70),(k*.76,-.76,2.56),.16,0,head,7)
    # Mouth and fangs are painted into the muzzle, not floating geometry.
    # Small swept cap tuft and continuous curling prehensile tail.
    C.spike((-.18,-.30,3.46),(-.24,-.18,3.71),.16,1,head,7)
    C.spike((.10,-.27,3.48),(.14,-.12,3.64),.14,1,head,7)
    tail=C.bone("tail",(0,.81,1.49),(0,1.65,2.71),1.2,(1,0,0),0)
    # Parallel transport the ring frame along the tail curve, so tight
    # curls don't twist a tube through itself at vertical tangents.
    points=[(0,.77,1.38),(0,1.08,1.47),(.05,1.37,1.72),(.09,1.60,2.04),
      (.12,1.74,2.44),(.17,1.79,2.89),(.22,1.70,3.26),(.27,1.47,3.50),
      (.33,1.15,3.56),(.41,.89,3.39),(.46,.83,3.10),(.48,1.03,2.92)]
    radii=[.235,.229,.213,.198,.174,.149,.132,.121,.112,.099,.082,.047]
    pts=[V(p) for p in points];rr=[];u=V((1,0,0));N=10
    for i,(p,rad) in enumerate(zip(pts,radii)):
        t=normal(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)])
        u=normal(u-t*np.dot(u,t));v=normal(np.cross(t,u))
        rr.append([p+rad*(u*math.cos(TAU*j/N)+v*math.sin(TAU*j/N))for j in range(N)])
    C.face(rr[0],0,tail,pts[1]);C.face(rr[-1],6,tail,pts[-2])
    for i in range(len(rr)-1):
        for j in range(N):
            k=(j+1)%N
            C.face([rr[i][j],rr[i][k],rr[i+1][k],rr[i+1][j]],0 if i<7 else 1,tail,(pts[i]+pts[i+1])*.5)
    return C

def main():
    p=argparse.ArgumentParser();p.add_argument("out");a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    c=monkey();m=c.build();raw=ddd.encode(m);t=c.texture();(out/"JGMONKEY.DDD").write_bytes(raw);(out/"JGMONKT.JPG").write_bytes(t)
    print(json.dumps({"model":"JGMONKEY.DDD","texture":"JGMONKT.JPG","vertices":len(m.shapes[0].verts),"triangles":m.shapes[0].triangles,"bones":len(m.shapes[0].bone_ids),"frames":len(m.frames),"bounds":[list(np.round(m.shapes[0].verts.min(0)*m.unit,3)),list(np.round(m.shapes[0].verts.max(0)*m.unit,3))],"sha256":hashlib.sha256(raw).hexdigest(),"texture_sha256":hashlib.sha256(t).hexdigest(),"visual_only":True},indent=2))
if __name__=="__main__":main()
