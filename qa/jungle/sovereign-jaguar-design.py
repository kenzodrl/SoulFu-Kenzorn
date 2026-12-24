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
                    if name not in ("body","jaw"):ang=.035*math.sin(t+phase)
                elif action==2:
                    bob=0.;ang=.48 if name=="jaw" else 0.
                else:bob=0.
                if name=="body" and self.style=="rooted":bob=0
                b=a+rot(b-a,axis,ang)
                a+=V((0,0,bob));b+=V((0,0,bob))
                axisv=normal(b-a);ref=V((0,-1,0))
                if abs(np.dot(axisv,ref))>.9:ref=V((0,0,1))
                if name=="jaw":ref=rot((0,0,1),axis,ang)
                f=normal(ref-axisv*np.dot(axisv,ref))
                joints.extend([a,b]);fronts.append(np.rint(f*32767).astype(np.int16))
            return ddd.Frame(action,0,0,np.zeros(2,np.int16),np.asarray(fronts,np.int16),np.rint(np.asarray(joints)/UNIT).astype(np.int16),[(0,None)]*4)
        frames=[frame(0,0)]+[frame(1,TAU*k/6)for k in range(6)]+[frame(2,0)]
        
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
        pts=[V(p)for p in points];rings=[];previous_u=None
        for i,p in enumerate(pts):
            tangent=normal(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)])
            # Minimal-turn transported frame: a change of bone angle must
            # not flip the ring by 90/180 degrees (old knee self-intersection).
            if previous_u is None:u,v=basis(tangent)
            else:
                u=normal(previous_u-tangent*np.dot(previous_u,tangent))
                if np.linalg.norm(u)<.2:u,v=basis(tangent)
                else:v=normal(np.cross(tangent,u))
            previous_u=u;rad=radii[i]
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
        # Right half is the lighter shoulder/hair texture on the original
        # Wuff layer-1 faces: same rosettes, brighter ochre brushwork.
        hair=np.array(im.crop((72,0,144,128)),float)
        hair=np.clip(hair*V((1.10,1.09,1.08))[None,None,:]+V((4,4,2))[None,None,:],0,255).astype(np.uint8)
        im.paste(Image.fromarray(hair),(72,0));P.paste(im,(0,0))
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
        # Eyes painted on the sculpted brow, narrow but unmistakably feline;
        # no thick mask from eye to chin. Separate spot clusters, amber pupils,
        # creamy pads and dark mouth follow the short real muzzle.
        for side in (-1,1):
            def xy(p):return [(56+side*x,y)for x,y in p]
            # Golden upper lids with a strongly defined black slanted rim.
            g.polygon(xy([(11,42),(20,36),(35,35),(44,41),(38,51),(24,52),(15,48)]),fill=char)
            g.polygon(xy([(13,44),(24,39),(38,40),(43,43),(37,49),(24,50),(15,47)]),fill=dark)
            g.polygon(xy([(17,44),(25,41),(36,42),(39,44),(33,47),(25,48)]),fill=yellow)
            g.ellipse((56+side*29-3.3,40,56+side*29+3.3,49),fill=(25,22,19))
            g.ellipse((56+side*28-1.3,42,56+side*28+1.3,44),fill=(255,239,179))
            # Short tear-duct mark and small dots, not cheetah-like black stripes.
            g.polygon(xy([(11,48),(17,49),(15,56),(10,59),(8,55)]),fill=dark)
            for x,y,r in [(23,17,3.7),(37,20,4),(49,29,3.4),(48,57,3.4),(43,64,4),
                          (37,72,3),(15,28,2.5),(47,82,3.3),(33,11,3.1)]:
                xx=56+side*x;g.ellipse((xx-r,y-r,xx+r,y+r),fill=char)
            # White muzzle pads are painted on broad actual projecting cheeks.
            g.polygon(xy([(4,76),(13,68),(27,70),(39,81),(36,92),(23,96),(10,92),(5,86)]),fill=cream)
            for i in range(4):
                x=56+side*(11+i*6);y=84+(i%2)*4
                g.ellipse((x-1.6,y-1.6,x+1.6,y+1.6),fill=dark)
        # The foremost rings are already dark nose geometry; only the little
        # central philtrum and short mouth seam remain painted on the skin.
        
        g.line([(56,86),(56,94)],fill=(98,65,43),width=1)
        g.line([(42,95),(56,95),(70,95)],fill=(92,61,40),width=1)
        g.line([(42,103),(56,105),(70,103)],fill=(139,102,62),width=2)
        # Fine scar on only one brow, and two very small painted ivory tips.
        g.polygon([(77,19),(81,18),(78,30),(73,37),(71,36),(76,28)],fill=(99,66,38))
        g.line([(80,20),(77,30),(73,36)],fill=(225,154,81),width=1)
        
        P.paste(face,(144,0))
        # Legs, paws and tail get distinct painted bands/spot map; lower
        # swatches remain available for solid nose, ears, claws.
        alt=Image.new("RGB",(256,48),(192,126,49));g=ImageDraw.Draw(alt)
        for i in range(30):
            x=(i*37+11)%151;y=3+(i*19)%42;r=3+(i%3);h=1+(i%2)*.28
            g.ellipse((x-r,y-h,x+r,y+h),fill=(39,31,24))
            if i%4==0:g.ellipse((x-r*.48,y-h*.3,x+r*.48,y+h*.3),fill=(133,81,36))
        # Tail stripe atlas: wraps across circumference, dark last quarter.
        for y in range(0,48,8):g.rectangle((156,y,255,y+2),fill=(44,31,23))
        g.rectangle((156,37,255,47),fill=(35,27,25))
        P.paste(alt,(0,128))
        # Fine tapered brushwork along the short mane shell, broad dark coat
        # and warm brush highlights, not a rigid single brown band.
        fur=Image.new("RGB",(256,16),(119,77,37));g=ImageDraw.Draw(fur)
        for i in range(37):
            x=(i*19)%256;g.polygon([(x,1),(x+3,6),(x+7,15),(x+4,11),(x-1,5)],fill=(80,53,30))
            if i%3==0:g.line([(x+3,1),(x+5,7),(x+8,13)],fill=(151,104,49),width=1)
        P.paste(fur,(0,240))
        rgb=np.array(P)
        for i,c in enumerate(self.palette):
            for shade,f in enumerate((.85,1.,1.12)):
                j=i*3+shade;x=(j%16)*16;y=176+(j//16)*16
                yy,xx=np.mgrid[0:16,0:16];v=np.clip(V(c)[None,None,:]*f*(.9+.12*yy[:,:,None]/15),0,255)
                rgb[y:y+16,x:x+16]=v
        # Native source indexed PCX, no external texture.
        im=Image.fromarray(rgb).quantize(colors=256,method=Image.Quantize.MEDIANCUT)
        out=io.BytesIO();im.save(out,"PCX");return out.getvalue()

def sovereign(variant='B',headstyle='A',bodyshape='B',wuff_dir=Path('datadir')):
    C=Sovereign("JSOVJAG",[(176,119,50),(71,49,32),(206,169,103),(225,199,149),
          (39,30,27),(231,184,79),(237,218,166),(129,85,41),(93,67,39),
          (233,215,173),(36,27,25),(111,77,44),(148,93,41),(211,177,121),
          (43,71,43),(81,146,76),(167,201,106),(82,58,29),(145,104,43),(203,163,77)])
    r=C.root
    # The actual original Wuff body skin is transplanted below, after the
    # Jaguar head bone is allocated; no lofted circular torso.
    # A true feline skull lofted in sagittal cross sections. The rounded
    # forehead, brow/cheekbones, paired muzzle pads and lower jaw are one
    # coherent skin; eyes and expression are painted on the actual surface.
    head=C.bone("head",(0,-2.35,2.72),(0,-3.58,2.68),0,(0,0,1),.035)
    # Profile A: heavy broad jaguar muzzle, short forward projection.
    # Profile B: more raised brow, subtly fuller jaw and shorter nose.
    hp=[(-2.42,2.73,.68,.62),(-2.64,2.80,.95,.79),(-2.91,2.81,1.08,.82),
        (-3.15,2.77,1.12,.76),(-3.35,2.68,.99,.64),(-3.51,2.59,.81,.48),
        (-3.65,2.58,.61,.36),(-3.74,2.66,.31,.23),(-3.81,2.67,.24,.15)]
    if headstyle=='B':
        hp=[(-2.42,2.73,.68,.62),(-2.64,2.84,.98,.82),(-2.91,2.84,1.12,.84),
            (-3.13,2.79,1.15,.78),(-3.31,2.69,1.05,.67),(-3.46,2.60,.87,.49),
            (-3.59,2.57,.65,.38),(-3.66,2.66,.33,.23),(-3.72,2.67,.25,.15)]
    R=24;H=[]
    for i,(y,z,w,h) in enumerate(hp):
        ring=[]
        for j in range(R):
            t=TAU*j/R;side=math.sin(t);up=math.cos(t);x=w*side
            if i>=len(hp)-2:x*=.95-.07*max(0.,-up)
            # Jaguar is a wide, heavily muscled cat, with distinct whisker
            # pads; upper cheeks/forehead sloping down into a short muzzle.
            if i in (3,4,5,6) and up<.40:
                swell={3:.07,4:.13,5:.16,6:.10}[i]*math.exp(-((abs(side)-.73)/.37)**2)
                x+=math.copysign(swell,side)
            yy=y
            if i in (4,5,6) and -.65<up<.30:
                yy-=.10*math.exp(-((abs(side)-.72)/.34)**2)
            zz=z+h*up
            # Only the rear underside of the cranium overlaps the Wuff neck.
            # Raise this local bulge so the throat transitions smoothly;
            # cheeks, muzzle, brow and all visible face rings stay exact.
            if i in (0,1) and up<0:
                zz+=.23*(-up);x*=1-.075*(-up)
            if i in (4,5,6) and up<-.30:zz-=.05*(1-abs(side))
            # Upper muzzle and cranial shell end over an actual separate
            # lower jaw piece, with a small real oral clearance.
            if i>=3 and up<-.12:
                bottom=2.37+.045*(i-3)
                if zz<bottom:zz=bottom+.025*(up+1)
            if i in (2,3) and up>.25:
                zz+=.055*math.exp(-((abs(side)-.55)/.30)**2)
            ring.append(V((x,yy,zz)))
        H.append(ring)
    def face_uv(q):
        return ((200+q[0]/1.20*53)/256,(2+(3.69-q[2])/1.62*123)/256)
    def fur_uv(j,i):
        return ((12+(j/R)*121)/256,(30+i/(len(hp)-1)*87)/256)
    C.face(H[0],0,head,(0,-2.55,2.75));C.face(H[-1][::-1],3,head,(0,hp[-2][0],2.66))
    for i in range(len(H)-1):
        for j in range(R):
            k=(j+1)%R;ps=[H[i][j],H[i][k],H[i+1][k],H[i+1][j]]
            ce=(0,(hp[i][0]+hp[i+1][0])*.5,(hp[i][1]+hp[i+1][1])*.5)
            if i>=3 and math.cos(TAU*(j+.5)/R)<-.70:
                C.face(ps,10,head,ce)
            elif i==len(H)-2:
                C.face(ps,3,head,ce)
            elif i>=2:
                C.face_uv(ps,[face_uv(p)for p in ps],head,ce)
            else:
                C.face_uv(ps,[fur_uv(j,i),fur_uv(j+1,i),fur_uv(j+1,i+1),fur_uv(j,i+1)],head,ce)
    # Genuine isolated native Wuff nose mesh: extract its seven original
    # layer-1 vertices and ten triangles, retain connectivity, adapt
    # width/depth/height to short feline snout with a dark matte finish.
    wn=ddd.decode((wuff_dir/'WUFFNOSE.DDD').read_bytes(),'WUFFNOSE')
    W=wn.shapes[0];nt=W.layers[1].tris[:,:,0];nids=sorted(set(int(i) for i in nt.ravel()))
    assert len(nids)==7 and len(nt)==10
    np0=W.verts[nids].astype(float)*wn.unit;lo=np0.min(0);hi=np0.max(0)
    nose={}
    for i,v in zip(nids,np0):
        t=(v-lo)/(hi-lo)
        nose[i]=V(((t[0]-.5)*.59,-3.62-t[1]*.42,2.62+t[2]*.23))
    for k,coords in enumerate(nt):
        C.tri([nose[int(i)] for i in coords],4,head,(0,-3.86,2.73),False,2 if k==0 else None)
    # Two discreet actual upper fangs at the corners of the new oral seam.
    for k in (-1,1):
        C.spike((k*.53,-3.48,2.47),(k*.51,-3.50,2.40),.037,9,head,6)
    for k in (-1,1):
        # Modest rounded cat ears at the rear of the crown, not bear-like
        # huge circles. Native dark inset gives each real outer rim.
        C.ell((k*.78,-2.76,3.55),(.30,.25,.30),8,head,12,5)
        C.ell((k*.79,-2.96,3.57),(.185,.064,.18),1,head,10,4)
    # AUTHENTIC WUFFBODY native standing geometry, derived from sfpreview's
    # exact posed vertices and original skin/hair topology. Keep native
    # shoulder high / rear low / curved belly / actual limb mass connectivity.
    wb0=ddd.decode((wuff_dir/'WUFFBODY.DDD').read_bytes(),'WUFFBODY')
    wa0=ddd.decode((wuff_dir/'WUFFANIM.DDD').read_bytes(),'WUFFANIM')
    original=wb0.shapes[0]
    posed=json.loads(Path('qa/jungle/wuff-native-pose.json').read_text())
    assert posed['source_sha256']==hashlib.sha256((wuff_dir/'WUFFBODY.DDD').read_bytes()).hexdigest()
    P=np.asarray(posed['vertices'],float);assert len(P)==len(original.verts)==285
    # Collapse the old pointed Wuff ears (not the cernelha/mane) into the
    # connected neck surface, because feline rounded ears belong to the head.
    for i in range(249,259):
        P[i][2]-=.38;P[i][0]*=.88;P[i][1]-=.045
    wf=wa0.frames[posed['frame']].joints.astype(float)*wa0.unit
    # Two body shape studies preserve the same source triangles. B is a
    # slightly more compact Wuff-like chest, A a longer feline adaptation.
    X,Y,Z=(1.20,1.48,1.12) if bodyshape=='A' else (1.26,1.42,1.15)
    def bodymap(v):return V((-v[0]*X,-v[1]*Y,v[2]*Z))
    # New visual rig maps Wuff's four actual loaded limb chains to a single
    # corresponding bone each. Shared vertex choice is deterministic.
    fore_l=C.bone('foreleg-1',bodymap(wf[8]),bodymap(wf[2]),-1,(1,0,0),.03)
    hind_l=C.bone('hindleg-1',bodymap(wf[14]),bodymap(wf[28]),1,(1,0,0),.03)
    fore_r=C.bone('foreleg1',bodymap(wf[9]),bodymap(wf[3]),1,(1,0,0),.03)
    hind_r=C.bone('hindleg1',bodymap(wf[15]),bodymap(wf[29]),-1,(1,0,0),.03)
    def mapbone(k):
        if 10<=k<=12:return fore_l
        if 13<=k<=15:return fore_r
        if 16<=k<=18:return hind_l
        if 19<=k<=21:return hind_r
        return r
    source_faces=0;clipped_faces=0;cut=[]
    cutoff=1.82
    def vertex_bone(i):
        a,b=map(int,original.binds[i]);A,B=mapbone(a),mapbone(b)
        if A==B:return A
        if r in (A,B):return r if P[i][2]>1.8 else max(A,B)
        return A
    def addtri(records,layer):
        q=[bodymap(v[0])for v in records];inds=[C.vi(p,b)for p,(_,b) in zip(q,records)]
        if len(set(inds))<3:return
        n=np.cross(q[1]-q[0],q[2]-q[0])
        if np.linalg.norm(n)<.000004:return
        if True:
            # Native torso and original lighter shoulder skin both use a
            # contour-following coat map; distinct right-hand atlas for mane.
            allleg=all(b!=r and b==records[0][1] for _,b in records)
            u=[]
            for p,b in records:
                x,y,z=p
                if allleg and layer==0:
                    centerx=.77 if x>=0 else -.77
                    theta=math.atan2(abs(x-centerx),max(.08,z)) 
                    uv=((2+theta/(math.pi/2)*148)/256,(130+min(1.,max(0.,1-z/2.3))*44)/256)
                else:
                    mid=1.93+.35*max(0.,min(1.,(y+.8)/1.8))
                    theta=math.atan2(abs(x),z-mid)
                    uu=(2+theta/math.pi*69) if layer==0 else (141-theta/math.pi*68)
                    uv=(uu/256,(2+min(1.,max(0.,(y+2.0)/3.86))*122)/256)
                v=tuple(int(round(x*256))for x in uv)
                if v not in C.umap:C.umap[v]=len(C.uvs);C.uvs.append(v)
                u.append(C.umap[v])
        C.layers[0].append(tuple(zip(inds,u)))
    for l in (0,1):
        for face in original.layers[l].tris[:,:,0]:
            ids=[int(i)for i in face]
            # Old tail and mandible are replaced by the Jaguar's own actual
            # pieces. Keep the complete original Wuff torso and limbs.
            if any(any(5<=int(k)<=9 for k in original.binds[i])for i in ids):continue
            if all(P[i][1]>cutoff for i in ids):continue
            rec=[(P[i],vertex_bone(i)) for i in ids];poly=[]
            for v,w in zip(rec,rec[1:]+rec[:1]):
                a,ba=v;b,bb=w;inside=a[1]<=cutoff;inside2=b[1]<=cutoff
                if inside:poly.append(v)
                if inside!=inside2:
                    f=(cutoff-a[1])/(b[1]-a[1]);p=a+(b-a)*f
                    poly.append((p,r));cut.append(p)
            if len(poly)<3:continue
            source_faces+=1
            if len(poly)!=3 or any(P[i][1]>cutoff for i in ids):clipped_faces+=1
            for j in range(1,len(poly)-1):addtri([poly[0],poly[j],poly[j+1]],l)
    # Plane cut only at the upper skull connection. Close the internal
    # neck boundary (occluded by the new two-piece feline head).
    unique={tuple(round(float(x),5)for x in v):v for v in cut}
    pts=list(unique.values());assert len(pts)>=6 and source_faces>180
    mid=np.mean(pts,axis=0);pts.sort(key=lambda p:math.atan2(p[2]-mid[2],p[0]-mid[0]))
    C.face([bodymap(p) for p in pts],12,r,bodymap(mid+V((0,-.10,0))))
    C.source_body_triangles=source_faces;C.source_body_trimmed=clipped_faces
    # Four tiny painted/native ivory claw tips on the broad original pads,
    # positioned at the native Wuff paw extremities rather than boots.
    for bones,bi in [((10,11,12),fore_l),((13,14,15),fore_r),((16,17,18),hind_l),((19,20,21),hind_r)]:
        paw=[P[i]for i in range(len(P))if any(int(k)in bones for k in original.binds[i])and P[i][2]<.35]
        if not paw:continue
        cx=float(np.mean([p[0]for p in paw]));yf=max(float(p[1])for p in paw)
        for j in range(3):
            A=bodymap(V((cx+(j-1)*.115,yf-.18,.10)));D=bodymap(V((cx+(j-1)*.115,yf-.045,.045)))
            C.spike(A,D,.032,9,bi,6)
    # Long smooth tapered cat tail, low S curve and a small upward tip.
    tail=C.bone("tail",(0,2.52,2.51),(0,5.37,1.60),1.5,(0,0,1),.055)
    C.tube_uv([(0,2.60,2.52),(.04,3.00,2.38),(.17,3.42,2.15),(.35,3.83,1.93),
       (.58,4.23,1.78),(.83,4.60,1.74),(1.11,4.93,1.78),(1.40,5.21,1.90),
       (1.67,5.36,2.08),(1.88,5.35,2.29),(1.98,5.23,2.49)],
       [.29,.275,.25,.23,.205,.18,.155,.13,.103,.078,.025],tail,(156,130,96,44),14)
    # Remove only the protruding decorative vine collar/jade amulet after
    # visual feedback. All body, face, jaw and tail geometry is unchanged.
    # The original Wuff's connected tuft/hair faces were preserved above.
    # No second cylindrical ruff is placed over the neck.
    # Wuff's original mandibular geometry is separated with bone9 in its
    # own rig. Use the actual bone axis and geometry extents, then rebuild
    # clean shell cross-sections because the original narrow pointed dog jaw
    # cannot fit a broad feline upper muzzle without intersecting.
    wb=ddd.decode((wuff_dir/'WUFFBODY.DDD').read_bytes(),'WUFFBODY')
    wa=ddd.decode((wuff_dir/'WUFFANIM.DDD').read_bytes(),'WUFFANIM')
    B=wb.shapes[0];assert list(B.bone_joints[9])==[26,27]
    jids={i for i,b in enumerate(B.binds) if int(b[0])==9 and int(b[1])==9}
    jawfaces=[t for t in B.layers[0].tris[:,:,0] if any(int(i) in jids for i in t)]
    assert len(jids)==16 and len(jawfaces)==24 and len(wa.frames)>200
    J0=wb.frames[0].joints[26].astype(float)*wb.unit
    J1=wb.frames[0].joints[27].astype(float)*wb.unit
    ax=normal(J1-J0);original_pts=B.verts[sorted(jids)].astype(float)*wb.unit
    width=float(np.max(np.abs(original_pts[:,0])));length=float(np.ptp((original_pts-J0)@ax))
    assert .35<width<.38 and .95<length<1.1
    # Adapt width factor 2.05 and shorten its fore-aft length to 0.88.
    # Mandibular axis/pivot remains a completely separate rigid bone.
    jaw=C.bone("jaw",(0,-2.95,2.33),(0,-3.70,2.34),0,(1,0,0),0.)
    sections=[(-2.94,width*1.72,2.30,2.12),
              (-3.15,width*2.07,2.30,2.11),
              (-3.35,width*1.97,2.35,2.13),
              (-3.52,width*1.72,2.40,2.18),
              (-3.67,width*1.37,2.45,2.25),
              (-3.78,width*.90,2.50,2.33),
              (-3.82,width*.42,2.53,2.39)]
    J=[];N=16
    for y,w,top,bottom in sections:
        zc=(top+bottom)*.5;h=(top-bottom)*.5;row=[]
        for j in range(N):
            t=TAU*j/N;up=math.cos(t)
            # flat-ish dark oral surface, rounded sturdy chin below.
            z=zc+h*(up if up<0 else min(1.,up*1.20))
            row.append(V((w*math.sin(t),y,z)))
        J.append(row)
    C.face(J[0],13,jaw,(0,-3.10,2.24));C.face(J[-1][::-1],13,jaw,(0,-3.72,2.44))
    for i in range(len(J)-1):
        for j in range(N):
            k=(j+1)%N;up=math.cos(TAU*(j+.5)/N)
            col=10 if up>.42 else (3 if up>-.26 else 13)
            C.face([J[i][j],J[i][k],J[i+1][k],J[i+1][j]],col,jaw,(0,(sections[i][0]+sections[i+1][0])*.5,(sections[i][2]+sections[i][3])*.5))
    # Two tiny ivory lower tips, seated in the dark mouth and below the
    # upper surface when closed. No intersecting faces or giant teeth.
    for k in (-1,1):
        C.spike((k*.48,-3.51,2.37),(k*.47,-3.50,2.43),.032,9,jaw,6)
    # Increase boss scale ~16%, preserving posture and all bound joints.
    # Candidate B is more low-slung/stalking; same architecture, alternate
    # head/neck/limb proportions judged in game silhouettes before delivery.
    def pose(p):
        x,y,z=p
        if variant=='B':
            front=max(0.,min(1.,(-y-1.4)/2.3))
            return V((x*(.92+.08*(1-front)),y*1.075,z*(1-.10*front)))*1.16
        return V((x,y,z))*1.16
    for i,v in enumerate(C.verts):C.verts[i]=tuple(round(q)for q in pose(V(v)*UNIT)/UNIT)
    C.bones=[(n,pose(a),pose(b),p,axis,sw)for n,a,b,p,axis,sw in C.bones]
    return C

if __name__=="__main__":
    out=Path(__import__('sys').argv[1]);out.mkdir(parents=True,exist_ok=True)
    variant=__import__("sys").argv[2] if len(__import__("sys").argv)>2 else "B";headstyle=__import__("sys").argv[3] if len(__import__("sys").argv)>3 else "A";bodyshape=__import__('sys').argv[4] if len(__import__('sys').argv)>4 else 'B';c=sovereign(variant,headstyle,bodyshape);m=c.build();raw=ddd.encode(m);tex=c.texture()
    (out/"JSOVJAG.DDD").write_bytes(raw);(out/"JSOVJAT.PCX").write_bytes(tex)
    print(json.dumps(dict(native_wuff_body_faces=c.source_body_triangles,trimmed_faces=c.source_body_trimmed,vertices=len(m.shapes[0].verts),triangles=m.shapes[0].triangles,bones=len(m.shapes[0].bone_ids),frames=len(m.frames),bounds=[(m.shapes[0].verts.min(0)*m.unit).tolist(),(m.shapes[0].verts.max(0)*m.unit).tolist()],sha=hashlib.sha256(raw).hexdigest(),texture=hashlib.sha256(tex).hexdigest())))
