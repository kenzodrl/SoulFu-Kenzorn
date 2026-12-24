#!/usr/bin/env python3
"""SoulFu: Kenzorn - native prototype beasts of the jungle.
Original low-poly DDD meshes and model-local colour atlases. No combat,
AI, spawn table, scripts or campaign integration. Temporary rig poses only.
"""
from pathlib import Path
import argparse, math, hashlib, json
import numpy as np
from PIL import Image
import io
from sfpipe import ddd

SCALE=8
UNIT=SCALE/20000
TAU=2*math.pi
def V(v):return np.asarray(v,float)
def normal(v):
    v=V(v);r=np.linalg.norm(v)
    return v/max(r,1e-9)
def rot(v,axis,angle):
    a=normal(axis);v=V(v)
    return v*math.cos(angle)+np.cross(a,v)*math.sin(angle)+a*np.dot(a,v)*(1-math.cos(angle))
def basis(axis):
    a=normal(axis);ref=V((0,0,1)) if abs(a[2])<.85 else V((0,1,0))
    u=normal(np.cross(a,ref));v=normal(np.cross(a,u))
    return u,v
class Creature:
    def __init__(self,name,palette,style="land"):
        self.name=name;self.palette=palette;self.style=style
        self.verts=[];self.bind=[];self.vmap={};self.uvs=[];self.umap={}
        self.layers=[[],[]]
        self.bones=[];self.root=self.bone("body",(0,0,1),(0,0,0),0)
    def bone(self,name,a,b,phase=0,axis=(1,0,0),swing=0.0):
        a,b=V(a),V(b);self.bones.append((name,a,b,phase,axis,swing))
        return len(self.bones)-1
    def vi(self,p,b):
        q=tuple(int(round(c/UNIT))for c in p)
        if max(abs(c)for c in q)>=32767:raise ValueError((self.name,p))
        k=(*q,b)
        if k not in self.vmap:
            self.vmap[k]=len(self.verts);self.verts.append(q);self.bind.append(b)
        return self.vmap[k]
    def ui(self,col,shade):
        idx=col*3+shade
        assert 0<=idx<64,(self.name,col,shade)
        # Palette is mirrored vertically in the image; explicit UV mode uses the authored colour, independent of orientation.
        p=(int((idx%16+.5)*16),int((idx//16+.5)*16))
        if p not in self.umap:self.umap[p]=len(self.uvs);self.uvs.append(p)
        return self.umap[p]
    def tri(self,p,col,b=0,center=None,detail=False,shade=None):
        p=[V(v)for v in p]
        n=np.cross(p[1]-p[0],p[2]-p[0])
        if np.linalg.norm(n)<.000004:return
        if center is not None and np.dot(n,(p[0]+p[1]+p[2])/3-V(center))<0:
            p[1],p[2]=p[2],p[1];n=-n
        if shade is None:
            brightness=np.dot(normal(n),normal((-.43,-.57,.83)))
            shade=0 if brightness<-.22 else (2 if brightness>.52 else 1)
        uv=self.ui(col,shade);v=[self.vi(q,b)for q in p]
        if len(set(v))!=3:return
        self.layers[1 if detail else 0].append(tuple((i,uv)for i in v))
    def face(self,p,col,b=0,center=None,detail=False,shade=None):
        for k in range(1,len(p)-1):self.tri([p[0],p[k],p[k+1]],col,b,center,detail,shade)
    def ell(self,c,r,col,b=0,n=10,bands=5,angle=0,paint=None,detail=False):
        c=V(c);r=V(r)
        if max(r)<.48:n=min(n,7);bands=min(bands,4)
        def pt(t,p):
            q=V((r[0]*math.cos(t)*math.cos(p),r[1]*math.sin(t)*math.cos(p),r[2]*math.sin(p)))
            return c+rot(q,(0,0,1),angle)
        bottom=c+V((0,0,-r[2]));top=c+V((0,0,r[2]))
        ph=np.linspace(-math.pi/2,math.pi/2,bands+1)[1:-1]
        rings=[[pt(TAU*j/n,p)for j in range(n)]for p in ph]
        def choose(a,k):
            return paint(a,k) if paint else col
        for j in range(n):
            k=(j+1)%n
            self.tri([bottom,rings[0][k],rings[0][j]],choose(j,0),b,c,detail)
            for l in range(len(rings)-1):
                self.face([rings[l][j],rings[l][k],rings[l+1][k],rings[l+1][j]],choose(j,l+1),b,c,detail)
            self.tri([rings[-1][j],rings[-1][k],top],choose(j,bands-1),b,c,detail)
    def tube(self,points,radii,col,b=0,n=7,detail=False,paint=None):
        pts=[V(p)for p in points]
        rr=[]
        for i,p in enumerate(pts):
            a=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]
            u,v=basis(a)
            r=radii[i];rx,ry=(r,r) if np.isscalar(r)else r
            rr.append([p+rx*math.cos(TAU*j/n)*u+ry*math.sin(TAU*j/n)*v for j in range(n)])
        self.face(rr[0],col,b,pts[0]+normal(pts[1]-pts[0])*.2,detail)
        self.face(rr[-1][::-1],col,b,pts[-1]-normal(pts[-1]-pts[-2])*.2,detail)
        for i in range(len(rr)-1):
            center=(pts[i]+pts[i+1])*.5
            for j in range(n):
                k=(j+1)%n;cc=paint(j,i) if paint else col
                self.face([rr[i][j],rr[i][k],rr[i+1][k],rr[i+1][j]],cc,b,center,detail)
    def spike(self,a,b,r,col,bone=0,n=6,detail=False):
        a,b=V(a),V(b);u,v=basis(b-a)
        q=[a+r*(u*math.cos(TAU*j/n)+v*math.sin(TAU*j/n))for j in range(n)]
        c=(a+b)*.5
        self.face(q,col,bone,c,detail)
        for j in range(n):self.tri([q[j],q[(j+1)%n],b],col,bone,c,detail)
    def block(self,c,r,col,b=0,bevel=.24,angle=0,paint=None):
        c=V(c);rx,ry,rz=r
        # Work from an octagonal footprint and three irregularly
        # bevelled contour levels rather than naked six-faced boxes.
        q=[(-rx*(1-bevel),-ry),(rx*(1-bevel),-ry),(rx,-ry*(1-bevel)),(rx,ry*(1-bevel)),(rx*(1-bevel),ry),(-rx*(1-bevel),ry),(-rx,ry*(1-bevel)),(-rx,-ry*(1-bevel))]
        rings=[]
        for z,f in [(-rz,.80),(-rz*.72,1.),(rz*.73,1.),(rz,.77)]:
            rings.append([c+rot((x*f,y*f,z),(0,0,1),angle)for x,y in q])
        self.face(rings[0][::-1],col,b,c)
        self.face(rings[-1],col,b,c)
        for i in range(3):
            for j in range(8):
                k=(j+1)%8;cc=paint(i,j) if paint else col
                self.face([rings[i][j],rings[i][k],rings[i+1][k],rings[i+1][j]],cc,b,c)
    def leaf(self,base,tip,width,col,b=0,vein=None):
        a,e=V(base),V(tip);d=e-a;side=normal(np.cross(d,(0,0,1)))
        if np.linalg.norm(side)<.3:side=V((1,0,0))
        m=a+d*.50;ridge=m+V((0,0,.15))
        q=[a,m+d*.12+side*width,e,m+d*.08-side*width]
        for i in range(4):
            self.tri([q[i],q[(i+1)%4],ridge],col,b,m-V((0,0,.18)))
            self.tri([q[(i+1)%4],q[i],m-V((0,0,.08))],col,b,m+V((0,0,.2)))
        if vein is not None:self.tube([a+V((0,0,.025)),ridge,e],[.035,.045,.017],vein,b,5,True)
    def rosette(self,c,r,theta,phi,size,col,inside,b=0):
        # Dark broken rosettes projected directly to the outer skin.
        c=V(c);r=V(r)
        def p(t,f):
            q=V((math.cos(t)*math.cos(f),math.sin(t)*math.cos(f),math.sin(f)))
            return c+q*r+normal(q/r)*.017
        rings=[]
        for scale in (1.,.48):
            rings.append([p(theta+size*scale*math.cos(TAU*j/7)/max(.35,math.cos(phi)),phi+size*scale*.85*math.sin(TAU*j/7))for j in range(7)])
        for j in range(7):
            k=(j+1)%7
            if j not in (1,):self.face([rings[0][j],rings[0][k],rings[1][k],rings[1][j]],col,b,c,True,1)
        self.face(rings[1],inside,b,c,True,1)
    def build(self):
        n=len(self.verts);binds=np.array([[i,i]for i in self.bind],np.uint8)
        ls=[ddd.Layer(1,ddd.CARTOON,255,np.asarray(self.layers[0],np.uint16).reshape(-1,3,2))]
        ls.append(ddd.Layer(1,ddd.NO_LINE,255,np.asarray(self.layers[1],np.uint16).reshape(-1,3,2)) if self.layers[1] else ddd.Layer())
        ls+= [ddd.Layer(),ddd.Layer()]
        nj=len(self.bones)*2
        shape=ddd.Shape(np.asarray(self.verts,np.int16),binds,np.full(n,63,np.uint8),np.asarray(self.uvs,np.int16),ls,np.full(nj,5,np.uint8),np.zeros(len(self.bones),np.uint8),np.asarray([[2*i,2*i+1]for i in range(len(self.bones))],np.uint16))
        def frame(action,t):
            joints=[];fronts=[]
            for name,a,b,phase,axis,swing in self.bones:
                a,b=a.copy(),b.copy();ang=0
                if action==1:
                    bob=.025*math.sin(t)
                    if self.style=="rooted" and name=="body":bob=0.
                    if name!="body":ang=.035*math.sin(t+phase)
                elif action==2:
                    bob=.075*abs(math.sin(t)) if self.style!="rooted" else 0.
                    ang=swing*math.sin(t+phase)
                else:bob=0.
                if name=="body" and self.style=="rooted":bob=0
                b=a+rot(b-a,axis,ang)
                a+=V((0,0,bob));b+=V((0,0,bob))
                axisv=normal(b-a);ref=V((0,-1,0))
                if abs(np.dot(axisv,ref))>.9:ref=V((0,0,1))
                f=normal(ref-axisv*np.dot(axisv,ref))
                joints.extend([a,b]);fronts.append(np.rint(f*32767).astype(np.int16))
            return ddd.Frame(action,0,0,np.zeros(2,np.int16),np.asarray(fronts,np.int16),np.rint(np.asarray(joints)/UNIT).astype(np.int16),[(0,None)]*4)
        frames=[frame(0,0)]+[frame(1,TAU*k/6)for k in range(6)]
        if self.style!="rooted":frames += [frame(2,TAU*k/12)for k in range(12)]
        # Native character forward axis is +Y. Rotate the entire
        # mesh and rig by 180 degrees, preserving winding.
        shape.verts[:,:2]*=-1
        for f in frames:
            f.joints[:,:2]*=-1
            f.fronts[:,:2]*=-1
        m=ddd.Model(SCALE,49151,0,b"\0"*4,b"",[shape],frames)
        ddd.check(m,self.name)
        return m
    def texture(self):
        # Native 256px art atlas, three tonal variants of each colour.
        # Subtle cell grain is painted into the colour swatch; all
        # colours are authored for the SoulFu cartoon outline shader.
        p=np.zeros((256,256,3),np.uint8);yy,xx=np.mgrid[0:16,0:16]
        grain=1.8*np.sin((xx+yy)*.31)+.9*np.cos(xx*.67-yy*.45)
        for i,c in enumerate(self.palette):
            for shade,f in enumerate((.77,1.,1.17)):
                j=i*3+shade;x=(j%16)*16;y=(j//16)*16
                rgb=np.clip(V(c)[None,None,:]*f+grain[:,:,None],0,255).astype(np.uint8)
                p[y:y+16,x:x+16]=rgb
                p[240-y:256-y,x:x+16]=rgb[::-1]
        img=Image.fromarray(p);b=io.BytesIO();img.save(b,"JPEG",quality=96,subsampling=0);return b.getvalue()

class PoisonFrog(Creature):
    # Refined frog only: continuous sculpted skin with a dedicated
    # hand-shaped dorsal texture and connected webbed foot geometry.
    def tri_uv(self,p,uv,b=0,center=None,detail=False):
        p=[V(q)for q in p];uv=list(uv)
        n=np.cross(p[1]-p[0],p[2]-p[0])
        if np.linalg.norm(n)<.000004:return
        if center is not None and np.dot(n,(p[0]+p[1]+p[2])/3-V(center))<0:
            p[1],p[2]=p[2],p[1];uv[1],uv[2]=uv[2],uv[1]
        vi=[self.vi(q,b)for q in p]
        if len(set(vi))!=3:return
        ui=[]
        for q in uv:
            k=tuple(int(round(v*256))for v in q)
            if k not in self.umap:self.umap[k]=len(self.uvs);self.uvs.append(k)
            ui.append(self.umap[k])
        self.layers[1 if detail else 0].append(tuple(zip(vi,ui)))
    def face_uv(self,p,uv,b=0,center=None):
        for j in range(1,len(p)-1):
            self.tri_uv([p[0],p[j],p[j+1]],[uv[0],uv[j],uv[j+1]],b,center)
    def texture(self):
        pal=Image.open(io.BytesIO(super().texture())).convert("RGB")
        # The mid-rows of the native atlas are a bespoke continuous
        # skin map, separated from the mirror-safe palette cells.
        # Upper dorsal ridge has deliberate symmetrical teardrop
        # markings; lower flanks fade into jade and pale throat.
        N=256;H=128
        yy,xx=np.mgrid[0:H,0:N]
        theta=TAU*xx/N
        z=np.cos(theta)
        top=V((95,145,53));side=V((45,102,78));belly=V((180,177,111))
        w=np.clip((z+.38)/.93,0,1)
        skin=side[None,None,:]*(1-w[:,:,None])+top[None,None,:]*w[:,:,None]
        k=np.clip((-z-.31)/.55,0,1)
        skin=skin*(1-k[:,:,None])+belly[None,None,:]*k[:,:,None]
        # Broad painted tone (not noisy per-face rainbow).
        shade=0.90+.15*(.5+.5*z)+.045*np.cos((yy/H)*math.pi*2)
        skin=np.clip(skin*shade[:,:,None],0,255).astype(np.uint8)
        im=Image.fromarray(skin);from PIL import ImageDraw
        d=ImageDraw.Draw(im)
        # Dorsal poison marks on both sides of the spine, unequal
        # spacing and a long, clean middle ridge. Mirrored seam.
        marks=[(20,22,12,10),(29,42,13,14),(15,58,13,10),(33,74,12,13),(16,91,12,9)]
        for x,y,rx,ry in marks:
            for xx0 in (x,N-x):
                d.polygon([(xx0-rx,y),(xx0-rx*.66,y-ry*.70),(xx0,y-ry),
                    (xx0+rx*.73,y-ry*.58),(xx0+rx,y+.13*ry),
                    (xx0+rx*.20,y+ry),(xx0-rx*.64,y+ry*.64)],fill=(46,92,49))
                d.polygon([(xx0-rx*.48,y),(xx0,y-ry*.67),(xx0+rx*.53,y),(xx0,y+ry*.65)],fill=(32,73,46))
        # Tiny yellow warning freckles where the dorsal sides
        # approach the large, attached poison glands.
        for x,y in ((44,31),(47,59),(39,84),(212,31),(209,59),(217,84)):
            d.ellipse((x-3,y-4,x+3,y+4),fill=(186,139,56))
        pal.paste(im,(0,64))
        out=io.BytesIO();pal.save(out,"JPEG",quality=96,subsampling=0)
        return out.getvalue()

def frog():
    C=PoisonFrog("JGFROG",[
      (93,140,56),(53,106,74),(31,62,43),(181,180,114),(204,150,55),
      (172,104,43),(34,54,35),(222,218,164),(216,156,44),(55,74,42),
      (55,94,63),(67,123,85),(20,25,20),(134,151,68),(172,153,67)])
    r=C.root
    # One continuous squat head, throat and back: broad frog
    # muzzle, deep hindquarters and soft raised orbital lobes.
    rings=[]
    profile=[(1.47,.84,.10,.13),(1.28,.94,.72,.48),
             (.82,1.00,1.17,.64),(.25,1.03,1.28,.70),
             (-.33,1.06,1.16,.63),(-.77,1.10,1.09,.54),
             (-1.10,1.08,.97,.43),(-1.36,1.02,.79,.30),
             (-1.51,.99,.42,.18),(-1.55,.99,.025,.018)]
    N=16
    for i,(y,zc,rx,rz) in enumerate(profile):
        row=[]
        for j in range(N):
            theta=TAU*j/N
            # Bulging eye seat is part of the actual silhouette,
            # rather than two spheres sitting on the head.
            bump=.20*math.exp(-((abs(math.sin(theta))-.71)/.30)**2) if i in (4,5,6) and math.cos(theta)>.15 else 0
            row.append(V((rx*math.sin(theta),y,zc+rz*math.cos(theta)+bump)))
        rings.append(row)
    for i in range(len(rings)-1):
        center=(V((0,profile[i][0],profile[i][1]))+V((0,profile[i+1][0],profile[i+1][1])))*.5
        for j in range(N):
            k=(j+1)%N
            # Full-body skin UV; native row 64..192 only.
            u0=j/N;u1=(j+1)/N
            v0=.257+(i/(len(rings)-1))*.485;v1=.257+((i+1)/(len(rings)-1))*.485
            C.face_uv([rings[i][j],rings[i][k],rings[i+1][k],rings[i+1][j]],
                      [(u0,v0),(u1,v0),(u1,v1),(u0,v1)],r,center)
    C.face(rings[0],0,r,(0,1.3,.91))
    C.face(rings[-1],0,r,(0,-1.40,1.06))
    # Wide organic mouth seam and subtle pale lower lip follow
    # the curved actual muzzle, not a separate large tube.
    line=[(-.965,-1.10,1.02),(-.79,-1.35,.96),(-.42,-1.52,.92),(-.19,-1.558,.91),(0,-1.568,.91),
          (.19,-1.558,.91),(.42,-1.52,.92),(.79,-1.35,.96),(.965,-1.10,1.02)]
    for j in range(len(line)-1):
        a,b=V(line[j]),V(line[j+1])
        q=[a+V((0,-.008,-.022)),b+V((0,-.008,-.022)),b+V((0,-.008,.023)),a+V((0,-.008,.023))]
        C.face(q,6,r,(0,0,1.1),True,1)
    for k in (-1,1):
        # Small nostrils, sitting on rounded muzzle.
        C.ell((k*.24,-1.512,1.15),(.055,.034,.038),6,r,7,3,detail=True)
        # Integrated eye dome: one closed surface of four bands,
        # including amber iris and vertical dark pupil, no layered
        # intersecting globes and no black shards across iris.
        c=V((k*.76,-.90,1.61));n=normal((k*.32,-.94,.12))
        u=normal(np.cross(n,(0,0,1)));v=normal(np.cross(u,n))
        E=14;eye=[]
        for depth,rx,rz in [(-.16,.25,.25),(-.030,.335,.308),(.050,.295,.266),
                            (.105,.225,.195),(.130,.155,.091),(.145,.050,.040)]:
            q=[]
            for j in range(E):
                t=TAU*j/E
                top=max(0,math.sin(t))
                # Upper eyelid gently narrowed: confident expression.
                q.append(c+n*depth+u*(rx*math.cos(t))+v*(rz*math.sin(t)-.038*top))
            eye.append(q)
        for i,col in enumerate((0,1,4,8,12)):
            for j in range(E):
                jj=(j+1)%E
                C.face([eye[i][j],eye[i][jj],eye[i+1][jj],eye[i+1][j]],col,r,c,False,1)
        C.face(eye[0][::-1],0,r,c,False,1)
        C.face(eye[-1],12,r,c,False,1)
        # One bright specular spot is painted as tiny no-line quad.
        hi=c+n*.135-u*.048+v*.055
        C.face([hi-u*.027-v*.026,hi+u*.027-v*.026,hi+u*.027+v*.026,hi-u*.027+v*.026],7,r,c,True,1)
        # Poison gland: sculpted shallow swelling behind each eye,
        # tucked into the shoulder and drawn without an inner outline.
        C.ell((k*1.08,-.03,1.35),(.13,.25,.19),4,r,10,4,detail=True)
    # All four feet are part of a single continuous mesh per limb.
    # Each foot has a scalloped, rounded 3-toe web shape; the ankle
    # ring is shared with the leg itself. No individual toe balls
    # or intersecting finger tubes that generate black interior shards.
    def leg(k,fore):
        if fore:
            bone=C.bone(f"fore{k}",(k*.81,-.47,1.02),(k*.98,-1.10,.20),-k*1.1,(1,0,0),.30)
            centers=[(k*.82,-.49,.97,.26,.25),(k*1.04,-.59,.72,.23,.22),(k*1.10,-.79,.49,.16,.18),
                     (k*.99,-1.03,.32,.13,.13)]
            x,y=k*.98,-1.13
            fp=.92
        else:
            bone=C.bone(f"hind{k}",(k*.78,.61,.97),(k*1.37,.05,.20),k*.9,(1,0,0),.26)
            centers=[(k*.78,.60,.94,.34,.40),(k*1.20,.82,.75,.47,.56),
                     (k*1.48,.82,.50,.32,.40),(k*1.51,.52,.37,.22,.29),(k*1.43,.29,.27,.15,.19)]
            x,y=k*1.28,.08
            fp=1.04
        # CCW natural web profile, 16 points from ankle heel
        # around the three broad tip lobes and shallow web scallops.
        outline=[(-.24,.24),(-.31,.10),(-.33,-.08),(-.39,-.22),
                 (-.32,-.34),(-.23,-.38),(-.16,-.30),(-.08,-.43),
                 (0,-.47),(.09,-.42),(.16,-.30),(.23,-.38),
                 (.33,-.34),(.39,-.22),(.33,-.08),(.28,.10),(.24,.24)]
        foot=[];bottom=[];ankle=[]
        for xx,yy in outline:
            d=normal((xx,yy,0))
            foot.append(V((x+xx*fp,y+yy*fp,.145+.02*max(0,yy))))
            bottom.append(V((x+xx*fp*.95,y+yy*fp*.95,.045)))
            ankle.append(V((x+d[0]*.13,y+d[1]*.13,.225)))
        # The last tube ring is exactly the inner top foot ring.
        coords=[]
        for cx,cy,cz,rx,ry in centers:
            coords.append([V((cx+normal((xx,yy,0))[0]*rx,cy+normal((xx,yy,0))[1]*ry,cz))for xx,yy in outline])
        coords.append(ankle)
        M=len(outline)
        C.face(coords[0],0,bone,(centers[0][0],centers[0][1],centers[0][2]-.2))
        for i in range(len(coords)-1):
            ce=(np.mean(coords[i],axis=0)+np.mean(coords[i+1],axis=0))*.5
            for j in range(M):
                jj=(j+1)%M
                col=1 if (not fore and i<=1 and outline[j][1]>.0) else 0
                C.face([coords[i][j],coords[i][jj],coords[i+1][jj],coords[i+1][j]],col,bone,ce)
        ce=V((x,y,.10))
        for j in range(M):
            jj=(j+1)%M
            tip=(outline[j][1]+outline[jj][1])*.5<-.27
            C.face([ankle[j],ankle[jj],foot[jj],foot[j]],13 if tip else 1,bone,ce)
            C.face([foot[j],foot[jj],bottom[jj],bottom[j]],14 if tip else 11,bone,ce)
        for j in range(M):C.tri([bottom[j],bottom[(j+1)%M],V((x,y,.045))],3,bone,ce)
    for k in (-1,1):leg(k,False);leg(k,True)
    return C

def centipede():
    C=Creature("JGCENTI",[
      (103,49,33),(154,77,39),(183,104,49),(66,39,29),
      (98,63,35),(181,137,69),(30,27,23),(120,69,37),
      (141,92,48),(192,146,64),(228,205,138),(31,25,22),
      (72,49,34),(205,151,68)])
    body=[];N=12
    # Overlapping natural chitin plates: one domed segment, not stacked
    # rectangular blocks. Width, spine height and curvature taper to the tail.
    for i in range(8):
        y=-2.06+i*.73
        x=.13*math.sin(i*.72-.35)
        w=[.79,.90,.91,.86,.80,.74,.66,.54][i]
        z=.68+(.09*math.sin((i+1)*.42))
        b=C.bone(f"segment{i}",(x,y-.34,z),(x,y+.32,z),i*.62,(0,0,1),.10)
        body.append(b)
        rings=[]
        for dy,wr,hr in [(-.43,.64,.56),(-.30,.91,.87),(.00,1.,1.),(.24,.90,.91),(.40,.72,.63)]:
            row=[]
            for j in range(N):
                t=TAU*j/N
                # Flatten underside, curved plated back, lateral shoulder ridge.
                zz=math.cos(t)
                row.append(V((x+wr*w*math.sin(t),y+dy,z+hr*(.49 if zz>0 else .27)*zz)))
            rings.append(row)
        C.face(rings[0],3,b,(x,y,z));C.face(rings[-1][::-1],3,b,(x,y,z))
        for l in range(len(rings)-1):
            ce=V((x,y+(-.32+l*.20),z))
            for j in range(N):
                jj=(j+1)%N
                angle=TAU*(j+.5)/N
                up=math.cos(angle)
                if up<-.05:col=3 if up<-.65 else 4
                elif up<.58:col=7 if l==0 else 1
                elif abs(math.sin(angle))<.35:col=0 if l==0 or l==3 else 1
                else:col=2 if l in (1,2) else 1
                C.face([rings[l][j],rings[l][jj],rings[l+1][jj],rings[l+1][j]],col,b,ce)
        for k in (-1,1):
            # Paired legs emerge from the real lateral seam at lower body;
            # slightly different sweep along body, curved joints and tapered toes.
            fore=.10*math.sin(i*.9+k*.8)
            reach=1.02-.045*i
            a=(x+k*w*.78,y+.04,z-.14)
            bb=(x+k*(w+reach*.38),y-.14+fore,.65+.07*math.sin(i*.65))
            cc=(x+k*(w+reach*.68),y+.19+fore,.30)
            dd=(x+k*(w+reach),y+.38+fore,.055)
            leg=C.bone(f"leg{i}_{k}",a,dd,i*.78+k*1.2,(0,0,1),.23)
            C.tube([a,bb,cc,dd],[.13,.105,.085,.04],7,leg,7,
                   paint=lambda j,l:12 if j in (3,4) else (8 if l==0 else 5 if l==2 else 7))
            # Tiny claw is just a point growing out of the leg, not a gold hook.
            C.spike(dd,(dd[0]+k*.095,dd[1]+.10,.035),.042,3,leg,5)
    head=body[0]
    x=0;y=-2.76;z=.74
    # Flattened wedge head smoothly meets first plate. Small integrated eyes
    # and paired, curved, pointed mandibles distinguish it from a mechanical bug.
    rings=[]
    for dy,w,h in [(.34,.62,.29),(.14,.80,.45),(-.18,.76,.41),(-.43,.57,.33),(-.59,.36,.23)]:
        rings.append([V((w*math.sin(TAU*j/N),y+dy,z+(h if math.cos(TAU*j/N)>0 else .25)*math.cos(TAU*j/N)))for j in range(N)])
    C.face(rings[0],0,head,(0,y,z));C.face(rings[-1][::-1],3,head,(0,y,z))
    for l in range(len(rings)-1):
        for j in range(N):
            jj=(j+1)%N;up=math.cos(TAU*(j+.5)/N)
            col=2 if up>.5 and l in (1,2) else 1 if up>.0 else 3
            C.face([rings[l][j],rings[l][jj],rings[l+1][jj],rings[l+1][j]],col,head,(0,y,z))
    for k in (-1,1):
        # Eyes nestled in head side, black oval with warm amber spot.
        C.ell((k*.63,-3.02,.94),(.14,.17,.14),6,head,8,4)
        C.ell((k*.68,-3.10,.97),(.075,.075,.075),9,head,7,3,detail=True)
        C.ell((k*.69,-3.159,1.00),(.025,.020,.026),10,head,6,3,detail=True)
        C.tube([(k*.39,-3.24,.68),(k*.52,-3.45,.55),(k*.48,-3.68,.51),(k*.22,-3.80,.54)],
          [.16,.13,.09,.025],4,head,7,paint=lambda j,l:5 if l==2 else 7)
        # Long, curved but tapered antennae arise from the forehead; no neon bulbs.
        C.tube([(k*.40,-3.02,1.03),(k*.57,-3.30,1.24),(k*.85,-3.58,1.34),(k*1.10,-3.84,1.24)],
          [.065,.057,.042,.016],12,head,6,paint=lambda j,l:7 if l==0 else 3)
    tail=body[-1]
    x=.13*math.sin(7*.72-.35)
    for k in (-1,1):
        C.tube([(x+k*.21,3.14,.65),(x+k*.30,3.46,.54),(x+k*.45,3.70,.33)],[.13,.085,.02],3,tail,6)
    return C

class ShadowJaguar(Creature):
    def tri_uv(self,p,uv,b=0,center=None):
        p=[V(q)for q in p];uv=list(uv)
        n=np.cross(p[1]-p[0],p[2]-p[0])
        if np.linalg.norm(n)<.000004:return
        if center is not None and np.dot(n,(p[0]+p[1]+p[2])/3-V(center))<0:
            p[1],p[2]=p[2],p[1];uv[1],uv[2]=uv[2],uv[1]
        vi=[self.vi(q,b)for q in p]
        if len(set(vi))!=3:return
        ui=[]
        for q in uv:
            k=tuple(int(round(v*256))for v in q)
            if k not in self.umap:self.umap[k]=len(self.uvs);self.uvs.append(k)
            ui.append(self.umap[k])
        self.layers[0].append(tuple(zip(vi,ui)))
    def face_uv(self,p,uv,b=0,center=None):
        for j in range(1,len(p)-1):
            self.tri_uv([p[0],p[j],p[j+1]],[uv[0],uv[j],uv[j+1]],b,center)
    def texture(self):
        pal=Image.open(io.BytesIO(super().texture())).convert("RGB")
        # Continuous muted charcoal coat, warm gray cheek and underside tones,
        # and broad dark painted jaguar rosettes (no extra raised geometry).
        N=256;H=128
        yy,xx=np.mgrid[0:H,0:N]
        theta=TAU*xx/N;z=np.cos(theta)
        top=V((49,51,58));side=V((63,66,70));belly=V((95,91,83))
        w=np.clip((z+.2)/1.1,0,1);skin=side[None,None,:]*(1-w[:,:,None])+top[None,None,:]*w[:,:,None]
        a=np.clip((-z-.3)/.7,0,1);skin=skin*(1-a[:,:,None])+belly[None,None,:]*a[:,:,None]
        tone=.91+.10*np.sin(yy/H*math.pi)+.04*np.cos(theta*2)
        skin=np.clip(skin*tone[:,:,None],0,255).astype(np.uint8)
        from PIL import ImageDraw
        im=Image.fromarray(skin);d=ImageDraw.Draw(im)
        # Organic broken rosettes on both flanks; simple hand-painted tonal
        # patches look like the classic creature markings at game scale.
        marks=[(35,22,10,9),(59,33,11,9),(22,42,9,9),(43,59,12,11),
             (68,69,10,9),(29,78,10,10),(55,93,11,12),(33,108,9,8)]
        for x,y,rx,ry in marks:
            for cx in (x,N-x):
                pts=[(cx+rx*math.cos(TAU*i/7)*(1+.12*math.sin(i*2.1)),y+ry*math.sin(TAU*i/7))for i in range(7)]
                d.polygon(pts,fill=(27,30,35))
                d.polygon([(cx+(px-cx)*.53,y+(py-y)*.56) for px,py in pts],fill=(54,56,59))
                d.polygon([pts[2],pts[3],(cx,y)],fill=(56,59,64))
        pal.paste(im,(0,64));out=io.BytesIO();pal.save(out,"JPEG",quality=96,subsampling=0);return out.getvalue()

def jaguar():
    C=ShadowJaguar("JGJAGUAR",[
      (54,56,62),(34,36,43),(85,82,79),(106,100,91),(24,26,31),
      (207,151,55),(230,204,109),(118,110,101),(50,49,51),
      (183,173,143),(17,19,23),(135,104,64),(68,68,70),(91,88,82)])
    r=C.root
    # Continuous long feline trunk with distinct shoulder ridge, tucked
    # waist, full hips and low stalking silhouette; not three round lobes.
    profile=[(1.55,1.23,.05,.07),(1.38,1.36,.61,.53),
             (.94,1.44,.76,.62),(.37,1.46,.61,.59),
             (-.12,1.48,.54,.63),(-.64,1.53,.69,.68),
             (-1.02,1.56,.74,.62),(-1.38,1.52,.49,.47),(-1.50,1.52,.12,.13)]
    N=14;rows=[]
    for y,z,xrad,zrad in profile:
        rows.append([V((xrad*math.sin(TAU*j/N),y,z+zrad*math.cos(TAU*j/N)))for j in range(N)])
    C.face(rows[0],1,r,(0,1.4,1.3));C.face(rows[-1],0,r,(0,-1.38,1.52))
    for i in range(len(rows)-1):
        ce=V((0,(profile[i][0]+profile[i+1][0])*.5,(profile[i][1]+profile[i+1][1])*.5))
        v0=.255+i/(len(rows)-1)*.49;v1=.255+(i+1)/(len(rows)-1)*.49
        for j in range(N):
            k=(j+1)%N;u0=j/N;u1=(j+1)/N
            C.face_uv([rows[i][j],rows[i][k],rows[i+1][k],rows[i+1][j]],[(u0,v0),(u1,v0),(u1,v1),(u0,v1)],r,ce)
    head=C.bone("head",(0,-1.13,1.60),(0,-2.04,1.66),0,(0,0,1),.12)
    # Broad, flat feline forehead, compact snout and square jaw.
    hp=[(-1.27,1.64,.40,.37),(-1.51,1.73,.58,.46),(-1.80,1.70,.61,.43),
        (-2.04,1.58,.48,.32),(-2.22,1.52,.39,.23),(-2.29,1.52,.20,.15)]
    skull=[]
    for y,z,w,h in hp:skull.append([V((w*math.sin(TAU*j/N),y,z+h*math.cos(TAU*j/N)))for j in range(N)])
    C.face(skull[0],0,head,(0,-1.4,1.65));C.face(skull[-1][::-1],4,head,(0,-2.18,1.53))
    for i in range(len(skull)-1):
        for j in range(N):
            k=(j+1)%N;up=math.cos(TAU*(j+.5)/N)
            col=0 if up>.35 else 12 if up>-.10 else 2
            if i>=3 and up<.1:col=13
            C.face([skull[i][j],skull[i][k],skull[i+1][k],skull[i+1][j]],col,head,(0,(hp[i][0]+hp[i+1][0])*.5,(hp[i][1]+hp[i+1][1])*.5))
    for k in (-1,1):
        # Small rounded ears and painted inner ear patch, unlike big teddy lobes.
        C.ell((k*.435,-1.53,2.10),(.20,.145,.19),0,head,9,4)
        C.ell((k*.44,-1.65,2.11),(.125,.049,.115),7,head,7,3,detail=True)
        # Eye socket and narrow almond eye placed on the flattened upper cheek.
        c=V((k*.405,-2.015,1.79));n=normal((k*.48,-.86,.13));u=normal(np.cross(n,(0,0,1)));v=normal(np.cross(u,n))
        outline=[(-.18,.01),(-.07,.095),(.10,.065),(.19,-.01),(.06,-.075),(-.10,-.055)]
        def patch(scale,depth,col):
            q=[c+n*depth+u*(x*scale)+v*(y*scale)for x,y in outline]
            C.face(q,col,head,c-n*.1,True,1)
        patch(1.12,.024,4);patch(.79,.039,5)
        pupil=c+n*.049;C.face([pupil-u*.037-v*.063,pupil+u*.035-v*.060,pupil+u*.025+v*.061,pupil-u*.023+v*.063],10,head,c-n*.1,True,1)
        hi=pupil+n*.006-u*.048+v*.031;C.face([hi-u*.022-v*.016,hi+u*.022-v*.016,hi+u*.022+v*.016,hi-u*.022+v*.016],6,head,c-n*.1,True,1)
        # Brow ridge is angled inward, feline rather than toy-round.
        C.tube([(k*.23,-1.99,1.88),(k*.43,-1.96,1.91),(k*.57,-1.84,1.91)],[.045,.07,.038],1,head,5,True)
        C.ell((k*.24,-2.20,1.47),(.20,.11,.12),13,head,8,4,detail=True)
        C.spike((k*.22,-2.23,1.39),(k*.22,-2.26,1.28),.045,9,head,5,True)
    C.ell((0,-2.33,1.56),(.18,.065,.092),4,head,8,4,detail=True)
    C.tube([(-.32,-2.20,1.40),(0,-2.36,1.39),(.32,-2.20,1.40)],[.027,.032,.027],4,head,5,True)
    for k in (-1,1):
        fore=C.bone(f"foreleg{k}",(k*.53,-.87,1.46),(k*.64,-1.12,.18),k*1.0,(1,0,0),.36)
        C.tube([(k*.52,-.88,1.42),(k*.60,-.82,1.04),(k*.61,-1.03,.56),(k*.63,-1.18,.22)],
              [.31,.24,.16,.19],0,fore,9,paint=lambda j,l:12 if j<3 else 0)
        C.ell((k*.63,-1.24,.18),(.24,.33,.17),1,fore,9,4)
        for j in range(3):C.spike((k*.63+(j-1)*.105,-1.48,.14),(k*.63+(j-1)*.105,-1.56,.09),.035,9,fore,5,True)
        hind=C.bone(f"hindleg{k}",(k*.55,1.01,1.40),(k*.63,1.13,.18),-k*1.0,(1,0,0),.36)
        C.tube([(k*.55,.98,1.38),(k*.66,.79,.96),(k*.67,1.22,.59),(k*.63,1.10,.23)],
              [.37,.28,.18,.16],0,hind,9,paint=lambda j,l:12 if j in (2,3) else 0)
        C.ell((k*.63,1.02,.17),(.24,.32,.17),1,hind,9,4)
    tail=C.bone("tail",(0,1.40,1.49),(0,2.57,1.25),1.7,(0,0,1),.24)
    C.tube([(0,1.46,1.48),(.03,1.91,1.33),(.18,2.48,1.14),(.48,2.91,1.18),(.73,3.13,1.37),(.89,3.04,1.56)],
      [.20,.18,.14,.115,.085,.054],0,tail,9,paint=lambda j,l:1 if l%2 else 0)
    return C

def plant():
    C=Creature("JGPLANT",[
      (58,111,47),(99,142,58),(32,68,38),(143,158,73),
      (112,49,76),(150,59,82),(77,36,53),(177,133,79),
      (217,200,145),(159,116,55),(71,48,29),(77,104,49),
      (188,99,58),(45,61,31)],"rooted")
    r=C.root
    # Uneven thick root collar and swept rooted foliage: organic silhouette
    # rather than identical flat green spokes on a wooden star.
    C.ell((0,0,.29),(.52,.61,.30),10,r,10,4)
    for k,a in enumerate([-.26,.82,2.07,3.47,4.64,5.46]):
        d=V((math.cos(a),math.sin(a),0));p=V((-d[1],d[0],0))
        R=[1.16,1.30,1.09,1.43,1.18,1.34][k]
        C.tube([d*.24+V((0,0,.24)),d*.63+p*.12+V((0,0,.13)),d*R+p*.10+V((0,0,.06))],[.19,.12,.038],10,r,7,
          paint=lambda j,l:11 if l==1 and j in (0,1) else 10)
        tip=d*(R+.30)+p*.20+V((0,0,.35+.24*(k%3)))
        C.leaf(d*.28+V((0,0,.38)),tip,.39+.06*(k%2),1 if k%2 else 0,r,3)
    # Bend in the thick living stem and small alternate leaf pairs.
    stem=C.bone("stem",(0,0,.31),(.06,.13,2.42),0,(0,1,0),.08)
    C.tube([(0,0,.31),(.18,.09,.76),(.13,.16,1.26),(-.08,.10,1.76),(.06,.13,2.30)],
           [.32,.26,.22,.24,.31],0,stem,9,paint=lambda j,l:2 if j in (3,4,5) else 0)
    C.leaf((.12,.10,.91),(-.95,.40,1.18),.35,1,stem,3)
    C.leaf((.01,.14,1.35),(1.12,.23,1.59),.38,0,stem,3)
    C.leaf((-.03,.12,1.83),(-.68,.67,2.18),.28,1,stem,3)
    # One actual hinged snap-trap flower: both concave lobes meet at the
    # same organic hinge. The front gape is readable but not exaggerated.
    hinge=V((.05,.12,2.35))
    C.ell(hinge,(.40,.36,.36),2,stem,10,4)
    for sign in (1,-1):
        ang=math.radians(36 if sign>0 else 22)
        fwd=V((0,-math.cos(ang),sign*math.sin(ang)))
        inward=V((0,-math.sin(ang),-sign*math.cos(ang)))
        axis=V((1,0,0))
        length=.98 if sign>0 else .94
        center=hinge+fwd*length
        bone=C.bone("upper_jaw" if sign>0 else "lower_jaw",hinge,hinge+fwd*1.55,0,(1,0,0),.11)
        N=16;rim=[];outer=[];inner=[]
        for j in range(N):
            t=TAU*j/N
            w=(.95+.10*math.cos(t))*math.sin(t)
            # A softly irregular lobed perimeter, narrow where both halves join.
            q=center+axis*w+fwd*(length*math.cos(t))
            rim.append(q)
            inner.append(center+axis*w*.80+fwd*(length*math.cos(t)*.80)-inward*.095)
            outer.append(center+axis*w*.78+fwd*(length*math.cos(t)*.79)-inward*.25)
        ic=center-inward*.22;oc=center-inward*.48
        for j in range(N):
            k=(j+1)%N;t=TAU*j/N
            # Outer surface dark green with painted broad vein variation.
            C.face([rim[j],rim[k],outer[k],outer[j]],0 if j%3 else 1,bone,center)
            C.tri([outer[j],outer[k],oc],2 if j%3 else 0,bone,center)
            # Continuous burgundy inner cup with warm fleshy lip.
            C.face([rim[j],rim[k],inner[k],inner[j]],5,bone,ic)
            C.tri([inner[j],inner[k],ic],4 if j%3 else 6,bone,oc)
            if math.cos(t)>-.50:
                # Tapered, slightly curved plant cilia, not giant detached fangs.
                a=rim[j]-inward*.005
                b=a+inward*(.18+.055*(j%3))-fwd*.035
                C.tube([a,(a+b)*.5+inward*.015,b],[.047,.030,.007],8,bone,5)
            if j%4==1 and math.cos(t)>.0:
                # Small painted olive fleck on the outer leaf, flush with shell.
                q=(outer[j]+rim[j])*.5-inward*.018
                C.ell(q,(.075,.034,.065),3,bone,6,3,detail=True)
        # Carved dark longitudinal lip, native bold cartoon borders around
        # the real lobe silhouette rather than an extra ring of solid teeth.
    return C

def guardian():
    C=Creature("JGGOLEM",[
      (103,112,98),(75,84,73),(144,141,114),(47,59,50),
      (66,129,105),(37,77,65),(170,144,85),(89,118,61),
      (38,47,38),(173,162,133),(71,97,58),(201,190,153),
      (119,117,92),(126,147,91)])
    r=C.root
    # Carved irregular stone masses. Each octagonal section has varying
    # edge cuts and tapered shoulders: rock sculpture, not modular armor.
    def stone(c,radius,bone,seed,col,incline=0,taper=1.0):
        c=V(c);rx,ry,rz=radius
        footprint=[(-.72,-1),( .64,-1),(1,-.69),(1,.65),(.69,1),(-.64,1),(-1,.70),(-1,-.65)]
        levels=[(-1.,.77),(-.70,.95),(.62,1.0),(1.,.74)]
        rings=[]
        for l,(z,f) in enumerate(levels):
            row=[]
            for j,(x,y) in enumerate(footprint):
                # Small deterministic chiselled irregularities, not noisy micro-facets.
                g=1+.055*math.sin(seed*2.4+j*1.7+l*.7)
                zz=rz*z+(rz*.048*math.sin(seed+j*2.0))*(1 if l in (0,3) else .5)
                xx=x*rx*f*g*(1+(taper-1)*(z+1)*.5)
                yy=y*ry*f*(1+.025*math.cos(seed+j))
                row.append(c+rot((xx,yy,zz),(0,1,0),incline))
            rings.append(row)
        C.face(rings[0][::-1],1,bone,c)
        C.face(rings[-1],2,bone,c)
        for l in range(3):
            for j in range(8):
                k=(j+1)%8
                cc=2 if l==2 and j in (0,1,2,7) else 1 if l==0 or j in (3,4,5) else col
                C.face([rings[l][j],rings[l][k],rings[l+1][k],rings[l+1][j]],cc,bone,c)
        return rings
    # Single massive carved chest, narrower waist and temple guardian posture.
    stone((0,0,3.04),(1.01,.60,.77),r,2.2,0,taper=1.18)
    stone((0,.01,2.13),(.74,.53,.42),r,3.7,1,taper=1.04)
    # Inlaid worn jade glyph, one emblem, not luminous armor plates.
    for cc,w,h,y in [(3,.40,.44,-.62),(5,.29,.32,-.645),(4,.18,.20,-.662)]:
        C.face([(0,y,3.12-h),(-w,y,3.12),(0,y,3.12+h),(w,y,3.12)],cc,r,(0,0,3.12),True,1)
    # Shallow painted cracks across selected frontal surfaces. Subtle dark
    # lines are laid on the stone face, not cut-up detached cubes.
    C.tube([(-.68,-.603,3.52),(-.58,-.617,3.27),(-.73,-.606,3.13),(-.60,-.611,2.94)],[.021,.027,.024,.014],3,r,5,True)
    C.tube([(.57,-.616,2.99),(.74,-.605,2.85),(.61,-.589,2.70)],[.022,.027,.014],3,r,5,True)
    for k in (-1,1):
        leg=C.bone(f"leg{k}",(k*.45,.01,1.96),(k*.59,-.03,.22),k*(TAU/4),(1,0,0),.34)
        stone((k*.51,.02,1.49),(.38,.45,.57),leg,4.4+k,0,incline=k*.05,taper=.96)
        stone((k*.57,.01,.78),(.36,.43,.41),leg,5.1+k,1,incline=-k*.05,taper=1.05)
        stone((k*.57,-.13,.26),(.48,.60,.25),leg,6.2+k,2,incline=0,taper=.88)
        # Irregular moss painted into frontal ankle surface, not a neon buckle.
        C.face([(k*.57-.16,-.54,.70),(k*.57+.12,-.55,.72),(k*.57+.20,-.53,.54),
                (k*.57-.08,-.55,.47)],10,leg,(k*.57,.0,.59),True,1)
        arm=C.bone(f"arm{k}",(k*1.02,0,3.43),(k*1.49,-.03,1.64),-k*(TAU/4),(1,0,0),.38)
        # Slightly asymmetrical rock shoulders and two sizable limb stones.
        stone((k*1.18,.015,3.44),(.55+.045*k,.60,.43),arm,7.2+k,0,incline=k*.10,taper=.92)
        stone((k*1.43,.04,2.85),(.35,.43,.52),arm,8.8+k,1,incline=-k*.06,taper=.94)
        stone((k*1.52,-.02,2.13),(.43,.48,.52),arm,9.6+k,0,incline=k*.07,taper=1.15)
        stone((k*1.54,-.08,1.57),(.39,.43,.32),arm,10.2+k,2,incline=-k*.06,taper=.92)
        # Large weathered moss fleck lying flat on the shoulder tops.
        if k<0:
            C.face([(k*1.18-.35,-.10,3.84),(k*1.18+.21,-.24,3.86),
                    (k*1.18+.38,.11,3.86),(k*1.18+.07,.40,3.86),
                    (k*1.18-.31,.28,3.85)],7,arm,(k*1.18,.01,3.44),True,1)
        else:
            C.face([(k*1.18-.15,-.07,3.86),(k*1.18+.23,-.04,3.87),
                    (k*1.18+.26,.25,3.86),(k*1.18-.05,.29,3.86)],10,arm,(k*1.18,.01,3.44),True,1)
        C.tube([(k*1.50-.16,-.49,2.35),(k*1.50+.05,-.50,2.20),
                (k*1.50-.03,-.49,1.96)],[.022,.028,.014],3,arm,5,True)
    head=C.bone("head",(0,0,3.62),(0,-.02,4.62),0,(0,0,1),.10)
    stone((0,-.01,4.12),(.66,.48,.57),head,12.1,0,incline=.02,taper=.95)
    # An ancient mask carved in the same stone: heavy brow, angular nose,
    # narrow recessed eyes and squared mouth. No bright helmet electronics.
    C.block((0,-.50,4.42),(.59,.15,.13),2,head,.31)
    C.block((0,-.52,4.11),(.20,.23,.28),2,head,.36)
    for k in (-1,1):
        C.block((k*.33,-.46,4.20),(.25,.10,.13),3,head,.30)
        C.face([(k*.33-.17,-.572,4.22),(k*.33+.17,-.572,4.23),
                (k*.33+.13,-.578,4.16),(k*.33-.11,-.578,4.16)],4,head,(0,0,4.20),True,1)
        C.block((k*.48,-.44,3.94),(.18,.16,.17),12,head,.30)
    C.block((0,-.47,3.83),(.41,.14,.16),2,head,.31)
    C.tube([(-.30,-.592,3.86),(0,-.61,3.83),(.30,-.592,3.86)],[.029,.032,.029],3,head,5,True)
    # Single chipped, stepped stone crest with moss accent, no layered crown.
    stone((0,.015,4.77),(.72,.50,.15),head,13.9,2,incline=.03,taper=.9)
    C.face([(-.48,-.12,4.918),(-.12,-.22,4.925),(.18,.10,4.928),(-.03,.34,4.925),(-.42,.25,4.92)],7,head,(0,0,4.77),True,1)
    C.face([(-.23,-.49,4.53),(0,-.527,4.70),(.23,-.49,4.53),(0,-.53,4.45)],3,head,(0,0,4.55),True,1)
    return C

def build_all():
    return [frog(),centipede(),jaguar(),plant(),guardian()]
TEX={"JGFROG":"JGFROGT","JGCENTI":"JGCENTT","JGJAGUAR":"JGJAGUT","JGPLANT":"JGPLANTT","JGGOLEM":"JGGOLEMT"}
def main():
    p=argparse.ArgumentParser();p.add_argument("out");args=p.parse_args()
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    reports=[]
    for c in build_all():
        m=c.build();raw=ddd.encode(m);t=c.texture();model=c.name+".DDD";tex=TEX[c.name]+".JPG"
        (out/model).write_bytes(raw);(out/tex).write_bytes(t)
        reports.append(dict(model=model,texture=tex,vertices=len(m.shapes[0].verts),triangles=m.shapes[0].triangles,bones=len(m.shapes[0].bone_ids),frames=len(m.frames),bounds=[list(np.round(m.shapes[0].verts.min(0)*m.unit,3)),list(np.round(m.shapes[0].verts.max(0)*m.unit,3))],sha256=hashlib.sha256(raw).hexdigest(),texture_sha256=hashlib.sha256(t).hexdigest(),visual_only=True))
    print(json.dumps(reports,indent=2))
if __name__=="__main__":main()
