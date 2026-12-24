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
    C=Creature("JGCENTI",[(129,39,37),(208,74,29),(234,127,40),(69,27,28),(76,43,29),(247,171,63),(25,23,32),(159,60,26),(183,122,42),(155,206,58),(222,211,141),(19,16,17)])
    body=[]
    for i in range(8):
        y=-2.14+i*.72;w=.86-.040*i;z=.78+(.05*math.sin(i*.8))
        b=C.bone(f"segment{i}",(0,y-.3,z),(0,y+.3,z),i*.75,(0,0,1),.10)
        body.append(b)
        C.ell((0,y,z),(w,.47,.42),0,b,10,5,paint=lambda j,k:3 if k<=1 else (1 if k==3 else 2))
        C.block((0,y,.99),(w*.66,.35,.20),1,b,.39,paint=lambda l,j:2 if l==2 else 0)
        C.ell((0,y-.05,1.21),(w*.30,.24,.10),2,b,8,4)
        for k in (-1,1):
            C.ell((k*w*.66,y-.01,.91),(.18,.20,.15),5,b,7,3)
            leg=C.bone(f"leg{i}_{k}",(k*w*.70,y,.70),(k*(w+1.0),y+.23,.19),i*.86+k*1.2,(0,0,1),.24)
            # Long distinct angular arthropod legs with three
            # chitin segments, dark articulations and pointed claws.
            a=(k*w*.70,y,.71);bb=(k*(w+.48),y-.12,.63);cc=(k*(w+.74),y+.13,.28);dd=(k*(w+1.10),y+.27,.06)
            C.tube([a,bb,cc],[.125,.12,.09],7,leg,6)
            C.ell(bb,(.12,.12,.11),4,leg,6,3)
            C.tube([cc,dd],[.092,.062],8,leg,6)
            C.spike(dd,(k*(w+1.24),y+.35,.06),.06,3,leg,5)
    head=body[0]
    C.ell((0,-2.76,.84),(.94,.75,.58),0,head,12,5,paint=lambda j,k:3 if k==0 else (2 if k>=3 else 1))
    C.block((0,-2.74,1.21),(.69,.43,.24),2,head,.35)
    for k in (-1,1):
        C.ell((k*.64,-3.10,1.04),(.22,.24,.21),6,head,8,4)
        C.ell((k*.69,-3.27,1.05),(.11,.08,.12),9,head,7,4)
        C.ell((k*.70,-3.335,1.08),(.045,.035,.05),10,head,6,3,detail=True)
        C.tube([(k*.47,-3.14,.74),(k*.72,-3.46,.58),(k*.56,-3.81,.53),(k*.22,-3.93,.57)],[.18,.16,.12,.045],5,head,7)
        C.tube([(k*.48,-2.93,1.3),(k*.80,-3.22,1.66),(k*1.08,-3.6,1.55),(k*1.32,-3.75,1.34)],[.08,.065,.05,.025],3,head,6)
        C.ell((k*1.32,-3.75,1.34),(.06,.06,.06),9,head,6,3)
    tail=body[-1]
    for k in (-1,1):
        C.tube([(k*.20,3.23,.73),(k*.49,3.63,.61),(k*.66,3.95,.57)],[.14,.10,.025],3,tail,6)
    return C

