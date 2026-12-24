#!/usr/bin/env python3
"""Shared Kenzorn native creature mesh/rig foundation, derived from approved jungle concept authoring. Visual only."""
from pathlib import Path
import argparse, math, hashlib, json
import numpy as np
from PIL import Image
import io
from sfpipe import ddd

SCALE=12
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
        cx=(idx%16)*16+8;cy=176+(idx//16)*16+8
        if p is not None:
            x,y,z=p
            height=4.5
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

class Sovereign(Creature):
    def tube_uv(self,points,radii,b,rect,n=12):
        pts=[V(p)for p in points];rings=[]
        for i,p in enumerate(pts):
            tangent=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)];u,v=basis(tangent);rad=radii[i]
            rings.append([p+rad*(math.cos(TAU*j/n)*u+math.sin(TAU*j/n)*v)for j in range(n)])
        x,y,w,h=rect
        def uv(j,i):return ((x+w*j/n)/256,(y+h*i/(len(rings)-1))/256)
        self.face(rings[0],0,b,pts[0]+normal(pts[1]-pts[0])*.2);self.face(rings[-1],1,b,pts[-1]-normal(pts[-1]-pts[-2])*.2)
        for i in range(len(rings)-1):
            ce=(pts[i]+pts[i+1])*.5
            for j in range(n):
                k=(j+1)%n;self.face_uv([rings[i][j],rings[i][k],rings[i+1][k],rings[i+1][j]],[uv(j,i),uv(j+1,i),uv(j+1,i+1),uv(j,i+1)],b,ce)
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
        # Independently painted 256 px palette atlas. Coat is warm antique
        # ochre with deep brown/charcoal rosettes and a pale belly. Face is
        # an actual contiguous UV painting on the front of the same skull.
        from PIL import ImageDraw
        P=Image.new("RGB",(256,256),(111,73,37))
        yy,xx=np.mgrid[0:128,0:144];theta=TAU*xx/143;top=np.cos(theta)
        gold=V((204,137,53));back=V((129,86,40));cream=V((237,207,146))
        w=np.clip((top+.14)/1.14,0,1)
        skin=gold[None,None,:]*(1-w[:,:,None])+back[None,None,:]*w[:,:,None]
        k=np.clip((-top-.32)/.68,0,1)
        skin=skin*(1-k[:,:,None])+cream[None,None,:]*k[:,:,None]
        skin=skin*(.94+.08*np.sin(yy/127*math.pi)+.025*np.cos(theta*5))[:,:,None]
        im=Image.fromarray(np.clip(skin,0,255).astype(np.uint8));d=ImageDraw.Draw(im)
        # Deliberately spaced jaguar rosettes with characteristic inner spot.
        marks=[(8,6,4,4),(26,8,5,4),(44,9,5,4),(61,13,5,5),
          (17,21,6,5),(36,24,6,6),(56,29,6,5),(7,34,4,5),
          (25,38,6,6),(45,41,6,5),(66,45,4,5),(11,52,5,6),
          (32,54,6,6),(53,55,6,5),(20,68,6,6),(40,69,6,6),
          (65,71,5,6),(7,78,4,5),(30,83,6,6),(52,84,6,5),
          (18,96,6,6),(40,98,5,6),(61,99,6,5),(6,112,4,5),
          (29,112,6,5),(48,114,5,5),(67,118,4,5),(15,124,4,3)]
        for j,(x,y,rx,ry) in enumerate(marks):
            for cx in (x,143-x):
                pts=[(cx+rx*math.cos(TAU*i/8)*(1+.15*math.sin(i*2.7+j)),y+ry*math.sin(TAU*i/8))for i in range(8)]
                d.polygon(pts,fill=(34,26,21))
                p2=[(cx+(px-cx)*.55,y+(py-y)*.52)for px,py in pts]
                d.polygon(p2,fill=(164,108,43))
                d.ellipse((cx-1.5,y-1.5,cx+1.5,y+1.5),fill=(43,34,26))
                d.polygon([pts[2],p2[2],p2[3],pts[3]],fill=(98,64,34))
        P.paste(im,(0,0))
        # The front atlas maps the actual x/z (not floating eye or mouth polygons).
        # Coordinates local to the 112x128 face: sweeping black tear stripes,
        # intense amber almond eyes, dark Wuff-style nose and painted muzzle.
        W,H=112,128;fy,fx=np.mgrid[0:H,0:W];nx=(fx-56)/56
        shade=np.clip((1-fy/127)*.77+(1-abs(nx))*.24,0,1)
        col=V((171,112,49))[None,None,:]+shade[:,:,None]*V((36,36,22))
        lower=np.clip((fy-66)/35,0,1)*np.clip(1-abs(nx)*.6,0,1)
        col=col*(1-lower[:,:,None])+V((210,175,119))[None,None,:]*lower[:,:,None]
        face=Image.fromarray(np.clip(col,0,255).astype(np.uint8));g=ImageDraw.Draw(face)
        dark=(20,17,16);char=(48,34,25);cream=(244,215,156);yellow=(255,195,51)
        # Dark eyebrow masks descend toward the nose; clean optic line.
        for side in (-1,1):
            def xy(p):return [(56+side*x,y)for x,y in p]
            g.polygon(xy([(8,41),(18,34),(38,32),(50,43),(43,53),(30,51),(14,54)]),fill=char)
            g.polygon(xy([(12,45),(22,39),(37,40),(44,45),(33,51),(20,51)]),fill=dark)
            g.polygon(xy([(16,45),(25,42),(37,43),(40,45),(32,48),(23,49)]),fill=yellow)
            g.ellipse((56+side*29-3.5,41,56+side*29+3.5,49),fill=(27,24,21))
            g.ellipse((56+side*28-1.5,42,56+side*28+1.5,44),fill=(255,239,179))
            # Strong tear stripe from corner and cheek spots characteristic of jaguar.
            g.polygon(xy([(10,47),(15,50),(13,62),(8,72),(4,70),(7,60)]),fill=dark)
            g.polygon(xy([(40,57),(49,52),(50,65),(44,75),(36,81),(30,77),(40,69)]),fill=char)
            g.ellipse((56+side*27-11,69,56+side*27+11,91),fill=cream)
            for i in range(3):
                x=56+side*(12+i*6);y=85+(i%2)*3
                g.ellipse((x-1.8,y-1.8,x+1.8,y+1.8),fill=dark)
            for x,y,r in [(24,17,4),(43,21,4),(43,88,3),(38,10,3)]:
                xx=56+side*x;g.ellipse((xx-r,y-r,xx+r,y+r),fill=char)
        g.polygon([(40,72),(48,68),(64,68),(72,72),(67,82),(56,87),(45,82)],fill=dark)
        g.polygon([(45,73),(50,70),(63,71),(68,74),(62,78),(50,78)],fill=(78,58,42))
        g.line([(56,84),(56,92)],fill=dark,width=3)
        g.line([(23,94),(37,98),(49,94),(56,92),(63,94),(75,98),(89,94)],fill=dark,width=4)
        # A slight visible ivory lip, painted, not a detached artificial grin.
        g.line([(41,101),(55,103),(70,101)],fill=(124,91,62),width=2)
        # Old healed brow scar, an unmistakable asymmetry without gore.
        g.polygon([(77,18),(82,16),(79,31),(73,40),(70,39),(76,29)],fill=(85,52,35))
        g.line([(80,19),(77,30),(72,38)],fill=(224,159,91),width=1)
        # Two tiny ivory fang tips, painted onto the sculpted lip, not separate models.
        g.polygon([(35,96),(42,96),(39,103)],fill=cream);g.polygon([(70,96),(77,96),(73,103)],fill=cream)
        P.paste(face,(144,0))
        # Legs, paws and tail get distinct painted bands/spot map; lower
        # swatches remain available for solid nose, ears, claws.
        alt=Image.new("RGB",(256,48),(192,126,49));g=ImageDraw.Draw(alt)
        for i in range(56):
            x=(i*37+11)%151;y=3+(i*19)%42;r=2+(i%3)
            g.ellipse((x-r,y-r,x+r,y+r),fill=(39,31,24))
            if i%3==0:g.ellipse((x-r*.5,y-r*.5,x+r*.5,y+r*.5),fill=(133,81,36))
        # Tail stripe atlas: wraps across circumference, dark last quarter.
        for y in range(0,48,8):g.rectangle((156,y,255,y+2),fill=(44,31,23))
        g.rectangle((156,37,255,47),fill=(35,27,25))
        P.paste(alt,(0,128))
        rgb=np.array(P)
        for i,c in enumerate(self.palette):
            for shade,f in enumerate((.85,1.,1.12)):
                j=i*3+shade;x=(j%16)*16;y=176+(j//16)*16
                yy,xx=np.mgrid[0:16,0:16];v=np.clip(V(c)[None,None,:]*f*(.9+.12*yy[:,:,None]/15),0,255)
                rgb[y:y+16,x:x+16]=v
        # Native source indexed PCX, no external texture.
        im=Image.fromarray(rgb).quantize(colors=256,method=Image.Quantize.MEDIANCUT)
        out=io.BytesIO();im.save(out,"PCX");return out.getvalue()

def sovereign():
    C=Sovereign("JSOVJAG",[(176,119,50),(71,49,32),(206,169,103),(225,199,149),
          (39,30,27),(231,184,79),(237,218,166),(129,85,41),(93,67,39),
          (233,215,173),(36,27,25),(111,77,44),(148,93,41),(211,177,121),
          (43,71,43),(81,146,76),(167,201,106),(82,58,29),(145,104,43),(203,163,77)])
    r=C.root
    # Native units: enormous but still nimble big cat, 9.0 body+tail,
    # 4.1 high; deep chest, narrower abdominal waist, round muscular haunch.
    prof=[(2.42,2.25,.16,.19),(2.10,2.30,1.10,.90),(1.25,2.42,1.28,1.00),
          (.35,2.52,1.03,.92),(-.36,2.58,1.05,1.00),(-1.17,2.68,1.43,1.20),
          (-1.95,2.68,1.36,1.18),(-2.38,2.70,.93,.87),(-2.52,2.72,.43,.50)]
    N=18;rows=[]
    for y,z,w,h in prof:rows.append([V((w*math.sin(TAU*j/N),y,z+h*math.cos(TAU*j/N)))for j in range(N)])
    C.face(rows[0],1,r,(0,2.25,2.22));C.face(rows[-1],0,r,(0,-2.4,2.7))
    for i in range(len(rows)-1):
        ce=(V((0,prof[i][0],prof[i][1]))+V((0,prof[i+1][0],prof[i+1][1])))*.5
        v0=(2+i/(len(rows)-1)*122)/256;v1=(2+(i+1)/(len(rows)-1)*122)/256
        for j in range(N):
            k=(j+1)%N;u0=(2+j/N*140)/256;u1=(2+(j+1)/N*140)/256
            C.face_uv([rows[i][j],rows[i][k],rows[i+1][k],rows[i+1][j]],[(u0,v0),(u1,v0),(u1,v1),(u0,v1)],r,ce)
    # Heavy, integrated feline skull, small ears, flat broad cheeks. A
    # forward face grid forms a genuine muzzle rather than painted sphere.
    head=C.bone("head",(0,-1.9,2.75),(0,-3.45,2.86),0,(0,0,1),.06)
    # z levels, width, center y, frontal extrusion
    lev=[(2.02,.25,-2.68,.22),(2.20,.57,-2.76,.62),(2.38,.88,-2.78,.86),
         (2.58,1.12,-2.76,1.08),(2.84,1.17,-2.78,.83),(3.10,1.10,-2.70,.66),
         (3.35,1.03,-2.62,.59),(3.61,.79,-2.55,.48),(3.76,.37,-2.48,.33)]
    R=20;H=[]
    for z,w,y,dep in lev:
        ring=[]
        for j in range(R):
            theta=TAU*j/R
            x=w*math.sin(theta)
            # flatter front plane, rounded back; muzzle naturally pushes forward
            f=math.cos(theta)
            y1=y-dep*(f**.65 if f>=0 else -abs(f)*.8)
            if f>0:
                y1-=.105*math.exp(-((abs(x)-.47)/.32)**2-((z-2.58)/.24)**2)*f
                y1-=.085*math.exp(-((abs(x)-.59)/.24)**2-((z-3.27)/.18)**2)*f
            ring.append(V((x,y1,z)))
        H.append(ring)
    def face_uv(q):
        # exact frontal planar mapping in x and z, UV face features permanently
        # attached to skeletal head; no eye/nose/mouth overlay geometry.
        return ((200+q[0]/1.22*54)/256,(2+(3.77-q[2])/1.77*123)/256)
    def fur_uv(j,i):
        return ((26+(j/R)*95)/256,(55+i/(len(lev)-1)*65)/256)
    for i in range(len(H)-1):
        for j in range(R):
            k=(j+1)%R;ps=[H[i][j],H[i][k],H[i+1][k],H[i+1][j]]
            if math.cos(TAU*(j+.5)/R)>.05:
                C.face_uv(ps,[face_uv(p)for p in ps],head,(0,-2.64,(lev[i][0]+lev[i+1][0])*.5))
            else:
                C.face_uv(ps,[fur_uv(j,i),fur_uv(j+1,i),fur_uv(j+1,i+1),fur_uv(j,i+1)],head,(0,-2.64,(lev[i][0]+lev[i+1][0])*.5))
    C.face(H[0],3,head,(0,-2.7,2.13));C.face(H[-1],0,head,(0,-2.5,3.65))
    for k in (-1,1):
        C.ell((k*.83,-2.44,3.72),(.35,.26,.38),8,head,12,5)
        # Inner ear included as dark model-native depression, not detached eye.
        C.ell((k*.84,-2.64,3.75),(.21,.065,.23),1,head,8,4)
        # Short feline cheeks and shoulder feathered tuft integrated with body.
        # Shoulder mass is part of the continuous torso, not a detached patch.
        # Thick snarling limbs taper to broad heavy paws with actual claws.
        fore=C.bone(f"foreleg{k}",(k*.94,-1.40,2.62),(k*.99,-1.80,.18),k*1.3,(1,0,0),.12)
        C.tube_uv([(k*.94,-1.48,2.50),(k*1.04,-1.40,1.84),(k*1.08,-1.62,1.03),(k*1.04,-1.79,.42)],
               [.57,.44,.31,.35],fore,(2,130,148,44),12)
        C.ell((k*1.06,-1.94,.30),(.48,.62,.29),1,fore,12,5)
        for j in range(4):C.spike((k*1.06+(j-1.5)*.19,-2.40,.20),(k*1.06+(j-1.5)*.19,-2.55,.105),.085,9,fore,6)
        hind=C.bone(f"hindleg{k}",(k*.91,1.45,2.41),(k*1.02,1.72,.2),-k*1.3,(1,0,0),.10)
        C.ell((k*.90,1.55,2.0),(.60,.76,.91),0,hind,12,5)
        C.tube_uv([(k*.98,1.37,1.95),(k*1.10,1.03,1.28),(k*1.10,1.81,.77),(k*1.05,1.56,.42)],
               [.59,.40,.28,.30],hind,(2,130,148,44),12)
        C.ell((k*1.04,1.39,.27),(.44,.57,.27),1,hind,12,5)
        for j in range(3):C.spike((k*1.04+(j-1)*.19,.96,.17),(k*1.04+(j-1)*.19,.84,.10),.067,9,hind,6)
    # Long, thick serpentine feline tail, dark tip, no ridiculous mane.
    tail=C.bone("tail",(0,2.25,2.45),(0,4.8,1.80),1.5,(0,0,1),.11)
    C.tube_uv([(0,2.28,2.48),(.08,3.03,2.24),(.44,3.78,1.80),(.94,4.43,1.68),
            (1.66,4.72,1.86),(2.08,4.49,2.18),(2.14,4.18,2.55)],
           [.34,.28,.23,.19,.15,.12,.055],tail,(156,130,96,44),12)
    # Distinctive ancient artifact worn around the neck: a dark twisted vine
    # collar with narrow ochre bronze trim and a single weathered jade talisman.
    # It belongs to the ruin setting rather than generic modern armour.
    loop=[]
    for j in range(25):
        t=TAU*j/24;loop.append((1.07*math.sin(t),-2.28+.12*math.cos(t),2.76+1.10*math.cos(t)))
    C.tube(loop,[.13]*len(loop),14,r,8)
    for j in (5,8,16,19):
        p=loop[j];C.ell(p,(.22,.15,.23),18,r,8,4)
    C.tube([(-.22,-2.39,1.81),(0,-2.48,1.62),(.22,-2.39,1.81)],[.075,.09,.075],18,r,7)
    C.block((0,-2.66,1.54),(.36,.16,.38),17,r,.34)
    C.block((0,-2.82,1.54),(.25,.08,.27),15,r,.35)
    C.block((0,-2.90,1.54),(.10,.035,.13),16,r,.32)
    # Short wild shaggy ruff: a jaguar fantasy boss, not a lion.
    # One closed sculpted low-poly mane shape follows the actual neck and
    # shoulders. Unequal angular tufts form a striking dark outline, but
    # remain behind the sculpted face and leave most spotted body uncovered.
    n=20;M=[]
    for row,(y,rx,rz,zc) in enumerate([(-2.55,1.02,.98,2.73),(-2.25,1.43,1.36,2.79),(-1.76,1.52,1.26,2.80),(-1.30,1.25,1.02,2.72)]):
        ring=[]
        for j in range(n):
            t=TAU*j/n;up=math.cos(t)
            # Short jagged tufts at temples/dorsal slope; slender throat and
            # solid smooth underside leave the ancient jade talisman exposed.
            amp=(.16+.12*max(0,up))*(1 if row in (1,2) else .25)
            bump=amp*((1 if j%2==0 else -.36)+.23*math.sin(j*2.4+row))
            ring.append(V(((rx+bump)*math.sin(t),y+.10*math.sin(j*2.2+row)*(1 if row in (1,2) else .3),zc+(rz+bump)*math.cos(t))))
        M.append(ring)
    for i in range(len(M)-1):
        for j in range(n):
            k=(j+1)%n;up=math.cos(TAU*(j+.5)/n)
            # Deep ochre hair mixed with muted charcoal; individual colored
            # tufts share one coherent dark hairy mass.
            col=8 if j%3==0 else (7 if up>.15 else 1)
            if i==0 and j%4==1:col=12
            C.face([M[i][j],M[i][k],M[i+1][k],M[i+1][j]],col,r,(0,-2.0,2.75))
    C.face(M[0],7,r,(0,-2.35,2.7));C.face(M[-1],7,r,(0,-1.50,2.7))
    # Increase boss scale ~16%, preserving posture and all bound joints.
    for i,v in enumerate(C.verts):C.verts[i]=tuple(round(q*1.16)for q in v)
    C.bones=[(n,a*1.16,b*1.16,p,axis,sw)for n,a,b,p,axis,sw in C.bones]
    return C

if __name__=="__main__":
    out=Path(__import__('sys').argv[1]);out.mkdir(parents=True,exist_ok=True)
    c=sovereign();m=c.build();raw=ddd.encode(m);tex=c.texture()
    (out/"JSOVJAG.DDD").write_bytes(raw);(out/"JSOVJAT.PCX").write_bytes(tex)
    print(json.dumps(dict(vertices=len(m.shapes[0].verts),triangles=m.shapes[0].triangles,bones=len(m.shapes[0].bone_ids),frames=len(m.frames),bounds=[(m.shapes[0].verts.min(0)*m.unit).tolist(),(m.shapes[0].verts.max(0)*m.unit).tolist()],sha=hashlib.sha256(raw).hexdigest(),texture=hashlib.sha256(tex).hexdigest())))
