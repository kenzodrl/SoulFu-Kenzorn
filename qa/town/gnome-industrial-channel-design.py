#!/usr/bin/env python3
"""Approved industrial city: clearer shop fronts and winding native kart course."""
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


def industrial_textures(assets_dir=None):
    """Original, cartoony seamless dark stone/metal textures; no borrowed
    reference pixels. Native room-local JPGs, not global texture changes."""
    N=256
    rng=random.Random(884)
    def jpg(im):
        out=io.BytesIO();im.save(out,"JPEG",quality=94,subsampling=0);return out.getvalue()
    def value(c,d):return tuple(max(0,min(255,int(x+d))) for x in c)
    def stone(base,nx,ny,rough=False):
        im=Image.new("RGB",(N,N),(25,29,31));D=ImageDraw.Draw(im)
        w=N/nx;h=N/ny
        for row in range(-1,ny+1):
            xoff=w*.5*(row&1)
            for col in range(-1,nx+1):
                x=col*w+xoff;y=row*h;delta=rng.randint(-17,17)
                q=[(x+3,y+3),(x+w-3,y+3),(x+w-2,y+h-4),(x+w-5,y+h-2),(x+3,y+h-3)]
                if rough:q=[(x+3,y+rng.randint(2,7)),(x+w-6,y+rng.randint(2,7)),(x+w-2,y+h*.4),(x+w-6,y+h-rng.randint(3,8)),(x+w*.27,y+h-3),(x+2,y+h*.58)]
                D.polygon(q,fill=value(base,delta),outline=(36,40,42),width=2)
                D.line([q[0],q[1]],fill=value(base,delta+15),width=2)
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
    return {"GNROCK.JPG":jpg(stone((69,75,79),4,5,True)),
            "GNSTONE.JPG":jpg(stone((84,88,89),3,5)),
            "GNFLOOR.JPG":jpg(stone((82,84,82),5,5)),
            "GNIRON.JPG":jpg(metal((66,73,77))),
            "GNROOF.JPG":jpg(metal((53,60,64),roof=True)),
            "GNDECK.JPG":jpg(metal((70,70,69),deck=True)),
            "GNGLOW.JPG":jpg(glow),
            "GNTOOLS.JPG":create_atlas(),"GNSIGNS.JPG":shop_signs(assets_dir),"GNDOOR.JPG":jpg(Image.new("RGB",(64,64),(3,3,3))),"GNPAINT.JPG":jpg(Image.new("RGB",(64,64),(239,238,232)))}