def jaguar():
    C=Creature("JGJAGUAR",[(48,48,66),(31,29,47),(74,65,92),(91,83,105),(18,18,28),(225,159,42),(247,214,106),(116,109,126),(42,39,52),(182,171,154),(12,14,20),(140,103,64)])
    r=C.root
    coat=(0,.27,1.45);rad=(.74,1.54,.69)
    C.ell(coat,rad,0,r,12,6,paint=lambda j,k:2 if k==0 else 0)
    C.ell((0,-.84,1.46),(.83,.72,.80),0,r,12,5)
    C.ell((0,1.05,1.38),(.77,.80,.70),0,r,12,5)
    # Dark, broken rosettes on the real body skin, from each flank.
    for th in [0.12,.54,1.1,1.68,2.28,2.85,3.37,3.92,4.52,5.06,5.62,6.0]:
        for ph in (.24,.65):
            C.rosette(coat,rad,th+(.11 if ph>.4 else 0),ph,.12 if ph>.4 else .145,3,1,r)
    neck=C.bone("head",(0,-.90,1.62),(0,-1.76,1.86),0,(0,0,1),.12)
    C.ell((0,-1.48,1.72),(.70,.70,.66),0,neck,12,5)
    # Broad, blunt feline muzzle, cheek pads (not a wolf snout).
    for k in (-1,1):
        C.ell((k*.28,-1.99,1.56),(.35,.39,.28),2,neck,10,5)
        C.ell((k*.53,-1.62,1.74),(.32,.36,.33),0,neck,9,4)
        C.ell((k*.53,-1.47,2.24),(.28,.22,.27),0,neck,9,4)
        C.ell((k*.53,-1.63,2.26),(.16,.10,.17),3,neck,8,4,detail=True)
        # Slanted golden feline eyes under a heavy brow.
        C.ell((k*.36,-1.97,1.95),(.23,.12,.17),4,neck,9,4)
        C.ell((k*.36,-2.057,1.95),(.17,.06,.11),5,neck,8,4)
        C.ell((k*.37,-2.106,1.95),(.046,.028,.09),10,neck,6,3)
        C.ell((k*.43,-2.12,1.99),(.031,.018,.035),9,neck,6,3,detail=True)
        for j in range(3):
            C.ell((k*(.34+j*.10),-2.23+.045*j,1.55+.04*j),(.052,.028,.04),4,neck,6,3,detail=True)
        C.spike((k*.31,-2.11,1.40),(k*.30,-2.14,1.21),.080,9,neck,5,True)
    C.ell((0,-2.22,1.63),(.25,.20,.16),4,neck,9,4)
    C.ell((0,-1.99,1.32),(.47,.39,.15),2,neck,10,4)
    C.tube([(-.51,-2.04,1.43),(0,-2.30,1.43),(.51,-2.04,1.43)],[.055,.045,.055],4,neck,6,True)
    for k in (-1,1):
        front=C.bone(f"foreleg{k}",(k*.58,-.94,1.37),(k*.62,-.95,.16),k*1.0,(1,0,0),.45)
        C.tube([(k*.56,-.97,1.46),(k*.61,-.97,.72),(k*.62,-1.04,.22)],[.34,.23,.19],0,front,9)
        C.ell((k*.61,-1.12,.20),(.29,.39,.20),1,front,9,4)
        for j in range(3):C.spike((k*.61+(j-1)*.13,-1.37,.17),(k*.61+(j-1)*.13,-1.51,.09),.048,9,front,5,True)
        back=C.bone(f"hindleg{k}",(k*.56,1.13,1.35),(k*.64,1.04,.18),-k*1.0,(1,0,0),.43)
        C.ell((k*.59,1.11,.91),(.38,.47,.53),0,back,10,5)
        C.tube([(k*.60,1.17,.90),(k*.67,1.48,.50),(k*.66,1.20,.18)],[.26,.18,.16],0,back,8)
        C.ell((k*.66,1.09,.16),(.27,.39,.18),1,back,9,4)
    tail=C.bone("tail",(0,1.52,1.54),(0,2.65,1.43),1.7,(0,0,1),.28)
    C.tube([(0,1.60,1.52),(0,2.12,1.45),(.22,2.65,1.57),(.43,3.12,1.93),(.59,3.33,2.27),(.76,3.24,2.43)],[.23,.19,.16,.13,.10,.07],0,tail,9,paint=lambda j,k:1 if k%2 else 0)
    C.ell((.76,3.24,2.43),(.09,.10,.10),1,tail,7,4)
    return C

