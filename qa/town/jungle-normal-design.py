import math,random,copy
from jungle_tree_species import paint_tree
from jungle_architecture_cleanup import clean_architecture
from jungle_organic_ground import organic_ground
import numpy as np
import copy,math
import numpy as np
class Edit:
    def __init__(self,room):
        self.room=room;self.v=list(map(tuple,room.verts));self.uv=list(map(tuple,room.uvs))
        self.t=[list(map(tuple,x)) for x in room.tris]
        self.vm={v:i for i,v in enumerate(self.v)};self.um={v:i for i,v in enumerate(self.uv)}
    def vi(self,p):
        q=tuple(round(float(x)*256) for x in p)
        if q not in self.vm:self.vm[q]=len(self.v);self.v.append(q)
        return self.vm[q]
    def ui(self,p):
        q=tuple(round(float(x)*256) for x in p)
        if q not in self.um:self.um[q]=len(self.uv);self.uv.append(q)
        return self.um[q]
    def tri(self,s,p,uv):
        if np.linalg.norm(np.cross(np.asarray(p[1])-p[0],np.asarray(p[2])-p[0]))<.0001:return
        self.t[s].append(tuple((self.vi(x),self.ui(y)) for x,y in zip(p,uv)))
    def quad(self,s,p,uv=None,double=False):
        if uv is None:uv=[(0,0),(1,0),(1,1),(0,1)]
        for k in [(0,1,2),(0,2,3)]:
            self.tri(s,[p[i] for i in k],[uv[i] for i in k])
            if double:self.tri(s,[p[i] for i in k[::-1]],[uv[i] for i in k[::-1]])
    def finish(self):
        self.room.verts=np.asarray(self.v,np.int64);self.room.uvs=np.asarray(self.uv,np.int64)
        self.room.tris=[np.asarray(x,np.int64).reshape(-1,3,2) for x in self.t]
        return self.room

