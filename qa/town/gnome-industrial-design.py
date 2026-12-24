#!/usr/bin/env python3
"""Industrial Gnome borough: stone, iron, copper machines and cavern glow."""
import io, math, copy, random, json, base64
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt

def create_atlas():
    # Room-local low-resolution painted materials and clear English shop signs.
    # Use a deterministic palette; each tile has a dark inked perimeter.
    cols=[(138,82,43),(63,93,91),(43,48,54),(78,66,54),
          (112,101,73),(68,78,75),(54,145,160),(251,174,42),
          (190,128,49),(234,184,89),(47,73,88),(117,58,37)]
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
    for n,(name,color) in enumerate([("SUPPLIES",(50,57,57)),("WORKSHOP",(69,49,36)),("ARMOR",(48,58,67)),("ARCANA",(45,63,69))]):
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


def industrial_textures():
    """Original, cartoony seamless dark stone/metal textures; no borrowed
    reference pixels. Native room-local JPGs, not global texture changes."""
    N=256
    rng=random.Random(884)
    def jpg(im):
        out=io.BytesIO();im.save(out,"JPEG",quality=94,subsampling=0);return out.getvalue()
    def value(c,d):return tuple(max(0,min(255,int(x+d))) for x in c)
    def stone(base,nx,ny,rough=False):
        im=Image.new("RGB",(N,N),(18,21,23));D=ImageDraw.Draw(im)
        w=N/nx;h=N/ny
        for row in range(-1,ny+1):
            xoff=w*.5*(row&1)
            for col in range(-1,nx+1):
                x=col*w+xoff;y=row*h;delta=rng.randint(-14,15)
                q=[(x+3,y+3),(x+w-3,y+3),(x+w-2,y+h-4),(x+w-5,y+h-2),(x+3,y+h-3)]
                if rough:q=[(x+3,y+rng.randint(2,7)),(x+w-6,y+rng.randint(2,7)),(x+w-2,y+h*.4),(x+w-6,y+h-rng.randint(3,8)),(x+w*.27,y+h-3),(x+2,y+h*.58)]
                D.polygon(q,fill=value(base,delta),outline=(24,26,27),width=2)
                D.line([q[0],q[1]],fill=value(base,delta+20),width=2)
                D.line([q[-1],q[0]],fill=value(base,delta+12),width=1)
                for _ in range(8):
                    px=int(x+rng.uniform(7,w-7));py=int(y+rng.uniform(5,h-5))
                    D.line((px,py,px+rng.randint(2,7),py+rng.randint(-1,1)),fill=value(base,delta+rng.choice([-11,9])),width=1)
        return im
    def metal(base,roof=False,deck=False):
        im=Image.new("RGB",(N,N),value(base,-15));D=ImageDraw.Draw(im)
        sx=64 if roof else 85;sy=64 if roof else (64 if deck else 128)
        for y in range(-sy,N+sy,sy):
            for x in range(-sx,N+sx,sx):
                d=rng.randint(-9,9)
                for k in range(sy):
                    c=value(base,d+9*math.cos(k/sy*math.pi)-6*(k>sy-5))
                    D.line((x+2,y+k,x+sx-3,y+k),fill=c)
                D.rectangle((x,y,x+sx-1,y+sy-1),outline=(17,21,23),width=3)
                D.line((x+4,y+3,x+sx-5,y+3),fill=value(base,22),width=2)
                if roof:
                    D.line((x+3,y+3,x+3,y+sy-5),fill=(119,93,66),width=2)
                if deck:
                    for j in range(10,sy-8,11):
                        for k in range(10,sx-8,13):
                            D.rounded_rectangle((x+k,y+j,x+k+6,y+j+3),1,fill=(30,32,34),outline=(75,69,57))
                for xx in (x+7,x+sx-7):
                    for yy in (y+7,y+sy-7):
                        D.ellipse((xx-3,yy-3,xx+3,yy+3),fill=(24,23,23),outline=(112,88,61),width=1)
                        D.point((xx-1,yy-2),fill=(176,140,78))
        return im
    glow=Image.new("RGB",(512,512),(18,21,25));D=ImageDraw.Draw(glow)
    cols=[(230,123,31),(84,167,167),(252,195,65),(156,75,26),
          (255,190,54),(154,88,31),(255,107,15),(35,183,242),
          (232,121,29),(255,182,56),(43,151,200),(170,103,34),
          (251,132,24),(190,130,50),(26,167,240),(255,212,91)]
    for n,c in enumerate(cols):
        x=(n%4)*128;y=(n//4)*128
        for j in range(128):
            for i in range(128):
                f=0.48+0.52*math.exp(-((i-61)**2+(j-66)**2)/3500.)
                glow.putpixel((x+i,y+j),tuple(int(v*f) for v in c))
        if n in (6,12):
            for k in range(8):
                xx=x+11+k*15;D.line((xx,y+4,xx,y+124),fill=(44,34,25),width=5)
                D.line((xx+3,y+4,xx+3,y+124),fill=(161,96,32),width=2)
            D.rectangle((x+4,y+4,x+124,y+124),outline=(47,31,24),width=5)
        elif n in (7,10,14):
            D.polygon([(x+32,y+18),(x+73,y+40),(x+27,y+77)],fill=(109,223,255))
            D.polygon([(x+96,y+43),(x+113,y+67),(x+83,y+104)],fill=(76,186,233))
        else:
            D.rectangle((x+6,y+6,x+122,y+122),outline=(76,46,22),width=3)
    return {"GNROCK.JPG":jpg(stone((72,79,83),5,6,True)),
            "GNSTONE.JPG":jpg(stone((83,88,89),4,6)),
            "GNFLOOR.JPG":jpg(stone((84,85,83),5,5)),
            "GNIRON.JPG":jpg(metal((66,73,77))),
            "GNROOF.JPG":jpg(metal((53,60,64),roof=True)),
            "GNDECK.JPG":jpg(metal((70,70,69),deck=True)),
            "GNGLOW.JPG":jpg(glow),
            "GNTOOLS.JPG":create_atlas()}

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
        if slot in (22,23,27):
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
        if r>=.16 and slot!=22:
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


def make_layout(room,srf):
    before=copy.deepcopy(room)
    # Only native data. Reserve original texture slots for wall, track,
    # stalagmites and mailbox models; all terrain is authored anew.
    room.verts=np.zeros((0,3),np.int64);room.uvs=np.zeros((0,2),np.int64)
    room.tris=[np.zeros((0,3,2),np.int64) for _ in range(32)]
    room.groups=[[] for _ in before.groups]
    B=Builder(room)
    mats={0:("GNROCK",5),1:("GNROCK",35),2:("GNROCK",35),3:("GNROCK",35),
          4:("GNROCK",0),5:("GNROCK",0),6:("GNROCK",0),
          7:("GNFLOOR",5),8:("GNSTONE",0),9:("GNSTONE",2),
          10:("GNIRON",0),11:("GNIRON",2),12:("GNFLOOR",5),
          13:("GNROOF",2),15:("GNDECK",5),16:("GNSTONE",0),
          18:("GNROCK",0),19:("GNROCK",0),
          22:("GNTOOLS",34),23:("MPCP05A",0),26:("GNDECK",2),27:("GNGLOW",98)}
    for i,(n,f) in mats.items():room.names[i]=n.encode().ljust(8,b'\0');room.flags[i]=f
    def frame_at(x,y,dx,dy,z):
        d=math.hypot(dx,dy);dx/=d;dy/=d
        return lambda a,b,c: (x+dy*a+dx*b,y-dx*a+dy*b,z+c)
    def rect(F,x0,y0,x1,y1,z,slot=12,scale=(1.,1.),z2=None):
        if z2 is None:z2=z
        B.quad(slot,[F(x0,y0,z),F(x1,y0,z),F(x1,y1,z2),F(x0,y1,z2)],scale=scale)
    def tiled_rect(F,x0,y0,x1,y1,z,slot=12,step=3.,z2=None):
        if z2 is None:z2=z
        nx=max(1,math.ceil((x1-x0)/step));ny=max(1,math.ceil((y1-y0)/step))
        for a in range(nx):
            for b in range(ny):
                xa=x0+(x1-x0)*a/nx;xb=x0+(x1-x0)*(a+1)/nx
                ya=y0+(y1-y0)*b/ny;yb=y0+(y1-y0)*(b+1)/ny
                za=z+(z2-z)*b/ny;zb=z+(z2-z)*(b+1)/ny
                rect(F,xa,ya,xb,yb,za,slot,scale=(.60,.65),z2=zb)
    def wall_radius(t):return 102.1+1.5*math.cos(3*t+.3)+.8*math.sin(7*t)
    def road_out(t):return 78.7+2.0*math.cos(2*t)-1.2*math.cos(4*t)
    def road_in(t):return road_out(t)-18.5
    def island_r(t):return 49.1+1.0*math.sin(2*t+.2)
    def P(r,t,z):return (r*math.cos(t),r*math.sin(t),z)
    angles=[];poly=[];newwalls=[]
    for vi,flag in before.walls:
        x,y,z=np.asarray(before.verts[vi])/256.;t=math.atan2(y+5.5,x)%math.tau
        v=P(wall_radius(t),t,0.0);angles.append(t);poly.append(v[:2])
        newwalls.append((B.vi(v),flag))
    room.walls=newwalls
    # Full map footprint is retained in the minimap collision polygon,
    # including the river and outer rock. It follows the real authored wall.
    vc=B.vi((0.,0.,0.01))
    room.minimap=np.asarray([(vc,newwalls[i][0],newwalls[(i+1)%len(newwalls)][0]) for i in range(len(newwalls))],np.int64)
    # Resample at exact exterior vertices and regular angular stations;
    # ray-edge intersections ensure floor meets every native wall, no gaps.
    ang=sorted(set(round(t,9) for t in angles+[k*math.tau/96 for k in range(96)]))
    def actual_wall(t):
        u=np.array([math.cos(t),math.sin(t)]);best=1e9
        for i,a in enumerate(poly):
            a=np.asarray(a);b=np.asarray(poly[(i+1)%len(poly)]);v=b-a
            den=u[0]*v[1]-u[1]*v[0]
            if abs(den)<1e-9:continue
            r=(a[0]*v[1]-a[1]*v[0])/den
            s=(a[0]*u[1]-a[1]*u[0])/den
            if r>0 and -.000001<=s<=1.000001:best=min(best,r)
        assert best<109,(t,best)
        return best
    def ring(fn0,fn1,z0,z1,slot,paint=False):
        length=0
        for i,t in enumerate(ang):
            u=ang[(i+1)%len(ang)];u+=math.tau if u<t else 0
            a,b=P(fn0(t),t,z0),P(fn1(t),t,z1)
            c,d=P(fn1(u),u,z1),P(fn0(u),u,z0)
            if paint:
                nxt=length+math.dist(a[:2],d[:2])/7.0
                B.quad(slot,[a,b,c,d],uv=[(0,length),(1,length),(1,nxt),(0,nxt)])
                length=nxt
            else:B.quad(slot,[a,b,c,d],scale=(max(.25,math.dist(a[:2],b[:2])/6),max(.25,math.dist(a[:2],d[:2])/6)))
    # Wider uninterrupted 18.5ft race pavement, sidewalks and generous outer
    # dry land. No collision geometry on the driving surface.
    ring(road_out,actual_wall,.30,.00,0)
    ring(road_in,road_out,.30,.30,17,True)
    ring(lambda t:road_in(t)-2.2,road_in,0.12,.30,12)
    ring(lambda t:road_in(t)-3.25,lambda t:road_in(t)-2.2,-3.0,.12,4)
    ring(island_r,lambda t:road_in(t)-3.25,-3.0,-3.0,0)
    ring(island_r,lambda t:road_in(t)-2.2,0.0,0.0,31)
    ring(lambda t:island_r(t)-1.0,island_r,2.8,-3.0,8)
    # Stone island has segmented, livable flat floor. The old hamlet inside
    # the racing circle was replaced by a ~96ft-diameter urban island.
    for r in (0.0,.27,.53,.76,.95,1.0):
        if r==1.0:break
        s={0.:.27,.27:.53,.53:.76,.76:.95,.95:1.}[r]
        ring(lambda t,r=r:r*(island_r(t)-1),lambda t,s=s:s*(island_r(t)-1),2.8,2.8,0)
    # Crossing at two banks. Both are ramps with a walkable wood deck,
    # neither extends on top of the race lane.
    bridges=[]
    for t in (-math.pi/2,-2.53):
        r0=island_r(t)-1.8;r1=road_in(t)-.25
        F=frame_at(0,0,math.cos(t),math.sin(t),0)
        tiled_rect(F,-3.25,r0,3.25,r1,2.85,15,step=2.5,z2=.32)
        for a in (-3.05,3.05):
            for b in np.arange(r0+.35,r1-.35,2.4):
                h=2.85+(b-r0)/(r1-r0)*(.32-2.85)
                B.box(10,(a-.15,b-.15,a+.15,b+.15),(h,h+1.22),frame=F)
            B.beam(11,F(a,r0,3.85),F(a,r1,1.32),.16,n=4)
            B.beam(11,F(a,r0,3.38),F(a,r1,.85),.10,n=4)
        for b in (r0+3,r1-3):
            for a in (-2.55,2.55):
                B.box(8,(a-.38,b-.38,a+.38,b+.38),(-3.0,2.85+(b-r0)/(r1-r0)*(.32-2.85)),frame=F)
        bridges.append((t,r0,r1))
    W=frame_at(0,0,0,1,0)
    # Broad main street enters from the south. West branch links the
    # second bridge to the lower village without any buildings on the exit.
    tiled_rect(W,-6,-46,6,11,2.84,12)
    tiled_rect(W,-38,-10,38,3,2.86,12)
    # Raised northern terrace is a distinct usable level rather than a
    # disconnected scenic wall. Retaining stone fronts flank the ramp.
    ZTOP=8.3
    B.box(8,(-33.0,10.,33.,37.),(2.8,ZTOP),frame=W)
    tiled_rect(W,-33.,10.,33.,37.,ZTOP+.02,12)
    # Straight sloped central avenue: 5.5ft rise over 20ft.
    tiled_rect(W,-6.5,-10,6.5,10,2.88,12,step=2.6,z2=ZTOP+.02)
    for x in (-6.5,6.5):
        B.quad(8,[W(x,-10,2.8),W(x,10,2.8),W(x,10,ZTOP+.02),W(x,-10,2.88)],double=True)
    # Additional side stairs, six broad flights each <=.56ft rise/tread.
    for x in (-20,20):
        for k in range(10):
            y=0+k;z=2.8+(ZTOP-2.8)*(k+1)/10
            B.box(8,(x-2.3,y,x+2.3,y+1),(2.8,z),frame=W)
            rect(W,x-2.3,y+.015,x+2.3,y+.995,z+.025,12)
        for xx in (x-2.38,x+2.38):
            B.beam(11,W(xx,0,3.85),W(xx,10,ZTOP+1.0),.13,n=4)
    # Top terrace retaining edge and trim only at inaccessible sections.
    for x0,x1 in ((-33,-22.6),(-17.4,-6.6),(6.6,17.4),(22.6,33)):
        B.box(8,(x0,9.76,x1,10.0),(ZTOP-.12,ZTOP+.68),frame=W)
        B.beam(11,W(x0,9.88,ZTOP+.76),W(x1,9.88,ZTOP+.76),.13,n=4)
    # Wide shared timber gallery on the terrace joins the residential rows.
    tiled_rect(W,-31.5,17.,31.5,23.5,ZTOP+.045,15,step=2.4)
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
                p=[point(rim[i],side*depth/2),point(rim[j],side*depth/2),point(inner[j],side*depth/2),point(inner[i],side*depth/2)]
                B.quad(22,p[::-1] if (side==1)==(axis=="y") else p,tile)
            B.quad(22,[point(rim[i],-depth/2),point(rim[j],-depth/2),point(rim[j],depth/2),point(rim[i],depth/2)],tile)
            B.quad(22,[point(inner[i],-depth/2),point(inner[i],depth/2),point(inner[j],depth/2),point(inner[j],-depth/2)],2)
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
            B.box(8,(x-.34,y-.34,x+.34,y+.34),(z,z+.19),frame=F)
            B.box(11,(x-.14,y-.14,x+.14,y+.14),(z+.19,z+3.15),frame=F)
            z+=3.15
        B.box(22,(x-.35,y-.35,x+.35,y+.35),(z,z+.12),tile=8,frame=F)
        B.box(22,(x-.28,y-.28,x+.28,y+.28),(z+.12,z+.83),tile=7,frame=F)
        # Copper rim and the atlas's dark borders imply mullions; no tiny bars.
        B.box(22,(x-.39,y-.39,x+.39,y+.39),(z+.83,z+.97),tile=8,frame=F)
        B.cylinder(22,x,y,z+.97,z+1.10,.15,4,0,F)
    def crystals(F,x,y,z=0,scale=1):
        for off,r,h in [((0.,0.),.45,1.8),((.63,.24),.32,1.05),((-.41,.52),.28,1.3)]:
            X=x+off[0]*scale;Y=y+off[1]*scale;r*=scale;h*=scale
            a=[F(X+r*math.cos(i*math.pi/3),Y+r*math.sin(i*math.pi/3),z) for i in range(6)]
            b=[F(X+.13*scale+r*.72*math.cos(i*math.pi/3),Y+r*.72*math.sin(i*math.pi/3),z+h*.8) for i in range(6)];peak=F(X+.24*scale,Y,z+h)
            for i in range(6):
                j=(i+1)%6;B.quad(27,[a[i],a[j],b[j],b[i]],7)
                B.tri(27,[b[i],b[j],peak],B.uv4(27,7)[:3])

    # Residential and workshop houses deliberately share one architecture:
    # same 10x8.4 modules, slate double pitched roof, timber framed cream
    # plaster and stone plinth. Identity is equipment, not disparate roofs.
    residents=[];shops={};buildings=[];rowstats=[];vents=[]

    # Narrow, repeating masonry industrial modules; never timber/plaster
    # cottages. Taller dark iron roof, deep arched warm-lit windows,
    # architectural scale steam pipes, riveted ribs and chimney stacks.
    def arched(F,x,y,z,w=1.7,h=2.7,tile=9):
        r=w*.5;hh=h-r
        poly=[(-r,0),(r,0),(r,hh)]+[(r*math.cos(k*math.pi/5),hh+r*math.sin(k*math.pi/5)) for k in range(1,6)]
        cx,cz=0,h*.45; p=[F(x+u,y,z+v) for u,v in poly];core=F(x+cx,y,z+cz)
        tx=(tile%4)/4+.010;ty=(tile//4)/4+.010
        def uv(a,b):return (tx+.23*(a/r+1)*.5,ty+.23*(1-b/h))
        # Dark metal arch surround is a true fitted single-sided rim;
        # no unnecessary round beams/double faces on six windows per bay.
        outer=[F(x+u*1.105,y+.025,z+v+(v/h-.5)*.14) for u,v in poly]
        inner=[F(x+u,y+.028,z+v) for u,v in poly]
        for i in range(len(p)):
            j=(i+1)%len(p)
            B.tri(27,[core,p[j],p[i]],[uv(cx,cz),uv(*poly[j]),uv(*poly[i])])
            B.quad(22,[outer[i],outer[j],inner[j],inner[i]][::-1],tile=2)
        B.beam(22,F(x,y+.045,z),F(x,y+.045,z+h),.075,2,4)
        if w>2.1:B.beam(22,F(x-r,y+.045,z+hh*.58),F(x+r,y+.045,z+hh*.58),.065,2,4)
    def sign(F,kind):
        n=kind;u=n/4
        p=[F(-2.03,2.94,3.84),F(2.03,2.94,3.84),F(2.03,2.94,4.91),F(-2.03,2.94,4.91)]
        B.quad(22,p[::-1],double=True,uv=[(u+.008,.758),(u+.242,.758),(u+.242,.992),(u+.008,.992)])
        for p0,p1 in zip(p,p[1:]+p[:1]):B.beam(22,p0,p1,.10,8,4)
    def pipe_path(F,pts,r=.34,tile=0,joints=True):
        for p,q in zip(pts,pts[1:]):
            A,C=F(*p),F(*q);B.beam(22,A,C,r,tile,6)
            if joints and math.dist(A,C)>1.15:
                vec=np.asarray(C)-A;A1=np.asarray(A)+vec*.10;C1=np.asarray(A)+vec*.18
                B.beam(22,A1,C1,r*1.23,8,6)
        if joints:
            for p,q in zip(pts[-2:-1],pts[-1:]):
                A,C=np.asarray(F(*p)),np.asarray(F(*q));v=C-A
                B.beam(22,C-v*.13,C,r*1.21,8,6)
    def pipe(F,x,y,z,hand=1,large=True):
        r=.38 if large else .24
        pts=[(x,y,z),(x,y,z+4.4),(x-hand*.86,y,z+5.25),(x-hand*.86,y-.90,z+6.0)]
        pipe_path(F,pts,r,0)
        for j in range(4):
            q=j*math.pi/2;B.beam(22,F(x,y+.38,z+1.40),F(x+.54*math.cos(q),y+.38,z+1.40+.54*math.sin(q)),.095,8,4)
        B.beam(22,F(x,y+.22,z+1.4),F(x,y+.57,z+1.4),.20,2,6)
    def chimney(F,x,y,z,r=.57,h=5.4,smoke=True):
        B.cylinder(8,x,y,z,z+h*.35,r*1.25,6,frame=F)
        B.cylinder(22,x,y,z+h*.32,z+h,r,6,2,F)
        B.cylinder(22,x,y,z+h*.38,z+h*.38+.17,r*1.13,6,8,F)
        B.cylinder(22,x,y,z+h-.20,z+h+.12,r*1.29,6,2,F)
        if smoke:vents.append(F(x,y,z+h+.2))
    def module(F,orn,kind=None,worker=None,pit=False):
        w=5.0;d=8.4;low=2.80;eave=9.35;ridge=13.75
        # Solid dark stone masonry. Distinct iron belts/pilasters and tall
        # recessed industrial windows; same building envelope in each row.
        B.box(8,(-w,-d,w,.02),(0,.17),frame=F)
        for r in [(-w,-d,w,-d+.42),(-w,-d+.42,-w+.42,0),(w-.42,-d+.42,w,0)]:
            B.box(8,r,(.17,eave),frame=F)
        for r in [(-w,-.36,-1.94,0),(1.94,-.36,w,0)]:
            B.box(8,r,(.17,eave),frame=F)
        # The dark lintel is an overhead surface, not a collision trap.
        B.box(9,(-w,-.36,w,0),(4.80,eave),frame=F)
        # Portal: blackened iron arch with thick bronze surround. Actual
        # store entrances stay open at floor; residences have riveted doors.
        for x in (-1.99,1.99):
            B.box(10,(x-.24,-.55,x+.23,.16),(.17,3.40),frame=F)
        arc=[F(2.0*math.cos(k*math.pi/10),.16,3.40+1.38*math.sin(k*math.pi/10)) for k in range(11)]
        for p,q in zip(arc,arc[1:]):B.beam(22,p,q,.20,8,6)
        if kind is None and not pit:
            B.box(10,(-1.91,-.32,1.91,-.03),(.17,4.20),frame=F)
            B.beam(22,F(0,.09,.18),F(0,.09,4.12),.12,8,4)
            for x in (-.69,.69):
                B.beam(22,F(x,.13,2.2),F(x+.22,.13,2.2),.10,8,6)
        for x in (-w+.19,w-.19):
            B.box(10,(x-.19,-.45,x+.19,.17),(.18,eave),frame=F)
        for z in (low,4.94,8.95):
            for xa,xb in ((-w-.04,-2.12),(2.12,w+.04)):
                B.box(11,(xa,-.46,xb,.15),(z,z+.25),frame=F)
            if z>4.8:B.box(11,(-w-.04,-.46,w+.04,.15),(z,z+.25),frame=F)
            if z<3.0:
                for x in (-w,w):B.box(11,(x-.12,-d-.05,x+.12,.02),(z,z+.25),frame=F)
        # Warm vertical arches on two levels. Light belongs to the window
        # surfaces rather than bright plaster walls.
        for x in (-3.56,3.56):arched(F,x,.23,1.37,1.42,2.78,9)
        for x in (-2.55,2.55):arched(F,x,.23,5.48,1.73,2.98,9 if orn%3 else 2)
        for x in (-4.47,4.47):B.beam(22,F(x,.18,5.24),F(x,.18,8.90),.11,8,6)
        # Same sloping dark standing-seam iron roof on all thirty-one
        # buildings. Taller chimney silhouettes vary by industrial function.
        prof=[(-5.40,eave),(-3.60,eave+.85),(0,ridge),(3.60,eave+.85),(5.40,eave)]
        ya=-d-.52;yb=.54
        for (x,z),(xx,zz) in zip(prof,prof[1:]):
            B.quad(13,[F(x,ya,z),F(xx,ya,zz),F(xx,yb,zz),F(x,yb,z)],scale=(.95,1.8))
            for y in (ya+.03,yb-.03):
                B.quad(9,[F(x,y,eave-.25),F(xx,y,eave-.25),F(xx,y,zz),F(x,y,z)],double=True)
            B.beam(22,F(x,yb+.06,z),F(xx,yb+.06,zz),.13,2,4)
        B.beam(22,F(0,ya-.12,ridge+.035),F(0,yb+.11,ridge+.035),.15,8,6)
        arched(F,0,yb+.10,eave+.35,1.35,1.75,9)
        # Architectural machinery, not random tiny props. Every connected
        # building exposes a function: water/steam, power, or crystal heat.
        if orn%4==0:
            gear(3.48,.45,7.14,1.18,.26,F,8,teeth=6)
            pipe_path(F,[(3.48,.35,4.45),(3.48,.35,5.3),(4.2,.35,5.9),(4.2,.35,8.95)],.29)
        elif orn%4==1:
            pipe(F,4.40,.43,.6,1);chimney(F,3.55,-d+.87,eave-1.4,.68,6.1,orn%3==1)
        elif orn%4==2:
            gear(-3.42,.46,7.15,1.20,.22,F,8,teeth=9)
            pipe(F,-4.42,.45,.6,-1)
        else:
            pipe(F,4.42,.43,.6,1)
        if orn%4!=1 and orn%3!=2:chimney(F,-3.35,-d+.78,eave-1.6,.54,4.5+(orn%3)*1.75,orn%3==0)
        if kind is not None:
            sign(F,kind);shops[kind]=F(0,1.15,.21)
            if kind==0:
                crate(F,-3.45,.95,.17,.84);barrel(F,-4.05,.9,.17,.39,1.0)
            elif kind==1:
                table(F,-3.35,.8,1.9,.95);gear(-3.3,.8,2.3,.72,.23,F,8,teeth=8)
            elif kind==2:
                table(F,-3.35,.80,1.72,.95)
                p=[F(-3.78,.8,2.75),F(-3.55,.8,2.85),F(-3.35,.8,2.64),F(-3.15,.8,2.85),F(-2.92,.8,2.75),F(-3.10,.8,1.85),F(-3.60,.8,1.85)]
                for p0,p1 in zip(p,p[1:]+p[:1]):B.beam(22,p0,p1,.09,8,4)
                for k in range(1,len(p)-1):B.tri(22,[p[0],p[k],p[k+1]],B.uv4(22,2)[:3])
            else:
                table(F,-3.25,.75,1.8,.9);crystals(F,-3.25,.75,1.65,.64)
        if pit:
            table(F,-3.30,.7,1.8,.95);gear(-3.3,.70,2.45,.74,.22,F,8,teeth=8)
            crate(F,3.6,.80,.17,.78);barrel(F,4.05,.4,.17,.38,.86)
        if worker is not None:
            x=3.25 if kind is not None else -3.20
            p=F(x,1.40,.27);f0=F(0,0,0);f1=F(0,1,0)
            residents.append((worker,p,math.atan2(f1[1]-f0[1],f1[0]-f0[0])))
        buildings.append(dict(center=F(0,-4.2,0),front=F(0,0,0),kind=kind,ornament=orn,level=round(F(0,0,0)[2],2)))
    def row(F,count,orn0,roles=None,workers=None,pitindex=None):
        roles=roles or {};workers=workers or {};spacing=10.8
        span=(count-1)*spacing/2+5.4
        tiled_rect(F,-span,0,span,3.45,.18,15,step=2.6)
        # Linked iron galleries, common roof canopy and a large copper
        # service conduit crossing every storefront at high level.
        rect(F,-span,-.12,span,3.40,5.25,13,scale=(count*1.4,.9),z2=4.96)
        B.beam(22,F(-span,3.40,4.95),F(span,3.40,4.95),.18,2,6)
        pipe_path(F,[(-span,.44,8.95),(span,.44,8.95)],.38,0)
        for j in range(count+1):
            x=-span+j*spacing
            B.box(10,(x-.20,3.16,x+.20,3.45),(.18,5.0),frame=F)
            B.beam(22,F(x,3.3,3.55),F(x,2.35,4.82),.14,2,4)
            if j<count:
                B.beam(22,F(x,.44,8.95),F(x+1.1,.44,8.95),.48,8,8)
        for j in range(count):
            x=(j-(count-1)/2)*spacing
            G=lambda a,b,c,x=x:F(a+x,b,c)
            module(G,orn0+j,roles.get(j),workers.get(j),j==pitindex)
            # Consistent lantern per bay, beside door on front support.
            if j%2==0:lantern(G,4.4,.24,2.80,False)
        rowstats.append(dict(count=count,origin=F(0,0,0),width=2*span,level=F(0,0,0)[2]))
    # Lower market: two long parallel blocks beside broad central street,
    # four original shops and two houses, not stand-alone huts.
    row(frame_at(-13.3,-18.5,1,0,2.8),3,0,{0:0,1:1},{0:0,1:1})
    row(frame_at(13.3,-18.5,-1,0,2.8),3,2,{1:2,2:3},{1:2,2:3})
    # Back-to-back buildings double the dense settled frontage, making
    # the inner borough a true city block, with canal-side service lanes.
    row(frame_at(-30.3,-16.3,-1,0,2.8),3,24)
    row(frame_at(30.3,-16.3,1,0,2.8),3,27)
    # High iron gantry connects the machinery belts of the two blocks;
    # nonheight visual deck keeps the existing ground road unobstructed.
    F=frame_at(0,-18.4,0,1,2.8)
    B.box(26,(-13.85,-1.55,13.85,1.55),(9.50,9.72),frame=F)
    for y in (-1.50,1.50):
        B.beam(22,F(-13.85,y,9.80),F(13.85,y,9.80),.19,2,6)
        B.beam(22,F(-13.85,y,11.27),F(13.85,y,11.27),.14,2,6)
        for x in np.arange(-13.25,13.1,2.7):
            B.beam(11,F(x,y,9.77),F(x,y,11.24),.12,n=4)
            B.beam(22,F(x,y,9.80),F(x+2.5,y,11.24),.09,2,4)
    pipe_path(F,[(-13.8,-1.8,9.03),(13.8,-1.8,9.03)],.52,0)
    pipe_path(F,[(-13.8,1.8,9.10),(13.8,1.8,9.10)],.37,0)
    # Northern upper terrace: long contiguous five-house row, then two
    # matching return houses enclosing the elevated workshop plaza.
    row(frame_at(0,27,-0.,-1,8.3),5,4,workers={1:5,3:6})
    row(frame_at(-23.5,16.0,1,0,8.3),1,10,workers={0:7})
    row(frame_at(23.5,16.0,-1,0,8.3),1,11)

    # Central steam furnace, copper pressure vessels and an oversized
    # mechanism rather than a decorative fountain. It is a coherent
    # industrial landmark, with fiery grated windows and practical pipes.
    F=frame_at(0,-27,0,-1,2.8)
    B.box(8,(-2.25,-2.25,2.25,2.25),(0,.38),frame=F)
    B.box(10,(-1.92,-1.70,1.92,1.63),(.38,4.90),frame=F)
    B.box(11,(-2.02,-1.79,2.02,1.79),(4.65,5.03),frame=F)
    arched(F,0,1.68,.80,2.6,3.7,6)
    for x in (-1.61,1.61):
        B.beam(22,F(x,1.76,.47),F(x,1.76,4.90),.16,8,6)
    for x in (-1.08,0.0,1.08):B.beam(22,F(x,1.82,.82),F(x,1.82,3.84),.075,2,4)
    B.cylinder(22,0,-.72,5.,8.35,1.22,12,2,F)
    B.cylinder(22,0,-.72,5.1,5.40,1.31,12,8,F)
    B.cylinder(22,0,-.72,8.05,8.5,1.34,12,8,F)
    chimney(F,0,-.72,8.3,.68,4.65,True)
    # Large power wheel stands directly on the furnace mechanism.
    gear(2.35,1.82,3.33,1.57,.33,F,8,teeth=12)
    pipe_path(F,[(-1.83,0,.5),(-1.83,0,3.75),(-1.2,0,4.45),(-1.2,-.72,6.3)],.37,0)
    pipe_path(F,[(1.50,-1.5,.4),(1.5,-1.50,5.0),(.78,-1.50,5.75),(.78,-.72,6.65)],.33,0)
    # Upper powerhouse towers: boilers and smokestacks are built into the
    # highest masonry district, with amber light bands and metal trim.
    for x,rad,H in [(-19.,1.48,8.5),(0.,2.15,11.4),(19.,1.57,7.6)]:
        G=frame_at(x,33.8,0,-1,8.3)
        B.cylinder(8,0,0,9.4,14.2,rad,10,frame=G)
        B.cylinder(22,0,0,14.05,14.2+H*.55,rad*.84,10,2,G)
        for z in (10.0,13.5,14.4+H*.36):
            B.cylinder(22,0,0,z,z+.22,rad*(1.08 if z<14 else .94),10,8,G)
        arched(G,0,rad+.035,11.0,rad*.84,2.2,9)
        chimney(G,0,0,14.1+H*.52,rad*.45,H*.50,True)
    # Large elevated copper train across the industrial terrace facade.
    G=frame_at(0,23.0,0,1,8.3)
    pipe_path(G,[(-30,0,6.7),(-27.9,0,8.6),(27.9,0,8.6),(30,0,6.7)],.55,0)
    for X,Y in [(-8,-37),(8,-37),(-8,-11),(8,-11),(-10,6),(10,6),(-17,20),(17,20)]:
        z=8.3 if Y>=10 else 2.8;lantern(frame_at(X,Y,0,1,z),0,0,0)
    # Blue crystal growth marks the cavern service lanes and shore.
    for X,Y in [(-35,-30),(35,-30),(-43,4),(43,4),(-26,35.6),(26,35.6)]:
        z=8.3 if Y>=10 and abs(X)<33 and Y<=37 else 2.8
        crystals(frame_at(X,Y,0,1,z),0,0,0,1.25)
    # Residential neighborhoods outside the racetrack on their own
    # gently raised stone terraces. Same modules, common frontage. Pit
    # workshop is included in the south row, close to the starting grid.
    outer=[]
    for n,(theta,level) in enumerate([(0.,2.1),(math.pi/2,4.2),(2.59,2.1),(-math.pi/2,2.10)]):
        c,s=math.cos(theta),math.sin(theta);R=89.25;F=frame_at(R*c,R*s,-c,-s,0)
        span=16.45
        B.box(8,(-span,-9.0,span,5.0),(.04,level),frame=F)
        tiled_rect(F,-span,-9,span,5,level+.025,12,step=2.8)
        # Side promenade and front access: higher north terrace gains a
        # longer tangent ramp, others have modest sloped entry ramps.
        if level>3:
            # Ramp runs along the front of the row, not across the track.
            def G(x,y,z):return F(y,-x+7.2,z)
            tiled_rect(G,-1.9,-16.0,1.9,-1.0,.26,15,step=2.2,z2=level+.03)
            for a in (-1.92,1.92):B.beam(11,G(a,-16,.95),G(a,-1,level+.75),.10,n=4)
            tiled_rect(F,-1.05,3.30,4.5,6.8,level+.035,15,step=2.4)
        else:
            yend=R-road_out(theta)-.75
            assert yend>7.8
            tiled_rect(F,-2.6,5,2.6,yend,level+.020,15,step=2.1,z2=.32)
            for a in (-2.55,2.55):B.beam(11,F(a,5,level+.88),F(a,yend,1.15),.11,n=4)
        G=lambda x,y,z:F(x,y,z+level)
        row(G,3,12+n*3,workers={1:4} if n==3 else ({1:5+n%3}),pitindex=1 if n==3 else None)
        outer.append((theta,level))
        for xx in (-13.5,13.5):lantern(G,xx,4.12,.025)
    # Visible stone/copper gateway approach at the original linked passage;
    # keep its clear path and all building footprints off the road.
    dooridx=next(i for i,w in enumerate(before.walls) if w[1]&15>=3)
    a=np.asarray(poly[dooridx]);b=np.asarray(poly[(dooridx+1)%len(poly)])
    mid=(a+b)/2;t=math.atan2(mid[1],mid[0]);F=frame_at(0,0,math.cos(t),math.sin(t),0)
    rb=road_out(t)+.2;re=np.linalg.norm(mid)-.70
    tiled_rect(F,-3.6,rb,3.6,re,.32,12,step=2.9,z2=.075)
    # Use real original object records with relocated coordinates. All
    # gameplay kinds, flags and identities are retained, not fabricated.
    def rawplace(o,p,facing=None):
        o=copy.deepcopy(o);o.place=tuple(round(c*256) for c in p)
        if facing is not None:o.facing=round(facing*256/math.tau)%256
        return o
    origshops={o.detail&15:o for o in before.groups[0] if o.name=="PSHOP.RUN"}
    for kind,p in shops.items():room.groups[0].append(rawplace(origshops[kind+4],p))
    # Original four actual driveable karts grid: two columns each lane
    # on the continuous ring. The native PRACE script handles camera.
    karts=[o for o in before.groups[0] if o.name=="CKART.RUN"]
    start=-math.pi/2-.19
    for j,o in enumerate(karts):
        t=start+(j//2)*.12;r=(road_in(t)+road_out(t))*.5+(-3.45 if j%2==0 else 3.45)
        room.groups[0].append(rawplace(o,P(r,t,.30),t+math.pi/2))
    rp=next(o for o in before.groups[0] if o.name=="PRACE.RUN")
    room.groups[0].append(rawplace(rp,P(road_out(start)+.4,start,.30)))
    # White real race start line across the full track. Grid markings
    # are decorative on the road, not physical barriers.
    t=start-.10;dq=.011
    B.quad(14,[P(road_in(t)+.04,t,.32),P(road_out(t)-.04,t,.32),P(road_out(t+dq)-.04,t+dq,.32),P(road_in(t+dq)+.04,t+dq,.32)],double=True)
    for j in range(4):
        t=start+(j//2)*.12;r=(road_in(t)+road_out(t))*.5+(-3.45 if j%2==0 else 3.45)
        xx,yy,_=P(r,t,0);G=frame_at(xx,yy,math.cos(t+math.pi/2),math.sin(t+math.pi/2),.325)
        for xa,xb in ((-2.8,-2.55),(2.55,2.8)):
            rect(G,xa,-3.2,xb,3.2,0,14)
        rect(G,-2.8,-3.2,2.8,-2.95,0,14)
    # Preserve mailbox and original cave stalag models, now intentionally
    # outside streets and track. Keep decorative cave identity.
    mailbox=next(o for o in before.groups[0] if o.name=="MAILBX00.DDD")
    pp=F(5.6,rb+5.0,.16);room.groups[0].append(rawplace(mailbox,pp,t+math.pi))
    rocks=[o for o in before.groups[0] if o.name.startswith("STALAG")]
    # Stalags spaced along banks between three-house districts and bridge
    # landings, never on road or module platforms.
    locs=[(1.0,85.4),(1.09,85.0),(1.10,89.1),(1.92,85.5),(1.96,88.5),
          (.53,87.2),(.61,88.7),(-.62,87.6),(-.67,89.5),
          (-1.03,85.6),(-2.01,86.0),(-2.06,90.0),(-2.95,87.0)]
    for o,(theta,r) in zip(rocks,locs):
        room.groups[0].append(rawplace(o,P(r,theta,.12)))
    for role,p,a in residents:
        room.groups[0].append(srf.Thing(b"CGNWORK.RUN".ljust(13,b"\0"),248+role,2,round(a*256/math.tau)%256,tuple(round(c*256) for c in p)))
    for p in vents:
        room.groups[0].append(srf.Thing(b"PGNVENT.RUN".ljust(13,b"\0"),240,0,0,tuple(round(c*256) for c in p)))
    # Original secondary groups are intentionally retained (normally empty).
    for i in range(1,len(before.groups)):room.groups[i]=copy.deepcopy(before.groups[i])
    room=B.finish()
    assert [w[1] for w in room.walls]==[w[1] for w in before.walls]
    assert room.head==before.head and room.title==before.title
    assert np.max(np.linalg.norm(room.verts[:,:2]/256.,axis=1))<109.5
    # No high geometry protrudes through the cave boundary; radius also
    # stays safe after actual campaign room rotation.
    clearance=max(math.hypot(x,y)-actual_wall(math.atan2(y,x)%math.tau) for x,y,z in room.verts/256. if z>1)
    assert clearance<-.50,clearance
    assert room.triangles()<48000,(room.triangles(),dict(enumerate(B.added)))
    assert len(shops)==4 and sum(o.name=="CKART.RUN" for o in room.groups[0])==4
    assert len(buildings)==31 and len(residents)==11
    # Shop thresholds must be the real open porch floor, not roofs.
    block=tuple(i for i in range(32) if room.blocks(i))
    for kind,p in shops.items():
        z=sample(room,[p[:2]],block)[0][0]
        assert abs(z-p[2])<.35,(kind,p,z)
    # Resident feet and actual multi-level routes meet native terrain.
    for role,p,t in residents:
        vz=sample(room,[p[:2]],block)[0][0]
        assert abs(vz-p[2])<.42,(role,p,vz)
    for y in np.arange(-9.5,9.6,.8):
        pp=[(x,y) for x in (-4.8,0,4.8)]
        z=sample(room,pp,block)[0]
        want=2.88+(ZTOP+.02-2.88)*(y+10)/20.
        assert np.max(abs(z-want))<.23,(y,z,want)
    # All road samples across both lanes are flat, continuous and free of
    # static obstacles. Native path/finish proof runs additionally in CI.
    pts=np.asarray([P(road_in(t)+u*(road_out(t)-road_in(t)),t,.3)[:2] for t in np.arange(0,math.tau,.04) for u in (.03,.15,.30,.5,.7,.85,.97)])
    z,_=sample(room,pts,block)
    assert np.max(abs(z-.296875))<.12,(float(z.min()),float(z.max()))
    return room,dict(buildings=buildings,rows=rowstats,levels=[0.3,2.1,2.8,4.2,8.3],shops=shops,residents=residents,bridges=bridges,outer=outer,triangles=room.triangles(),vertices=len(room.verts),road_points=len(pts))

if __name__=="__main__":
    import argparse,pathlib
    from sfpipe import srf
    p=argparse.ArgumentParser();p.add_argument("source",type=pathlib.Path);p.add_argument("outdir",type=pathlib.Path)
    args=p.parse_args();args.outdir.mkdir(parents=True,exist_ok=True)
    old=srf.decode(args.source.read_bytes(),"CAVESTN0.SRF")
    new,report=make_layout(old,srf)
    (args.outdir/"CAVESTN0.SRF").write_bytes(srf.encode(new))
    for name,data in industrial_textures().items():(args.outdir/name).write_bytes(data)
    print(json.dumps(report,indent=2))
