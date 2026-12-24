#!/usr/bin/env python3
"""Shared native texture authoring helpers: mirrored palette atlas, painted
detail tiles, UV continuity on sculpted regions. No game logic."""
from pathlib import Path
import math,runpy,io
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
lib=runpy.run_path(str(Path(__file__).with_name("jungle-mob-design.py")))
Creature,V,normal,TAU=lib["Creature"],lib["V"],lib["normal"],lib["TAU"]
from sfpipe import ddd

W,H,COLS=84,64,6
class PaintedCreature(Creature):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);self.special={};self.paintkind=""
    def uv(self,t,u,v):
        # The native renderer can flip V when uploading the JPG.
        # Mirror matched atlas halves to preserve the intended coordinates.
        px=(t%COLS)*W+3+np.clip(u,0,1)*(W-7)
        py=(t//COLS)*H+3+np.clip(v,0,1)*(H-7)
        q=(int(round(px/2)),int(round(py/2)))
        if q not in self.umap:self.umap[q]=len(self.uvs);self.uvs.append(q)
        return self.umap[q]
    def tri_tex(self,p,col,uv,b=0,center=None,detail=False):
        p=[V(q)for q in p];uv=list(uv)
        n=np.cross(p[1]-p[0],p[2]-p[0])
        if np.linalg.norm(n)<.000004:return
        if center is not None and np.dot(n,(p[0]+p[1]+p[2])/3-V(center))<0:
            p[1],p[2]=p[2],p[1];uv[1],uv[2]=uv[2],uv[1]
        vi=[self.vi(q,b)for q in p]
        if len(set(vi))!=3:return
        ui=[self.uv(col,*q)for q in uv]
        self.layers[1 if detail else 0].append(tuple(zip(vi,ui)))
    def face_tex(self,p,col,uv,b=0,center=None,detail=False):
        for i in range(1,len(p)-1):
            self.tri_tex([p[0],p[i],p[i+1]],col,[uv[0],uv[i],uv[i+1]],b,center,detail)
    def tri(self,p,col,b=0,center=None,detail=False,shade=None):
        p=[V(q)for q in p];n=np.cross(p[1]-p[0],p[2]-p[0])
        if np.linalg.norm(n)<.000004:return
        if center is not None and np.dot(n,(p[0]+p[1]+p[2])/3-V(center))<0:
            p[1],p[2]=p[2],p[1];n=-n
        bright=np.clip(.50+.43*np.dot(normal(n),normal((-.43,-.57,.83))),.04,.96)
        if shade is not None:bright=(.19,.53,.82)[shade]
        # Continuous color gradient from lighting, plus subtle pigment lines.
        uv=[(np.clip(bright+.075*(q[2]-.5)+.034*q[0],.02,.98),
             .5+.44*math.sin(q[0]*1.66+q[1]*.92+q[2]*.50))for q in p]
        self.tri_tex(p,col,uv,b,None,detail)
    def tube(self,points,radii,col,b=0,n=7,detail=False,paint=None):
        pts=[V(p)for p in points];rings=[];u=None
        for i,p in enumerate(pts):
            t=normal(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)])
            if u is None:
                q=V((1,0,0)) if abs(t[0])<.85 else V((0,1,0))
                u=normal(q-t*np.dot(q,t))
            else:u=normal(u-t*np.dot(u,t))
            v=normal(np.cross(t,u))
            rad=radii[i];rx,ry=(rad,rad)if np.isscalar(rad)else rad
            rings.append([p+rx*math.cos(TAU*j/n)*u+ry*math.sin(TAU*j/n)*v for j in range(n)])
        self.face(rings[0],col,b,pts[1],detail);self.face(rings[-1],col,b,pts[-2],detail)
        for i in range(len(rings)-1):
            center=(pts[i]+pts[i+1])*.5
            for j in range(n):
                k=(j+1)%n
                self.face([rings[i][j],rings[i][k],rings[i+1][k],rings[i+1][j]],paint(j,i)if paint else col,b,center,detail)
    def patch_ell(self,c,r,t,b=0,n=14,bands=7,detail=True,flip=False):
        c=V(c);r=V(r);rings=[]
        for ph in np.linspace(-math.pi/2,math.pi/2,bands+1)[1:-1]:
            rings.append([c+r*V((math.cos(TAU*j/n)*math.cos(ph),math.sin(TAU*j/n)*math.cos(ph),math.sin(ph)))for j in range(n)])
        top=c+V((0,0,r[2]));bottom=c-V((0,0,r[2]))
        def face(p):
            uv=[((.5-(q[0]-c[0])/(2*r[0]) if flip else .5+(q[0]-c[0])/(2*r[0])),.5-(q[2]-c[2])/(2*r[2]))for q in p]
            self.face_tex(p,t,uv,b,c,detail)
        for j in range(n):
            k=(j+1)%n;face([bottom,rings[0][k],rings[0][j]])
            for i in range(len(rings)-1):face([rings[i][j],rings[i][k],rings[i+1][k],rings[i+1][j]])
            face([rings[-1][j],rings[-1][k],top])
    def texture(self):
        a=Image.new("RGB",(512,512),(50,40,32))
        yy,xx=np.mgrid[0:H,0:W];u=xx/(W-1);v=yy/(H-1)
        for i,rgb in enumerate(self.palette):
            rgb=np.array(rgb,float)
            # Classic diffuse material has soft light in the texture,
            # substantial dark/light contrast, a little pigment grain.
            f=.61+.55*u+.06*np.sin(v*math.pi)+.022*np.sin(xx*.28+yy*.47)
            if self.paintkind in ("monkey","armadillo") and i in (0,1,2,10,11):
                # Fine, elongated painted streaks rather than extra geometry.
                f+=.035*np.sin(xx*.53+yy*.15)*np.sin(yy*.33)
            p=np.clip(rgb[None,None,:]*f[:,:,None],0,255).astype(np.uint8)
            tile=Image.fromarray(p)
            a.paste(tile,((i%COLS)*W,(i//COLS)*H))
        for i,tile in self.special.items():a.paste(tile.resize((W,H)),((i%COLS)*W,(i//COLS)*H))
        # Native UVs read a vertically flipped upload on some backends.
        a.paste(a.crop((0,0,512,256)).transpose(Image.Transpose.FLIP_TOP_BOTTOM),(0,256))
        o=io.BytesIO();a.save(o,"JPEG",quality=96,subsampling=0);return o.getvalue()

def gradient(rgb,bright=1.0,low=.68):
    yy,xx=np.mgrid[0:H,0:W];f=low+(bright-low)*np.exp(-((xx-W*.36)/(W*.77))**2-((yy-H*.29)/(H*.67))**2)
    return Image.fromarray(np.clip(np.array(rgb)[None,None,:]*f[:,:,None],0,255).astype(np.uint8))

def monkey_face():
    im=gradient((224,171,99),1.11,.78);d=ImageDraw.Draw(im)
    # Dark cap border/temples and two deliberate angry SoulFu eye masks.
    d.polygon([(0,0),(84,0),(84,12),(72,15),(66,7),(55,4),(42,7),(28,4),(17,7),(12,15),(0,12)],fill=(84,47,29))
    for k in (-1,1):
        def xy(x,y):return (42+k*x,y)
        pp=[xy(5,23),xy(8,16),xy(25,10),xy(31,14),xy(27,23),xy(25,34),xy(18,38),xy(12,32)]
        d.polygon(pp,fill=(31,23,20));d.ellipse((min(42+k*15,42+k*24),22,max(42+k*15,42+k*24),33),fill=(250,240,205))
        d.polygon([xy(26,36),xy(31,39),xy(33,36),xy(31,44),xy(25,42)],fill=(146,87,46))
    d.polygon([(35,35),(42,31),(49,35),(46,40),(38,40)],fill=(123,72,41))
    return im.filter(ImageFilter.GaussianBlur(.45))

def muzzle_face():
    im=gradient((183,124,70),1.13,.73);d=ImageDraw.Draw(im)
    d.polygon([(7,32),(18,29),(29,31),(42,33),(55,31),(66,29),(77,32),(65,47),(42,51),(20,47)],fill=(42,27,23))
    d.polygon([(16,32),(25,34),(23,43)],fill=(244,228,181));d.polygon([(59,34),(68,32),(61,43)],fill=(244,228,181))
    d.line([(15,51),(42,56),(69,51)],fill=(123,76,45),width=3)
    return im.filter(ImageFilter.GaussianBlur(.4))

def bug_eye():
    im=gradient((38,119,85),1.25,.50);d=ImageDraw.Draw(im)
    # Tiny bright white SoulFu eye inside heavy black brow/socket;
    # soft painted highlight on the surrounding compound eye.
    d.polygon([(8,15),(72,7),(80,12),(77,24),(60,34),(53,49),(31,51),(18,40),(19,28)],fill=(13,25,21))
    d.ellipse((34,27,51,44),fill=(248,244,202))
    d.polygon([(5,9),(18,6),(27,9),(16,12)],fill=(80,180,112))
    return im.filter(ImageFilter.GaussianBlur(.6))

def wing_skin():
    yy,xx=np.mgrid[0:H,0:W];u=xx/(W-1);v=yy/(H-1)
    a=np.array((92,142,141));b=np.array((195,234,210))
    weight=.22+.65*np.exp(-((v-.5)/.31)**2)*(.65+.35*np.sin(u*math.pi))
    p=np.clip(a[None,None,:]*(1-weight[:,:,None])+b[None,None,:]*weight[:,:,None],0,255).astype(np.uint8)
    im=Image.fromarray(p);d=ImageDraw.Draw(im)
    # Long subtle translucent cell veins along the actual wing span.
    for x in (19,38,58,73):
        d.line([(x,5),(x+7,29),(x+2,59)],fill=(93,150,145),width=1)
    return im.filter(ImageFilter.GaussianBlur(.35))

def shell_skin():
    im=gradient((156,107,61),1.24,.63);d=ImageDraw.Draw(im)
    # Irregular angular bands and offset scutes drawn directly on the
    # curved shell's UV surface. No decorative floating studs.
    for y in (13,21,29,37,45,54):
        path=[(x,y+1.8*math.sin(x*.095+y*.20)+.9*math.sin(x*.22-y))for x in range(0,85,4)]
        d.line(path,fill=(70,45,32),width=3)
        d.line([(x,z-2)for x,z in path],fill=(212,162,94),width=1)
    for k,y in enumerate((17,25,33,41,49)):
        for x in range(8+(k%2)*7,81,15):
            d.line([(x,y-3),(x+2,y),(x-1,y+3)],fill=(109,72,44),width=1)
            d.line([(x+4,y-1),(x+8,y-1)],fill=(191,138,77),width=1)
    # Subtle distinct rough scutes etched into front and rear shoulder shields.
    for y in (5,60):
        for x in (10,26,41,57,72):
            d.line([(x-6,y),(x-3,y-3),(x+3,y-3),(x+6,y),(x+3,y+3),(x-3,y+3),(x-6,y)],fill=(103,67,44),width=1)
    return im.filter(ImageFilter.GaussianBlur(.3))

def armadillo_eye():
    im=gradient((141,91,51),1.10,.70);d=ImageDraw.Draw(im)
    d.polygon([(5,19),(65,9),(79,14),(75,24),(55,33),(48,50),(26,47),(18,35)],fill=(25,22,20))
    d.ellipse((35,27,51,42),fill=(246,239,206))
    return im.filter(ImageFilter.GaussianBlur(.45))

def fur_bib():
    im=gradient((161,104,52),1.22,.60);d=ImageDraw.Draw(im)
    for x,y in ((13,17),(20,28),(26,42),(63,17),(56,30),(50,43)):
        d.polygon([(x-5,y-7),(x+4,y-2),(x+3,y+9),(x,y+3),(x-2,y+8)],fill=(111,63,36))
    d.line([(33,17),(42,21),(49,17)],fill=(219,154,81),width=2)
    return im.filter(ImageFilter.GaussianBlur(.65))