def plant():
    C=Creature("JGPLANT",[(44,137,45),(76,184,56),(24,87,47),(113,203,79),(140,41,91),(204,51,93),(101,19,60),(239,194,88),(242,229,159),(186,121,34),(75,42,28),(62,105,48),(236,111,38)],"rooted")
    r=C.root
    C.ell((0,0,.37),(.61,.63,.42),2,r,10,5)
    for k in range(6):
        t=TAU*k/6;d=V((math.cos(t),math.sin(t),0))
        end=d*(1.20+.13*(k%2));C.tube([d*.25+V((0,0,.28)),d*.66+V((0,0,.16)),end+V((0,0,.06))],[.20,.15,.055],10,r,7)
        tip=d*(1.65+.23*(k%2))+V((0,0,.68+.23*(k%2)))
        C.leaf(d*.30+V((0,0,.40)),tip,.36+.11*(k%2),1,r,3)
    stem=C.bone("stem",(0,0,.35),(.05,.03,2.36),0,(0,1,0),.10)
    C.tube([(0,0,.36),(.13,.10,1.0),(-.10,.10,1.65),(0,.0,2.45)],[.30,.25,.23,.33],0,stem,9,paint=lambda j,k:2 if j%3==0 else 0)
    for k in (-1,1):
        C.leaf((0,0,1.10),(k*1.2,.36,1.43),.43,1,stem,3)
        C.leaf((0,.04,1.68),(k*.97,.63,2.18),.31,0,stem,3)
    # Two actual concave jaw lobes. The rim and inner bowl are
    # textured separately by geometry; mouth points toward -Y.
    for sign in (-1,1):
        upper=sign==1
        center=V((0,-.56,2.56+sign*.62))
        fwd=normal((0,-1,sign*.68))
        nrm=normal((0,-sign*.38,-sign*1.0))
        axis=V((1,0,0))
        bone=C.bone("upper_jaw" if upper else "lower_jaw",(0,.04,2.57),(0,-.85,2.57+sign*.83),0,(1,0,0),.12)
        N=14
        rim=[center+axis*1.05*math.cos(TAU*j/N)+fwd*.95*math.sin(TAU*j/N)for j in range(N)]
        inner=[center+axis*.77*math.cos(TAU*j/N)+fwd*.68*math.sin(TAU*j/N)-nrm*.13 for j in range(N)]
        outer=[center+axis*.85*math.cos(TAU*j/N)+fwd*.75*math.sin(TAU*j/N)-nrm*.35 for j in range(N)]
        inside_c=center-nrm*.27;outside_c=center-nrm*.52
        for j in range(N):
            k=(j+1)%N
            C.face([rim[j],rim[k],outer[k],outer[j]],0,bone,outside_c)
            C.tri([outer[j],outer[k],outside_c],2,bone,center+nrm*.5)
            C.face([rim[j],rim[k],inner[k],inner[j]],5,bone,inside_c)
            C.tri([inner[j],inner[k],inside_c],6,bone,outside_c)
            t=TAU*j/N
            # Teeth grow from the front and side lip, not behind hinge.
            if math.sin(t)>-.40:
                a=rim[j]-nrm*.015
                b=a+nrm*(.31+(j%3)*.045)-fwd*.06
                C.spike(a,b,.105,8,bone,6)
        for k in (-1,1):
            C.ell(center+axis*k*.68 - nrm*.31 + fwd*.08,(.16,.12,.13),7,bone,7,4)
    C.ell((0,.17,2.47),(.49,.41,.41),2,stem,10,5)
    return C