def shop_signs(assets_dir=None, supplied=None):
    """Compose native plaque atlas from the original SoulFu 16x16 alphabet
    and the original registered inventory art, with only room-local framing.
    No shared texture or source icon is modified."""
    from pathlib import Path
    source = Path(assets_dir) if assets_dir else Path(__file__).resolve().parents[2]/"datadir"
    def original(name):
        raw=supplied[name] if supplied is not None else (source/(name+".PCX")).read_bytes()
        im=Image.open(io.BytesIO(raw)).convert("RGBA")
        px=np.array(im)
        mask=(px[:,:,0]>225)&(px[:,:,1]<35)&(px[:,:,2]>225)
        px[mask,3]=0
        return Image.fromarray(px,"RGBA")
    alphabet=original("=ASCII")
    icons=[original("=IHEAL"),original("=IBAXE"),original("=IBODY3"),original("=ISPELL")]
    # Same spell orb and fireball overlay used by the registered shop stock.
    fire=original("=OFBALL").resize((30,30),Image.Resampling.NEAREST)
    icons[3].alpha_composite(fire,(17,17))
    names=["SUPPLIES","WEAPONS","ARMOR","MAGIC"]
    colors=[(109,137,78),(181,100,48),(100,143,169),(61,162,155)]
    gold=(211,157,80);ink=(17,18,20);im=Image.new("RGBA",(512,256),(22,25,26,255))
    D=ImageDraw.Draw(im)
    for n,name in enumerate(names):
        x=(n%2)*256;y=(n//2)*128;c=colors[n]
        D.rounded_rectangle((x+2,y+3,x+253,y+124),10,fill=(31,35,37),outline=ink,width=5)
        D.rounded_rectangle((x+8,y+9,x+247,y+118),7,outline=gold,width=4)
        D.rounded_rectangle((x+14,y+15,x+241,y+112),5,outline=c,width=3)
        D.line((x+91,y+27,x+91,y+101),fill=gold,width=3)
        ic=icons[n].resize((70,70),Image.Resampling.NEAREST)
        im.alpha_composite(ic,(x+15,y+29))
        glyphs=[]
        for ch in name:
            cp=ord(ch);cx=(cp%16)*16;cy=(cp//16)*16
            g=alphabet.crop((cx,cy,cx+16,cy+16))
            # The real native black outlined glyph is retained.
            glyphs.append(g.resize((18,24),Image.Resampling.NEAREST))
        step=17;total=len(glyphs)*step+1
        left=x+94+(145-total)//2
        for j,g in enumerate(glyphs):
            im.alpha_composite(g,(left+j*step,y+51))
        for xx in (x+19,x+237):
            for yy in (y+20,y+108):
                D.ellipse((xx-3,yy-3,xx+3,yy+3),fill=(87,70,45),outline=gold,width=2)
    out=io.BytesIO();im.convert("RGB").save(out,"JPEG",quality=97,subsampling=0);return out.getvalue()

class Builder:
    def __init__(self,room):
        self.room=room;self.v=list(map(tuple,room.verts));self.u=list(map(tuple,room.uvs))
        self.t=[list(map(tuple,tr)) for tr in room.tris]
        self.vm={v:i for i,v in enumerate(self.v)};self.um={v:i for i,v in enumerate(self.u)}
        self.added=[0]*32
        self.transform=None
    def vi(self,p):
        if self.transform is not None:p=self.transform(p)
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
          4:("GNROCK",0),5:("GNPAINT",35),6:("GNDOOR",2),
          7:("GNSIGNS",98),8:("GNSTONE",0),9:("GNSTONE",2),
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
    def island_r(t):return 49.1+1.0*math.sin(2*t+.2)
    def angle_gap(t,c):return abs(math.atan2(math.sin(t-c),math.cos(t-c)))
    def bump(t,c,w):
        d=angle_gap(t,c)
        return math.cos(math.pi*d/(2*w))**2 if d<w else 0.
    def start_blend(t):
        d=angle_gap(t,-math.pi/2)
        if d<=.24:return 1.
        if d>=.40:return 0.
        return math.cos((d-.24)/.16*math.pi/2)**2
    def road_out(t):
        # Broad S-curves in the empty bank sectors, asymmetric radius and
        # nearly straight southern starting section. Preserve district
        # frontages, the entrance opening and both connected bridges.
        r=78.7+2.0*math.cos(2*t)-1.2*math.cos(4*t)
        r+=5.5*bump(t,.74,.42)-4.2*bump(t,.31,.29)
        r+=5.7*bump(t,-.68,.43)-4.5*bump(t,-1.10,.29)
        r+=4.3*bump(t,2.04,.37)-3.6*bump(t,-2.43,.34)
        w=start_blend(t)
        if w:r=r*(1-w)+w*75.9/max(.5,-math.sin(t))
        return r
    def road_in(t):
        w=start_blend(t); r=road_out(t)-(17.8+.65*math.sin(2*t+.45))
        if w:r=r*(1-w)+w*57.5/max(.5,-math.sin(t))
        return max(r,island_r(t)+7.2)
    def P(r,t,z):return (r*math.cos(t),r*math.sin(t),z)
    angles=[];poly=[];newwalls=[]
    for vi,flag in before.walls:
        x,y,z=np.asarray(before.verts[vi])/256.;t=math.atan2(y+5.5,x)%math.tau
        v=P(wall_radius(t),t,0.0);angles.append(t);poly.append(v[:2])
        newwalls.append((B.vi(v),flag))
    room.walls=newwalls
    # Engine room_find_wall_center uses previous wall vertex to current flag vertex.
    dooridx=next(i for i,w in enumerate(before.walls) if w[1]&15>=3)
    door_mid=(np.asarray(poly[(dooridx-1)%len(poly)])+np.asarray(poly[dooridx]))*.5
    arrival=math.atan2(door_mid[1],door_mid[0])
    city_delta=arrival+math.pi/2
    secondary=arrival-math.pi/2
    co,si=math.cos(city_delta),math.sin(city_delta)
    def rotate(p):
        x,y,z=p
        return (co*x-si*y,si*x+co*y,z)
    # Full map footprint is retained in the minimap collision polygon,
    # including the river and outer rock. It follows the real authored wall.
    vc=B.vi((0.,0.,0.01))
    room.minimap=np.asarray([(vc,newwalls[i][0],newwalls[(i+1)%len(newwalls)][0]) for i in range(len(newwalls))],np.int64)
    # Resample at exact exterior vertices and regular angular stations;
    # ray-edge intersections ensure floor meets every native wall, no gaps.
    jump_start,jump_end=1.075,1.225
    launch_start,landing_end=.91,1.39
    ang=sorted(set(round(t,9) for t in angles+[k*math.tau/128 for k in range(128)]+[launch_start,jump_start,jump_end,landing_end]))
    def wet(t):return jump_start+1e-8<t<jump_end-1e-8
    def track_z(t):
        t=t%math.tau
        if launch_start<=t<=jump_start+1e-8:return .30+2.55*(t-launch_start)/(jump_start-launch_start)
        if jump_end-1e-8<=t<=landing_end:return .30+1.18*(landing_end-t)/(landing_end-jump_end)
        return .30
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
    def ring(fn0,fn1,z0,z1,slot,paint=False,exclude=None):
        length=0
        for i,t in enumerate(ang):
            u=ang[(i+1)%len(ang)];u+=math.tau if u<t else 0
            if exclude and exclude((t+u)/2):continue
            zz=lambda z,v:z(v) if callable(z) else z
            a,b=P(fn0(t),t,zz(z0,t)),P(fn1(t),t,zz(z1,t))
            c,d=P(fn1(u),u,zz(z1,u)),P(fn0(u),u,zz(z0,u))
            if paint:
                nxt=length+math.dist(a[:2],d[:2])/7.0
                B.quad(slot,[a,b,c,d],uv=[(0,length),(1,length),(1,nxt),(0,nxt)])
                length=nxt
            else:B.quad(slot,[a,b,c,d],scale=(max(.25,math.dist(a[:2],b[:2])/6),max(.25,math.dist(a[:2],d[:2])/6)))
    # Preserve the exact ramp and road vertices; only the water branch
    # beyond the existing gap is curved. The outer-bank mesh uses a
    # bounded, continuously warped polar strip rather than a rectangle.
    channel_lo=max(t for t in ang if t<jump_start-.27)
    channel_hi=min(t for t in ang if t>jump_end+.27)
    local=lambda t:channel_lo<t<channel_hi
    dry=lambda t:not wet(t)
    def smooth(u):return u*u*(3.-2.*u)
    def bends(s):
        # Gentle S bend away from the north cargo gantry, widening in
        # mid-channel and narrowing into the original cavern wall.
        center=(jump_start+jump_end)*.5-.115*smooth(s)
        width=(jump_end-jump_start)+.068*math.sin(math.pi*s)-.012*s*s
        return center-width*.5,center+width*.5
    def warp(t,s):
        left,right=bends(s)
        if t<=jump_start:
            return t+(left-jump_start)*smooth((t-channel_lo)/(jump_start-channel_lo))
        if t>=jump_end:
            return t+(right-jump_end)*smooth((channel_hi-t)/(channel_hi-jump_end))
        return left+(right-left)*(t-jump_start)/(jump_end-jump_start)
    def road_edge(t):
        # Exact ray intersection with the accepted road's tessellated
        # chord. Additional channel samples therefore cannot open seams
        # at the unchanged asphalt or alter the ramp geometry.
        i=int(np.searchsorted(ang,t,side="right"))-1
        i=max(0,min(i,len(ang)-2));ta,tb=ang[i],ang[i+1]
        A=np.asarray(P(road_out(ta),ta,0)[:2]);C=np.asarray(P(road_out(tb),tb,0)[:2])
        v=C-A;u=np.array([math.cos(t),math.sin(t)])
        den=u[0]*v[1]-u[1]*v[0]
        r=(A[0]*v[1]-A[1]*v[0])/den
        f=(A[0]*u[1]-A[1]*u[0])/den
        return r,track_z(ta)+(track_z(tb)-track_z(ta))*f
    def outer_point(t,s,z):
        theta=warp(t,s)
        rr=(1.-s)*road_edge(theta)[0]+s*actual_wall(theta)
        return P(rr,theta,z)
    def bank_z(t,s):return road_edge(t)[1]*(1.-s)
    section=[t for t in ang if channel_lo-1e-8<=t<=channel_hi+1e-8]
    # Include each exact original wall vertex on the outermost warped
    # bank. The terminal water/land boundary meets the actual stone wall.
    for target in angles:
        if channel_lo<target<channel_hi:
            low,high=channel_lo,channel_hi
            for k in range(45):
                mid=(low+high)*.5
                if warp(mid,1.)<target:low=mid
                else:high=mid
            section.append((low+high)*.5)
    section=sorted(set(round(t,9) for t in section))
    rows=np.linspace(0.,1.,10)
    # Unchanged outer paving beyond this local branch.
    ring(road_out,actual_wall,track_z,.00,0,exclude=local)
    ring(road_in,road_out,track_z,track_z,17,True,exclude=wet)
    # Curved water and bordering stone deck are one continuous tessellated
    # strip. Each pair of boundaries shares its exact vertices.
    for t,u in zip(section,section[1:]):
        for s,v in zip(rows,rows[1:]):
            if wet((t+u)*.5):
                for z,slot in ((-3.,0),(0.,31)):
                    B.quad(slot,[outer_point(t,s,z),outer_point(t,v,z),
                                 outer_point(u,v,z),outer_point(u,s,z)],
                           scale=(.70,.72))
            else:
                A=outer_point(t,s,bank_z(t,s));C=outer_point(t,v,bank_z(t,v))
                D=outer_point(u,v,bank_z(u,v));E=outer_point(u,s,bank_z(u,s))
                B.quad(0,[A,C,D,E],scale=(max(.20,math.dist(A,C)/6),max(.20,math.dist(A,E)/6)))
    for t in (jump_start,jump_end):
        for s,v in zip(rows,rows[1:]):
            B.quad(8,[outer_point(t,s,-3),outer_point(t,v,-3),
                      outer_point(t,v,bank_z(t,v)),outer_point(t,s,bank_z(t,s))],
                   scale=(.64,.64),double=True)
    # Rounded fillet at the annular river junction, entirely inside the
    # pedestrian shoulder. The unchanged kart deck remains full width.
    def bank_edge(t):
        return road_in(t)-2.2+1.55*max(bump(t,jump_start,.11),bump(t,jump_end,.11))
    ring(bank_edge,road_in,lambda t:track_z(t)-.18,track_z,12,exclude=wet)
    ring(lambda t:bank_edge(t)-1.05,bank_edge,-3.0,lambda t:track_z(t)-.18,4,exclude=wet)
    ring(bank_edge,road_out,-3.0,-3.0,0,exclude=dry)
    ring(bank_edge,road_out,0.,0.,31,exclude=dry)
    for t in (jump_start,jump_end):
        h=track_z(t)
        for r0,r1,h0,h1 in [(bank_edge(t),road_in(t),h-.18,h),
                             (road_in(t),road_out(t),h,h)]:
            B.quad(8,[P(r0,t,-3),P(r1,t,-3),P(r1,t,h1),P(r0,t,h0)],double=True)
        d=-.009 if t==jump_start else .009;u=t+d
        B.quad(14,[P(road_in(t)+.15,t,h+.035),P(road_out(t)-.15,t,h+.035),P(road_out(u)-.15,u,track_z(u)+.035),P(road_in(u)+.15,u,track_z(u)+.035)],double=True)
    # Raised deck surfaces make the takeoff and landing copper/iron
    # engineering pieces immediately distinct from asphalt. Road curbs
    # remain uncovered on either side.
    ring(lambda t:road_in(t)+1.0,lambda t:road_out(t)-1.0,lambda t:track_z(t)+.025,lambda t:track_z(t)+.025,15,exclude=lambda t:not (launch_start<t<jump_start or jump_end<t<landing_end))
    for t in (launch_start+.045,launch_start+.095,jump_end+.045):
        mid=(road_in(t)+road_out(t))/2
        for r in (mid-4.,mid+4.):
            pts=[P(r-1.30,t-.012,track_z(t-.012)+.04),P(r,t+.016,track_z(t+.016)+.04),P(r+1.30,t-.012,track_z(t-.012)+.04)]
            B.tri(14,pts);B.tri(14,pts[::-1])
    ring(island_r,lambda t:bank_edge(t)-1.05,-3.0,-3.0,0)
    ring(island_r,bank_edge,0.0,0.0,31)
    ring(lambda t:island_r(t)-1.0,island_r,2.8,-3.0,8)
    # Low iron retaining guardrails at the trickier wide S-curves. The
    # clear paved racing surface itself is unchanged by these bank rails.
    for lo,hi in [(.06,1.19),(-1.21,-.29),(1.80,2.32),(-2.90,-2.10)]:
        ts=np.linspace(lo,hi,1+math.ceil((hi-lo)/.073))
        for t,u in zip(ts,ts[1:]):
            if any(angle_gap((t+u)/2,v)<.18 for v in (arrival,secondary)) or launch_start-.025<(t+u)/2<landing_end+.025:continue
            A=P(road_in(t)-1.55,t,.17);C=P(road_in(u)-1.55,u,.17)
            for z in (.43,.86):
                B.beam(22,(A[0],A[1],z),(C[0],C[1],z),.085,2 if z<.5 else 8,4)
            B.beam(22,(A[0],A[1],.13),(A[0],A[1],.99),.12,2,4)
    # Stone island has segmented, livable flat floor. The old hamlet inside
    # the racing circle was replaced by a ~96ft-diameter urban island.
    for r in (0.0,.27,.53,.76,.95,1.0):
        if r==1.0:break
        s={0.:.27,.27:.53,.53:.76,.76:.95,.95:1.}[r]
        ring(lambda t,r=r:r*(island_r(t)-1),lambda t,s=s:s*(island_r(t)-1),2.8,2.8,0)
    # Crossing at two banks. Both are ramps with a walkable wood deck,
    # neither extends on top of the race lane.
    bridges=[]
    for t in (arrival,secondary):
        r0=island_r(t)-1.8;r1=road_in(t)-.25
        # Primary bridge exactly aligned to the actual cave-wall door;
        # secondary follows the unobstructed west cross-street.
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
    # Rotate only the approved inner settlement; outer track, karts and
    # industry are untouched. Native vertices, shops, visitors, vent
    # locations and mannequin yaw all share this rigid city transform.
    city_start=len(B.v);B.transform=rotate
    W=frame_at(0,0,0,1,0)
    # Broad main street enters from the south. West branch links the
    # second bridge to the lower village without any buildings on the exit.
    tiled_rect(W,-6,-46,6,3,2.84,12)
    # Taper the paving to meet the actual main bridge deck, without
    # a barren strip or disconnected approach at the retaining bank.
    end=-bridges[0][1]+.08
    B.quad(12,[W(-3.18,end,2.84),W(3.18,end,2.84),W(6,-46,2.84),W(-6,-46,2.84)],scale=(1.1,.60),double=True)
    tiled_rect(W,-38,-10,38,3,2.86,12)
    tiled_rect(W,-bridges[1][1]+.08,-2.1,46,3.0,2.86,12)
    # Actual geometric map center is a broad level pedestrian court,
    # not a raised ramp. The avenue climbs only beyond the respawn.
    # Raised northern terrace is a distinct usable level rather than a
    # disconnected scenic wall. Retaining stone fronts flank the ramp.
    ZTOP=8.3
    # Chamfer the former unsupported rear foundation corners. All
    # structural edges are inside the circular native retaining wall.
    terrace=[(-33.,14.),(33.,14.),(33.,31.7),(27.0,37.),(-27.0,37.),(-33.,31.7)]
    B.prism(8,terrace,2.8,ZTOP,frame=W)
    tiled_rect(W,-33.,14.,33.,31.7,ZTOP+.02,12)
    tiled_rect(W,-27.,31.7,27.,37.,ZTOP+.02,12)
    for side in (-1,1):
        B.tri(12,[W(side*27.,31.7,ZTOP+.02),W(side*33.,31.7,ZTOP+.02),W(side*27.,37.,ZTOP+.02)])
        B.tri(12,[W(side*27.,37.,ZTOP+.02),W(side*33.,31.7,ZTOP+.02),W(side*27.,31.7,ZTOP+.02)])
    # Straight sloped central avenue: 5.5ft rise over 20ft.
    tiled_rect(W,-6.5,3,6.5,14,2.88,12,step=2.6,z2=ZTOP+.02)
    for x in (-6.5,6.5):
        B.quad(8,[W(x,3,2.8),W(x,14,2.8),W(x,14,ZTOP+.02),W(x,3,2.88)],double=True)
    # Additional side stairs, six broad flights each <=.56ft rise/tread.
    for x in (-20,20):
        for k in range(10):
            y=4+k;z=2.8+(ZTOP-2.8)*(k+1)/10
            B.box(8,(x-2.3,y,x+2.3,y+1),(2.8,z),frame=W)
            rect(W,x-2.3,y+.015,x+2.3,y+.995,z+.025,12)
        for xx in (x-2.38,x+2.38):
            B.beam(11,W(xx,4,3.85),W(xx,14,ZTOP+1.0),.13,n=4)
    # Top terrace retaining edge and trim only at inaccessible sections.
    for x0,x1 in ((-33,-22.6),(-17.4,-6.6),(6.6,17.4),(22.6,33)):
        B.box(8,(x0,13.76,x1,14.0),(ZTOP-.12,ZTOP+.68),frame=W)
        B.beam(11,W(x0,13.88,ZTOP+.76),W(x1,13.88,ZTOP+.76),.13,n=4)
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
    residents=[];shops={};buildings=[];rowstats=[];vents=[];mannequins=[]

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
        # Large bright enamel sign, readable above the canopy from normal
        # isometric camera, plus a projecting double-sided icon marker for
        # approach along the street. Exactly four original shop entrances.
        u=(kind%2)*.5;v=(kind//2)*.5
        p=[F(-3.24,3.30,6.45),F(3.24,3.30,6.45),F(3.24,3.30,8.81),F(-3.24,3.30,8.81)]
        uv=[(u+.005,v+.010),(u+.495,v+.010),(u+.495,v+.490),(u+.005,v+.490)]
        B.quad(7,p[::-1],double=True,uv=uv)
        for P0,P1 in zip(p,p[1:]+p[:1]):B.beam(22,P0,P1,.10,8,4)
        for x in (-2.70,2.70):
            B.beam(11,F(x,.09,8.55),F(x,3.19,8.55),.12,n=4)
            B.beam(11,F(x,.09,6.98),F(x,3.20,8.55),.09,n=4)
        # Square shop icon projects from the entrance, both directions of
        # the avenue can identify it without turning the camera.
        x=-2.82;ya=3.40;yb=5.24
        q=[F(x,ya,6.62),F(x,yb,6.62),F(x,yb,8.53),F(x,ya,8.53)]
        vid0=v+.084;vid1=v+.413;uid0=u+.030;uid1=u+.167
        B.quad(7,q[::-1],double=True,uv=[(uid0,vid0),(uid1,vid0),(uid1,vid1),(uid0,vid1)])
        for P0,P1 in zip(q,q[1:]+q[:1]):B.beam(22,P0,P1,.095,8,4)
        B.beam(11,F(x,2.84,8.67),F(x,5.30,8.67),.11,n=4)
        for y in (3.64,5.04):B.beam(22,F(x,y,8.53),F(x,y,8.67),.075,8,4)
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

    # Architectural massing tools: continuous factory podiums, stepped solid
    # volumes, contrasting roofs and integrated machinery. No copied house
    # modules or a repeating residential gable row.
    def shifted(F,x=0,y=0,z=0):
        return lambda a,b,c:F(a+x,b+y,c+z)
    def slot_window(F,x,y,z,w,h,tile=9):
        p=[F(x-w/2,y,z),F(x+w/2,y,z),F(x+w/2,y,z+h),F(x-w/2,y,z+h)]
        B.quad(27,p[::-1],tile=tile)
        for A,C in zip(p,p[1:]+p[:1]):B.beam(22,A,C,.12,2,4)
        if w>1.9:
            B.beam(22,F(x,y+.035,z),F(x,y+.035,z+h),.095,2,4)
    def flat_roof(F,xy,z,rail=True):
        x0,y0,x1,y1=xy
        B.box(26,(x0-.26,y0-.23,x1+.26,y1+.23),(z,z+.22),frame=F)
        for p,q in [((x0,y0),(x1,y0)),((x1,y0),(x1,y1)),((x1,y1),(x0,y1)),((x0,y1),(x0,y0))]:
            B.beam(22,F(*p,z+.23),F(*q,z+.23),.16,2,6)
            if rail:
                B.beam(11,F(*p,z+.97),F(*q,z+.97),.10,n=4)
                L=math.dist(p,q);n=max(1,math.ceil(L/3.4))
                for k in range(n+1):
                    t=k/n;x=p[0]+t*(q[0]-p[0]);y=p[1]+t*(q[1]-p[1])
                    B.beam(11,F(x,y,z+.22),F(x,y,z+.98),.08,n=4)
    def shed_roof(F,xy,z,rise=2.8,reverse=False):
        x0,y0,x1,y1=xy;ya=y0-.28;yb=y1+.30;xa=x0-.26;xb=x1+.26
        za=z if reverse else z+rise;zb=z+rise if reverse else z
        P=[F(xa,ya,za),F(xb,ya,za),F(xb,yb,zb),F(xa,yb,zb)]
        B.quad(13,P,scale=(max(.6,(x1-x0)/5),max(.6,(y1-y0)/4)))
        for x in (x0,x1):
            B.quad(9,[F(x,y0,z-.04),F(x,y1,z-.04),F(x,yb,zb),F(x,ya,za)],double=True)
            B.beam(22,F(x,ya,za),F(x,yb,zb),.14,2,4)
        if za>z+.1:B.quad(9,[F(x0,y0,z),F(x1,y0,z),F(x1,ya,za),F(x0,ya,za)],double=True)
        if zb>z+.1:B.quad(9,[F(x0,y1,z),F(x1,y1,z),F(x1,yb,zb),F(x0,yb,zb)],double=True)
        for A,C in zip(P,P[1:]+P[:1]):B.beam(22,A,C,.15,2,4)
        for x in np.linspace(xa+.5,xb-.5,max(2,math.ceil((xb-xa)/4))):
            B.beam(11,F(x,ya,za+.06),F(x,yb,zb+.06),.082,n=4)
    def vault_roof(F,xy,z,rise=3.2):
        x0,y0,x1,y1=xy;mid=(x0+x1)*.5;r=(x1-x0)*.5+.28
        # Elliptical cross-section differs from a pitched repeating house.
        pts=[(mid+r*math.cos(k*math.pi/10),z+rise*math.sin(k*math.pi/10)) for k in range(11)]
        for (x,h),(xx,hh) in zip(pts,pts[1:]):
            P=[F(xx,y0-.20,hh),F(x,y0-.20,h),F(x,y1+.25,h),F(xx,y1+.25,hh)]
            B.quad(13,P,scale=(.95,max(.9,(y1-y0)/5)))
            for y in (y0-.02,y1+.06):
                B.quad(9,[F(x,y,z-.05),F(xx,y,z-.05),F(xx,y,hh),F(x,y,h)],double=True)
            for y in (y0-.21,(y0+y1)/2,y1+.26):B.beam(22,F(x,y,h+.04),F(xx,y,hh+.04),.12,2,4)
        for x in (x0-.2,x1+.2):B.beam(22,F(x,y0-.22,z+.03),F(x,y1+.27,z+.03),.16,8,6)
    def side_arches(F,xy,z,style=0):
        x0,y0,x1,y1=xy;ym=(y0+y1)*.5
        for side,x in ((-1,x0),(1,x1)):
            G=lambda u,v,w,side=side,x=x:F(x+side*v,ym-side*u,w)
            if y1-y0>7:
                for k in (-.27,.28):
                    arched(G,(y1-y0)*k,.12,z,1.42 if style else 1.74,2.65,9 if style else 2)
            else:slot_window(G,0,.12,z,1.48,2.4,9)
    def solid(F,xy,z0,z1,mat=8,roof="flat",rise=2.0,front=(),side=False,trim=True):
        x0,y0,x1,y1=xy;B.box(mat,xy,(z0,z1),frame=F)
        # Distinct structural belts and pier proportions. No decorative
        # wood grid and no repetition of identical facade bays.
        if trim:
            B.box(11,(x0-.12,y1+.015,x1+.12,y1+.16),(z0+.27,z0+.54),frame=F)
            B.box(11,(x0-.12,y1+.015,x1+.12,y1+.16),(z1-.32,z1-.07),frame=F)
            for x in (x0+.24,x1-.24):B.box(11,(x-.17,y1+.01,x+.17,y1+.19),(z0+.12,z1),frame=F)
        for x,bottom,w,h,style in front:
            if style=="slot":slot_window(F,x,y1+.185,bottom,w,h)
            else:arched(F,x,y1+.185,bottom,w,h,7 if style=="blue" else (6 if style=="fire" else 9))
        if side and z1-z0>3.2:side_arches(F,xy,z0+.5,1)
        if roof=="flat":flat_roof(F,xy,z1,True)
        elif roof=="shed":shed_roof(F,xy,z1,rise)
        elif roof=="shedback":shed_roof(F,xy,z1,rise,True)
        elif roof=="vault":vault_roof(F,xy,z1,rise)
    def portal(F,x,w,h,opened=True):
        # Ground-level large factory entrance; existing shop marker remains
        # in front and separate. Thick cast-iron arch/jambs.
        r=w*.5;leg=h-r*.72
        for xx in (x-r,x+r):
            B.box(10,(xx-.23,-.49,xx+.23,.22),(.17,leg),frame=F)
        pts=[F(x+r*math.cos(k*math.pi/8),.25,leg+r*.72*math.sin(k*math.pi/8)) for k in range(9)]
        for p,q in zip(pts,pts[1:]):B.beam(22,p,q,.21,8,6)
        if opened:
            # Deep matte custom black arched entrance, behind jambs.
            y=-.64
            B.quad(6,[F(x-r+.02,y,.17),F(x+r-.02,y,.17),F(x+r-.02,y,leg),F(x-r+.02,y,leg)],double=True)
            center=F(x,y,leg)
            for k in range(8):
                p=F(x+r*math.cos(k*math.pi/8),y,leg+r*.72*math.sin(k*math.pi/8))
                q=F(x+r*math.cos((k+1)*math.pi/8),y,leg+r*.72*math.sin((k+1)*math.pi/8))
                B.tri(6,[center,p,q]);B.tri(6,[center,q,p])
        if not opened:
            B.box(10,(x-r+.15,-.32,x+r-.15,-.06),(.18,leg+.4),frame=F)
            for xx in np.linspace(x-r+.35,x+r-.35,3):
                B.beam(22,F(xx,.03,.18),F(xx,.03,leg+.2),.095,2,4)
    def podium(F,x0,x1,d,H,doors=(),porch=3.0):
        # One connected continuous stone foundation and face; apertures
        # only where actual commerce or industrial loading needs them.
        B.box(8,(x0,-d,x1,0),(0,.17),frame=F)
        for r in [(x0,-d,x1,-d+.40),(x0,-d+.40,x0+.42,0),(x1-.42,-d+.4,x1,0)]:
            B.box(8,r,(.17,H),frame=F)
        cur=x0
        for x,w,h,opened in sorted(doors):
            left=x-w/2-.14;right=x+w/2+.14
            if left>cur:B.box(8,(cur,-.43,left,0),(.17,H),frame=F)
            B.box(9,(left,-.43,right,0),(h,H),frame=F)
            portal(F,x,w,h,opened);cur=right
        if cur<x1:B.box(8,(cur,-.43,x1,0),(.17,H),frame=F)
        if porch>0:
            tiled_rect(F,x0,0,x1,porch,.18,15,step=2.5)
            # Continuous metal verandah, natively modeled truss and roof.
            # Higher and shallower canopy: minimum 6.6ft clearance,
            # including native tall hat models/mannequins. Physical
            # underside no longer crosses any inhabitant's head.
            cover=min(porch,2.58);front=max(H-1.05,6.82);back=max(H-.68,7.08)
            assert front-.20>=6.60
            B.quad(13,[F(x0,-.13,back),F(x1,-.13,back),F(x1,cover,front),F(x0,cover,front)],scale=(max(1,(x1-x0)/5),.7),double=True)
            B.beam(22,F(x0,cover,front-.025),F(x1,cover,front-.025),.16,2,6)
            for x in [x0,x1]+[x0+(x1-x0)*f for f in (.27,.61)]:
                B.box(10,(x-.17,cover-.16,x+.17,cover+.12),(.18,front),frame=F)
                B.beam(22,F(x,cover,front-.72),F(x,cover-.80,front-.04),.13,2,4)
    def cylinder_tower(F,x,y,z0,z1,r,steam=False,blue=False):
        # Integral vertical cylinder: stone base, dark riveted pressure
        # vessel, light slots, copper hoops, flanged cap and vent.
        h=z1-z0;B.cylinder(8,x,y,z0,z0+h*.40,r,12,frame=F)
        B.cylinder(22,x,y,z0+h*.38,z1,r*.91,12,2,F)
        for z in (z0+h*.40,z0+h*.72,z1-.27):
            B.cylinder(22,x,y,z,z+.22,r*(1.08 if z<z0+h*.6 else .99),12,8,F)
        for j in range(6):
            t=j*math.pi/3
            G=lambda a,b,c,t=t:F(x+r*.945*math.cos(t)+a*math.sin(t)+b*math.cos(t),y+r*.945*math.sin(t)-a*math.cos(t)+b*math.sin(t),c)
            arched(G,0,.06,z0+h*.47,min(1.25,r*.63),min(2.7,h*.22),7 if blue else 9)
        B.cylinder(22,x,y,z1,z1+.20,r*1.05,12,2,F)
        if steam:chimney(F,x,y,z1,r*.43,3.8,True)

    def shopfront(F,x,kind,role,fixture="gear"):
        G=shifted(F,x,0,0);sign(G,kind);shops[kind]=G(0,1.15,.21)
        tint=(5,0,10,7)[kind]
        # Dedicated paved approach from the common avenue, bevel from the
        # real porch, and narrow metal color accents at the actual doorway.
        tiled_rect(G,-2.25,3.10,2.25,3.62,.18,15,step=1.3,z2=.065)
        tiled_rect(G,-2.25,3.62,2.25,7.45,.065,12,step=2.2)
        for side in (-1,1):
            B.beam(22,G(side*2.31,3.59,.09),G(side*2.31,7.40,.09),.075,8,4)
            B.beam(27,G(side*2.02,.31,.55),G(side*2.02,.31,3.37),.070,tint,4)
            B.box(27,(side*2.06-.13,.30,side*2.06+.13,.50),(2.88,3.20),tint,G)
        B.quad(27,[G(-2.24,3.28,.20),G(2.24,3.28,.20),G(2.24,3.47,.18),G(-2.24,3.47,.18)],tile=tint,double=True)
        if fixture=="supply":
            # Provision crates, barrel, and healing/mana bottles on shelf.
            crate(G,-3.75,.68,.17,.88);barrel(G,-4.05,1.40,.17,.40,.97)
            table(G,-3.33,2.02,1.85,.95)
            for x0,t in [(-3.92,6),(-3.40,11),(-2.93,1)]:
                B.cylinder(22,x0,2.03,1.65,2.05,.17,6,t,G)
                B.cylinder(22,x0,2.03,2.03,2.19,.09,6,8,G)
        elif fixture=="gear":
            # Weapon shop: identifiable actual stock categories, a
            # decorative bow, hatchet and pick silhouette on iron rack.
            B.box(10,(-4.45,.93,-2.64,1.39),(.18,2.92),frame=G)
            B.box(11,(-4.52,1.37,-2.53,1.55),(2.74,2.92),frame=G)
            bx=-4.01;by=1.60
            pts=[G(bx+.41*math.cos(k*math.pi/8-math.pi/2),by,1.72+.96*math.sin(k*math.pi/8-math.pi/2)) for k in range(9)]
            for p,q in zip(pts,pts[1:]):B.beam(22,p,q,.075,8,4)
            B.beam(22,pts[0],pts[-1],.025,4,4)
            B.beam(22,G(-3.39,1.61,.70),G(-3.07,1.61,2.61),.10,0,6)
            # Stylized native axe display blade, purely an inventory prop.
            p=[G(-3.07,1.62,2.53),G(-2.70,1.62,2.65),G(-2.48,1.62,2.29),G(-2.91,1.62,2.21)]
            B.quad(22,p,tile=1,double=True);B.beam(22,p[0],p[1],.06,8,4)
            B.beam(22,G(-2.86,1.60,.56),G(-2.82,1.60,2.06),.081,0,4)
            B.beam(22,G(-3.17,1.60,2.06),G(-2.43,1.60,2.06),.09,1,4)
            crate(G,-4.08,2.45,.17,.70)
        elif fixture=="crystal":
            table(G,-3.15,1.50,1.9,.95);crystals(G,-3.15,1.50,1.65,.78)
            for k in range(3):
                B.box(22,(-4.04+k*.26,1.25,-3.82+k*.26,1.74),(1.66,2.02+.08*(k%2)),[10,1,11][k],G)
            B.cylinder(22,-3.92,2.45,.18,1.00,.46,8,2,G)
            B.cylinder(27,-3.92,2.45,1.00,1.40,.31,8,7,G)
        elif fixture=="armor":
            # Native light platemail display: actual tier-3 stock of this shop.
            B.box(8,(-4.14,1.21,-2.42,2.94),(.18,.34),frame=G)
            B.box(22,(-4.19,1.18,-2.37,2.98),(.34,.39),8,G)
            P0=G(0,0,0);P1=G(0,1,0)
            mannequins.append((G(-3.28,2.08,.42),math.atan2(P1[1]-P0[1],P1[0]-P0[0])-math.pi/2))
        # Former merchants now occupy separate public activity spaces.
    def resident(F,x,y,role):
        p=F(x,y,.27);a=F(0,0,0);b=F(0,1,0)
        residents.append((role,p,math.atan2(b[1]-a[1],b[0]-a[0])))
    # WEST: industrial supply works. One continuous rugged podium, tall
    # vaulted fabrication hall at one end, lower recessed service wing,
    # bespoke rear tower and cylindrical pressure plant.
    L=frame_at(-13.3,-18.5,1,0,2.8)
    podium(L,-16.0,16.0,16.4,5.40,[(-10.8,3.8,4.49,True),(0.,4.05,4.63,True)],3.15)
    solid(L,(-16,-16.4,16,-.08),5.4,9.15,8,"none",front=[(-12.0,5.98,2.5,2.54,"arch"),(-7.0,6.08,1.76,2.62,"slot"),(.4,5.88,2.45,2.80,"arch"),(7.2,6.02,2.6,2.50,"slot"),(12.6,5.98,1.8,2.54,"arch")],side=True)
    solid(L,(-16.0,-16.4,-2.5,-.18),9.15,14.95,8,"vault",3.75,front=[(-12.0,10.02,2.9,3.78,"arch"),(-6.1,10.13,1.80,3.47,"slot")],side=True)
    solid(L,(-2.5,-15.60,16.0,-.24),9.15,11.75,10,"shed",2.35,front=[(2.0,9.60,2.7,1.73,"slot"),(8.9,9.60,3.3,1.73,"slot")],trim=False)
    # Rear power tower rises through the hall, recessed from the street.
    solid(L,(-9.6,-16.2,-2.75,-9.0),14.8,23.7,8,"flat",front=[(-6.2,16.4,1.65,4.1,"arch")],side=True)
    solid(L,(-8.65,-15.45,-3.75,-9.9),23.7,26.3,10,"flat",front=[(-6.2,24.1,1.30,1.7,"slot")],trim=False)
    chimney(L,-6.25,-12.65,26.3,.81,4.8,True)
    cylinder_tower(L,9.60,-11.8,12.5,22.8,2.68,True)
    # Major gear and drive shaft part of the facade itself, not a tiny
    # isolated decoration. Another pipe enters the recessed pressure tower.
    gear(-3.6,.54,8.91,2.07,.40,L,8,teeth=10)
    gear(-6.05,.52,7.1,1.04,.26,L,0,teeth=7)
    pipe_path(L,[(-15.65,.40,.5),(-15.65,.40,8.35),(-14.65,.40,9.35),(-6.0,.40,9.35),(-5.3,.40,10.05)],.48)
    pipe_path(L,[(4.05,.44,1.0),(4.05,.44,8.50),(5.3,.44,9.70),(14.8,.44,9.70),(14.8,-9.0,9.70),(9.7,-9.0,12.5)],.49)
    for x in (-13.2,5.2,13.0):arched(L,x,.18,1.04,1.45,2.91,9)
    shopfront(L,-10.8,0,0,"supply");shopfront(L,0.,1,1,"gear")
    lantern(L,14.8,2.45,0.18)
    buildings.append(dict(name="West fabrication works",bounds=[-16,-16.4,16,0],masses=5,level=2.8))
    # EAST: asymmetric alloy foundry and arcane pressure laboratory. The
    # towering smelter and blue resonance tower are tied into one
    # foundation, with a sloped stepped roof shoulder.
    R=frame_at(13.3,-18.5,-1,0,2.8)
    podium(R,-16,16,16.5,6.15,[(-10.6,4.25,4.92,False),(0.,3.95,4.70,True),(10.8,3.9,4.62,True)],3.10)
    solid(R,(-16,-16.5,6.3,-.08),6.15,13.10,8,"shedback",2.85,front=[(-12.20,7.30,2.30,4.10,"arch"),(-7.05,7.48,3.15,3.92,"slot"),(-1.2,7.15,2.0,4.20,"arch")],side=True)
    solid(R,(6.30,-14.6,16,-.06),6.15,10.95,10,"flat",front=[(9.25,7.02,1.6,2.95,"blue"),(13.45,7.02,2.1,2.95,"arch")],side=True)
    # Rectangular smelter core and cylindrical boiler interlock above roof.
    solid(R,(-4.25,-16.5,3.50,-7.7),13.1,22.4,8,"none",front=[(-.2,14.6,2.1,5.2,"arch")],side=True)
    solid(R,(-3.3,-15.5,2.45,-8.75),22.4,25.0,10,"flat",front=[(-.4,22.85,1.7,1.62,"slot")],trim=False)
    chimney(R,-.35,-12.05,25.0,.74,4.7,True)
    cylinder_tower(R,-10.25,-10.7,12.4,24.2,2.74,True)
    # Arcane power tower has a stepped base, cool glowing windows, an
    # actual luminous crystal conductor on its metal summit.
    solid(R,(7.65,-13.8,15.9,-5.75),10.95,17.45,8,"none",front=[(11.75,12.0,2.6,3.96,"blue")],side=True)
    solid(R,(8.55,-12.95,15.10,-6.55),17.45,22.35,10,"flat",front=[(11.85,18.2,2.0,3.18,"blue")])
    crystals(R,11.85,-9.72,22.56,1.28)
    # Large furnace integrated into the loading facade; heated door and
    # big flywheel at the building, not an isolated street monument.
    arched(R,-10.6,.25,.50,3.80,4.20,6)
    gear(-5.55,.56,5.65,2.02,.35,R,8,teeth=10)
    pipe_path(R,[(-15.75,.40,.40),(-15.75,.40,5.5),(-14.30,.40,6.9),(-10.65,.40,6.9),(-10.65,-8.0,6.9),(-10.65,-8.0,13.0)],.56)
    pipe_path(R,[(5.2,.45,.5),(5.2,.45,7.6),(6.4,.45,8.8),(14.7,.45,8.8),(14.7,-5.0,8.8),(12.1,-5.0,12.0)],.43)
    for x in (-6.6,4.2,14.0):slot_window(R,x,.22,1.24,1.28,2.9,9)
    shopfront(R,0.,2,2,"armor");shopfront(R,10.8,3,3,"crystal")
    lantern(R,-15.20,2.25,.18)
    buildings.append(dict(name="East alloy and pressure works",bounds=[-16,-16.5,16,0],masses=7,level=2.8))
    # Offset service bridge at the actual roofs, asymmetrical rather than
    # a uniform row. Dark iron truss and two massive copper pipes tie the
    # opposing industrial complexes together without blocking the avenue.
    A=np.array([-13.42,-12.4,13.2]);C=np.array([13.45,-17.85,14.0])
    delta=C-A;side=np.array([-delta[1],delta[0],0.]);side=side/np.linalg.norm(side)*1.46
    up=np.array([0.,0.,1.60])
    B.quad(26,[tuple(A-side),tuple(C-side),tuple(C+side),tuple(A+side)],scale=(4.4,.8),double=True)
    for sign0 in (-1,1):
        E=A+side*sign0;J=C+side*sign0
        B.beam(22,E,J,.22,2,6);B.beam(22,E+up,J+up,.16,2,6)
        for j in range(9):
            p=E+(J-E)*j/9;q=E+(J-E)*(j+1)/9
            B.beam(11,p,p+up,.12,n=4)
            B.beam(22,p+up,q,.11,2,4)
        B.beam(22,J,J+up,.13,2,4)
        B.beam(22,E-np.array([0,0,.52]),J-np.array([0,0,.52]),.39 if sign0==1 else .52,0,8)
        for j in (1,4,7):
            p=E+(J-E)*j/9-np.array([0,0,.52]);q=p+(J-E)*.025
            B.beam(22,p,q,.53 if sign0==1 else .65,8,8)
    # UPPER: a single stepped powerhouse on the terrace with irregular
    # towers recessed within the skyline. Three connected masses on one
    # long base, two attached return wings forming an L-shaped complex.
    U=frame_at(0,27,0,-1,8.3)
    podium(U,-27.2,27.2,9.1,6.20,[(-18.2,5.4,5.4,False),(-1.8,5.0,5.45,False),(16.7,4.3,5.0,False)],3.0)
    solid(U,(-27.2,-9.1,-10.6,-.10),6.2,12.65,8,"shed",3.15,front=[(-23.6,7.08,2.50,4.09,"arch"),(-14.3,7.02,3.5,4.10,"slot")],side=True)
    solid(U,(-10.6,-9.1,10.1,-.06),6.2,16.1,8,"vault",4.10,front=[(-6.7,7.80,2.0,5.6,"arch"),(-.2,8.9,3.70,5.15,"slot"),(5.9,7.55,2.0,5.85,"arch")],side=True)
    solid(U,(10.1,-8.85,27.2,-.09),6.2,10.7,10,"flat",front=[(13.7,7.1,2.7,2.7,"slot"),(23.6,7.1,2.0,2.8,"arch")],side=True)
    solid(U,(-9.0,-8.98,-1.2,-1.70),16.1,25.9,8,"none",front=[(-5.1,18.3,2.55,5.0,"arch")],side=True)
    solid(U,(-8.2,-8.20,-2.0,-2.40),25.9,29.7,10,"flat",front=[(-5.1,26.5,1.7,2.3,"slot")])
    chimney(U,-5.1,-5.7,29.7,.87,5.20,True)
    # Two different cylindrical stacks built into the roof shoulders.
    cylinder_tower(U,-21.2,-5.45,12.65,24.4,2.37,True)
    cylinder_tower(U,19.6,-5.55,10.7,20.9,2.82,True)
    pipe_path(U,[(-26.5,.4,2.3),(-26.5,.4,8.3),(-24.6,.4,10.3),(-5.5,.4,10.3),(-3.2,.4,12.6),(9.4,.4,12.6),(12.7,.4,9.3),(26.4,.4,9.3)],.45,0)
    gear(9.4,.54,8.95,1.89,.38,U,8,teeth=10)
    gear(6.5,.58,7.75,.96,.22,U,0,teeth=7)
    for x in (-22.8,-12.9,3.8,11.2,22.4):arched(U,x,.21,1.10,1.45,3.1,9)
    # Distinct lower return wings join the powerhouse at right angles,
    # their rear edges meeting its continuous foundation.
    UL=frame_at(-19.3,21.7,1,0,8.3)
    podium(UL,-5.3,5.7,11.55,5.20,[(.2,3.2,4.6,False)],2.4)
    solid(UL,(-5.3,-11.55,5.7,-.07),5.20,10.20,10,"shedback",2.4,front=[(-2.8,6.15,1.8,3.1,"arch"),(2.8,6.1,1.6,3.0,"slot")],side=True)
    chimney(UL,2.7,-8.9,11.8,.70,5.6,True)
    UR=frame_at(19.3,22.1,-1,0,8.3)
    podium(UR,-5.2,5.5,11.35,5.40,[(.4,3.1,4.6,False)],2.5)
    solid(UR,(-5.2,-11.35,5.5,-.07),5.4,11.4,8,"vault",2.45,front=[(-2.8,6.25,1.8,3.5,"arch"),(3.1,6.22,1.7,3.5,"arch")],side=True)
    pipe_path(UR,[(-5,.4,.5),(-5,.4,6.4),(-3.8,.4,7.6),(4.8,.4,7.6)],.39)
    # Residents inhabit the front gallery and return wing, gracefully
    # positioned on the actual existing levels.
    resident(W,-11.5,16.0,5);resident(W,11.5,16.0,6);resident(W,27.3,15.0,7)
    for i in range(len(residents)-3,len(residents)):
        role,p,a=residents[i];residents[i]=(role,(p[0],p[1],8.38),a)
    buildings.append(dict(name="Upper stepped powerhouse and adjoining wings",bounds=[-27.2,-9.1,27.2,0],masses=9,level=8.3))
    # Former doorkeepers occupy distinct public work yards.
    def yard(x,y,dx,dy,role,work=False,z=2.8):
        G=frame_at(x,y,dx,dy,z)
        resident(G,0,0,role)
        if work:
            table(G,0,2.0,2.45,1.0)
            gear(0,2,1.85,.65,.20,G,8,teeth=7)
            crate(G,1.85,2.0,.05,.65)
    yard(-10.3,-38.2,0,1,0)
    yard(-11.3,1.15,0,1,1,True)
    yard(10.3,-38.2,0,1,2)
    yard(30.,.85,-1,0,3)
    G=frame_at(-11.5,18.0,0,1,8.34);table(G,0,0,2.4,1.0);gear(0,0,1.85,.65,.20,G,8,teeth=7)
    # Open industrial street with practical forecourt posts and crystal
    # light at the shoulders. No freestanding monument in the main axis.
    for X,Y in [(-8,-37),(8,-37),(-8,-11),(8,-11),(-10,6),(10,6),(-12,20),(12,20)]:
        z=8.3 if Y>=10 else 2.8;lantern(frame_at(X,Y,0,1,z),0,0,0)
    for X,Y in [(-38,-25),(38,-23),(-43,4),(43,4),(-27.8,34.3),(27.8,34.3)]:
        z=8.3 if Y>=10 and abs(X)<33 and Y<=37 else 2.8
        crystals(frame_at(X,Y,0,1,z),0,0,0,1.06)
    # All central building vertices and their foundations must fit on
    # the actual ring of dry island. No rear corner may hang over water.
    B.transform=None
    city_vertices=np.asarray(B.v[city_start:],float)/256.
    over=max(math.hypot(x,y)-(island_r(math.atan2(y,x))-1.) for x,y,z in city_vertices if z>=2.75)
    assert over<.20,("unsupported island corner",over)
    shops={k:rotate(p) for k,p in shops.items()}
    residents=[(role,rotate(p),ang+city_delta) for role,p,ang in residents]
    vents=[rotate(p) for p in vents]
    mannequins=[(rotate(p),ang+city_delta) for p,ang in mannequins]
    # Four distinct exterior industrial complexes retain their original
    # usable raised foundations and ramp access. Each is a connected
    # building with individually planned industrial roofs and silhouette.
    outer=[]
    for n,(theta,level) in enumerate([(0.,2.1),(math.pi/2,4.2),(2.59,2.1),(-math.pi/2,2.10)]):
        c,s=math.cos(theta),math.sin(theta);RADIUS=89.25;F=frame_at(RADIUS*c,RADIUS*s,-c,-s,0)
        span=16.45
        B.box(8,(-span,-9.0,span,5.0),(.04,level),frame=F)
        tiled_rect(F,-span,-9,span,5,level+.025,12,step=2.8)
        if level>3:
            def G0(x,y,z):return F(y,-x+7.2,z)
            tiled_rect(G0,-1.9,-16.0,1.9,-1.0,.26,15,step=2.2,z2=level+.03)
            for v in (-1.92,1.92):B.beam(11,G0(v,-16,.95),G0(v,-1,level+.75),.10,n=4)
            tiled_rect(F,-1.05,3.30,4.5,6.8,level+.035,15,step=2.4)
        else:
            yend=RADIUS-road_out(theta)-.75
            tiled_rect(F,-2.6,5,2.6,yend,level+.02,15,step=2.1,z2=.32)
            for v in (-2.55,2.55):B.beam(11,F(v,5,level+.88),F(v,yend,1.15),.11,n=4)
        G=lambda x,y,z:F(x,y,z+level)
        if n==0:
            # East open-air pressure works: exposed furnace, pipe manifold
            # and two linked pressure vessels. No habitable facade/house.
            B.box(8,(-15.3,-8.0,-4.2,-.4),(0,1.0),frame=G)
            cylinder_tower(G,-11.4,-4.7,1.0,11.9,3.05,True)
            cylinder_tower(G,-5.7,-5.3,.18,6.9,2.32,False)
            # Low firebox and real cast iron flue, open mechanical yard.
            B.box(8,(-3.35,-7.5,3.2,-2.4),(.10,4.8),frame=G)
            B.box(10,(-3.6,-7.72,3.45,-2.18),(4.60,4.95),frame=G)
            H=shifted(G,0,-2.20,0);arched(H,0,.06,.55,3.20,3.75,6)
            chimney(G,1.4,-5.35,4.95,.80,5.3,True)
            pipe_path(G,[(-14.5,-4.7,7.4),(-14.5,-2.0,7.4),(-12.,-.88,7.4),(-6.0,-.88,7.4),(-3.0,-.88,5.2),(1.45,-.88,5.2),(1.45,-3.3,5.2)],.56)
            gear(-.15,-1.75,3.2,1.32,.35,G,8,teeth=9)
            # Service rail and a real workbench on the open forecourt.
            for x in (-14.6,-9.7,-4.8):
                B.beam(22,G(x,-.2,.1),G(x,-.2,1.15),.11,2,4)
            B.beam(22,G(-14.6,-.2,1.05),G(-4.8,-.2,1.05),.11,8,4)
            resident(G,8.8,3.9,5);role,p,ang0=residents[-1];residents[-1]=(role,p,ang0+math.pi)
            table(G,8.8,1.9,2.1,1.0);gear(8.8,1.9,1.75,.52,.18,G,8,teeth=7)
            name="Open east pressure furnaces"
        elif n==1:
            # North cargo gantry: freestanding trussed crane and storage
            # with open sky between the supports, no town houses.
            for x in (-12.3,12.3):
                B.box(8,(x-1.75,-7.65,x+1.75,-3.4),(.05,.58),frame=G)
                for y in (-7.1,-3.9):
                    B.box(10,(x-.31,y-.31,x+.31,y+.31),(.58,12.25),frame=G)
                for z in (3.6,7.3,11.5):
                    B.beam(22,G(x,-7.1,z),G(x,-3.9,z),.18,8,4)
                    B.beam(22,G(x,-7.1,z-2.6),G(x,-3.9,z),.13,2,4)
            for y in (-7.1,-3.9):
                B.beam(22,G(-13.3,y,12.25),G(13.3,y,12.25),.33,2,4)
                B.beam(22,G(-13.3,y,10.55),G(13.3,y,10.55),.24,8,4)
                for j in range(8):
                    x=-13.1+j*3.25
                    B.beam(22,G(x,y,10.55),G(x+3.22,y,12.25),.13,2,4)
            for x in np.linspace(-12.2,12.2,8):
                B.beam(22,G(x,-7.1,12.13),G(x,-3.9,12.13),.17,2,4)
            # Hoist carriage hangs from the gantry; suspended gear cradle
            # over a low cargo pallet, safely outside resident routes.
            B.box(10,(.4,-7.25,3.85,-3.75),(10.65,11.42),frame=G)
            B.cylinder(22,2.1,-5.5,10.18,10.65,.82,10,8,G)
            for xx in (1.83,2.37):B.beam(22,G(xx,-5.5,10.30),G(xx,-5.5,5.42),.074,2,4)
            gear(2.10,-5.5,4.7,.86,.21,G,8,teeth=8)
            B.box(8,(-.1,-7.1,4.2,-3.05),(.12,.30),frame=G)
            # Scenic cargo, deliberately NOT destructible/loot entities.
            crate(G,-7.6,-5.75,.05,1.65);crate(G,-5.8,-5.75,.05,1.18)
            crate(G,-7.55,-5.7,1.7,1.10);barrel(G,7.6,-6,.05,.68,1.45)
            barrel(G,9.1,-5.75,.05,.58,1.24)
            resident(G,-11.1,3.9,6)
            name="North mechanical cargo crane"
        elif n==2:
            # Northwest pumping station: its exposed flywheel, separate
            # pressure reservoir and large piping are architecture, not
            # repeated houses. Visible open space for maintenance.
            B.box(8,(-14.5,-8.0,-7.5,-1.0),(0,.74),frame=G)
            cylinder_tower(G,-11.0,-4.5,.65,9.6,2.62,True)
            for x in (-5.5,3.7):
                B.box(8,(x-.8,-7.35,x+.8,-.7),(0,2.3),frame=G)
                B.box(10,(x-.52,-6.7,x+.52,-1.3),(2.3,5.55),frame=G)
            gear(-.9,-3.65,4.8,3.72,.56,G,8,teeth=14)
            # Mechanical drive shaft and bronze valve cylinders.
            B.beam(22,G(-5.6,-3.65,4.8),G(3.7,-3.65,4.8),.42,2,10)
            B.cylinder(22,5.7,-5.9,.10,5.65,1.72,10,0,G)
            B.cylinder(22,5.7,-5.9,5.65,5.94,1.94,10,8,G)
            pipe_path(G,[(-11.,-2.,4.4),(-11.,-.5,4.4),(-7.8,.10,4.4),(-7.8,.10,1.15),(6.55,.10,1.15),(6.55,-3.2,1.15),(6.55,-5.5,3.3)],.48)
            resident(G,10.8,3.9,7)
            name="Northwest flywheel and water pump"
        else:
            # South kart pit: open-sided repair shed with a practical
            # clear bay, high steel canopy and spare wheels. Not a house.
            for x in (-14.2,-2.5,10.7):
                for y in (-7.5,-.25):
                    B.box(8,(x-.46,y-.46,x+.46,y+.46),(.05,.48),frame=G)
                    B.box(10,(x-.21,y-.21,x+.21,y+.21),(.48,7.7),frame=G)
                B.beam(22,G(x,-7.5,7.7),G(x,-.25,7.7),.23,2,4)
            B.quad(13,[G(-14.9,-8.05,8.75),G(11.4,-8.05,8.75),G(11.4,.4,7.72),G(-14.9,.4,7.72)],scale=(4.5,2.0),double=True)
            B.beam(22,G(-14.9,.35,7.69),G(11.4,.35,7.69),.23,8,4)
            B.beam(22,G(-14.9,-8,8.72),G(11.4,-8,8.72),.23,2,4)
            for x in (-12.1,-8.3,-4.5,-.7,3.1,6.9,10.7):
                B.beam(22,G(x,-7.9,8.7),G(x,.40,7.72),.13,2,4)
            # Work bench, gear assembly, spare wheel stacks and engine
            # bay floor; no interactive loot added to the original map.
            table(G,-4.15,.8,1.9,.92);gear(-4.15,.82,2.38,.68,.22,G,8,teeth=7)
            for x,y in ((-11.0,-5.45),(-9.0,-5.45),(7.4,-5.45)):
                for z in (.12,.62,1.12):
                    gear(x,y,z,.78,.38,G,2,axis="z",teeth=8)
            B.box(10,(3.6,-6.1,7.1,-3.4),(.10,1.55),frame=G)
            B.cylinder(22,5.4,-4.8,1.55,2.5,.73,8,8,G)
            gear(5.35,-3.12,1.75,.73,.25,G,0,teeth=8)
            pipe_path(G,[(5.35,-4.8,2.4),(7.9,-4.8,2.4),(7.9,-6.5,3.9)],.30)
            resident(G,-4.15,3.34,4);role,p,ang0=residents[-1];residents[-1]=(role,p,ang0+math.pi)
            name="South open kart repair pit"
        for xx in (-13.5,13.5):lantern(G,xx,4.12,.025)
        outer.append((theta,level))
        buildings.append(dict(name=name,bounds=[-16,-8.35,16,0],masses=1,level=level))
    # Visible stone/copper gateway approach at the original linked passage;
    # keep its clear path and all building footprints off the road.
    dooridx=next(i for i,w in enumerate(before.walls) if w[1]&15>=3)
    a=np.asarray(poly[(dooridx-1)%len(poly)]);b=np.asarray(poly[dooridx])
    mid=(a+b)/2;t=math.atan2(mid[1],mid[0]);F=frame_at(0,0,math.cos(t),math.sin(t),0)
    rb=road_out(t)+.2;re=np.linalg.norm(mid)-.70
    tiled_rect(F,-3.6,rb,3.6,re,.32,12,step=2.9,z2=.075)
    # Flush crosswalk marking connects the actual approach to the bridge.
    # No height/collision changes on the race lane, and no fence on axis.
    ri=road_in(t)+.25;ro=road_out(t)-.25
    for rr in np.linspace(ri+.55,ro-.55,8):
        B.quad(5,[F(-3.24,rr-.36,.327),F(3.24,rr-.36,.327),
                  F(3.24,rr+.36,.327),F(-3.24,rr+.36,.327)],double=True)
    # Use real original object records with relocated coordinates. All
    # gameplay kinds, flags and identities are retained, not fabricated.
    def rawplace(o,p,facing=None):
        o=copy.deepcopy(o);o.place=tuple(round(c*256) for c in p)
        if facing is not None:o.facing=round(facing*256/math.tau)%256
        return o
    origshops={o.detail&15:o for o in before.groups[0] if o.name=="PSHOP.RUN"}
    for kind,p in shops.items():room.groups[0].append(rawplace(origshops[kind+4],p))
    # Native kart staging on the real straight southern pavement. Native
    # room_spawn_all adds a quarter-turn (16384), so raw spin 192 faces
    # world heading +X, i.e. increasing track angle towards the jump.
    # All four longitudinal axes are parallel, not angled across traffic.
    karts=[o for o in before.groups[0] if o.name=="CKART.RUN"]
    start=-math.pi/2-.19
    grid=[(3.25,-62.2),(3.25,-70.8),(-6.25,-62.2),(-6.25,-70.8)]
    for o,(x,y) in zip(karts,grid):
        room.groups[0].append(rawplace(o,(x,y,.30),-math.pi/2))
    rp=next(o for o in before.groups[0] if o.name=="PRACE.RUN")
    room.groups[0].append(rawplace(rp,P(road_out(start)+.4,start,.30)))
    # Two-row black/white transverse start-finish stripe across the real
    # 18.4ft straight section. Both native slots are NOHEIGHT (2 bit set).
    # The road beneath, its collision height and pitch remain identical.
    y0,y1=-75.74,-57.66;line_x=9.25;line_w=1.78
    for i in range(12):
        ya=y0+(y1-y0)*i/12;yb=y0+(y1-y0)*(i+1)/12
        for j in range(2):
            xa=line_x+j*line_w/2;xb=line_x+(j+1)*line_w/2
            B.quad(5 if (i+j)%2==0 else 6,[(xa,ya,.327),(xb,ya,.327),(xb,yb,.327),(xa,yb,.327)],double=True)
    # Individual painted grid boxes behind the line; two lanes/two rows.
    for x,y in grid:
        G=frame_at(x,y,1,0,.325)
        for xa,xb in ((-3.25,-3.01),(3.01,3.25)):
            rect(G,xa,-3.75,xb,3.75,0,5)
        rect(G,-3.25,-3.75,3.25,-3.51,0,5)
        # Clear forward corners, leaving a wide uninterrupted launch gap.
        for xa,xb in ((-3.25,-1.6),(1.6,3.25)):
            rect(G,xa,3.51,xb,3.75,0,5)
        assert x+3.75<line_x
        for yy in (y-3.25,y+3.25):
            for xx in (x-3.75,x+3.75):
                theta=math.atan2(yy,xx);rr=math.hypot(xx,yy)
                assert road_in(theta)+.1<rr<road_out(theta)-.1,(x,y,xx,yy)
    assert (grid[0][0]-grid[2][0])>7.5 and abs(grid[0][1]-grid[1][1])>6.5
    # Preserve existing mailbox orientation from the preceding candidate.
    t=start+.12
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
        if launch_start-.04<theta<landing_end+.04:theta=.86
        r=max(r,road_out(theta)+6.6)
        r=min(r,actual_wall(theta)-5.1)
        room.groups[0].append(rawplace(o,P(r,theta,.12)))
    for role,p,a in residents:
        room.groups[0].append(srf.Thing(b"CGNWORK.RUN".ljust(13,b"\0"),248+role,2,round((a-math.pi/2)*256/math.tau)%256,tuple(round(c*256) for c in p)))
    for p in vents:
        room.groups[0].append(srf.Thing(b"PGNVENT.RUN".ljust(13,b"\0"),240,0,0,tuple(round(c*256) for c in p)))
    for p,t in mannequins:
        room.groups[0].append(srf.Thing(b"CGNARMR.RUN".ljust(13,b"\0"),240,2,round(t*256/math.tau)%256,tuple(round(c*256) for c in p)))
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
    assert len(buildings)==7 and len(residents)==11
    # Shop thresholds must be the real open porch floor, not roofs.
    block=tuple(i for i in range(32) if room.blocks(i))
    for kind,p in shops.items():
        z=sample(room,[p[:2]],block)[0][0]
        assert abs(z-p[2])<.35,(kind,p,z)
    # Resident feet and actual multi-level routes meet native terrain.
    for role,p,t in residents:
        vz=sample(room,[p[:2]],block)[0][0]
        assert abs(vz-p[2])<.42,(role,p,vz)
        # Sample the actual bounded routes, not just each spawn.
        waypoints=[(.40,0),(0,1.05),(0,0)] if role in (1,4,5) else [(0,1.7),(.60,-1.5),(0,0)]
        prev=np.asarray(p[:2])
        for f,r in waypoints:
            dest=np.asarray(p[:2])+np.asarray([math.cos(t)*f+math.sin(t)*r,math.sin(t)*f-math.cos(t)*r])
            checks=[prev+(dest-prev)*k/8 for k in range(9)]
            heights,_=sample(room,checks,block)
            assert np.max(abs(heights-vz))<.65,(role,p,heights,vz)
            prev=dest
    for y in np.arange(3.4,13.8,.8):
        pp=[rotate((x,y,0))[:2] for x in (-4.8,0,4.8)]
        z=sample(room,pp,block)[0]
        want=2.88+(ZTOP+.02-2.88)*(y-3)/11.
        assert np.max(abs(z-want))<.23,(y,z,want)
    # Verify a flat actual central respawn and continuous primary access
    # across entire aligned corridor. Sample three lanes and no jumps.
    for off in (-2.0,0,2.0):
        route=np.array([rotate((off,y,0))[:2] for y in np.arange(-np.linalg.norm(door_mid)+1.9,1.0,.5)])
        z,_=sample(room,route,block)
        assert np.min(z)>-.5 and np.max(z)<3.25,(off,z.min(),z.max())
        assert np.max(abs(np.diff(z)))<.75,(off,np.max(abs(np.diff(z))))
    z,_=sample(room,[rotate((x,y,0))[:2] for x in (-2.,0.,2.) for y in (-2.,0.,2.)],block)
    assert np.max(abs(z-2.85))<.1,z
    # Secondary bridge reaches the same public cross street, not a back wall.
    secondary_pts=[rotate((x,0.,0))[:2] for x in np.arange(-road_in(secondary)+.6,-1,.5)]
    z,_=sample(room,secondary_pts,block)
    assert np.min(z)>-.5 and np.max(z)<3.25,(z.min(),z.max())
    # All road samples across both lanes are flat, continuous and free of
    # static obstacles. Native path/finish proof runs additionally in CI.
    ts=[t for t in np.arange(0,math.tau,.04) if not wet(t) and abs(t-jump_start)>.01 and abs(t-jump_end)>.01]
    pts=np.asarray([P(road_in(t)+u*(road_out(t)-road_in(t)),t,.3)[:2] for t in ts for u in (.03,.15,.30,.5,.7,.85,.97)])
    z,_=sample(room,pts,block)
    want=np.repeat([track_z(t) for t in ts],7)
    assert np.max(abs(z-want))<.40,(float(np.max(abs(z-want))),float(z.min()),float(z.max()))
    gaps=[P(road_in(t)+u*(road_out(t)-road_in(t)),t,0)[:2] for t in np.linspace(jump_start+.025,jump_end-.025,5) for u in (.2,.5,.8)]
    zz,_=sample(room,gaps,block)
    assert np.max(zz)<.15,zz
    channel_pts=[outer_point(jump_start+(jump_end-jump_start)*k,s,0)[:2] for s in np.linspace(.12,.94,9) for k in (.20,.50,.80)]
    zz,_=sample(room,channel_pts,block)
    assert np.max(zz)<.15,('channel submerged',zz)
    bank_pts=[outer_point(t,s,0)[:2] for s in np.linspace(.13,.93,8) for t in (jump_start-.045,jump_end+.045)]
    zz,_=sample(room,bank_pts,block)
    assert np.min(zz)>-.05,('dry channel bank',zz)
    return room,dict(buildings=buildings,rows=rowstats,levels=[0.3,2.1,2.8,4.2,8.3],shops=shops,residents=residents,bridges=bridges,outer=outer,triangles=room.triangles(),vertices=len(room.verts),road_points=len(pts),island_max_overhang=over,arrival_angle=arrival,arrival_center=door_mid.tolist())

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
