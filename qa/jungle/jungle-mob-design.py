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
    def ui(self,col,shade,p=None):
        idx=col*3+shade
        assert 0<=idx<64,(self.name,col,shade)
        # Palette is mirrored vertically in the image; explicit UV mode uses the authored colour, independent of orientation.
        cx=(idx%16)*16+8;cy=(idx//16)*16+8
        if p is not None:
            x,y,z=p
            height={'JGFROG':2.0,'JGCENTI':1.5,'JGJAGUAR':2.5,'JGPLANT':3.8,'JGGOLEM':5.0}.get(self.name,4.)
            dx=5.5*math.tanh((x+.24*y)*.62)
            dy=5.5*(2*min(1.,max(0.,z/height))-1.)
            q=(int(round(cx+dx)),int(round(cy+dy)))
        else:q=(cx,cy)
        if q not in self.umap:self.umap[q]=len(self.uvs);self.uvs.append(q)
        return self.umap[q]
    def tri(self,p,col,b=0,center=None,detail=False,shade=None):
        p=[V(v)for v in p]
        n=np.cross(p[1]-p[0],p[2]-p[0])
        if np.linalg.norm(n)<.000004:return
        if center is not None and np.dot(n,(p[0]+p[1]+p[2])/3-V(center))<0:
            p[1],p[2]=p[2],p[1];n=-n
        if shade is None:
            brightness=np.dot(normal(n),normal((-.43,-.57,.83)))
            shade=0 if brightness<-.22 else (2 if brightness>.52 else 1)
        uv=[self.ui(col,shade,None if detail else q)for q in p];v=[self.vi(q,b)for q in p]
        if len(set(v))!=3:return
        self.layers[1 if detail else 0].append(tuple(zip(v,uv)))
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
        grain=.45*np.sin((xx+yy)*.31);paint=.80+.23*(yy/15)+.07*(1-xx/15)
        for i,c in enumerate(self.palette):
            for shade,f in enumerate((.87,1.,1.11)):
                j=i*3+shade;x=(j%16)*16;y=(j//16)*16
                rgb=np.clip(V(c)[None,None,:]*f*paint[:,:,None]+grain[:,:,None],0,255).astype(np.uint8)
                p[y:y+16,x:x+16]=rgb
                p[240-y:256-y,x:x+16]=rgb[::-1]
        img=Image.fromarray(p);b=io.BytesIO();img.save(b,"JPEG",quality=96,subsampling=0);return b.getvalue()


def face_uv_coord(p,xbound,zmin,zmax):
    x,z=float(p[0]),float(p[2])
    u=.5+.49*min(1.,max(0.,(x+xbound)/(2*xbound)))
    v=.255+.49*min(1.,max(0.,(zmax-z)/(zmax-zmin)))
    return (u,v)

def painted_face(top,mid,bottom,xbound,zmin,zmax,style):
    from PIL import ImageDraw
    N=128;yy,xx=np.mgrid[0:N,0:N];t=yy/(N-1)
    base=V(top)[None,None,:]*(1-t[:,:,None])+V(mid)[None,None,:]*t[:,:,None]
    k=np.clip((t-.55)/.45,0,1);base=base*(1-k[:,:,None])+V(bottom)[None,None,:]*k[:,:,None]
    light=.94+.085*(1-xx/(N-1))
    # Same longitudinal skin tones where front-projected face UV meets the
    # body/neck chart. Fade the face highlight smoothly at the cheeks, so
    # there is no visibly different pasted-on rectangle from the side.
    xf=(xx/(N-1)*2-1)*xbound
    zf=zmax-t*(zmax-zmin)
    if style=="frog":
        up=np.clip((zf-1.10)/.60,-1,1)
        w=np.clip((up+.38)/.93,0,1)
        skin=V((45,102,78))[None,None,:]*(1-w[:,:,None])+V((95,145,53))[None,None,:]*w[:,:,None]
        z=np.clip((-up-.31)/.55,0,1);skin=skin*(1-z[:,:,None])+V((180,177,111))[None,None,:]*z[:,:,None]
        skin=skin*(.90+.15*(.5+.5*up))[:,:,None]
        a=np.clip(1-(np.abs(xf)/1.03)**1.6,0,1)*.42
        base=skin*(1-a[:,:,None])+base*a[:,:,None]
    if style=="jaguar":
        up=np.clip((zf-1.65)/.54,-1,1);w=np.clip((up+.2)/1.1,0,1)
        skin=V((63,66,70))[None,None,:]*(1-w[:,:,None])+V((49,51,58))[None,None,:]*w[:,:,None]
        z=np.clip((-up-.3)/.7,0,1);skin=skin*(1-z[:,:,None])+V((95,91,83))[None,None,:]*z[:,:,None]
        a=np.clip(1-(np.abs(xf)/.68)**1.7,0,1)*.67
        base=skin*(1-a[:,:,None])+base*a[:,:,None]
    im=Image.fromarray(np.clip(base*light[:,:,None],0,255).astype(np.uint8));d=ImageDraw.Draw(im)
    def pix(x,z):return ((x+xbound)/(2*xbound)*(N-1),(zmax-z)/(zmax-zmin)*(N-1))
    def poly(points,col):d.polygon([pix(x,z)for x,z in points],fill=col)
    def line(points,col,width):d.line([pix(x,z)for x,z in points],fill=col,width=width,joint="curve")
    def oval(cx,cz,rx,rz,col):
        a=pix(cx-rx,cz+rz);b=pix(cx+rx,cz-rz);d.ellipse((a,b),fill=col)
    dark=(19,23,18) if style=="frog" else (21,22,23)
    cream=(230,223,177)
    if style=="frog":
        # Black painted angular brow + small white eye, on the same skin.
        for k in (-1,1):
            poly([(k*1.01,1.83),(k*.75,2.01),(k*.51,1.84),(k*.53,1.64),(k*.72,1.57),(k*.94,1.65)],dark)
            oval(k*.75,1.79,.155,.161,(211,164,55))
            oval(k*.74,1.79,.064,.103,(22,30,22))
            oval(k*.71,1.85,.034,.037,cream)
            # Thick painted upper lid follows the curved sculpt, not an added eye ball.
            poly([(k*.98,1.94),(k*.74,2.02),(k*.51,1.88),(k*.56,1.82),(k*.76,1.91),(k*.94,1.85)],dark)
            oval(k*.22,1.16,.055,.032,(40,58,38))
            oval(k*1.04,1.34,.075,.066,(171,132,58))
        line([(-.82,1.01),(-.52,.95),(0,.93),(.52,.95),(.82,1.01)],(31,43,30),5)
        line([(-.60,.89),(0,.88),(.60,.89)],(184,181,109),3)
    elif style=="centipede":
        for k in (-1,1):
            poly([(k*.73,1.09),(k*.49,1.11),(k*.32,.96),(k*.43,.81),(k*.64,.83),(k*.77,.96)],(23,24,18))
            oval(k*.55,.96,.098,.086,(198,147,58))
            oval(k*.55,.96,.049,.063,(20,24,18))
            oval(k*.52,.99,.036,.042,cream)
        line([(-.42,.67),(-.17,.61),(0,.59),(.17,.61),(.42,.67)],(52,32,25),4)
        poly([(-.40,.78),(0,.72),(.40,.78),(0,.82)],(106,56,31))
    elif style=="jaguar":
        # Wuff-like bold angular muzzle and eyebrows, paint follows actual skull.
        for k in (-1,1):
            poly([(k*.58,1.89),(k*.35,1.95),(k*.20,1.80),(k*.35,1.70),(k*.56,1.73)],(77,77,76))
            poly([(k*.58,1.91),(k*.34,1.94),(k*.22,1.78),(k*.35,1.70),(k*.56,1.73)],dark)
            poly([(k*.51,1.82),(k*.36,1.86),(k*.28,1.78),(k*.37,1.74),(k*.49,1.77)],(211,162,58))
            oval(k*.405,1.80,.034,.053,(16,19,20))
            oval(k*.385,1.82,.026,.031,cream)
            for j in range(3):oval(k*(.18+j*.065),1.47+.014*j,.020,.018,(32,34,34))
        # Deep black outline around blunt feline nose, white subtle highlight.
        poly([(-.19,1.66),(.19,1.66),(.15,1.55),(0,1.48),(-.15,1.55)],(10,12,14))
        poly([(-.12,1.63),(.12,1.63),(.09,1.57),(-.06,1.57)],(56,61,61))
        line([(-.32,1.43),(-.13,1.38),(0,1.43),(.13,1.38),(.32,1.43)],(16,18,21),4)
        poly([(-.25,1.42),(-.16,1.41),(-.21,1.31)],(221,211,173))
        poly([(.25,1.42),(.16,1.41),(.21,1.31)],(221,211,173))
    elif style=="guardian":
        # Strong black mask carved into the same stone plane. No glowing
        # detached gems or eye blocks; tiny pale pupils and engraved mouth.
        for k in (-1,1):
            poly([(k*.57,4.39),(k*.18,4.33),(k*.14,4.13),(k*.45,4.08),(k*.57,4.21)],(36,45,35))
            poly([(k*.49,4.27),(k*.25,4.26),(k*.23,4.15),(k*.43,4.13)],(104,155,116))
            oval(k*.34,4.21,.065,.065,(216,220,177))
        line([(-.31,3.89),(-.15,3.92),(0,3.91),(.15,3.92),(.31,3.89)],(42,50,39),5)
        line([(-.24,3.82),(.20,3.82)],(166,162,133),2)
    return im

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
        marks=[(19,14,10,7),(31,27,9,8),(17,39,9,7)]
        for x,y,rx,ry in marks:
            for xx0 in (x,N-x):
                d.polygon([(xx0-rx,y),(xx0-rx*.66,y-ry*.70),(xx0,y-ry),
                    (xx0+rx*.73,y-ry*.58),(xx0+rx,y+.13*ry),
                    (xx0+rx*.20,y+ry),(xx0-rx*.64,y+ry*.64)],fill=(54,100,51))
                d.polygon([(xx0-rx*.48,y),(xx0,y-ry*.67),(xx0+rx*.53,y),(xx0,y+ry*.65)],fill=(41,80,47))
        # Tiny yellow warning freckles where the dorsal sides
        # approach the large, attached poison glands.
        for x,y in ((43,19),(46,36),(213,19),(210,36)):
            d.ellipse((x-3,y-4,x+3,y+4),fill=(186,139,56))
        pal.paste(im.resize((128,128),Image.Resampling.LANCZOS),(0,64))
        pal.paste(painted_face((96,148,54),(69,120,67),(178,178,110),1.32,.48,2.15,'frog'),(128,64))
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
    N=20
    for i,(y,zc,rx,rz) in enumerate(profile):
        row=[]
        for j in range(N):
            theta=TAU*j/N
            # Bulging eye seat is part of the actual silhouette,
            # rather than two spheres sitting on the head.
            bump=({4:.20,5:.51,6:.37,7:.095}.get(i,0))*math.exp(-((abs(math.sin(theta))-.68)/.32)**2) if i in (4,5,6,7) and math.cos(theta)>.15 else 0
            row.append(V((rx*math.sin(theta),y,zc+rz*math.cos(theta)+bump)))
        rings.append(row)
    for i in range(len(rings)-1):
        center=(V((0,profile[i][0],profile[i][1]))+V((0,profile[i+1][0],profile[i+1][1])))*.5
        for j in range(N):
            k=(j+1)%N
            # Full-body skin UV; native row 64..192 only.
            u0=j/N;u1=(j+1)/N
            v0=.257+(i/(len(rings)-1))*.485;v1=.257+((i+1)/(len(rings)-1))*.485
            pp=[rings[i][j],rings[i][k],rings[i+1][k],rings[i+1][j]]
            if i>=5:
                C.face_uv(pp,[face_uv_coord(q,1.32,.48,2.15)for q in pp],r,center)
            else:
                C.face_uv(pp,[(u0*.5,v0),(u1*.5,v0),(u1*.5,v1),(u0*.5,v1)],r,center)
    C.face(rings[0],0,r,(0,1.3,.91))
    C.face_uv(rings[-1],[face_uv_coord(q,1.32,.48,2.15)for q in rings[-1]],r,(0,-1.40,1.06))
    # Eyes, mouth, nostrils and warning spots are now painted into the actual
    # surface. Only the subtle orbital rise in the continuous skull remains.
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

class PaintedCentipede(PoisonFrog):
    def texture(self):
        pal=Image.open(io.BytesIO(Creature.texture(self))).convert("RGB")
        N=256;H=128;yy,xx=np.mgrid[0:H,0:N]
        theta=TAU*xx/N;up=np.cos(theta)
        upper=V((174,105,55));flank=V((114,66,38));under=V((51,32,26))
        w=np.clip((up+.05)/.85,0,1)
        skin=flank[None,None,:]*(1-w[:,:,None])+upper[None,None,:]*w[:,:,None]
        w2=np.clip((-up-.16)/.80,0,1)
        skin=skin*(1-w2[:,:,None])+under[None,None,:]*w2[:,:,None]
        # Broad brush-like highlights over curved chitin; dark irregular
        # seams and a slightly darker dorsal ridge replace repeated flat slabs.
        seg=np.cos((yy+.5)*TAU/16+.22*np.sin(theta*3))
        longitudinal=.88+.14*seg+.05*np.sin(yy*.11+theta*2)
        crest=.08*np.exp(-((np.abs(np.sin(theta))-.52)/.34)**2)
        skin=np.clip(skin*(longitudinal+crest)[:,:,None],0,255).astype(np.uint8)
        from PIL import ImageDraw
        im=Image.fromarray(skin);d=ImageDraw.Draw(im)
        for k in range(8):
            y=8+k*16
            for x in (37+((k*5)%7),219-((k*3)%8)):
                d.line([(x-7,y-5),(x-2,y-7),(x+5,y-4)],fill=(194,125,65),width=2)
                d.line([(x-10,y+5),(x-2,y+6),(x+7,y+3)],fill=(87,48,32),width=2)
        pal.paste(im.resize((128,128),Image.Resampling.LANCZOS),(0,64))
        pal.paste(painted_face((157,97,47),(139,74,36),(70,40,28),.84,.38,1.27,'centipede'),(128,64))
        out=io.BytesIO();pal.save(out,"JPEG",quality=96,subsampling=0);return out.getvalue()

def centipede():
    C=PaintedCentipede("JGCENTI",[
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
                v0=.255+((i+l/(len(rings)-1))/8)*.49
                v1=.255+((i+(l+1)/(len(rings)-1))/8)*.49
                C.face_uv([rings[l][j],rings[l][jj],rings[l+1][jj],rings[l+1][j]],
                    [(j/N*.5,v0),((j+1)/N*.5,v0),((j+1)/N*.5,v1),(j/N*.5,v1)],b,ce)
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
    for dy,w,h in [(.34,.64,.31),(.14,.83,.47),(-.18,.78,.44),(-.43,.59,.35),(-.59,.38,.25)]:
        rings.append([V((w*math.sin(TAU*j/N),y+dy,z+(h if math.cos(TAU*j/N)>0 else .25)*math.cos(TAU*j/N)))for j in range(N)])
    C.face(rings[0],0,head,(0,y,z));C.face_uv(rings[-1][::-1],[face_uv_coord(q,.84,.38,1.27)for q in rings[-1][::-1]],head,(0,y,z))
    for l in range(len(rings)-1):
        for j in range(N):
            jj=(j+1)%N;up=math.cos(TAU*(j+.5)/N)
            col=2 if up>.5 and l in (1,2) else 1 if up>.0 else 3
            pp=[rings[l][j],rings[l][jj],rings[l+1][jj],rings[l+1][j]]
            if l>=1:C.face_uv(pp,[face_uv_coord(q,.84,.38,1.27)for q in pp],head,(0,y,z))
            else:C.face(pp,col,head,(0,y,z))
    for k in (-1,1):
        # The eye and mouth shapes are painted directly on the head UV.
        C.tube([(k*.38,-3.24,.68),(k*.58,-3.45,.57),(k*.57,-3.70,.48),(k*.24,-3.86,.53)],
          [.18,.15,.105,.028],4,head,7,paint=lambda j,l:5 if l==2 else (8 if l==1 else 7))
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
        marks=[(35,22,10,9),(59,34,9,7),(22,45,8,7),(43,61,12,9),
             (67,71,9,8),(28,83,9,10),(57,96,10,11),(33,108,8,7)]
        for x,y,rx,ry in marks:
            for cx in (x,N-x):
                pts=[(cx+rx*math.cos(TAU*i/7)*(1+.12*math.sin(i*2.1)),y+ry*math.sin(TAU*i/7))for i in range(7)]
                d.polygon(pts,fill=(38,41,45))
                d.polygon([(cx+(px-cx)*.53,y+(py-y)*.56) for px,py in pts],fill=(55,57,60))
                d.polygon([pts[2],pts[3],(cx,y)],fill=(60,62,66))
        pal.paste(im.resize((128,128),Image.Resampling.LANCZOS),(0,64))
        pal.paste(painted_face((56,58,63),(75,75,73),(111,104,93),.75,1.22,2.24,'jaguar'),(128,64))
        out=io.BytesIO();pal.save(out,"JPEG",quality=96,subsampling=0);return out.getvalue()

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
            C.face_uv([rows[i][j],rows[i][k],rows[i+1][k],rows[i+1][j]],[(u0*.5,v0),(u1*.5,v0),(u1*.5,v1),(u0*.5,v1)],r,ce)
    head=C.bone("head",(0,-1.13,1.60),(0,-2.04,1.66),0,(0,0,1),.12)
    # Broad, flat feline forehead, compact snout and square jaw.
    hp=[(-1.27,1.64,.40,.37),(-1.51,1.73,.59,.47),(-1.80,1.70,.64,.43),
        (-2.04,1.58,.52,.34),(-2.21,1.52,.43,.25),(-2.31,1.55,.22,.15),(-2.40,1.56,.175,.095)]
    skull=[]
    for i,(y,z,w,h) in enumerate(hp):
        row=[]
        for j in range(N):
            t=TAU*j/N;side=math.sin(t);up=math.cos(t)
            # Actual cheek musculature emerges continuously from the skull
            # near the lower jaw. No separate floating cheek or eye meshes.
            swell=({2:.055,3:.085,4:.070}.get(i,0))*math.exp(-((abs(side)-.83)/.25)**2) if up<.25 else 0.
            row.append(V((w*side+math.copysign(swell,side),y,z+h*up-.024*swell)))
        skull.append(row)
    C.face(skull[0],0,head,(0,-1.4,1.65));C.face(skull[-1][::-1],4,head,(0,-2.31,1.55))
    for i in range(len(skull)-1):
        for j in range(N):
            k=(j+1)%N;up=math.cos(TAU*(j+.5)/N)
            col=0 if up>.35 else 12 if up>-.10 else 2
            if i>=3 and up<.1:col=13
            pp=[skull[i][j],skull[i][k],skull[i+1][k],skull[i+1][j]]
            ce=(0,(hp[i][0]+hp[i+1][0])*.5,(hp[i][1]+hp[i+1][1])*.5)
            if i==len(skull)-2:C.face(pp,4,head,ce) # protruding black nose integral to skull
            elif i>=2:C.face_uv(pp,[face_uv_coord(q,.75,1.22,2.24)for q in pp],head,ce)
            else:C.face(pp,col,head,ce)
    for k in (-1,1):
        # Small rounded ears and painted inner ear patch, unlike big teddy lobes.
        C.ell((k*.435,-1.53,2.10),(.20,.145,.19),0,head,9,4)
        C.ell((k*.44,-1.65,2.11),(.125,.049,.115),7,head,7,3,detail=True)
    # The eyes, brows, whisker points, mouth and fangs are painted on the skull;
    # only the continuous muzzle geometry is raised, with a bold black nose.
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

class PaintedPlant(PoisonFrog):
    def texture(self):
        pal=Image.open(io.BytesIO(Creature.texture(self))).convert("RGB")
        N=128;yy,xx=np.mgrid[0:N,0:N];u=(xx-63.5)/63.5;v=(yy-63.5)/63.5
        r=np.clip(np.sqrt(u*u+v*v),0,1)
        # Smooth, dark red/purple mouth cavity hand-painted into the skin; no
        # fan-like per-triangle patches. Rim has warmer, desaturated pink tone.
        dark=V((37,18,26));light=V((143,75,91));t=np.clip(r**1.55+.10*(v+.2),0,1)
        mouth=dark[None,None,:]*(1-t[:,:,None])+light[None,None,:]*t[:,:,None]
        mouth=Image.fromarray(np.clip(mouth,0,255).astype(np.uint8))
        top=V((115,148,67));edge=V((41,82,41));l=np.clip(.30+.68*r+.10*u,0,1)
        leaf=top[None,None,:]*(1-l[:,:,None])+edge[None,None,:]*l[:,:,None]
        from PIL import ImageDraw
        leaf=Image.fromarray(np.clip(leaf,0,255).astype(np.uint8));d=ImageDraw.Draw(leaf)
        # Painted branching central vein, bold tapered leaves instead of
        # textureless green plastic triangles.
        d.line([(64,10),(63,37),(65,65),(64,96),(63,118)],fill=(39,78,37),width=3)
        d.line([(66,18),(66,64),(66,104)],fill=(155,169,84),width=2)
        for y in (35,53,72,92):
            d.line([(64,y),(44,y+11),(25,y+15)],fill=(58,103,44),width=3)
            d.line([(64,y),(84,y+10),(103,y+16)],fill=(58,103,44),width=3)
        pal.paste(mouth,(0,64));pal.paste(leaf,(128,64))
        out=io.BytesIO();pal.save(out,"JPEG",quality=96,subsampling=0);return out.getvalue()

def plant():
    C=PaintedPlant("JGPLANT",[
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
        def uv(t,radius,outer=False):
            return ((.75 if outer else .25)+radius*.225*math.sin(t),.5+radius*.225*math.cos(t))
        for j in range(N):
            k=(j+1)%N;t=TAU*j/N;tt=TAU*k/N
            # Actual continuous painted leaf and cup textures over the native lobe.
            C.face_uv([rim[j],rim[k],outer[k],outer[j]],
                [uv(t,1,True),uv(tt,1,True),uv(tt,.78,True),uv(t,.78,True)],bone,center)
            C.tri_uv([outer[j],outer[k],oc],[uv(t,.78,True),uv(tt,.78,True),(.75,.50)],bone,center)
            C.face_uv([rim[j],rim[k],inner[k],inner[j]],
                [uv(t,1),uv(tt,1),uv(tt,.80),uv(t,.80)],bone,ic)
            C.tri_uv([inner[j],inner[k],ic],[uv(t,.80),uv(tt,.80),(.25,.50)],bone,oc)
            if math.cos(t)>-.48 and (j%2==0 or abs(math.cos(t))>.72):
                # Tapered, slightly curved plant cilia, not giant detached fangs.
                a=rim[j]-inward*.005
                b=a+inward*(.24+.072*(j%3))-fwd*.046
                C.tube([a,(a+b)*.5+inward*.015,b],[.061,.036,.009],8,bone,6)
        # Carved dark longitudinal lip, native bold cartoon borders around
        # the real lobe silhouette rather than an extra ring of solid teeth.
    return C

class PaintedGuardian(PoisonFrog):
    def texture(self):
        pal=Image.open(io.BytesIO(Creature.texture(self))).convert("RGB")
        N=256;H=128;yy,xx=np.mgrid[0:H,0:N]
        top=V((145,144,119));bottom=V((68,81,69))
        t=np.clip(yy/(H-1),0,1);stone=top[None,None,:]*(1-t[:,:,None])+bottom[None,None,:]*t[:,:,None]
        broad=.93+.10*np.sin(xx/256*TAU*2+.4)+.035*np.cos(xx/256*TAU*5)
        stone=np.clip(stone*broad[:,:,None],0,255).astype(np.uint8)
        from PIL import ImageDraw
        im=Image.fromarray(stone);d=ImageDraw.Draw(im)
        # Broad illustrated fissures and chips rather than microphoto texture.
        for pts in [[(18,13),(24,33),(17,49),(33,69),(31,94)],
                    [(74,20),(61,43),(73,55),(64,83),(80,102)],
                    [(138,12),(151,32),(143,48),(158,75),(148,104)],
                    [(204,27),(195,48),(215,65),(207,89),(223,110)]]:
            d.line(pts,fill=(44,55,47),width=3)
            d.line([(x+3,y+1)for x,y in pts],fill=(150,148,123),width=1)
        d.line([(17,49),(5,60),(0,61)],fill=(51,62,51),width=2)
        d.line([(143,48),(126,55),(118,73)],fill=(45,57,48),width=2)
        d.polygon([(0,0),(47,0),(38,12),(24,17),(15,27),(0,22)],fill=(86,113,61))
        d.polygon([(88,0),(119,0),(125,14),(108,8),(95,22),(81,19)],fill=(98,124,69))
        d.polygon([(179,0),(222,0),(215,16),(198,12),(187,27),(174,14)],fill=(85,112,60))
        # Painted wear marks with one lighter edge on the upper planes.
        for x,y in [(43,22),(89,45),(128,70),(174,43),(237,54)]:
            d.polygon([(x-7,y),(x+10,y-4),(x+6,y+3),(x-4,y+5)],fill=(153,148,122))
        pal.paste(im.resize((128,128),Image.Resampling.LANCZOS),(0,64))
        pal.paste(painted_face((144,141,117),(121,122,99),(91,97,78),.74,3.51,4.71,'guardian'),(128,64))
        out=io.BytesIO();pal.save(out,"JPEG",quality=96,subsampling=0);return out.getvalue()

def guardian():
    C=PaintedGuardian("JGGOLEM",[
      (103,112,98),(75,84,73),(144,141,114),(47,59,50),
      (66,129,105),(37,77,65),(170,144,85),(89,118,61),
      (38,47,38),(173,162,133),(71,97,58),(201,190,153),
      (119,117,92),(126,147,91)])
    r=C.root
    # Carved irregular stone masses. Each octagonal section has varying
    # edge cuts and tapered shoulders: rock sculpture, not modular armor.
    def stone(c,radius,bone,seed,col,incline=0,taper=1.0,face=False):
        c=V(c);rx,ry,rz=radius
        footprint=[(-.72,-1),( .64,-1),(1,-.69),(1,.65),(.69,1),(-.64,1),(-1,.70),(-1,-.65)]
        levels=[(-1.,.77),(-.70,.95),(-.16,1.0),(.18,.98),(.44,1.0),(.62,1.0),(1.,.74)] if face else [(-1.,.77),(-.70,.95),(.62,1.0),(1.,.74)]
        rings=[]
        for l,(z,f) in enumerate(levels):
            row=[]
            for j,(x,y) in enumerate(footprint):
                # Small deterministic chiselled irregularities, not noisy micro-facets.
                g=1+.055*math.sin(seed*2.4+j*1.7+l*.7)
                zz=rz*z+(rz*.048*math.sin(seed+j*2.0))*(1 if l in (0,3) else .5)
                xx=x*rx*f*g*(1+(taper-1)*(z+1)*.5)
                yy=y*ry*f*(1+.025*math.cos(seed+j))
                if face and y<-.50 and l in (3,4):yy+=.065*(1-abs(x)*.25) # carved eye recess
                row.append(c+rot((xx,yy,zz),(0,1,0),incline))
            rings.append(row)
        C.face(rings[0][::-1],1,bone,c)
        C.face(rings[-1],2,bone,c)
        for l in range(len(rings)-1):
            for j in range(8):
                k=(j+1)%8
                cc=2 if l==2 and j in (0,1,2,7) else 1 if l==0 or j in (3,4,5) else col
                phase=int(seed*3)%8
                u0=((j+phase)%8)/8;u1=u0+.125
                v0=.255+l*.49/(len(rings)-1);v1=.255+(l+1)*.49/(len(rings)-1)
                pp=[rings[l][j],rings[l][k],rings[l+1][k],rings[l+1][j]]
                if face and j in (0,1,7):
                    C.face_uv(pp,[face_uv_coord(q,.74,3.51,4.71)for q in pp],bone,c)
                else:
                    C.face_uv(pp,[(u0*.5,v0),(u1*.5,v0),(u1*.5,v1),(u0*.5,v1)],bone,c)
        return rings
    # Single massive carved chest, narrower waist and temple guardian posture.
    stone((0,0,3.04),(1.01,.60,.77),r,2.2,0,taper=1.18)
    stone((0,.01,2.13),(.74,.53,.42),r,3.7,1,taper=1.04)
    # Inlaid worn jade glyph, one emblem, not luminous armor plates.
    for cc,w,h,y in [(3,.40,.44,-.62),(5,.29,.32,-.645),(4,.18,.20,-.662)]:
        C.face([(0,y,3.12-h),(-w,y,3.12),(0,y,3.12+h),(w,y,3.12)],cc,r,(0,0,3.12),True,1)
    # Shallow painted cracks across selected frontal surfaces. Subtle dark
    # lines are laid on the stone face, not cut-up detached cubes.
    for k in (-1,1):
        leg=C.bone(f"leg{k}",(k*.45,.01,1.96),(k*.59,-.03,.22),k*(TAU/4),(1,0,0),.34)
        stone((k*.51,.02,1.49),(.38,.45,.57),leg,4.4+k,0,incline=k*.05,taper=.96)
        stone((k*.57,.01,.78),(.36,.43,.41),leg,5.1+k,1,incline=-k*.05,taper=1.05)
        stone((k*.57,-.13,.26),(.48,.60,.25),leg,6.2+k,2,incline=0,taper=.88)
        arm=C.bone(f"arm{k}",(k*1.02,0,3.43),(k*1.49,-.03,1.64),-k*(TAU/4),(1,0,0),.38)
        # Slightly asymmetrical rock shoulders and two sizable limb stones.
        stone((k*1.18,.015,3.44),(.55+.045*k,.60,.43),arm,7.2+k,0,incline=k*.10,taper=.92)
        stone((k*1.43,.04,2.85),(.35,.43,.52),arm,8.8+k,1,incline=-k*.06,taper=.94)
        stone((k*1.52,-.02,2.13),(.43,.48,.52),arm,9.6+k,0,incline=k*.07,taper=1.15)
        stone((k*1.54,-.08,1.57),(.39,.43,.32),arm,10.2+k,2,incline=-k*.06,taper=.92)
    head=C.bone("head",(0,0,3.62),(0,-.02,4.62),0,(0,0,1),.10)
    stone((0,-.01,4.12),(.66,.48,.57),head,12.1,0,incline=.02,taper=.95,face=True)
    # An ancient mask carved in the same stone: heavy brow, angular nose,
    # narrow recessed eyes and squared mouth. No bright helmet electronics.
    C.block((0,-.50,4.43),(.62,.18,.13),2,head,.31)
    C.block((0,-.52,4.11),(.22,.23,.28),2,head,.36)
    # Dark eye sockets and mouth line are painted on the true front stone.
    # The nose and brow remain carved structural stone, not floating eyes.
    for k in (-1,1):
        C.block((k*.48,-.44,3.94),(.18,.16,.17),12,head,.30)
    # Single chipped, stepped stone crest with moss accent, no layered crown.
    stone((0,.015,4.77),(.72,.50,.15),head,13.9,2,incline=.03,taper=.9)
    
    C.face([(-.23,-.49,4.53),(0,-.527,4.70),(.23,-.49,4.53),(0,-.53,4.45)],3,head,(0,0,4.55),True,1)
    # Real large mob, not enlarged camera. Scale every vertex and bone
    # before native DDD frame encoding; keep original ground contact plane.
    factor=1.50
    zmin=min(v[2]for v in C.verts)
    C.verts=[(int(round(x*factor)),int(round(y*factor)),int(round((z-zmin)*factor)))for x,y,z in C.verts]
    offset=V((0,0,-zmin*UNIT*factor))
    C.bones=[(name,a*factor+offset,b*factor+offset,phase,axis,swing)for name,a,b,phase,axis,swing in C.bones]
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