ROOMS=[
("JUNGLE00","Jungle Canopy Path",74,68,{"S":(4,8),"N":(4,8),"E":(5,8)}),
("JUNGLE01","Jungle Broken Terraces",72,64,{"S":(3,6),"N":(7,10),"W":(5,8)}),
("JUNGLE02","Jungle River Crossing",80,60,{"W":(4,7),"E":(4,7)}),
("JUNGLE03","Jungle Temple Court",58,58,{"S":(4,7),"N":(5,8),"E":(5,8)})]
def encounter(template,srf,k):
    stem,title,W,H,doors=ROOMS[k];r=copy.deepcopy(template);r.title=title.encode().ljust(32,b'\0');r.head=bytes([255,0,124 if k in (2,3) else 125,0,0,0,0,0]);r.verts=np.zeros((0,3),int);r.uvs=np.zeros((0,2),int);r.tris=[np.zeros((0,3,2),int) for _ in range(32)];r.walls=[];r.groups=[[]];r.minimap=np.zeros((0,3),int);r.bridges=(255,b'')
    # Native WALLSET0 passage geometry uses first seven slots; all are the approved stone materials.
    names=['ELRPATH','ELRSTONE','ELRCAP','ELRSTONE','ELRMOSS','ELRCAP','ELRNAT','ELRGRASS','ELRPATH','ELRPAVE','ELRSTAIR','ELRBARK','ELRROOT','ELRLEAF','ELRLEAF2','ELRLEAF3','ELRLEAF4','ELRVINE','ELRJADE','ELRSAND','ELRPOND','ELRDARK','ELRWOOD','ELRGLYPH','ELRGOLD','ELRBLACK','','','','','WATER','WATER']
    r.names=[n.encode().ljust(8,b'\0') for n in names];r.flags=[5,43,43,43,0,0,1,5,5,5,0,0,0,34,34,34,35,35,34,5,5,0,0,0,0,35,0,0,0,0,3,7]
    r.names[28]=b'ELRNAT\0\0'
    B=Edit(r);rng=random.Random(721+k*73);species_counts=[0]*5
    # Clear circulation envelopes around genuine door axes and cross-room junctions.
    # These are geometric placement keep-outs only, not new gameplay logic.
    open_paths=[
      [[(-3.08,-34),(-6,-20),(-3,-8),(0,0),(3,15),(3.08,34)],[(0,2.83),(18,2.83),(37,2.83)]],
      [[(-9,-32),(-9,-12),(0,0),(10,-3),(10,7),(12,14),(15,24),(15,32)],[(-36,2.67),(-22,2.67),(-10,2.7),(0,0)]],
      [[(-40,-2.5),(0,-2.8),(40,-2.5)],[(-19,-2.7),(-19,10)],[(20,-2.7),(20,10)]],
      [[(-2.42,-29),(-2.4,-10),(0,0),(8.5,7),(8.5,20),(2.42,29)],[(0,0),(10,2.42),(29,2.42)],[(-7.4,-1.5),(-7.4,9)]]][k]
    def travel_clear(x,y,rad,margin=3.8):
        p=np.asarray((x,y),float)
        for chain in open_paths:
            for aa,bb in zip(chain,chain[1:]):
                a=np.asarray(aa,float);b=np.asarray(bb,float);d=b-a
                t=np.clip(np.dot(p-a,d)/np.dot(d,d),0,1)
                if np.linalg.norm(p-a-d*t)<margin+rad:return False
        return True
    def q(s,p,uv=None,double=False):B.quad(s,p,uv,double)
    def tr(s,p,uv=None):B.tri(s,p,uv or [(0,0),(1,0),(.5,1)])
    def floor(s,p,scale=3.5):
        if np.cross(np.asarray(p[1])-p[0],np.asarray(p[2])-p[0])[2]<0:p=p[::-1]
        uv=[(a[0]/scale,a[1]/scale) for a in p]
        if len(p)==3:tr(s,p,uv)
        else:q(s,p,uv)
    def ring(x,y,z,rx,ry,n=9,phase=0,rough=0):
        return [(x+math.cos(phase+math.tau*i/n)*rx*(1+rough*math.sin(i*2.67)),y+math.sin(phase+math.tau*i/n)*ry*(1+rough*math.sin(i*2.67)),z) for i in range(n)]
    def shell(s,low,high,uvx=1,uvy=1):
        for i in range(len(low)):
            j=(i+1)%len(low);q(s,[low[i],low[j],high[j],high[i]],[(0,0),(uvx,0),(uvx,uvy),(0,uvy)])
    def disk(s,rr,center,scale=3.2):
        for i in range(len(rr)):floor(s,[rr[i],rr[(i+1)%len(rr)],center],scale)
    def rod(s,p1,p2,r1,r2,n=6):
        a=np.asarray(p1,float);b=np.asarray(p2,float);d=b-a
        if np.linalg.norm(d)<.035:return
        d/=np.linalg.norm(d);u=np.cross(d,[0,0,1])
        if np.linalg.norm(u)<.01:u=np.cross(d,[0,1,0])
        u/=np.linalg.norm(u);v=np.cross(d,u)
        low=[tuple(a+r1*(math.cos(i*math.tau/n)*u+math.sin(i*math.tau/n)*v)) for i in range(n)]
        high=[tuple(b+r2*(math.cos(i*math.tau/n)*u+math.sin(i*math.tau/n)*v)) for i in range(n)]
        shell(s,low,high,1,max(1,np.linalg.norm(b-a)/3))
    def box(s,x,y,z,dx,dy,h,top=None):
        a=(x-dx/2,y-dy/2,z);b=(x+dx/2,y-dy/2,z);c=(x+dx/2,y+dy/2,z);d=(x-dx/2,y+dy/2,z)
        e,f,g,j=[(p[0],p[1],z+h) for p in [a,b,c,d]]
        for p in [(a,b,f,e),(b,c,g,f),(c,d,j,g),(d,a,e,j)]:q(s,p,[(0,0),(math.dist(p[0][:2],p[1][:2])/2.8,0),(math.dist(p[0][:2],p[1][:2])/2.8,h/2),(0,h/2)])
        floor(s if top is None else top,[e,f,g,j],2.8)
    def boulder(x,y,z,rx,ry,h,slot=6):
        if slot!=1 and not travel_clear(x,y,max(rx,ry),3.6):return
        a=ring(x,y,z,rx*.87,ry*.84,7,.18,.11);b=ring(x+.13,y,z+h*.46,rx,ry,7,.18,.13);c=ring(x-.10,y+.1,z+h,rx*.49,ry*.53,7,.18,.10)
        # Natural boulders share the exclusive fractured bedrock material; reserve masonry only for ruins.
        for lo,hi in [(a,b),(b,c)]:
            for i in range(len(lo)):
                j=(i+1)%len(lo);p=[lo[i],lo[j],hi[j],hi[i]]
                dist=math.dist(lo[i],lo[j]);height=max(.4,math.dist(lo[i],hi[i]))
                uu=(x*.073+y*.043+i*.37)%1;vv=(y*.061+x*.039)%1
                q(28,p,[(uu,vv),(uu+dist/6.8,vv),(uu+dist/6.8,vv+height/6.8),(uu,vv+height/6.8)])
        disk(28,c,(x,y,z+h+.05),6.5)
    # Compact irregular native room envelope; selected three-cell stretches are genuine 15–20ft passage wall segments.
    NX=12 if k!=2 else 14;NY=12
    xs=np.linspace(-W/2,W/2,NX+1);ys=np.linspace(-H/2,H/2,NY+1)
    def path_axis(y):
        t=(y+H/2)/H;return -3.082+6.164*t-3.4*math.sin(math.tau*t)
    def river(y):return 1.2+3.7*math.sin(y/13)+.8*math.cos(y/6)
    def river_w(y):return 1+.12*math.sin(y/10)
    def v(i,j):
        y=float(ys[j]);x=float(xs[i])
        if k==0:
            c=path_axis(y);x=[-37,-30,-23,-17,c-9,c-4.60,c,c+4.60,c+9,17,23,30,37][i]
        if k==2:
            c=river(y);w=river_w(y);x=[-40,-34,-27,-20,c-10*w,c-6.2*w,c-3.6*w,c,c+3.8*w,c+6.2*w,c+10*w,20,27,34,40][i]
        # Natural irregular edges but keep every native doorway span straight and level.
        gate=((j==0 and "S" in doors and doors["S"][0]<=i<=doors["S"][1]) or (j==NY and "N" in doors and doors["N"][0]<=i<=doors["N"][1]) or (i==0 and "W" in doors and doors["W"][0]<=j<=doors["W"][1]) or (i==NX and "E" in doors and doors["E"][0]<=j<=doors["E"][1]))
        if not gate:
            if i in (0,NX):x+=(1 if i==NX else -1)*(1.45*math.sin(j*1.37+k)+.75*math.cos(j*.93))
            if j in (0,NY):y+=(1 if j==NY else -1)*(1.35*math.sin(i*.79+k)+.75*math.cos(i*1.5))
        # Sculpted geomorphology: steep side slopes / ridges, continuous walkable gate approaches.
        z=.15
        def mound(cx,cy,rx,ry,h):return h*math.exp(-((x-cx)/rx)**2-((y-cy)/ry)**2)
        if k==0:
            t=(y+H/2)/H;pathz=.2+3.9*max(0,math.sin(math.pi*t))**1.5
            d=abs(x-path_axis(y));off=min(1,max(0,(d-5.0)/8.5))
            z=pathz+off*(mound(-21,-15,11,12,7.9)+mound(19,15,9.5,12,8.3)+mound(21,-21,10,8,5.3)-mound(-17,12,8,9,4.0))
            # East fork descends smoothly to the actual doorway.
            if x>path_axis(y):
                f=max(0,1-abs(y-2.83)/8.5);east=.2+3.1*(1-min(1,max(0,x/37)))
                z=z*(1-f)+east*f
        elif k==1:
            # Broken slopes and exposed high earth embankments around a nested, level ruin complex.
            z=.22+mound(-25,15,9,11,8.7)+mound(26,-17,10,10,7.6)+mound(-24,-20,8,7,3.5)-mound(1,-8,11,8,1.2)
            if -24<x<26 and -17<y<27:z=min(z,2.6)
            if 0<x<27 and 0<y<29:z=min(z,1.2)
            if x<0:
                f=np.clip((abs(y-2.67)-4.7)/5.2,0,1);z=.32+(z-.32)*float(f)
        elif k==2:
            # Broad high rocky banks, much deeper incised water and a low continuous crossing approach.
            z=.25+mound(28,19,11,12,8.1)+mound(-28,-18,11,12,7.9)+mound(31,-20,8,10,4.7)+mound(-27,19,10,10,4.8)
            dpath=abs(y+2.8);blend=min(1,max(0,(dpath-5.1)/8.5));z=.2+(z-.2)*blend
        else:
            # Ruined temple at the edge of a genuine flooded lagoon on its south-west side.
            z=.28+mound(-22,16,8,10,4.8)+mound(19,13,7,10,7.6)+mound(20,-19,7,9,5.6)-mound(-18,-13,9.1,10.9,7.4)
            # Broad graded, curved east-side bypass; keep the high rocky shoulder beyond the clear lane.
            axis=(-2.4 if y<-10 else (-2.4+(y+10)*.24 if y<0 else min(8.5,y*1.22) if y<7 else 8.5 if y<20 else 8.5-(y-20)*.67))
            d=abs(x-axis);blend=np.clip((d-5.4)/5.2,0,1)
            if y>-11:z=.30+(z-.30)*float(blend)
            if x>4 and abs(y-2.42)<5.7:z=max(.18,min(z,.75))
            if abs(x)<7 and y<=0:z=max(.18,min(z,.80))
            if -22<x<4 and 4<y<25:z=max(.18,min(z,1.1))
        if not gate:
            edge=max(0,(abs(x)-W*.37)/(W*.13))*1.6+max(0,(abs(y)-H*.38)/(H*.12))*1.4
            z+=edge
        if k==2:
            if i in (6,7,8):z=-5.5-(i==7)*1.35+.12*math.sin(y/7)
            elif i in (5,9):z=-2.1+.23*math.sin(y/9)
            elif i in (4,10):z=.25+.18*math.sin(y/9)
        # Exact native doorway elevations and practical low, dry approaches.
        for side,(lo,hi) in doors.items():
            if side in ("N","S"):
                gx=float((xs[lo]+xs[hi])/2);gy=H/2 if side=="N" else -H/2
                if k==0:gx=path_axis(gy)
            else:
                gx=W/2 if side=="E" else -W/2;gy=float((ys[lo]+ys[hi])/2)
            d=math.hypot(x-gx,y-gy);blend=np.clip((d-5.9)/10.0,0,1)
            z=.20+(z-.20)*float(blend)
        if gate:z=.20
        return (x,y,z)
    pts=[[v(i,j) for i in range(NX+1)]for j in range(NY+1)]
    for j in range(NY):
      for i in range(NX):
        pp=[pts[j][i],pts[j][i+1],pts[j+1][i+1],pts[j+1][i]];x=sum(a[0] for a in pp)/4;y=sum(a[1] for a in pp)/4
        if k==0:
            s=8 if i in (5,6) or (j in (5,6) and i>=7) else 7
        elif k==1:
            s=9 if (abs(x)<14 and abs(y)<15) or (abs(x+8)<4 and y<-10) or (x<0 and abs(y-2.67)<5.5) or (x>5 and abs(x-13)<4.5 and y>7) else 7
        elif k==2:
            if i in (6,7):s=20
            elif i in (4,5,8,9):s=19
            elif abs(y+2.8)<6.0:s=8
            else:s=7
        else:
            axis=(-2.4 if y<-10 else -2.4+(y+10)*.24 if y<0 else min(8.5,y*1.22) if y<7 else 8.5 if y<20 else 8.5-(y-20)*.67)
            s=9 if abs(x)<19 and abs(y)<21 or abs(x-axis)<5.75 or (x>8 and abs(y-2.4)<5.5) else 7
            # Earth reclaimed distinct bays of the old pavement, allowing actual rooted trees in the temple interior.
            if ((x+17.5)/5.0)**2+((y+8.0)/6.0)**2<1 or ((x-16.0)/5.3)**2+((y-10.0)/5.8)**2<1:s=7
        if k==3 and min(p[2] for p in pp)<-.60:s=19
        # Exposed steep terrain faces are rock, not stretched grass.
        if max(p[2] for p in pp)-min(p[2] for p in pp)>3.7 and s==7:s=6
        floor(s,pp,11.5 if s==6 else 4.4 if s==9 else 3.8)
    # Ground sampler on actual quantized native triangles.
    gt=[];gs=[]
    for s in (6,7,8,9,19,20):
      for t in B.t[s]:gt.append([[c/256 for c in B.v[v]]for v,u in t]);gs.append(s)
    gt=np.array(gt,float);gs=np.array(gs,int);ga=gt[:,0];gu=gt[:,1,:2]-ga[:,:2];gv=gt[:,2,:2]-ga[:,:2];gd=gu[:,0]*gv[:,1]-gu[:,1]*gv[:,0]
    def ground(x,y):
        a=np.array([x,y])-ga[:,:2]
        with np.errstate(invalid='ignore',divide='ignore'):
            b=(a[:,0]*gv[:,1]-a[:,1]*gv[:,0])/gd;c=(gu[:,0]*a[:,1]-gu[:,1]*a[:,0])/gd
        ok=(b>=-1e-7)&(c>=-1e-7)&(b+c<=1.0000001)&(abs(gd)>1e-9);ix=np.flatnonzero(ok)
        if not len(ix):return None
        i=ix[0];return float(ga[i,2]+b[i]*(gt[i,1,2]-ga[i,2])+c[i]*(gt[i,2,2]-ga[i,2])),int(gs[i])
    def clear(x,y,rad,slots=(7,)):
        if not all((p:=ground(x+rad*math.cos(i*math.tau/16),y+rad*math.sin(i*math.tau/16))) is not None and p[1] in slots and p[0]>-.45 for i in range(16)):return False
        p=ground(x,y);return p is not None and p[1] in slots and p[0]>-.45
    organic=organic_ground(B,(6,7,8,9,19,20),{6:11.5,7:3.8,8:3.8,9:4.4,19:3.8,20:3.8},{8},{9},{6},{20})
    # Physically cut the original quantized terrain beneath the complete mountain stair footprint.
    # This is a mesh partition, not a decal or a floor overlaid on an intersecting slope.
    stair_cut=None
    if k==0:
        xa,xb=-22.2,-10.5;ya,yb=-22.55,-18.45
        stair_cut=(xa,xb,ya,yb)
        def clip_pair(poly,axis,t,sg):
            inside=[];outside=[]
            for a,b in zip(poly,np.roll(poly,-1,axis=0)):
                ia=sg*(a[axis]-t)>=-1e-9;ib=sg*(b[axis]-t)>=-1e-9
                (inside if ia else outside).append(a)
                if ia!=ib:
                    w=(t-a[axis])/(b[axis]-a[axis]);p=a+(b-a)*w;p[axis]=t
                    inside.append(p);outside.append(p)
            return inside,outside
        for slot in (6,7,8,9,19,20):
            orig=B.t[slot];B.t[slot]=[]
            for tri in orig:
                poly=[np.array([*(c/256 for c in B.v[v]),*(c/256 for c in B.uv[u])],float) for v,u in tri]
                if max(p[0] for p in poly)<xa or min(p[0] for p in poly)>xb or max(p[1] for p in poly)<ya or min(p[1] for p in poly)>yb:
                    B.t[slot].append(tri);continue
                remain=poly
                # Retain only the disjoint outer pieces; discard the final central polygon.
                for axis,t,sg in [(0,xa,1),(0,xb,-1),(1,ya,1),(1,yb,-1)]:
                    if len(remain)<3:break
                    remain,outer=clip_pair(remain,axis,t,sg)
                    for j in range(1,len(outer)-1):
                        p=[outer[0],outer[j],outer[j+1]]
                        B.tri(slot,[tuple(a[:3]) for a in p],[tuple(a[3:]) for a in p])
    def mountain_stair():
        xa,xb,ya,yb=stair_cut;yc=(ya+yb)/2
        z0=ground(xb,yc)[0];z1=ground(xa,yc)[0]
        n=max(14,math.ceil(abs(z1-z0)/.47))
        def cuts(axis,t,lo,hi):
            a=[lo,hi]
            for tri in gt:
                for p,q_ in zip(tri,np.roll(tri,-1,axis=0)):
                    if abs(p[axis]-q_[axis])<1e-8:continue
                    f=(t-p[axis])/(q_[axis]-p[axis])
                    if 0<f<1:
                        val=p[1-axis]+(q_[1-axis]-p[1-axis])*f
                        if lo<val<hi:a.append(val)
            return sorted(set(round(c,7) for c in a))
        def retain_y(y,left,right,top):
            xx=cuts(1,y,left,right)
            for a,b in zip(xx,xx[1:]):
                u=ground(a,y)[0];v=ground(b,y)[0]
                face=[(a,y,u),(b,y,v),(b,y,top),(a,y,top)];uv=[(a/6,u/6),(b/6,v/6),(b/6,top/6),(a/6,top/6)]
                if (y>yc)==(top>(u+v)/2):face=face[::-1];uv=uv[::-1]
                q(6,face,uv)
        def retain_x(x,top):
            yy=cuts(0,x,ya,yb)
            for a,b in zip(yy,yy[1:]):
                u=ground(x,a)[0];v=ground(x,b)[0]
                face=[(x,a,u),(x,b,v),(x,b,top),(x,a,top)];uv=[(a/6,u/6),(b/6,v/6),(b/6,top/6),(a/6,top/6)]
                if (x<xb)==(top>(u+v)/2):face=face[::-1];uv=uv[::-1]
                q(6,face,uv)
        for i in range(n):
            start=xb+(xa-xb)*i/n;end=xb+(xa-xb)*(i+1)/n
            previous=z0+(z1-z0)*i/n;top=z0+(z1-z0)*(i+1)/n
            floor(10,[(end,ya,top),(start,ya,top),(start,yb,top),(end,yb,top)],2.6)
            q(1,[(start,ya,previous),(start,yb,previous),(start,yb,top),(start,ya,top)],[(0,previous/2.5),((yb-ya)/3,previous/2.5),((yb-ya)/3,top/2.5),(0,top/2.5)])
            for y in (ya,yb):retain_y(y,end,start,top)
        retain_x(xb,z0);retain_x(xa,z1)
    # Clip a genuine native water surface exactly to the submerged terrain for the temple lagoon.
    if k==3:
        water=r.water["level"]
        for tri in gt:
            poly=[]
            for a,b in zip(tri,np.roll(tri,-1,axis=0)):
                ia=a[2]<water;ib=b[2]<water
                if ia:poly.append((a[0],a[1],water))
                if ia!=ib:
                    t=(water-a[2])/(b[2]-a[2]);v=a+(b-a)*t;poly.append((v[0],v[1],water))
            for j in range(1,len(poly)-1):floor(31,[poly[0],poly[j],poly[j+1]],5.0)
    # Boundary path in CCW order, native flag belongs to previous->current.  Combine three cells on each passage.
    chain=[];gate_indices=[]
    for side,indices in [("S",[(i,0)for i in range(NX+1)]),("E",[(NX,j)for j in range(1,NY+1)]),("N",[(i,NY)for i in range(NX-1,-1,-1)]),("W",[(0,j)for j in range(NY-1,0,-1)])]:
        for xidx,yidx in indices:
            idx=xidx if side in ("S","N") else yidx;spec=doors.get(side)
            if spec and spec[0]<idx<spec[1]:continue
            fin=spec and idx==(spec[1] if side in ("S","E") else spec[0])
            chain.append((pts[yidx][xidx],5 if fin else 2,side))
            if fin:gate_indices.append(len(chain)-1)
    r.walls=[(B.vi(p),flag)for p,flag,s in chain]
    # Preserve all passage mouths. Natural banks and broken rock close the remainder of the room edge.
    for i,(b,flag,side) in enumerate(chain):
        a=chain[i-1][0]
        if flag==5:continue
        # River ends at north/south edge, let native water disappear into shaded ravine.
        if k==2 and side in ("N","S") and abs((a[0]+b[0])/2-river((a[1]+b[1])/2))<9:continue
        ah=(a[0]*1.018,a[1]*1.018,a[2]+1.65+.75*math.sin(i*1.17+k))
        bh=(b[0]*1.018,b[1]*1.018,b[2]+1.65+.75*math.sin((i+1)*1.17+k))
        q(6,[b,a,ah,bh])
    r.minimap=np.array([[B.vi((0,0,.15)),B.vi(chain[i][0]),B.vi(chain[(i+1)%len(chain)][0])]for i in range(len(chain))],int)
    # Native gate actors/transition flags remain present; only native stone arch *visual* layers 1–3 are hidden.
    # Build a black, non-blocking natural threshold at each exact native passage midpoint.
    gates=[]
    for i in gate_indices:
        a=np.array(chain[i-1][0]);b=np.array(chain[i][0]);delta=b[:2]-a[:2];u=delta/np.linalg.norm(delta);inside=np.array([-u[1],u[0]])
        mid=(a+b)*.5;gates.append((mid,u,inside))
        # Native walkable passage floor remains layer0; black backdrop is entirely NOHEIGHT scenery.
        def P(x,z):return tuple(mid[:2]+u*x-inside*1.65)+(mid[2]+z,)
        ringp=[P(-6.35,-.48),P(6.35,-.48),P(6.0,6.4),P(4.8,8.6),P(.55,9.6),P(-3.4,9.0),P(-5.8,7.2)]
        center=P(0,4.05)
        for j in range(len(ringp)):
            v,w=ringp[j],ringp[(j+1)%len(ringp)];tr(25,[center,w,v])  # interior-facing only
    # Grounded tree trunks, tropical leaf forms and irregular rocks
    def canopy(x,y,z,rx,ry,h,seed):
        n=9;a=ring(x,y,z-h*.32,rx*.56,ry*.57,n,.16,.12);b=ring(x,y,z,rx,ry,n,.16,.13);c=ring(x+rx*.10,y-ry*.1,z+h*.58,rx*.77,ry*.75,n,.16,.10);d=ring(x,y,z+h,rx*.24,ry*.28,n,.16,.08)
        for ll,uu in [(a,b),(b,c),(c,d)]:
          for i in range(n):
            j=(i+1)%n;slot=[13,13,14,14,15,13,14,15][(i+seed)%8];q(slot,[ll[i],ll[j],uu[j],uu[i]],[(0,0),(1,0),(1,1),(0,1)])
        disk(14,d,(x,y,z+h+.08),2.4)
    # Room walls are themselves dense overlapping living forest, not bare terrain edges.
    # The trunks follow the exact boundary terrain and have independent irregular roots.
    def boundary_tree(x,y,z,h,rad,seed,portal_dir=None):
        gen=random.Random(seed);lx=gen.uniform(-.58,.58);ly=gen.uniform(-.50,.50)
        n=9
        a=ring(x,y,z,rad*1.45,rad*1.30,n,.11,.13)
        b=ring(x+lx*.20,y+ly*.20,z+h*.24,rad*.78,rad*.72,n,.31,.11)
        c=ring(x+lx*.66,y+ly*.66,z+h*.65,rad*.54,rad*.52,n,.48,.10)
        d=ring(x+lx,y+ly,z+h,rad*.22,rad*.20,n,.62,.08)
        for lo,hi in [(a,b),(b,c),(c,d)]:shell(11,lo,hi,1,2)
        for i in range(4):
            an=i*math.tau/4+gen.uniform(-.14,.14);dv=np.array([math.cos(an),math.sin(an)])
            if portal_dir is not None and np.dot(dv,portal_dir)<-.22:continue
            xx=x+dv[0]*rad*1.78;yy=y+dv[1]*rad*1.78;g=ground(xx,yy)
            end=(xx,yy,(g[0] if g else z-.12)+.03)
            rod(12,(x+dv[0]*rad*.72,y+dv[1]*rad*.72,z+rad*.94),end,rad*.42,.06,6)
        canopy(x+lx,y+ly,z+h*.87,3.3+gen.uniform(0,.9),3.0+gen.uniform(0,.7),2.2+gen.uniform(0,.9),seed+1)
        a1=(x+lx*.3,y+ly*.3,z+h*.63);b1=(x+lx+gen.uniform(-1.4,1.4),y+ly+gen.uniform(-1.2,1.2),z+h*.91)
        rod(11,a1,b1,rad*.32,rad*.10,6)
    classic_portal_tree=boundary_tree
    def boundary_tree(x,y,z,h,rad,seed,portal_dir=None):
        if portal_dir is not None:return classic_portal_tree(x,y,z,h,rad,seed,portal_dir)
        kind=seed%5;species_counts[kind]+=1
        # Same physical foot and clearance as original; only species-specific trunk/crown geometry varies.
        paint_tree(x,y,z,h,4.65+(.19*(seed%4)),seed,kind,(11,12,13,14,15,16,17),(q,tr,rod,shell,disk,ring),ground,rad,True,False)
    # Dense irregular leafbanks and overlapping crowns close every non-gate boundary.
    for i,(end,flag,side) in enumerate(chain):
        if flag==5:continue
        a=np.array(chain[i-1][0]);b=np.array(end);d=b[:2]-a[:2];L=np.linalg.norm(d)
        if L<1:continue
        u=d/L;inside=np.array([-u[1],u[0]]);mid=(a[:2]+b[:2])*.5
        if any(np.linalg.norm(mid-g[0][:2])<8.2 for g in gates):continue
        p=mid+inside*1.05;hit=ground(*p)
        if not hit or hit[0]<-.70:
            # The river continues under a dark green canopy at non-door ends, rather than appearing as an extra exit.
            if k==2 and side in ("N","S"):canopy(mid[0],mid[1],4.8,3.2,2.8,2.1,960+i)
            continue
        # Partial leaf cluster behind and between living trunks; dense enough to hide room edge, still organic.
        h=15.0+(i*7%6)*.97;rad=min(1.75,max(1.16,L*.24))
        boundary_tree(p[0],p[1],hit[0]-.06,h,rad,610+i*17)
        behind=mid-inside*.4
        canopy(behind[0],behind[1],hit[0]+4.6,4.0,3.30,2.60,810+i*19)
        if i%2==0:canopy(behind[0],behind[1],hit[0]+9.0,4.50,3.65,2.50,910+i*13)
    # Wide clean clearing between huge irregular trunks at each native passage. Overlapping leafy branches
    # frame its top; the actual black interior remains visible behind the native walkable threshold.
    for j,(mid,u,inside) in enumerate(gates):
        for sg in [-1,1]:
            p=mid[:2]+u*sg*7.3+inside*.70;g=ground(*p)
            z=g[0]-.04 if g else mid[2]-.12
            boundary_tree(p[0],p[1],z,15.2+((j+sg)%3)*.9,1.65,1300+j*13+sg,portal_dir=u*sg)
            # Branches connect the crown above, never cross playable headroom.
            a=(p[0],p[1],z+10.8);b=tuple(mid[:2]+u*sg*2.4-inside*.3)+(mid[2]+14.1,)
            rod(11,a,b,.58,.19,7)
        canopy(mid[0]-inside[0]*.30,mid[1]-inside[1]*.30,mid[2]+14.4,5.7,3.30,2.7,1500+j)
        canopy(mid[0]+u[0]*4.7,mid[1]+u[1]*4.7,mid[2]+12.5,3.3,2.8,1.6,1600+j)
        canopy(mid[0]-u[0]*4.7,mid[1]-u[1]*4.7,mid[2]+12.7,3.3,2.8,1.7,1700+j)
        # A lower leafy eave defines the actual modest door-sized clearing; the dark mask never reaches the crowns.
        for sg in [-1,1]:
            p=mid[:2]+u*sg*7.1+inside*.35;tip=mid[:2]+u*sg*2.0-inside*.32
            rod(11,(p[0],p[1],mid[2]+8.8),(tip[0],tip[1],mid[2]+10.7),.48,.16,6)
            pp=mid[:2]+u*sg*6.5-inside*.55
            canopy(pp[0],pp[1],mid[2]+7.0,2.12,1.65,1.48,1800+j*13+sg)
            # Dense side-return leaves hide the backdrop's own edge while remaining physically NOHEIGHT.
            pp=mid[:2]+u*sg*6.9-inside*.82
            canopy(pp[0],pp[1],mid[2]+3.9,1.95,1.65,1.42,1880+j*13+sg)
        canopy(mid[0]-inside[0]*.62,mid[1]-inside[1]*.62,mid[2]+10.03,6.0,2.9,2.25,1910+j)
    def tree(x,y,h,spread,seed):
        rad=h*.10
        if not clear(x,y,rad*2.15,(6,7)):return
        z=ground(x,y)[0]-.07;gen=random.Random(seed);lx=gen.uniform(-.16,.16)*h;ly=gen.uniform(-.12,.12)*h
        p=[(x,y,z),(x+lx*.12,y+ly*.12,z+h*.24),(x+lx*.6,y+ly*.6,z+h*.60),(x+lx,y+ly,z+h*.94)]
        rr=[ring(*a,rad*sz,rad*sz*.93,10,.10+i*.19,.15)for i,(a,sz)in enumerate(zip(p,[1.55,.82,.54,.25]))]
        for a,b in zip(rr,rr[1:]):shell(11,a,b,1,2)
        for i in range(5):
            aa=i*math.tau/5+.16;xx=x+math.cos(aa)*rad*1.95;yy=y+math.sin(aa)*rad*1.95;g=ground(xx,yy)
            rod(12,(x+math.cos(aa)*rad*.65,y+math.sin(aa)*rad*.65,z+rad*1.3),(xx,yy,g[0]+.02),rad*.43,.045,7)
        for i in range(4):
            a=i*math.tau/4+.22;xx=x+lx*.65+math.cos(a)*spread*.70;yy=y+ly*.65+math.sin(a)*spread*.67;zz=z+h*(.74+gen.uniform(-.06,.12))
            mid=((p[2][0]+xx)*.5,(p[2][1]+yy)*.5,zz-h*.13)
            rod(11,p[2],mid,rad*.28,rad*.18,6);rod(11,mid,(xx,yy,zz),rad*.18,rad*.07,6);canopy(xx,yy,zz,spread*.61,spread*.52,spread*.30,seed+i)
        canopy(x+lx,y+ly,z+h*.93,spread*.74,spread*.66,spread*.31,seed+8)
        return True
    classic_interior_tree=tree
    def tree(x,y,h,spread,seed):
        rad=h*.10
        if not clear(x,y,rad*2.15,(6,7)) or not travel_clear(x,y,rad*1.9):return
        if k==0 and -26<x<-7 and abs(y+20.5)<5.2:return
        z=ground(x,y)[0]-.07
        kind=seed%5;species_counts[kind]+=1
        paint_tree(x,y,z,h,spread,seed,kind,(11,12,13,14,15,16,17),(q,tr,rod,shell,disk,ring),ground,rad,False,False)
        return True
    def fern(x,y,sc,seed,z=None):
        if z is None:
          if k==0 and -24<x<-9 and abs(y+20.5)<2.6:return
          if not clear(x,y,sc*1.06):return
          z=ground(x,y)[0]-.02
        gen=random.Random(seed)
        for i in range(7):
            a=i*math.tau/7+gen.uniform(-.1,.1);u=np.array([math.cos(a),math.sin(a),0]);v=np.array([-u[1],u[0],0]);p=np.array([x,y,z]);m=p+u*.53*sc+[0,0,.80*sc];e=p+u*1.05*sc+[0,0,.28*sc]
            q(16,[tuple(p),tuple(m+v*.26*sc),tuple(e),tuple(m-v*.26*sc)],double=True)
    def vine(x,y,z,h,seed):
        n=max(3,int(h/.5));p=(x,y,z)
        for i in range(1,n+1):
            v=(x+.22*math.sin(seed+i*.62),y-.05+.065*math.sin(i),z-h*i/n);rod(17,p,v,.044,.032,4)
            if i%2==0:
                u=np.array(v);sg=1 if i%4 else -1;q(16,[tuple(u),tuple(u+[sg*.19,-.06,.13]),tuple(u+[sg*.44,-.07,-.07]),tuple(u+[sg*.19,-.06,-.20])],double=True)
            p=v
    def rectpoly(x,y,dx,dy,c=.6,skew=0):
        return [(x-dx/2+c,y-dy/2),(x+dx/2-c,y-dy/2),(x+dx/2,y-dy/2+c),(x+dx/2+skew,y+dy/2-c),(x+dx/2-c+skew,y+dy/2),(x-dx/2+c+skew,y+dy/2),(x-dx/2+skew,y+dy/2-c),(x-dx/2,y-dy/2+c)]
    def platform(x,y,dx,dy,z0,z1,c=.65,skew=0,slot=1,top=9):
        poly=rectpoly(x,y,dx,dy,c,skew);lo=[];hi=[]
        for px,py in poly:
            g=ground(px,py);lo.append((px,py,min(z0,g[0]-.08) if g else z0));hi.append((px,py,z1))
        for i in range(len(poly)):
            j=(i+1)%len(poly);L=math.dist(poly[i],poly[j]);q(slot if i%3 else 4,[lo[i],lo[j],hi[j],hi[i]],[(0,0),(L/2.8,0),(L/2.8,(z1-z0)/1.8),(0,(z1-z0)/1.8)])
        disk(top,hi,(x,y,z1),3.8)
    def masonry_stair(start,end,z1,z2,width,n,tread,side,wall):
        a=np.array(start,float);b=np.array(end,float);d=(b-a)/np.linalg.norm(b-a);right=np.array([d[1],-d[0]])*width/2
        def pt(p,z):return (float(p[0]),float(p[1]),float(z))
        def base(p):
            g=ground(*p);return min(z1,z2,g[0] if g else min(z1,z2))-.10
        for i in range(n):
            u=a+(b-a)*i/n;v=a+(b-a)*(i+1)/n
            prev=z1+(z2-z1)*i/n;top=z1+(z2-z1)*(i+1)/n
            ul,ur=u-right,u+right;vl,vr=v-right,v+right
            floor(tread,[pt(ul,top),pt(ur,top),pt(vr,top),pt(vl,top)],2.6)
            lo,hi=sorted((prev,top));p=[pt(ul,lo),pt(ur,lo),pt(ur,hi),pt(ul,hi)]
            uv=[(0,0),(width/3,0),(width/3,(hi-lo)/2.4),(0,(hi-lo)/2.4)]
            if z2<z1:p=p[::-1];uv=uv[::-1]
            q(wall,p,uv)
            step_len=float(np.linalg.norm(v-u))
            for isright,p0,p1 in [(False,ul,vl),(True,ur,vr)]:
                bz0,bz1=base(p0),base(p1)
                p=[pt(p0,bz0),pt(p1,bz1),pt(p1,top),pt(p0,top)]
                uv=[(0,bz0/2.5),(step_len/3,bz1/2.5),(step_len/3,top/2.5),(0,top/2.5)]
                if not isright:p=p[::-1];uv=uv[::-1]
                q(side,p,uv)
    def stair(x,y1,y2,z1,z2,width,n=6):
        masonry_stair((x,y1),(x,y2),z1,z2,width,n,10,4,1)
    def side_stair(x1,x2,y,z1,z2,width,n=6):
        masonry_stair((x1,y),(x2,y),z1,z2,width,n,10,4,1)
    def pier(x,y,z,h=4.2,w=1.65):
        box(4,x,y,z,w*1.25,w*1.25,.34,2);box(1,x,y,z+.34,w,w,h-.61,4);box(2,x,y,z+h-.27,w*1.17,w*1.17,.27,2)
        for i in range(2):box(3,x,y-w*.48,z+h*(.30+i*.28),w*.83,.12,.16,2)
    def masonry_wall(x1,y1,x2,y2,z,heights,w,slot,opposite,cap,ends):
        a=np.array([x1,y1],float);b=np.array([x2,y2],float);d=b-a;length=np.linalg.norm(d);u=d/length;v=np.array([-u[1],u[0]])*w/2;n=len(heights)
        def pt(p,z):return (float(p[0]),float(p[1]),float(z))
        def base(p):
            g=ground(*p);return min(z,g[0]-.08 if g else z)
        def end_face(p,lo,hi,forward):
            face=[pt(p-v,lo),pt(p+v,lo),pt(p+v,hi),pt(p-v,hi)]
            uv=[(0,lo/2.5),(w/3,lo/2.5),(w/3,hi/2.5),(0,hi/2.5)]
            if not forward:face=face[::-1];uv=uv[::-1]
            q(ends,face,uv)
        for i,h in enumerate(heights):
            p=a+d*i/n;p2=a+d*(i+1)/n;za=base(p);zb=base(p2);top=z+h;dx=length/n
            q(slot,[pt(p-v,za),pt(p2-v,zb),pt(p2-v,top),pt(p-v,top)],[(i*dx/3,za/2.5),((i+1)*dx/3,zb/2.5),((i+1)*dx/3,top/2.5),(i*dx/3,top/2.5)])
            q(opposite,[pt(p2+v,zb),pt(p+v,za),pt(p+v,top),pt(p2+v,top)], [((i+1)*dx/3,zb/2.5),(i*dx/3,za/2.5),(i*dx/3,top/2.5),((i+1)*dx/3,top/2.5)])
            floor(cap,[pt(p-v,top),pt(p2-v,top),pt(p2+v,top),pt(p+v,top)],2.8)
            if i==0:end_face(p,za,top,False)
            if i==n-1:end_face(p2,zb,top,True)
            if i+1<n:
                following=z+heights[i+1]
                if abs(top-following)>.001:end_face(p2,min(top,following),max(top,following),top>following)
    def broken(x1,y1,x2,y2,z,heights,w=1.2):
        masonry_wall(x1,y1,x2,y2,z,heights,w,1,4,2,1)
    def archway(x,y,z,width=6.8,h=5.8):
        for sg in [-1,1]:pier(x+sg*(width/2+.8),y,z,h,1.6)
        box(1,x,y,z+h,width+3.1,1.8,.75,2);box(4,x,y,z+h+.75,width+1.5,1.6,.31,2)
    def gem(x,y,z,h=.8):
        a=ring(x,y,z,.23,.23,5,.1);b=ring(x+.06,y,z+h*.36,.30,.3,5,.1);shell(18,a,b)
        for i in range(5):tr(18,[b[i],b[(i+1)%5],(x+.14,y+.02,z+h)])
    # Each encounter layout is unlike the others in footprint, landmark, usable level and passage directions.
    enemies=[];way=[]
    if k==0:
        # A weathered stair climbs one of the valley sides, giving an alternative overlook to the winding main trail.
        mountain_stair()
        # Wide winding path with rocky hills and scattered cover.
        for x,y,rx,ry,h in [(-14,-8,2.3,1.8,1.2),(11,-14,2.1,1.4,1.0),(15,11,2.9,1.8,1.7),(-17,13,2.6,1.9,1.5),(24,-4,1.5,1.2,.9)]:
            if clear(x,y,rx+.15):boulder(x,y,ground(x,y)[0]-.07,rx,ry,h,6)
        for i,(x,y,h,sp) in enumerate([(-26,-21,16,5.3),(-24,-1,20,5.7),(-26,20,19,5.5),(-15,27,15,4.8),(10,26,17,5.1),(26,20,18,5.5),(27,-15,17,5.2),(14,-24,19,5.6),(-28,-13,12,4.2),(-16,3,14,4.5),(21,10,14,4.7)]):
            tree(x,y,h,sp,100+i)
        for i in range(85):
            x=rng.uniform(-32,32);y=rng.uniform(-29,29)
            if math.hypot(x*.9,y*.85)>14:fern(x,y,.85+rng.random()*.45,200+i)
        enemies=[("CSNAKE",(-8,-13),12),("CGRUBBUG",(8,-6),17),("CTRANCH",(-9,12),69),("CSNAKE",(13,9),76),("CGRUBBUG",(3,18),14)]
        way=[(path_axis(-27),-27),(path_axis(-14),-14),(path_axis(0),0),(path_axis(15),15),(path_axis(28),28),(15,3),(30,3)]
    elif k==1:
        # Broken stone terraces: open lower fight court versus raised northern platform, two broad stair approaches.
        platform(12.0,14.0,21.5,14.8,.0,6.1,1.2,-.6,1,9)
        platform(15.0,19.8,15.3,7.7,6.1,9.2,.8,.2,4,2)
        stair(10.0,-3.0,6.6,ground(10,-3)[0],6.1,7.6,15)
        side_stair(-8.0,1.5,15.5,ground(-8,15.5)[0],6.1,6.3,14)
        # Older low terrace, partly reclaimed by jungle, gives another natural usable height in the lower court.
        platform(-15.0,11.4,8.6,6.6,ground(-15,11.4)[0]-.25,3.6,.80,-.35,1,9)
        side_stair(-5.2,-10.7,10.1,ground(-5.2,10.1)[0],3.6,4.1,10)
        # Raised terrace reaches northern exit without mandatory jumping; sloping stair down at rear.
        stair(15.2,23.6,31.0,9.2,ground(15.2,31)[0],7.1,19)
        stair(15.2,9.8,15.95,6.1,9.2,6.5,9)
        archway(13.5,20.2,9.2,6.3,5.4)
        broken(-19,-12,-19,-3.5,.05,[3.5,2.2],1.7)
        broken(-19,8.1,-19,10.5,.05,[3.0],1.7)
        broken(-20,9,-11,19,.12,[3.7,2.2,4.6],1.6)
        broken(-15,21,-4,23,.5,[2.9,4.1,2.1],1.45)
        broken(23.4,7.3,26.2,20.3,.8,[2.0,3.6,4.6,2.1],1.5)
        for x,y,h in [(-16,-7,4.9),(-16,8.0,3.2),(5,-16,3.6),(21,-10,4.1),(-5,18,4.3)]:
            z=ground(x,y)[0];pier(x,y,z,h,1.65);vine(x-.55,y-.80,z+h, h*.65,55+int(abs(x)))
        for x,y,rx,ry,h in [(-22,-15,2.1,1.4,1.2),(21,4,1.4,1.1,.8),(-7,22,1.8,1.25,1.0)]:
            g=ground(x,y);boulder(x,y,g[0]-.05,rx,ry,h,4)
        for i,(x,y,h,sp) in enumerate([(-27,-22,19,5.4),(-27,19,17,5.0),(-12,27,18,5.2),(26,23,17,4.8),(30,-14,18,5.2),(15,-24,17,4.7),(26,1,12,3.6)]):
            tree(x,y,h,sp,310+i)
        for i in range(55):
            x=rng.uniform(-30,30);y=rng.uniform(-27,27)
            if not (1<x<25 and 6<y<24):fern(x,y,1.0+rng.random()*.35,350+i)
        enemies=[("CTRANCH",(-8,-9),11),("CSNAKE",(9,-12),72),("CGRUBBUG",(-4,5),13),("CTRANCH",(7,11,6.1),73),("CBAT",(19,19,9.2),16)]
        way=[(-9,-28),(-9,-12),(0,0),(8,6),(11,13),(15,24),(15,29),(-13,4),(-30,4)]
    elif k==2:
        # Sinuous river with genuine native water. Dry shore combat pads, safe continuous stone crossing and secondary stepping stones.
        water=r.water['level']
        for j in range(NY):
          for i in range(5,9):
            p=[pts[j][i],pts[j][i+1],pts[j+1][i+1],pts[j+1][i]]
            floor(31,[(a[0],a[1],water)for a in p],5.0)
        yb=-2.8;cx=river(yb);xa=cx-10.8;xb=cx+10.8;n=14;z0=ground(xa,yb)[0];z1=ground(xb,yb)[0];wid=8.0
        def zz(i):return z0+(z1-z0)*i/n+.26+1.10*math.sin(math.pi*i/n)
        for i in range(n):
            a=xa+(xb-xa)*i/n;b=xa+(xb-xa)*(i+1)/n;za,zb=zz(i),zz(i+1)
            floor(10,[(a,yb-wid/2,za),(b,yb-wid/2,zb),(b,yb+wid/2,zb),(a,yb+wid/2,za)],2.7)
            for sg in [-1,1]:
                y=yb+sg*wid/2;face=[(a,y,za-.70),(b,y,zb-.70),(b,y,zb),(a,y,za)]
                q(1,face if sg<0 else face[::-1],[(a/3,0),(b/3,0),(b/3,.28),(a/3,.28)])
                if i%4==0:box(4,a,y-sg*.1,za+.02,.52,.50,.6,2)
        for yy in [-16,13]:
            xx=river(yy)
            for i in range(4):
                px=xx-4.5+i*3.0
                boulder(px,yy+.65*math.sin(i*1.4),water-.58,1.28,1.08,.80,1)
        for j in range(1,NY,2):
            y=ys[j];c=river(y)
            if abs(y-yb)<6:continue
            for sg in [-1,1]:
                x=c+sg*8.4*river_w(y);g=ground(x,y)
                if g and g[0]>-.6 and g[1] in (7,19):boulder(x,y,g[0]-.06,1.05,.76,.65,6)
            g=ground(c,y)
            if g and g[0]<water-.3:
                rr=ring(c+.7,y,water+.055,.49,.38,8,.1)
                for i in range(7):floor(16,[rr[i],rr[i+1],(c+.7,y,water+.065)],1.5)
        for i,(x,y,h,sp) in enumerate([(-29,-22,18,4.8),(-24,-12,15,4.3),(-29,15,20,5.4),(-22,22,17,4.8),(28,-18,19,5.4),(23,-11,13,4.1),(29,19,17,4.9),(18,22,15,4.5)]):tree(x,y,h,sp,490+i)
        for i in range(60):
            x=rng.uniform(-35,35);y=rng.uniform(-26,26)
            if abs(y-yb)>5:fern(x,y,.88+rng.random()*.38,511+i)
        enemies=[("CSNAKE",(-21,-9),13),("CGRUBBUG",(-17,10),15),("CBAT",(19,9),20),("CSNAKE",(23,-6.4),74)]
        way=[(-34,-2.8),(-19,-2.8),(xa,-2.8),(cx,-2.8),(xb,-2.8),(20,-2.8),(34,-2.8),(-22,13),(23,13)]
    else:
        # Compact former temple: close combat court, open partial arches, an elevated off-axis ritual dais.
        platform(-9.8,14.3,23.6,12.8,.1,5.4,1.1,-.45,1,9)
        platform(-12.2,18.3,12.2,7.1,5.4,8.1,.8,-.4,4,2)
        stair(-7.4,-1.5,8.4,ground(-7.4,-1.5)[0],5.4,7.0,14)
        stair(-12.2,10.5,14.8,5.4,8.1,5.2,8)
        stair(-4.0,20.7,27.0,5.4,ground(-4.0,27.0)[0],5.2,13)
        # Main route passes east/right of altar, no requirement to attack or jump upward.
        broken(-21,-16,-21,12,.12,[3.1,4.8,2.3,4.1,2.0],1.45)
        broken(-20,22,-4,24,2.6,[2.5,3.8,2.1,3.1],1.45)
        broken(14,-18,21,-18,.1,[2.7,3.8,1.5],1.4)
        broken(20,9,20,19,.15,[3.5,2.0,4.1],1.4)
        archway(-9.8,10.2,5.4,6.7,5.5)
        # Central jade altar, off the navigation axis; real stone shape and carved relief, not a functional quest marker.
        platform(-12.6,18.1,5.2,3.9,8.1,8.55,.58,0,4,2)
        box(1,-12.6,18.1,8.55,3.1,2.2,1.05,2);box(2,-12.6,18.1,9.60,3.7,2.7,.30,4);gem(-12.6,18.1,9.9,1.05)
        for xx,yy,h in [(-16,-9,4.7),(-16,1,4.0),(16.6,-9,4.8),(17.5,-4.0,3.3),(17,16,4.2)]:
            z=ground(xx,yy)[0];pier(xx,yy,z,h,1.45);vine(xx-.42,yy-.72,z+h,h*.62,230+int(abs(xx+yy)))
        # Paired ancient portal leaves and broken overhead lintel remain outside the fighting lanes.
        for xx,yy in [(-22,-17),(20,18)]:boulder(xx,yy,ground(xx,yy)[0]-.05,1.6,1.3,.9,4)
        for i,(x,y,h,sp) in enumerate([(-23,-23,16,4.7),(-24,18,18,5.2),(22,-21,17,4.8),(23,19,16,4.4),(-19,26,15,4.4)]):tree(x,y,h,sp,650+i)
        for i in range(45):
            x=rng.uniform(-25,25);y=rng.uniform(-25,25)
            if abs(x)>17 or abs(y)>22:fern(x,y,.9+rng.random()*.35,690+i)
        enemies=[("CTRANCH",(-6,-10),12),("CSNAKE",(8,-8),76),("CGRUBBUG",(-1,-2),20),("CTRANCH",(-9,9,5.4),78),("CBAT",(8,23),14)]
        way=[(-1,-25),(-1,-12),(0,0),(7,7),(7,19),(5,26),(15,4),(24,4),(-7,5),(-8,13)]
    # Art-directed interior vegetation, clustered stones and fallen timber. All additions are supported by 
    # the exact terrain triangles, placed away from actual monster spawn footprints and principal routes.
    enemy_xy=[tuple(p[:2]) for _,p,_ in enemies]
    def free_spawn(x,y,rad):
        return all(math.hypot(x-a,y-b)>rad+1.85 for a,b in enemy_xy)
    def route_clear(x,y,rad):
        # Preserve all main waypoints and navigation lanes; optional cover goes along their shoulders.
        edges=[[(0,1),(1,2),(2,3),(3,4),(2,5),(5,6)],[(0,1),(1,2),(2,3),(3,4),(4,5),(5,6),(2,7),(7,8)],[(0,1),(1,2),(2,3),(3,4),(4,5),(5,6),(1,7),(5,8)],[(0,1),(1,2),(2,3),(3,4),(4,5),(3,6),(6,7),(2,8),(8,9)]][k]
        if not travel_clear(x,y,rad,3.6):return False
        p=np.array([x,y],float)
        for a,b in edges:
            aa=np.array(way[a],float);bb=np.array(way[b],float);v=bb-aa;t=np.clip(np.dot(p-aa,v)/max(.001,np.dot(v,v)),0,1)
            if np.linalg.norm(p-aa-v*t)<rad+2.3:return False
        return True
    def stone_cluster(x,y,seed,scale=1.0,slots=(7,)):
        gen=random.Random(seed)
        for i,(dx,dy,rx,ry,h) in enumerate([(0,0,1.95,1.45,1.15),(1.85,.70,1.00,.84,.69),(-1.35,-.8,.78,.66,.53),(.8,-1.55,.60,.48,.42)]):
            xx=x+dx*scale;yy=y+dy*scale;rad=rx*scale
            g=ground(xx,yy)
            if g and clear(xx,yy,rad*.92,slots) and free_spawn(xx,yy,rad) and route_clear(xx,yy,rad):
                boulder(xx,yy,g[0]-.075,rx*scale,ry*scale,h*scale*(.88+gen.random()*.30),6 if i%2 else 4)
                if i==0:
                    for k in range(3):fern(xx+math.cos(k*2.0)*rad*.82,yy+math.sin(k*2.0)*rad*.82,.72+gen.random()*.24,seed+k+17)
    def log_cap(center,axis,rad,flip=False):
        c=np.array(center,float);d=np.array(axis,float);d/=np.linalg.norm(d);u=np.cross(d,[0,0,1])
        if np.linalg.norm(u)<.03:u=np.cross(d,[0,1,0])
        u/=np.linalg.norm(u);v=np.cross(d,u);n=12
        # Visible end grain sandstone-warm native wood texture with two dark concentric rings; native mesh, not a decal billboard.
        rr=[tuple(c+rad*(math.cos(i*math.tau/n)*u+math.sin(i*math.tau/n)*v))for i in range(n)]
        for i in range(n):
            j=(i+1)%n;tr(22,[tuple(c),rr[j],rr[i]] if flip else [tuple(c),rr[i],rr[j]],[(.5,.5),(.5+.49*math.cos(i*math.tau/n),.5+.49*math.sin(i*math.tau/n)),(.5+.49*math.cos(j*math.tau/n),.5+.49*math.sin(j*math.tau/n))])
        for f in (.42,.70):
            a=c+d*(.018*(-1 if flip else 1))
            for i in range(n):
                j=(i+1)%n
                def pt(i,r):return tuple(a+rad*r*(math.cos(i*math.tau/n)*u+math.sin(i*math.tau/n)*v))
                ps=[pt(i,f-.018),pt(i,f+.018),pt(j,f+.018),pt(j,f-.018)]
                q(21,ps if not flip else ps[::-1],double=True)
    def fallen_log(a,b,rad,seed,allow_stone=False):
        a=np.array(a,float);b=np.array(b,float);d=b-a;length=np.linalg.norm(d);u=d/length;v=np.array([-u[1],u[0]])
        gen=random.Random(seed);pts=[]
        # Full sampled log footprint (not just its center) must rest on suitable actual land and not clip a spawn/route.
        for j in range(9):
            p=a+d*j/8
            for sg in (0,-1,1):
                q_=p+v*rad*.78*sg;h=ground(*q_)
                if not h or h[1] not in ((7,9) if allow_stone else (7,)) or h[0]<-.75 or not free_spawn(*p,rad) or not route_clear(*p,rad):
                    return False
        for j in range(4):
            p=a+d*j/3;g=ground(*p);pts.append((p[0],p[1],g[0]+rad*.84))
        for j in range(3):rod(11,pts[j],pts[j+1],rad*(1-.08*j),rad*(.94-.08*j),10)
        axis=np.array(pts[1])-np.array(pts[0]);log_cap(pts[0],axis,rad,True);axis=np.array(pts[-1])-np.array(pts[-2]);log_cap(pts[-1],axis,rad*.78,False)
        # One broken branch stub gives the lying trunk an unmistakable natural silhouette.
        p=np.array(pts[1]);tip=p+np.array([v[0]*rad*1.5,v[1]*rad*1.5,rad*.58]);rod(11,tuple(p),tuple(tip),rad*.31,rad*.19,7);log_cap(tuple(tip),tip-p,rad*.19)
        for i,j in enumerate([0,2]):
            q_=np.array(pts[j])[:2]+v*rad*1.25*(1 if i==0 else -1);fern(q_[0],q_[1],.75,seed+19+i)
        return True
    def stump(x,y,rad,seed):
        if not clear(x,y,rad*1.72) or not free_spawn(x,y,rad*1.72) or not route_clear(x,y,rad*1.72):return
        g=ground(x,y);z=g[0]-.04;h=.8+rad*.62;gen=random.Random(seed);n=10
        low=ring(x,y,z,rad*1.34,rad*1.28,n,.2,.14);mid=ring(x,y,z+h*.35,rad*.87,rad*.84,n,.2,.11);hi=ring(x+.10,y-.05,z+h,rad*.72,rad*.69,n,.2,.10)
        hi=[(p[0],p[1],p[2]+.13*math.sin(i*1.7))for i,p in enumerate(hi)]
        shell(11,low,mid);shell(11,mid,hi);disk(22,hi,(x+.10,y-.05,z+h+.01),1.4)
        for i in range(4):
            a=i*math.tau/4+.1;xx=x+math.cos(a)*rad*1.65;yy=y+math.sin(a)*rad*1.62;at=ground(xx,yy)
            rod(12,(x+math.cos(a)*rad*.72,y+math.sin(a)*rad*.72,z+.46),(xx,yy,at[0]+.02),rad*.38,.045,6)
    # Different interior landmarks and trunks by encounter. Add several deliberately interior trees in each, 
    # along the main bends instead of another identical perimeter.
    interior=[
        [(-12.8,-5.8,12.8,4.3),(-17.2,16.5,15.6,4.6),(16.8,-14.0,14.3,4.5),(20.8,13.8,13.1,4.0),(-11.8,24.0,11.3,3.6)],
        [(-24.0,-7.0,13.7,4.1),(-16.4,-16.4,12.5,3.9),(-22.6,16.7,14.9,4.4),(25.0,-17.0,13.8,4.1),(20.0,5.0,12.7,3.4)],
        [(-23.0,7.8,13.6,4.4),(-18.7,-20.2,13.2,4.0),(22.0,16.0,14.9,4.7),(28.0,-8.4,13.5,4.3),(-30.5,2.6,12.2,3.8)],
        [(-17.5,-8.0,13.7,4.1),(19.8,21.8,13.4,4.1),(-23.0,5.4,12.1,3.6),(21.3,-10.5,12.0,3.6)]][k]
    placed=0
    for i,(x,y,h,sp) in enumerate(interior):
        rad=h*.10*2.15
        if free_spawn(x,y,rad) and route_clear(x,y,rad):
            if tree(x,y,h,sp,2050+k*39+i):placed+=1
    # Carefully selected fallen timber, on separate shoulders and not spanning the main native passage.
    logs=[
        [((-22,-12),(-17,-9),.93),((12,17),(18,19),.84),((17,-16),(23,-13),.78),((-19,4),(-24,6),.78)],
        [((-26,-15),(-20,-13),.82),((21,-16),(27,-14),.85),((-24,13),(-20,16),.78),((-8,24),(-13,27),.72)],
        [((-26,10),(-22,14),.90),((22,-19),(27,-17),.86),((-28,-16),(-23,-14),.75),((25,9),(29,12),.73)],
        [((-24,-12),(-21,-7),.83),((18,-16),(24,-14),.79),((-20,7),(-23,11),.72),((17,15),(21,19),.72)]][k]
    nlogs=0
    for i,(a,b,rad) in enumerate(logs):
        if fallen_log(a,b,rad,2500+k*53+i,k in (1,3)):nlogs+=1
    # Additional smaller stumps, independently supported rather than copied flat decorative shapes.
    for i,(x,y) in enumerate([(-18,-19),(18,-8),(-20,9),(17,20),(-10,23),(25,-22)]):
        stump(x,y,.70+(i%3)*.13,2700+k*31+i)
    groups=[
        [(-19,-12,.9),(13,-17,1.05),(-19,12,1.0),(17,16,.85),(25,-7,.76),(-11,22,.7)],
        [(-23,-18,.95),(18,-12,.8),(-21,8,1.05),(26,4,.88),(-12,24,.8)],
        [(-21,-17,1.0),(-20,10,.8),(22,-15,1.03),(24,15,.93),(30,3,.75)],
        [(-23,-10,.87),(20,-14,.82),(-20,11,.85),(19,16,1.0),(9,21,.68)]][k]
    for i,(x,y,sc) in enumerate(groups):stone_cluster(x,y,3100+k*67+i,sc,(7,9) if k in (1,3) else (7,))
    # Fern islands around genuine low land contours and rocky shoulders.
    for i in range(64):
        x=rng.uniform(-W*.39,W*.39);y=rng.uniform(-H*.39,H*.39)
        if free_spawn(x,y,1.25) and route_clear(x,y,1.25) and (abs(x)>8 or abs(y)>13):fern(x,y,.85+rng.random()*.55,3400+k*71+i)
    # Actual authored counts/relief are retained as source-level QA; they do not become new gameplay data.
    assert nlogs>=1,(k,placed,nlogs)
    # Large faceted natural cliff/boulder groups, outside principal corridors and actor silhouettes.
    rock_sites=[
        [(-19,-7,4.1,3.3,5.2),(15,17,4.5,3.6,5.6),(-21,16,3.2,2.9,3.8),(24,-20,3.8,3.0,4.6),(-13,-11,3.0,2.2,3.5)],
        [(-26,-7,4.1,3.0,4.4),(25,11,3.6,3.3,5.0),(-25,19,3.5,2.9,4.8)],
        [(-29,-15,4.1,3.4,4.7),(27,17,4.3,3.1,5.0),(-22,19,3.1,2.9,3.6),(29,-19,3.1,2.7,3.8),(14,16,3.2,2.5,4.0)],
        [(-23,4,3.4,2.6,4.2),(21,11,3.6,3.4,4.6),(20,-19,3.5,2.8,3.9)]][k]
    for x,y,rx,ry,h in rock_sites:
        at=ground(x,y)
        if at and at[0]>-.3 and free_spawn(x,y,rx) and route_clear(x,y,rx):
            # Bury the widest ring into the local slope, avoiding suspended rock bases.
            samples=[ground(x+math.cos(i*math.tau/9)*rx*.82,y+math.sin(i*math.tau/9)*ry*.82) for i in range(9)]
            zz=min([at[0]]+[g[0] for g in samples if g])-.18
            boulder(x,y,zz,rx,ry,h+at[0]-zz,6)
    # Grounded native fixed encounter examples: only existing C*.RUNs, no new scripts, no stock/items or campaign table.
    # Preview may move them as the actual engine ticks. Exact encounter balance and RANDMON region design explicitly deferred.
    for i,(name,p,detail) in enumerate(enemies):
        x,y=p[:2];h=ground(x,y);assert h is not None
        z=(p[2] if len(p)>2 else h[0])+.045
        assert name in ("CSNAKE","CGRUBBUG","CTRANCH","CBAT","CROACHIE")
        r.groups[0].append(srf.Thing((name+".RUN").encode().ljust(13,b'\0'),244+(detail>=64),1,(63+i*51+k*11)%256,tuple(round(c*256)for c in (x,y,z))))
    r.waypoints=np.array([[round(x*256),round(y*256)]for x,y in way],int);N=len(way)
    paths=[[(0,1),(1,2),(2,3),(3,4),(2,5),(5,6)],[(0,1),(1,2),(2,3),(3,4),(4,5),(5,6),(2,7),(7,8)],[(0,1),(1,2),(2,3),(3,4),(4,5),(5,6),(1,7),(5,8)],[(0,1),(1,2),(2,3),(3,4),(4,5),(3,6),(6,7),(2,8),(8,9)]]
    r.links=paths[k];adj=[[]for _ in range(N)]
    for a,b in r.links:adj[a].append(b);adj[b].append(a)
    route=np.zeros((N,N),int)
    for a in range(N):
        route[a,a]=a;seen={a};queue=[a]
        while queue:
            u=queue.pop(0)
            for v in adj[u]:
                if v in seen:continue
                seen.add(v);route[a,v]=v if u==a else route[a,u];queue.append(v)
        assert len(seen)==N
    r.routes=route
    # Original native rooms reserve wall-model texture layers 1–3 as NOHEIGHT/NOLINE; top arch cannot become collision floor.
    # Move authored solid masonry to independent layers, keeping those original native gateway flags.
    for old,new in [(1,26),(2,27),(3,29)]:
        B.t[new].extend(B.t[old]);B.t[old]=[];r.names[new]=r.names[old];r.flags[new]=0
    for i in (4,6,9,10,26,27,29):r.flags[i]|=1
    cleanup=clean_architecture(B,[10,27,9,29,26,4,6])
    r=B.finish()
    r._cleanup=cleanup
    r._organic=organic
    for s,t in enumerate(r.tris):
        if not len(t) and s>6:r.names[s]=b'\0'*8;r.flags[s]=0
    r._species_counts=species_counts
    assert 2<=len(gate_indices)<=4 and len(r.walls)<128 and r.triangles()<50000 and len(r.verts)<40000
    return r,gate_indices
