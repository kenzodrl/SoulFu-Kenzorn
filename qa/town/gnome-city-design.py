#!/usr/bin/env python3
"""Native Gnome city revision. All terrain, track, water, doors, karts, original
shop triggers, bridge/ramp and minimap remain intact. Geometry uses the same
SRF mesh pipeline as the initial city. No alterations to other rooms."""
import io, math, copy, random, json, base64
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt

def create_atlas():
    # Room-local low-resolution painted materials and clear English shop signs.
    # Use a deterministic palette; each tile has a dark inked perimeter.
    cols=[(147,85,40),(74,122,110),(83,78,74),(126,87,56),
          (215,186,125),(105,130,69),(65,157,159),(236,172,71),
          (184,128,46),(219,193,133),(65,102,145),(152,70,48)]
    im=Image.new("RGB",(512,512));draw=ImageDraw.Draw(im);rng=random.Random(17)
    for n,c in enumerate(cols):
        x=(n%4)*128;y=(n//4)*128
        for j in range(128):
            a=0.88+0.19*math.cos((j-26)/130*math.pi)+0.06*math.sin(j*0.14)
            color=tuple(max(0,min(255,round(v*a))) for v in c)
            draw.line((x,y+j,x+127,y+j),fill=color)
        if n in (0,1,2,8):
            for k in range(18):
                a=rng.randint(8,118);b=rng.randint(5,119);length=rng.randint(5,19)
                draw.line((x+a,y+b,min(x+120,x+a+length),y+b),fill=tuple(round(v*0.80) for v in c),width=1)
            for dx,dy in ((10,10),(118,10),(118,118),(10,118)):
                draw.ellipse((x+dx-3,y+dy-3,x+dx+3,y+dy+3),fill=(52,40,31))
                draw.point((x+dx-1,y+dy-1),fill=(244,210,145))
        if n in (3,4,5,10,11):
            for j in range(8,128,16):
                draw.line((x,y+j,x+127,y+j),fill=tuple(round(v*0.78) for v in c),width=1)
        if n==6:
            draw.polygon([(x+18,y+16),(x+53,y+16),(x+16,y+63)],fill=(149,218,210))
            draw.polygon([(x+100,y+72),(x+115,y+60),(x+115,y+75),(x+101,y+94)],fill=(101,184,180))
        if n==7:
            draw.ellipse((x+17,y+17,x+111,y+111),fill=(255,227,133))
            draw.ellipse((x+38,y+35,x+90,y+93),fill=(255,245,181))
        draw.rectangle((x,y,x+127,y+127),outline=tuple(round(v*.45) for v in c),width=2)
    # Compact, hand-drawn 5x7 lettering, independent of system fonts.
    font={
      'A':['01110','10001','10001','11111','10001','10001','10001'],
      'C':['01111','10000','10000','10000','10000','10000','01111'],
      'E':['11111','10000','10000','11110','10000','10000','11111'],
      'H':['10001','10001','10001','11111','10001','10001','10001'],
      'I':['11111','00100','00100','00100','00100','00100','11111'],
      'K':['10001','10010','10100','11000','10100','10010','10001'],
      'L':['10000','10000','10000','10000','10000','10000','11111'],
      'M':['10001','11011','10101','10101','10001','10001','10001'],
      'N':['10001','11001','10101','10011','10001','10001','10001'],
      'O':['01110','10001','10001','10001','10001','10001','01110'],
      'P':['11110','10001','10001','11110','10000','10000','10000'],
      'R':['11110','10001','10001','11110','10100','10010','10001'],
      'S':['01111','10000','10000','01110','00001','00001','11110'],
      'T':['11111','00100','00100','00100','00100','00100','00100'],
      'U':['10001','10001','10001','10001','10001','10001','01110'],
      'W':['10001','10001','10001','10101','10101','11011','10001'],
      'Y':['10001','10001','01010','00100','00100','00100','00100']}
    for n,(name,color) in enumerate([("SUPPLIES",(90,116,66)),("WORKSHOP",(145,83,43)),("ARMOR",(53,98,111)),("ARCANA",(105,77,132))]):
        x=n*128;y=384
        draw.rectangle((x,y,x+127,y+127),fill=(44,32,23))
        draw.rounded_rectangle((x+5,y+5,x+122,y+122),7,fill=color,outline=(204,150,77),width=4)
        scale=2; left=x+(128-(len(name)*6-1)*scale)//2
        for i,ch in enumerate(name):
            for r,row in enumerate(font[ch]):
                for c,px in enumerate(row):
                    if px=="1":draw.rectangle((left+6*i*scale+c*scale,y+91+r*scale,left+6*i*scale+c*scale+scale-1,y+91+r*scale+scale-1),fill=(254,232,171))
        cx=x+64;cy=y+49;ink=(41,32,22);gold=(222,174,93)
        if n==0:
            draw.rectangle((cx-25,cy-22,cx+25,cy+22),fill=(160,107,59),outline=ink,width=4)
            draw.line((cx-25,cy-20,cx+25,cy+20),fill=gold,width=6)
            draw.line((cx+25,cy-20,cx-25,cy+20),fill=gold,width=6)
        elif n==1:
            q=[]
            for j in range(32):
                a=j*2*math.pi/32;rr=29 if j%4 in (1,2) else 21;q.append((cx+rr*math.cos(a),cy+rr*math.sin(a)))
            draw.polygon(q,fill=gold,outline=ink,width=3);draw.ellipse((cx-10,cy-10,cx+10,cy+10),fill=color,outline=ink,width=3)
        elif n==2:
            draw.polygon([(cx-27,cy-24),(cx-10,cy-25),(cx,cy-15),(cx+10,cy-25),(cx+27,cy-24),(cx+21,cy-5),(cx+14,cy-5),(cx+21,cy+26),(cx-21,cy+26),(cx-14,cy-5),(cx-21,cy-5)],fill=(186,196,187),outline=ink,width=4)
            draw.line((cx-17,cy+5,cx+17,cy+5),fill=gold,width=5)
        else:
            draw.polygon([(cx,cy-29),(cx+16,cy-8),(cx+10,cy+19),(cx,cy+28),(cx-10,cy+19),(cx-16,cy-8)],fill=(149,222,219),outline=ink,width=4)
            draw.line((cx,cy-29,cx,cy+28),fill=(240,244,213),width=2)
    out=io.BytesIO();im.save(out,"JPEG",quality=91,subsampling=0);return out.getvalue()

class Builder:
    def __init__(self,room):
        self.room=room;self.v=list(map(tuple,room.verts));self.u=list(map(tuple,room.uvs))
        self.t=[list(map(tuple,tr)) for tr in room.tris]
        self.vm={v:i for i,v in enumerate(self.v)};self.um={v:i for i,v in enumerate(self.u)}
        self.added=[0]*32
    def vi(self,p):
        q=tuple(round(float(x)*256) for x in p)
        if q not in self.vm:self.vm[q]=len(self.v);self.v.append(q)
        return self.vm[q]
    def ui(self,p):
        q=tuple(round(float(x)*256) for x in p)
        if q not in self.um:self.um[q]=len(self.u);self.u.append(q)
        return self.um[q]
    @staticmethod
    def uv4(slot,tile=None,scale=(1.,1.),sign=False):
        if slot in (10,11): # original KZSMWOOD first quadrant: timber.
            x0,y0,x1,y1=.018,.018,.235,.235
        elif slot in (22,23,27):
            n=tile or 0;x0=(n%4)/4+.008;y0=(n//4)/4+.008;x1=x0+.234;y1=y0+.234
        else:x0,y0,x1,y1=0.,0.,scale[0],scale[1]
        return [(x0,y1),(x1,y1),(x1,y0),(x0,y0)] if sign else [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    def tri(self,slot,p,uv=None):
        a=np.asarray(p,dtype=float)
        if np.linalg.norm(np.cross(a[1]-a[0],a[2]-a[0]))<1e-7:return
        if uv is None:uv=[(0,0),(1,0),(0,1)]
        self.t[slot].append(tuple((self.vi(v),self.ui(u)) for v,u in zip(p,uv)));self.added[slot]+=1
    def quad(self,slot,p,tile=None,scale=(1.,1.),sign=False,double=False,uv=None):
        if uv is None:uv=self.uv4(slot,tile,scale,sign)
        self.tri(slot,[p[i] for i in (0,1,2)],[uv[i] for i in (0,1,2)])
        self.tri(slot,[p[i] for i in (0,2,3)],[uv[i] for i in (0,2,3)])
        if double:self.quad(slot,p[::-1],uv=uv[::-1])
    def box(self,slot,xy,z,tile=None,frame=None):
        x0,y0,x1,y1=xy;z0,z1=z
        if min(x1-x0,y1-y0,z1-z0)<=0:return
        p=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
        if frame:p=[frame(*v) for v in p]
        for inds in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            self.quad(slot,[p[i] for i in inds],tile,scale=(max(.2,(x1-x0)/5),max(.2,(z1-z0)/4)))
    def prism(self,slot,xy,z0,z1,tile=None,frame=None,cap=True):
        area=sum(xy[i][0]*xy[(i+1)%len(xy)][1]-xy[(i+1)%len(xy)][0]*xy[i][1] for i in range(len(xy)))
        if area<0:xy=xy[::-1]
        low=[(x,y,z0) for x,y in xy];hi=[(x,y,z1) for x,y in xy]
        if frame:low=[frame(*p) for p in low];hi=[frame(*p) for p in hi]
        n=len(xy);uv=self.uv4(slot,tile)
        for i in range(n):
            j=(i+1)%n
            self.quad(slot,[low[i],low[j],hi[j],hi[i]],tile)
        if cap:
            a=np.asarray(hi).mean(axis=0);b=np.asarray(low).mean(axis=0)
            for i in range(n):
                j=(i+1)%n
                self.tri(slot,[a,hi[i],hi[j]],[uv[0],uv[1],uv[2]])
                self.tri(slot,[b,low[j],low[i]],[uv[0],uv[1],uv[2]])
    def cylinder(self,slot,x,y,z0,z1,r,n=10,tile=None,frame=None):
        self.prism(slot,[(x+r*math.cos(i*2*math.pi/n),y+r*math.sin(i*2*math.pi/n)) for i in range(n)],z0,z1,tile,frame)
    def beam(self,slot,A,B,r=.22,tile=None,n=6):
        A=np.asarray(A,float);B=np.asarray(B,float);v=B-A
        if np.linalg.norm(v)<.1:return
        z=v/np.linalg.norm(v);a=np.cross(z,[0,0,1] if abs(z[2])<.9 else [1,0,0]);a/=np.linalg.norm(a);b=np.cross(z,a)
        ring=lambda c:[tuple(c+r*(a*math.cos(i*2*math.pi/n)+b*math.sin(i*2*math.pi/n))) for i in range(n)]
        p=ring(A);q=ring(B)
        for i in range(n):
            j=(i+1)%n;self.quad(slot,[p[i],p[j],q[j],q[i]],tile)
        uv=self.uv4(slot,tile)
        for i in range(1,n-1):
            self.tri(slot,[p[0],p[i+1],p[i]],[uv[0],uv[1],uv[2]])
            self.tri(slot,[q[0],q[i],q[i+1]],[uv[0],uv[1],uv[2]])
    def finish(self):
        self.room.verts=np.asarray(self.v,np.int64);self.room.uvs=np.asarray(self.u,np.int64)
        self.room.tris=[np.asarray(t,np.int64).reshape(-1,3,2) for t in self.t]
        return self.room

def sample(room,pts,slots=(0,4,5,6,7,17)):
    pts=np.asarray(pts,dtype=float).reshape(-1,2);z=np.full(len(pts),-999.); material=np.full(len(pts),-1)
    for i in slots:
        for t in room.verts[room.tris[i][...,0]]/256.:
            a,b,c=t[:,:2];u=b-a;v=c-a;w=pts-a;d=u[0]*v[1]-u[1]*v[0]
            if abs(d)<1e-10:continue
            m=(w[:,0]*v[1]-w[:,1]*v[0])/d;n=(u[0]*w[:,1]-u[1]*w[:,0])/d
            zz=t[0,2]*(1-m-n)+t[1,2]*m+t[2,2]*n
            yes=(m>=-1e-6)&(n>=-1e-6)&(1-m-n>=-1e-6)&(zz>=z-.01)
            z[yes]=zz[yes];material[yes]=i
    return z,material

def make_city(room,srf):
    original=copy.deepcopy(room)
    B=Builder(room)
    # Room-local slots only; original rock, asphalt, water, bridge/ramp, stalag,
    # doorway, start paint and mailbox texture layers are left byte-identical.
    mats={8:("KZWALL02",0),9:("KZPLAST",2),10:("KZSMWOOD",0),
          11:("KZSMWOOD",2),12:("KZPAVING",5),13:("KZROOF2",2),
          15:("MPROOF00",2),16:("KZPLAST",0),
          22:("GNTOOLS",34),23:("GNTOOLS",0),26:("KZROOF1",2),
          27:("GNTOOLS",34)}
    for i,(n,f) in mats.items():
        assert len(original.tris[i])==0,(i,"occupied")
        room.names[i]=n.encode().ljust(8,b'\0');room.flags[i]=f
    # The prior four identical cone huts were decoration models. Their
    # character/particle counterparts retain the original relative indices.
    room.groups[0]=[o for o in room.groups[0] if o.name!="HOUSE01.DDD"]
    assert len(original.groups[0])-len(room.groups[0])==4
    resident_specs=[]
    def foot(x,y):
        return float(sample(original,[(x,y)])[0][0])
    def frame_at(x,y,dx,dy,z):
        # Right and front form a positive local XY basis.
        norm=math.hypot(dx,dy);dx/=norm;dy/=norm
        return lambda a,b,c: (x+dy*a+dx*b,y-dx*a+dy*b,z+c)
    def check_dry(frame,xy,step=.65,avoid_road=True):
        x0,y0,x1,y1=xy
        p=np.array([frame(x,y,0)[:2] for x in np.linspace(x0,x1,1+max(2,math.ceil((x1-x0)/step))) for y in np.linspace(y0,y1,1+max(2,math.ceil((y1-y0)/step)))])
        h,m=sample(original,p)
        z=frame(0,0,0)[2]
        return np.all(h>0-.2) and np.max(abs(h-z))<.43 and (not avoid_road or np.all(m!=17))
    def window(F,x,y,z,w=1.65,h=2.05,style=6):
        p=[F(x-w/2,y,z),F(x+w/2,y,z),F(x+w/2,y,z+h),F(x-w/2,y,z+h)]
        B.quad(22,p,tile=style,double=True)
        for a,b in zip(p,p[1:]+p[:1]):B.beam(11,a,b,.105)
        B.beam(11,F(x,y,z),F(x,y,z+h),.085)
        B.beam(11,F(x-w/2,y,z+h/2),F(x+w/2,y,z+h/2),.075)
    def door_sign(F,z,title):
        # Panel facing open plaza. Native art sign tile, read from front.
        p=[F(-2.2,2.96,z-.64),F(2.2,2.96,z-.64),F(2.2,2.96,z+.64),F(-2.2,2.96,z+.64)]
        # local +Y is the plaza; front face needs reversed X direction.
        B.quad(22,p[::-1],tile=12+title,sign=True,double=True,
               uv=[(title/4+.008,.758),(title/4+.242,.758),(title/4+.242,.992),(title/4+.008,.992)])
        # Beam border and two hanging brass links.
        for a,b in zip(p,p[1:]+p[:1]):B.beam(11,a,b,.11)
        for x in (-1.75,1.75):B.beam(22,F(x,2.91,z+.64),F(x,2.91,z+.81),.07,8)
    def gear(xc,yc,zc,r,depth,F=None,tile=8,axis="y",teeth=10):
        # True extruded toothed rim with a circular bore, not a filled disc.
        F=F or (lambda x,y,z:(x,y,z))
        n=teeth*4;rim=[];inner=[]
        for i in range(n):
            a=2*math.pi*i/n;rr=r*(1 if i%4 in (1,2) else .82)
            rim.append((rr*math.cos(a),rr*math.sin(a)));inner.append((r*.38*math.cos(a),r*.38*math.sin(a)))
        def point(c,y):
            return F(xc+c[0],yc+y,zc+c[1]) if axis=="y" else F(xc+c[0],yc+c[1],zc+y)
        for i in range(n):
            j=(i+1)%n
            for side in (-1,1):
                B.quad(22,[point(rim[i],side*depth/2),point(rim[j],side*depth/2),point(inner[j],side*depth/2),point(inner[i],side*depth/2)],tile,double=True)
            B.quad(22,[point(rim[i],-depth/2),point(rim[j],-depth/2),point(rim[j],depth/2),point(rim[i],depth/2)],tile,double=True)
            B.quad(22,[point(inner[i],-depth/2),point(inner[i],depth/2),point(inner[j],depth/2),point(inner[j],-depth/2)],2,double=True)
        for k in range(4):
            a=k*math.pi/2;B.beam(22,point((r*.1*math.cos(a),r*.1*math.sin(a)),0),point((r*.38*math.cos(a),r*.38*math.sin(a)),0),r*.09,tile,4)
    def crate(F,x,y,z,w=1.05):
        B.box(10,(x-w/2,y-w/2,x+w/2,y+w/2),(z,z+w),frame=F)
        for k in (-.36,.36):
            B.box(11,(x+k*w-.07,y-w/2-.035,x+k*w+.07,y-w/2+.035),(z,z+w),frame=F)
            B.box(11,(x-w/2-.035,y+k*w-.07,x+w/2+.035,y+k*w+.07),(z+w,z+w+.07),frame=F)
        B.beam(11,F(x-w/2,y-w/2-.06,z),F(x+w/2,y-w/2-.06,z+w),.065, n=4)
    def barrel(F,x,y,z,r=.52,h=1.2):
        rings=[(.82,z),(1,z+h*.30),(1,z+h*.7),(.82,z+h)]
        n=10
        for (r1,z1),(r2,z2) in zip(rings,rings[1:]):
            for i in range(n):
                j=(i+1)%n;a=2*math.pi*i/n;b=2*math.pi*j/n
                B.quad(11,[F(x+r*r1*math.cos(a),y+r*r1*math.sin(a),z1),F(x+r*r1*math.cos(b),y+r*r1*math.sin(b),z1),F(x+r*r2*math.cos(b),y+r*r2*math.sin(b),z2),F(x+r*r2*math.cos(a),y+r*r2*math.sin(a),z2)])
        B.cylinder(10,x,y,z+.01,z+h,r*.82,10,frame=F)
        for z0 in (z+.25*h,z+.75*h):
            B.cylinder(22,x,y,z0-.07,z0+.07,r*1.025,10,tile=2,frame=F)
    def table(F,x,y,w=2.2,d=1.25,z=0):
        top=1.65
        for a in (-1,1):
            for b in (-1,1):
                X=x+a*(w/2-.2);Y=y+b*(d/2-.15)
                B.box(10,(X-.14,Y-.14,X+.14,Y+.14),(z,z+top),frame=F)
        B.box(10,(x-w/2,y-d/2,x+w/2,y+d/2),(z+top-.18,z+top),frame=F)
        B.box(11,(x-w/2-.07,y-d/2-.08,x+w/2+.07,y+d/2+.08),(z+top,z+top+.09),frame=F)
    def lantern(F,x,y,z=0,post=True):
        if post:
            B.box(8,(x-.40,y-.40,x+.40,y+.40),(z,z+.20),frame=F)
            B.cylinder(11,x,y,z+.15,z+3.2,.16,8,frame=F)
            z+=3.2
        B.cylinder(22,x,y,z,z+.12,.42,6,tile=0,frame=F)
        B.cylinder(22,x,y,z+.12,z+.86,.33,6,tile=7,frame=F)
        for i in range(6):
            a=i*math.pi/3;X=x+.35*math.cos(a);Y=y+.35*math.sin(a)
            B.beam(22,F(X,Y,z+.1),F(X,Y,z+.88),.041,2,4)
        B.cylinder(22,x,y,z+.84,z+.97,.45,6,tile=8,frame=F)
        B.prism(22,[(x+.17*math.cos(i*math.pi/3),y+.17*math.sin(i*math.pi/3)) for i in range(6)],z+.97,z+1.13,0,F)
    def crystals(F,x,y,z=0,scale=1):
        for off,r,h in [((0.,0.),.45,1.8),((.63,.24),.32,1.05),((-.41,.52),.28,1.3)]:
            X=x+off[0]*scale;Y=y+off[1]*scale;r*=scale;h*=scale
            a=[F(X+r*math.cos(i*math.pi/3),Y+r*math.sin(i*math.pi/3),z) for i in range(6)]
            b=[F(X+.13*scale+r*.72*math.cos(i*math.pi/3),Y+r*.72*math.sin(i*math.pi/3),z+h*.8) for i in range(6)];peak=F(X+.24*scale,Y,z+h)
            for i in range(6):
                j=(i+1)%6;B.quad(22,[a[i],a[j],b[j],b[i]],6)
                B.tri(22,[b[i],b[j],peak],B.uv4(22,6)[:3])
    def shop(kind,marker,heading):
        X,Y,Z=np.asarray(marker.place)/256.;z=foot(X,Y);F=frame_at(X,Y,*heading,z)
        # Real original marker is directly at the doorway floor projection,
        # and the 5ft trigger disk remains entirely unobstructed in front.
        w=4.25 if kind!=2 else 3.75;d=5.3 if kind!=2 else 4.8
        # Shorter pitside building does not overhang the actual racing road.
        if kind==3:w=3.8;d=4.9
        assert check_dry(F,(-w,-d,w,2.8)),(kind,"workshop would overlap water/track")
        # Base floor and foundation; keep the open center of the doorway.
        B.box(8,(-w,-d,w,0),(0,.20),frame=F)
        B.box(12,(-w-.15,0,w+.15,2.8),(0,.19),frame=F)
        # Rear and side stone masonry. Cream upper panels remain between
        # exposed dark timber uprights and planked corners.
        for rect in [(-w,-d,w,-d+.48),(-w,-d+.48,-w+.45,0),(w-.45,-d+.48,w,0)]:
            B.box(8,rect,(.20,2.),frame=F);B.box(16,rect,(2.,5.95),frame=F)
        # Opening has a clear 5-foot span; not a solid wall in front of NPC.
        for rect in [(-w,-.38,-2.52,0),(2.52,-.38,w,0)]:
            B.box(8,rect,(.20,2.),frame=F);B.box(16,rect,(2.,5.95),frame=F)
        B.box(9,(-w,-.38,w,0),(4.65,5.95),frame=F)
        for x in (-w+.15,w-.15,-2.45,2.45):
            B.box(10,(x-.18,-.54,x+.18,.17),(.20,5.95),frame=F)
        for y in (-d+.12,-d/2, -.1):
            for x in (-w+.04,w-.04):
                B.box(10,(x-.15,y-.14,x+.15,y+.14),(.20,6.02),frame=F)
        for z0 in (1.91,4.58,5.81):
            # Only jambs carry the low skirt beam. Lintels and overhead
            # decorative timbers are non-heightmap layers, as with roof planes.
            if z0<3:
                for xa,xb in ((-w-.17,-2.54),(2.54,w+.17)):B.box(10,(xa,-.57,xb,.15),(z0,z0+.25),frame=F)
            else:B.box(11,(-w-.17,-.57,w+.17,.15),(z0,z0+.25),frame=F)
            for x in (-w,w):
                B.box(10,(x-.14,-d-.14,x+.14,0),(z0,z0+.25),frame=F)
        # Two rustic black-braced cross-timbers, side glass in each wing.
        for side in (-1,1):
            B.beam(11,F(side*(w-.18),.18,2.12),F(side*2.54,.18,4.60),.12,n=4)
            B.beam(11,F(side*2.54,.18,2.12),F(side*(w-.18),.18,4.60),.12,n=4)
        window(F,-w/2-1.2,.195,2.15,min(1.25,w-2.65),1.45,6 if kind in (2,3) else 7)
        window(F,w/2+1.2,.195,2.15,min(1.25,w-2.65),1.45,6 if kind in (2,3) else 7)
        # Taller faceted eaves echo native PSHOP roof equation (apex=Z+7).
        # Copper collars, beams, and staggered tile rings make the pavilion
        # architecture distinctly gnomish rather than copied HOUSE01 huts.
        roofslot=[15,13,26,13][kind]
        cx=0;cy=-.45
        rx=w+.67;ry=d+1.0
        eave=6.35 if kind!=3 else 5.95;apex=(Z-z+7.0)
        if kind in (0,2):
            # Distinct, segmented gabled roofs with timber-framed gable
            # ends. Supplies has a long ridge; armour has a lower mansard.
            ys=(-d-.60,.75)
            if kind==0:
                profile=[(-rx,eave),(-rx*.62,eave+1.6),(0,apex),(.62*rx,eave+1.6),(rx,eave)]
            else:
                profile=[(-rx,eave),(-rx*.72,eave+2.9),(-rx*.36,apex-1.2),(0,apex),(.36*rx,apex-1.2),(.72*rx,eave+2.9),(rx,eave)]
            for (xx,zz),(xx2,zz2) in zip(profile,profile[1:]):
                A,B0,C,D=F(xx,ys[0],zz),F(xx2,ys[0],zz2),F(xx2,ys[1],zz2),F(xx,ys[1],zz)
                B.quad(roofslot,[A,B0,C,D],scale=(.76,1.35))
                B.beam(11,D,C,.18,n=4);B.beam(11,A,B0,.16,n=4)
                for yy in (ys[0]+.02,ys[1]-.02):
                    P=[F(xx,yy,eave-.47),F(xx2,yy,eave-.47),F(xx2,yy,zz2),F(xx,yy,zz)]
                    B.quad(9,P,double=True)
                # Timber detail on the two gables, independent of roof plates.
                for yy in (ys[0]-.04,ys[1]+.04):
                    B.beam(11,F(xx,yy,eave-.37),F(xx,yy,zz),.12,n=4)
            for xx,zz in (profile[0],profile[-1]):
                B.beam(11,F(xx,ys[0],zz),F(xx,ys[1],zz),.20,n=4)
            B.beam(11,F(0,ys[0]-.16,apex+.04),F(0,ys[1]+.16,apex+.04),.18,n=6)
            for yy in ys:
                B.beam(11,F(-rx,yy,eave-.35),F(rx,yy,eave-.35),.20,n=4)
            # Distinct functional gable details: vents and diagonal timber
            # braces are fitted inside the same roof profile, not loose strips.
            yf=ys[1]+.065
            if kind==0:
                for xw in (-1.05,1.05):window(F,xw,yf,eave+.48,.93,1.55,6)
                for side in (-1,1):
                    B.beam(11,F(side*2.1,yf,eave-.22),F(side*.22,yf,eave+2.28),.10,n=4)
                B.beam(11,F(-1.15,yf,eave+2.42),F(1.15,yf,eave+2.42),.14,n=4)
            else:
                window(F,0,yf,eave+.52,1.70,1.85,7)
                for side in (-1,1):
                    B.beam(11,F(side*2.35,yf,eave-.20),F(side*.88,yf,eave+2.55),.14,n=4)
                B.beam(11,F(-1.5,yf,eave+2.53),F(1.5,yf,eave+2.53),.17,n=4)
            if kind==2:
                # Proud black/copper furnace vent and sturdy armoury roof.
                B.cylinder(22,-w*.71,-d*.67,apex-4.6,apex-1.0,.40,8,2,F)
                B.cylinder(22,-w*.71,-d*.67,apex-1.0,apex-.70,.55,8,8,F)
        else:
            octangles=[i*2*math.pi/12+math.pi/12 for i in range(12)]
            rings=[]
            stages=[(1.,eave),(.88,eave+.95),(.53,eave+2.8),(.2,apex-.9),(.055,apex)]
            if kind==3:stages=[(1.,eave),(.75,eave+1.15),(.45,eave+2.4),(.61,eave+3.1),(.25,apex-.6),(.07,apex)]
            for fac,zz in stages:
                rings.append([F(cx+rx*fac*math.cos(a),cy+ry*fac*math.sin(a),zz) for a in octangles])
            for a,b in zip(rings,rings[1:]):
                for i in range(len(a)):
                    j=(i+1)%len(a);B.quad(roofslot,[a[i],a[j],b[j],b[i]],scale=(1,.75))
            for i,p in enumerate(rings[0]):B.beam(11,p,rings[0][(i+1)%len(rings[0])],.20)
            for i in range(0,len(octangles),2):
                B.beam(22,rings[2][i],rings[-1][i],.095,0,4)
            B.cylinder(22,0,cy,apex,apex+.36,.45,8,tile=8,frame=F)
            if kind==3:
                crystals(F,0,cy,apex+.36,.92)
            else:
                gear(0,cy,apex+.95,.64,.15,F,8,teeth=8)
        # Front canopies of cloth on real wooden sloped supports.
        for x in (-w+.20,w-.20):
            B.box(10,(x-.18,2.58,x+.18,2.94),(.20,5.60),frame=F)
            B.box(8,(x-.36,2.40,x+.36,3.08),(.20,.54),frame=F)
            B.beam(11,F(x,2.65,4.1),F(x,1.62,5.5),.12,n=4)
        for i in range(8):
            x0=-w+i*w/4;x1=x0+w/4
            B.quad(22,[F(x0,.35,6.0),F(x1,.35,6.0),F(x1,3.,5.45),F(x0,3.,5.45)],tile=[5,11,10,4][kind] if i%2==0 else 4,double=True)
            B.quad(22,[F(x0,3.,5.45),F(x1,3.,5.45),F(x1,3.,5.1),F(x0,3.,5.1)],tile=[5,11,10,4][kind] if i%2==0 else 4,double=True)
        B.beam(11,F(-w,3.0,5.44),F(w,3.0,5.44),.16,n=4)
        door_sign(F,4.66,kind)
        # Shelves and furniture stay on side margins; passage from front to
        # center of the shop is clear. Worker has a separate position.
        table(F,-w+.82,-2.5,w=1.3,d=2.4)
        table(F,w-.82,-2.5,w=1.3,d=2.4)
        if kind==0:
            crate(F,-w+.8,-3.,1.78,.7);crate(F,-w+.85,-1.9,1.78,.62)
            barrel(F,w-.82,-2.9,1.76,.43,.83);crate(F,w-.83,-1.85,1.76,.68)
            for x in (-w+.55,w-.55):lantern(F,x,.65,3.,False)
        elif kind==1:
            # Exposed timber workbench, spinning-machine silhouette, bronze
            # sprockets, drive shafts and copper pipe on its side.
            gear(-w+.9,-2.5,2.65,.78,.23,F,8,teeth=8)
            B.cylinder(22,w-.85,-2.75,1.76,2.32,.48,8,0,F)
            B.beam(22,F(w-.88,-3.5,2.25),F(w-.88,-1.65,2.25),.18,2)
            gear(w-.82,-2.02,2.45,.63,.18,F,0,teeth=8)
            # Tall roof vent with an offset bent copper exhaust outside the
            # doorway projection, mounted on the workshop's rear frame.
            B.box(8,(w-1.05,-d+.55,w-.35,-d+1.25),(.2,7.2),frame=F)
            P=[F(w-.70,-d+.9,6.95),F(w-.7,-d+.9,8.15),F(w-.7,-d+.05,8.15),F(w-.7,-d+.05,8.95)]
            for a,b in zip(P,P[1:]):B.beam(22,a,b,.27,0,8)
            for p in P[1:]:B.prism(22,[(p[0]+.32*math.cos(k*math.pi/4),p[1]+.32*math.sin(k*math.pi/4)) for k in range(8)],p[2]-.12,p[2]+.12,8)
            for x in (-w+.6,w-.6):lantern(F,x,.4,3.2,False)
        elif kind==2:
            for side in (-1,1):
                x=side*(w-.85);y=-2.25
                # Torso armor and helmet display, never a shield (which is
                # sold by the adjacent weapon merchant), above a wooden stand.
                B.cylinder(10,x,y,1.78,2.1,.15,8,frame=F)
                points=[(-.57,2.93),(-.25,3.02),(0,2.81),(.25,3.02),(.57,2.93),(.44,2.56),(.31,2.51),(.37,2.05),(-.37,2.05),(-.31,2.51),(-.44,2.56)]
                P=[F(x+q,y,zv) for q,zv in points]
                core=F(x,y+.24,2.48)
                for k in range(len(P)):B.tri(22,[core,P[k],P[(k+1)%len(P)]],B.uv4(22,1 if side==1 else 2)[:3])
                for a,b in zip(P,P[1:]+P[:1]):B.beam(22,a,b,.055,8)
                B.beam(22,F(x-.31,y+.24,2.52),F(x+.31,y+.24,2.52),.055,8)
                B.cylinder(22,x,-3.2,1.76,2.26,.45,8,2,F)
                B.cylinder(22,x,-3.2,2.23,2.43,.33,8,1,F)
            for x in (-w+.6,w-.6):lantern(F,x,.55,3.1,False)
        else:
            crystals(F,-w+.84,-2.8,1.75,.50)
            for k in range(4):
                B.box(22,(w-1.1+k*.18,-2.95,w-.94+k*.18,-2.45),(1.75,2.22+.08*(k%2)),tile=[11,10,5,9][k],frame=F)
            gear(-w+.8,-2.01,2.21,.45,.18,F,1,teeth=8)
            for x in (-w+.62,w-.62):lantern(F,x,.62,3.05,False)
        # Keep shop worker at a visibly distinct table, away from the
        # center of the actual open doorway.
        p=F(w-1.10,.76,.26)
        resident_specs.append((kind,p,math.atan2(heading[1],heading[0])))
        return F
    for kind in range(4):
        marker=next(o for o in original.groups[0] if o.name=="PSHOP.RUN" and o.detail&15==kind+4)
        x,y,_=np.asarray(marker.place)/256.
        heading=(-x,-y) if kind!=3 else (0,-1)
        shop(kind,marker,heading)
        if kind!=3:
            F=frame_at(x,y,*heading,foot(x,y));stop=math.hypot(x,y)-9.1
            for y0,y1 in zip(np.linspace(2.81,stop,max(2,math.ceil((stop-2.81)/1.8)+1))[:-1],np.linspace(2.81,stop,max(2,math.ceil((stop-2.81)/1.8)+1))[1:]):
                for xa,xb in ((-2.0,-1.69),(-1.69,0),(0,1.69),(1.69,2.0)):
                    P=[F(xa,y0,0),F(xb,y0,0),F(xb,y1,0),F(xa,y1,0)]
                    zz,mat=sample(original,[v[:2] for v in P]);assert np.all(mat==0) and np.max(abs(zz-4.9375))<.18
                    Q=[(v[0],v[1],float(z+.055)) for v,z in zip(P,zz)]
                    B.quad(12,Q,scale=(.35,.55))
    # Gear fountain on the original stone central dais. It stays outside
    # the walkable routes, making an inventor quarter focal point.
    center=np.array([.18,.28]);F=frame_at(*center,0,-1,8.13)
    B.cylinder(11,0,0,.02,.56,1.80,12,frame=F)
    B.cylinder(22,0,0,.56,.71,1.57,12,8,F)
    for x in (-1.55,1.55):
        B.box(11,(x-.2,-.25,x+.2,.25),(.55,3.0),frame=F)
        B.beam(22,F(x,-.32,.8),F(x,-.32,2.72),.095,0)
    gear(-.53,.05,2.65,1.58,.47,F,8,teeth=12)
    gear(1.53,.12,1.68,.79,.40,F,1,teeth=8)
    B.beam(22,F(-1.7,0,2.67),F(1.7,0,2.67),.13,2)
    lantern(F,0,-.20,4.02,False)
    # Native cobblestone ring at central square, only where exact original
    # walkable island floor is level. Original stump and bridge untouched.
    for r0,r1 in ((5.85,7.5),(7.5,9.15)):
        for k in range(36):
            a=k*math.tau/36;b=(k+1)*math.tau/36
            pts=[(r*math.cos(t),r*math.sin(t)) for r,t in [(r0,a),(r1,a),(r1,b),(r0,b)]]
            zz,mat=sample(original,pts)
            if np.all(abs(zz-4.9375)<.18):
                p=[(x,y,float(z+.045)) for (x,y),z in zip(pts,zz)]
                B.quad(12,p,scale=(.5,.6))
    # Walkable radial route from the bridge onto the island plaza.
    F=frame_at(0,0,-28.52,-26.55,4.9375)
    for y0 in np.arange(9.15,22.,1.5):
        y1=y0+1.5
        for xa,xb in ((-2.15,0),(0,2.15)):
            P=[F(xa,y0,0),F(xb,y0,0),F(xb,y1,0),F(xa,y1,0)]
            zz,mat=sample(original,[v[:2] for v in P])
            if np.all(mat==0) and np.max(abs(zz-4.9375))<.18:
                B.quad(12,[(v[0],v[1],float(z+.045)) for v,z in zip(P,zz)],scale=(.45,.6))
    # Four robust lantern posts at the plaza edges, on exact native floor
    # and away from paths, entrances and bridge.
    for X,Y in [(-12,-1),(-2,-12),(9,-9),(0,11.5)]:
        F=frame_at(X,Y,1,0,foot(X,Y))
        if check_dry(F,(-.7,-.7,.7,.7),.3):lantern(F,0,0,0,True)
    # Find a clean garage/pit spot away from the original asphalt and karts.
    # Use actual tile material / sampled heights rather than guesswork.
    # Preserve exact room/door and road collision even under the awning.
    targets=[(-32,-64),(24,-42),(48,-24),(52,40),(-55,43)]
    def pick_pad(target,width,depth):
        x0,y0=target
        opts=[]
        for dx in range(-10,11,2):
            for dy in range(-10,11,2):
                X=x0+dx;Y=y0+dy;z=foot(X,Y)
                if z<-.16 or z>.8:continue
                for hx,hy in [(1,0),(0,-1),(0,1),(-1,0)]:
                    F=frame_at(X,Y,hx,hy,z)
                    if check_dry(F,(-width/2,-depth/2,width/2,depth/2),.5):
                        # Clearance from original world objects, especially kart starts.
                        dmin=min(math.dist((X,Y),np.asarray(o.place)[:2]/256.) for o in original.groups[0] if o.name!="HOUSE01.DDD")
                        if dmin>=max(width,depth)*.65+2:
                            opts.append((dx*dx+dy*dy+.01*(abs(hx)),X,Y,z,hx,hy,F))
        assert opts,("no safe pit pad",target)
        return min(opts,key=lambda p:p[0])
    _,x,y,z,hx,hy,F=pick_pad(targets[0],8.,5.0)
    # Timber-framed servicing shed with open front and tools: small, warm,
    # medieval workshop by the kart staging area, NOT modern pit concrete.
    B.box(8,(-3.5,-2.1,3.5,2.1),(0,.16),frame=F)
    B.box(10,(-3.45,-2,3.45,-1.70),(.17,4.55),frame=F)
    for X in (-3.3,3.3):
        for Y in (-1.8,1.9):
            B.box(10,(X-.17,Y-.17,X+.17,Y+.17),(.17,4.6),frame=F)
        B.beam(11,F(X,1.9,3.25),F(X,.85,4.5),.13,n=4)
    roof=[F(-3.75,-2.35,4.6),F(3.75,-2.35,4.6),F(3.75,2.35,5.25),F(-3.75,2.35,5.25)]
    B.quad(15,roof,double=True);B.beam(11,roof[2],roof[3],.18)
    B.beam(11,roof[0],roof[1],.18);B.beam(11,roof[1],roof[2],.18);B.beam(11,roof[3],roof[0],.18)
    for xx in (-2.0,0,2.0):B.beam(11,F(xx,-2.32,4.62),F(xx,2.32,5.27),.12,n=4)
    for X in (-2.2,2.1):table(F,X,-.8,1.75,1.15)
    gear(-2.2,-.8,2.4,.65,.24,F,8,teeth=8)
    crate(F,2.15,-.65,1.76,.55);barrel(F,2.95,.8,.17,.42,.96)
    for X in (-2.9,2.9):lantern(F,X,1.7,3.0,False)
    resident_specs.append((4,F(1.35,1.1,.20),math.atan2(hy,hx)))
    pit=(x,y,z,hx,hy)
    # Selected workshop lanterns and crystal seams on dry banks only. These
    # low-profile additions never touch the asphalt. Original stalags stay.
    candidates=[(-67,0),(-56,-32),(-40,-60),(-5,-40),(58,-16),(60,20),(47,49),(-50,28),(-12,61),(28,-63)]
    marked=[]
    for X,Y in candidates:
        F=frame_at(X,Y,1,0,foot(X,Y))
        if foot(X,Y)<-.16 or foot(X,Y)>.8 or not check_dry(F,(-1.35,-1.35,1.35,1.35),.35):continue
        if any(math.dist((X,Y),np.asarray(o.place)[:2]/256.)<3.2 for o in original.groups[0]):continue
        if math.dist((X,Y),pit[:2])<6:continue
        lantern(F,-.35,0,0,True);crystals(F,.65,-.35,0,.65)
        marked.append((X,Y))
    # Place five inventor class residents with 100% spawn probability. These
    # are new neutral non-colliding dialogue NPCs, not shops nor vehicles.
    for role,(x,y,z),a in resident_specs:
        raw=b"CGNWORK.RUN".ljust(13,b"\0")
        facing=round(a*256/(2*math.pi))%256
        room.groups[0].append(srf.Thing(raw,248+role,2,facing,tuple(round(c*256) for c in (x,y,z))))
    room=B.finish()
    # Exact original functional data check (discrete spawn groups keep
    # relative order of all original script objects, particles and models).
    assert room.walls==original.walls and room.head==original.head
    assert np.array_equal(room.verts[:len(original.verts)],original.verts)
    for slot in (0,1,2,3,4,5,6,7,14,17,18,19,20,21,24,25,28,29,30,31):
        assert np.array_equal(room.tris[slot],original.tris[slot]),slot
        assert room.names[slot]==original.names[slot] and room.flags[slot]==original.flags[slot]
    assert np.array_equal(room.minimap,original.minimap)
    assert [o.pack() for o in room.groups[0][:-5]]==[o.pack() for o in original.groups[0] if o.name!="HOUSE01.DDD"]
    # All four purchasing thresholds must stay beneath the original
    # elevated native PSHOP. The actual player floor must not be an overhead beam.
    blocking=tuple(i for i in range(32) if room.blocks(i))
    for mark in (obj for obj in room.groups[0] if obj.name=="PSHOP.RUN"):
        xyz=np.asarray(mark.place)/256.;ground=sample(room,[xyz[:2]],blocking)[0][0]
        assert 2.5<xyz[2]-ground<9.,("blocked shop entrance",mark.detail&15,xyz,ground)
    return room,{"pit":pit,"lamps":marked,"residents":resident_specs,"triangles":room.triangles(),"vertices":len(room.verts),"uvs":len(room.uvs),"added":dict(enumerate(B.added))}

if __name__=="__main__":
    import argparse,pathlib
    from sfpipe import srf
    p=argparse.ArgumentParser();p.add_argument("source",type=pathlib.Path);p.add_argument("outdir",type=pathlib.Path)
    args=p.parse_args();args.outdir.mkdir(parents=True,exist_ok=True)
    old=srf.decode(args.source.read_bytes(),"CAVESTN0.SRF")
    new,report=make_city(old,srf)
    (args.outdir/"CAVESTN0.SRF").write_bytes(srf.encode(new))
    (args.outdir/"GNTOOLS.JPG").write_bytes(create_atlas())
    print(json.dumps(report,indent=2))