def guardian():
    C=Creature("JGGOLEM",[(102,113,105),(68,81,78),(145,145,122),(47,60,55),(42,175,148),(20,82,79),(196,157,74),(106,138,63),(33,43,38),(167,164,144),(71,108,64),(209,223,164)])
    r=C.root
    # Monumental squat stone humanoid, connected carved torso
    # with a massive shoulder silhouette and stylized jade crest.
    C.block((0,0,2.22),(.85,.54,.50),1,r,.28)
    C.block((0,-.02,3.10),(1.12,.61,.62),0,r,.30,paint=lambda l,j:2 if l==2 else 0)
    C.block((0,-.59,2.56),(.68,.15,.18),3,r,.26)
    C.block((0,-.72,2.57),(.29,.12,.22),6,r,.38)
    # Tiered carved diamond inset (a fictional temple glyph).
    for cc,w,h,y in [(5,.48,.48,-.64),(4,.30,.30,-.78),(6,.13,.13,-.88)]:
        q=[(0,y,3.18-h),(-w,y,3.18),(0,y,3.18+h),(w,y,3.18)]
        C.face(q,cc,r,(0,0,3.18),True,1)
    for k in (-1,1):
        leg=C.bone(f"leg{k}",(k*.48,0,1.97),(k*.60,0,.23),k*(TAU/4),(1,0,0),.36)
        C.block((k*.53,.01,1.46),(.42,.47,.56),0,leg,.24)
        C.block((k*.57,-.01,.77),(.38,.46,.38),1,leg,.25)
        C.block((k*.57,-.18,.27),(.53,.67,.26),2,leg,.32)
        C.block((k*.57,-.43,.71),(.28,.12,.18),7,leg,.3)
        arm=C.bone(f"arm{k}",(k*1.10,0,3.48),(k*1.50,-.04,1.80),-k*(TAU/4),(1,0,0),.43)
        C.block((k*1.17,.02,3.49),(.64,.66,.46),2,arm,.29)
        C.block((k*1.45,.04,2.90),(.42,.48,.47),0,arm,.27)
        C.block((k*1.57,-.02,2.22),(.51,.53,.45),1,arm,.24)
        C.block((k*1.60,-.10,1.69),(.45,.49,.31),2,arm,.24)
        C.block((k*1.58,-.53,2.25),(.28,.13,.31),5,arm,.30)
        C.block((k*1.58,-.64,2.25),(.16,.12,.19),4,arm,.35)
        # Moss in carved shoulder edge, irregular asym small stones.
        C.block((k*1.22,.03,3.92),(.47,.42,.15),7,arm,.38,angle=k*.08)
        for j in range(2):
            C.block((k*(1.29+.19*j),-.50,3.53+j*.10),(.15,.08,.08),10,arm,.35)
    head=C.bone("head",(0,0,3.58),(0,0,4.65),0,(0,0,1),.10)
    C.block((0,-.02,4.00),(.68,.50,.60),0,head,.25)
    C.block((0,-.52,3.72),(.52,.25,.25),2,head,.26)
    C.block((0,-.59,4.13),(.22,.27,.35),2,head,.38)
    for k in (-1,1):
        C.block((k*.36,-.51,4.16),(.26,.12,.20),8,head,.23)
        C.block((k*.36,-.63,4.17),(.17,.05,.085),4,head,.24)
        C.block((k*.39,-.53,4.39),(.33,.20,.12),2,head,.25)
        C.block((k*.64,-.05,4.04),(.20,.43,.36),1,head,.27)
        C.block((k*.69,-.24,4.05),(.13,.25,.21),6,head,.30)
    C.block((0,-.56,3.71),(.38,.14,.075),3,head,.28)
    # Thick stepped crown reads as a temple sentinel, not a stone
    # human reused from the Dwarf wall.
    C.block((0,.0,4.60),(.85,.58,.17),2,head,.22)
    C.block((0,.0,4.81),(.67,.51,.16),1,head,.24)
    C.block((0,.0,5.02),(.39,.39,.12),2,head,.35)
    C.block((0,-.51,4.77),(.28,.15,.25),5,head,.38)
    C.block((0,-.65,4.77),(.15,.09,.15),4,head,.38)
    for k in (-1,1):
        C.block((k*.62,.03,4.79),(.22,.39,.26),7,head,.28)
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
