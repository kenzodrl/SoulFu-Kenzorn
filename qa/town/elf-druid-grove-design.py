import math,random,copy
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

def create_grove(r,srf):
    r=copy.deepcopy(r);r.title=b'Willowheart Grove'.ljust(32,b'\0');r.head=bytes([255,0,124,0,2,4,11,12]);r.verts=np.zeros((0,3),int);r.uvs=np.zeros((0,2),int);r.tris=[np.zeros((0,3,2),int) for _ in range(32)];r.walls=[];r.groups=[[]];r.minimap=np.zeros((0,3),int);r.bridges=(255,b'')
    names=['ELFGRAS','ELFPATH','ELFPAVE','ELFMOSS','ELFBARK','ELFWOOD','ELFROOF','ELFROF2','ELFLEAF','ELFLEA2','ELFLEA3','ELFSTONE','ELFDOOR','ELFGOLD','ELFGLASS','ELFROOT','ELFDECK','ELFTRIM','ELFROCK','ELFFLOW','ELFGLOW','ELFSAND','ELFCAP','ELFBLOOM','ELFWALL','ELFBRIM','ELFLEAV','ELFSTAT','ELFDARK','ELFGRN','WATER','WATER']
    r.names=[v.encode().ljust(8,b'\0') for v in names];r.flags=[5,5,5,5,0,0,0,0,35,35,35,0,1,0,1,0,5,0,0,35,35,5,0,35,0,0,35,0,1,35,3,7]
    B=Edit(r);rng=random.Random(513)
    def q(s,ps,uv=None,double=False): B.quad(s,ps,uv,double)
    def tr(s,ps,uv=None): B.tri(s,ps,uv or [(0,0),(1,0),(.5,1)])
    def floor(s,ps,scale=3.0):
        # every patch faces upward
        if np.cross(np.asarray(ps[1])-ps[0],np.asarray(ps[2])-ps[0])[2]<0:ps=ps[::-1]
        if len(ps)==3:tr(s,ps,[(p[0]/scale,p[1]/scale) for p in ps])
        else:q(s,ps,[(p[0]/scale,p[1]/scale) for p in ps])
    def box(s,x,y,z,dx,dy,h):
        a=(x-dx/2,y-dy/2,z);b=(x+dx/2,y-dy/2,z);c=(x+dx/2,y+dy/2,z);d=(x-dx/2,y+dy/2,z)
        e,f,g,i=[(p[0],p[1],z+h) for p in [a,b,c,d]]
        for p in [(a,b,f,e),(b,c,g,f),(c,d,i,g),(d,a,e,i),(e,f,g,i)]:q(s,p)
    def ring(x,y,z,rx,ry,n=12,phase=0,rough=0):
        return [(x+math.cos(phase+math.tau*i/n)*rx*(1+rough*math.sin(i*2.17)),y+math.sin(phase+math.tau*i/n)*ry*(1+rough*math.sin(i*2.17)),z) for i in range(n)]
    def shell(s,low,high,uvx=1,uvy=1):
        for i in range(len(low)):
            j=(i+1)%len(low);q(s,[low[i],low[j],high[j],high[i]],[(0,0),(uvx,0),(uvx,uvy),(0,uvy)])
    def disk(s,rr,center,scale=3):
        for i in range(len(rr)):floor(s,[rr[i],rr[(i+1)%len(rr)],center],scale)
    def rod(s,p1,p2,r1,r2,n=8):
        a=np.array(p1,float);b=np.array(p2,float);d=b-a;d/=np.linalg.norm(d);u=np.cross(d,[0,0,1])
        if np.linalg.norm(u)<.01:u=np.cross(d,[0,1,0])
        u/=np.linalg.norm(u);v=np.cross(d,u)
        low=[tuple(a+r1*(math.cos(i*math.tau/n)*u+math.sin(i*math.tau/n)*v)) for i in range(n)]
        high=[tuple(b+r2*(math.cos(i*math.tau/n)*u+math.sin(i*math.tau/n)*v)) for i in range(n)]
        shell(s,low,high,1,max(1,np.linalg.norm(b-a)/4))
    def boulder(x,y,z,rx,ry,h,s=18,n=7):
        a=ring(x,y,z,rx*.85,ry*.85,n,.2,.13);b=ring(x+.1,y,z+h*.48,rx,ry,n,.2,.12);c=ring(x-.2,y+.1,z+h,rx*.44,ry*.48,n,.2,.1);shell(s,a,b);shell(s,b,c);disk(s,c,(x,y,z+h+.08))
    # polar floor: sectors define exact integrated grass/paver/paths/water
    N=72;R=[0,5.2,7,13,14,18,24,29,33,38,45,49]
    def theta(i):return -math.pi/2+math.tau*i/N
    def pondfactor(i):
        # southwest natural kidney-shaped pool; broad midpoint, tapered ends
        d=min(abs((i%N)-60),N-abs((i%N)-60));return max(0,1-d/8)
    def vertex(j,i):
        a=theta(i);rr=R[j]
        if j==0:return (0,0,.26)
        wav=(.8*math.sin(3*a+.7)+.6*math.cos(7*a))*min(1,max(0,(rr-14)/10))
        rad=rr+wav
        x=rad*math.cos(a);y=rad*math.sin(a)*.92
        z=.16+.12*math.sin(a*3)*min(1,rr/25)
        if j<=2:z=.36
        if j>=10:z=.25+(j-10)*.9+(.6+.5*math.sin(a*6))
        if 5<=j<=9 and pondfactor(i)>0:
            # pool floor irregular tapered shore; center floor -2.1
            f=pondfactor(i);dep={5:0,6:1.8,7:2.4,8:1.5,9:0}[j];z-=dep*min(1,f*2.2)
        return (x,y,z)
    terrain=[]
    for j in range(len(R)-1):
        for i in range(N):
            a=vertex(j,i);b=vertex(j+1,i);c=vertex(j+1,i+1);d=vertex(j,i+1)
            # direct entrance, west/east/north path and concentric promenade
            radial=min(min(abs((i+.5)%N-k),N-abs((i+.5)%N-k)) for k in [0,18,36,54])
            width=2
            ispond=5<=j<=8 and pondfactor(i+.5)>.12
            if ispond:
                s=21 if j in [5,8] or pondfactor(i+.5)<.30 else 3
            elif j==0:s=3
            elif j==1:s=11
            elif j==2:s=2 if i%9 not in (0,1) else 11
            elif j==3:s=11
            elif j in (6,) or radial<width:s=1
            else:s=0
            if j==0:floor(s,[a,b,c],3)
            else:floor(s,[a,b,c,d],3)
            terrain.append((j,i,s))
    # Exact planar triangle support oracle used only for visual placement, before any architecture.
    gt=[];gs=[]
    for s in (0,1,2,3,11,21):
        for tri in B.t[s]:
            gt.append([[c/256 for c in B.v[v]] for v,u in tri]);gs.append(s)
    gt=np.array(gt,float);gs=np.array(gs,int);ga=gt[:,0];gu=gt[:,1,:2]-ga[:,:2];gv=gt[:,2,:2]-ga[:,:2];gd=gu[:,0]*gv[:,1]-gu[:,1]*gv[:,0]
    def ground(x,y):
        e=np.array([x,y])-ga[:,:2]
        with np.errstate(invalid="ignore",divide="ignore"):
            b=(e[:,0]*gv[:,1]-e[:,1]*gv[:,0])/gd;c=(gu[:,0]*e[:,1]-gu[:,1]*e[:,0])/gd
        ok=(b>=-1e-7)&(c>=-1e-7)&(b+c<=1.0000001)&(abs(gd)>1e-8)
        ix=np.flatnonzero(ok)
        if not len(ix):return None
        k=ix[0];return float(ga[k,2]+b[k]*(gt[k,1,2]-ga[k,2])+c[k]*(gt[k,2,2]-ga[k,2])),int(gs[k])
    def grass_clear(x,y,radius):
        for a in [None]+[i*math.tau/16 for i in range(16)]:
            h=ground(x if a is None else x+radius*math.cos(a),y if a is None else y+radius*math.sin(a))
            if h is None or h[1] not in (0,3) or h[0]<-.10:return False
        return True
    # only central submerged polygon water, water surface = room water level
    water=r.water['level']
    for j in (6,7):
      for i in range(54,66):
        if pondfactor(i+.5)>.22:
          ps=[vertex(j,i),vertex(j+1,i),vertex(j+1,i+1),vertex(j,i+1)]
          floor(31,[(p[0],p[1],water) for p in ps],5)
    # outer cliff perimeter, gate area south as a scenic closed arch, no campaign transition
    outer=[vertex(len(R)-1,i) for i in range(N)]
    r.walls=[(B.vi(p),2) for p in outer]
    for i in range(N):
        if min(i,N-i)<3:continue
        j=(i+1)%N;a=outer[i];b=outer[j]
        high=[(a[0]*1.025,a[1]*1.025,3.5+1.3*math.sin(i*1.6)),(b[0]*1.025,b[1]*1.025,3.5+1.3*math.sin(j*1.6))]
        q(18,[b,a,high[0],high[1]])
    r.minimap=np.array([[B.vi(vertex(0,0)),B.vi(outer[i]),B.vi(outer[(i+1)%N])] for i in range(N)],int)
    # living trees: organically bent trunk, rooted in solid terrain and lush stylized foliage masses
    def canopy(x,y,z,rx,ry,h,seed):
        rr=random.Random(seed);n=14
        a=ring(x,y,z-h*.38,rx*.57,ry*.59,n,.2,.14);b=ring(x,y,z,rx,ry,n,.2,.076);c=ring(x+.18*rx,y-.12*ry,z+h*.62,rx*.77,ry*.75,n,.2,.13);d=ring(x+.1*rx,y,z+h,rx*.25,ry*.25,n,.2,.1)
        for l,u in [(a,b),(b,c),(c,d)]:
            for i in range(n):
                k=(i+1)%n;s=rr.choice([8,8,9,9,10]);q(s,[l[i],l[k],u[k],u[i]],[(0,0),(1,0),(1,1),(0,1)])
        disk(9,d,(x,y,z+h+.15),2)
    def tree(x,y,z,height,spread,seed,roots=True):
        rr=random.Random(seed);n=10;radius=height*.105
        if abs(x)+abs(y)>.1 and not grass_clear(x,y,radius*2.83):return
        at=ground(x,y);z=at[0]-.06 if at is not None else z
        a=ring(x,y,z,radius*1.52,radius*1.4,n,.1,.15);b=ring(x+.20,y-.1,z+height*.22,radius*.79,radius*.88,n,.1,.11);c=ring(x-.35,y+.2,z+height*.65,radius*.60,radius*.63,n,.1,.10);d=ring(x+.3,y+.1,z+height,radius*.31,radius*.30,n,.1,.1)
        for ll,uu in [(a,b),(b,c),(c,d)]:shell(4,ll,uu,1,2)
        if roots:
          for k in range(5):
            an=k*math.tau/5+rr.uniform(-.2,.2);px=x+math.cos(an)*radius*2.8;py=y+math.sin(an)*radius*2.7;hit=ground(px,py);p=(px,py,hit[0]+.025 if hit else z+.025);m=(x+math.cos(an)*radius*.9,y+math.sin(an)*radius*.9,z+radius*.8)
            rod(15,m,p,radius*.53,.18,6)
        for k in range(5):
            an=k*math.tau/5+rr.uniform(-.25,.25);xx=x+math.cos(an)*spread*.65;yy=y+math.sin(an)*spread*.65;zz=z+height*.72+rr.uniform(-.8,.8)
            rod(4,(x,y,z+height*.48),(xx,yy,zz),radius*.39,radius*.13,6)
            canopy(xx,yy,zz,spread*.62,spread*.54,spread*.39,seed+k+11)
        canopy(x,y,z+height*.91,spread*.78,spread*.75,spread*.35,seed+30)
    # Ancient central sacred tree rises above a low mossy round foundation.
    tree(0,0,.36,19,9.1,44)
    # inner ceremonial stone ring segmented seating and herb beds, southern entrance and all cardinal routes unobstructed.
    for k in [1,3,5,7,9,11,13,15]:
        a=k*math.tau/16;x=math.cos(a)*13.65;y=math.sin(a)*12.5
        if abs(x)<5 or abs(y)<4:continue
        boulder(x,y,.26,1.2,.85,.45,11)
    # layered stylized blossoms / ferns: small broad patches outside circulation and no grass overlap.
    def fern(x,y,z,sc=1,seed=0):
        rr=random.Random(seed);n=6
        if not grass_clear(x,y,sc*.96):return
        z=ground(x,y)[0]-.015
        for k in range(n):
            a=k*math.tau/n+rr.random()*.2;d=np.array([math.cos(a),math.sin(a),0]);v=np.array([-d[1],d[0],0]);p=np.array([x,y,z]);l=p+d*.9*sc;mid=p+d*.48*sc+np.array([0,0,.60*sc]);q(26,[tuple(p),tuple(mid+v*.19*sc),tuple(l+np.array([0,0,.22*sc])),tuple(mid-v*.19*sc)],double=True)
    def flowers(x,y,z,sc=1,seed=0):
        rr=random.Random(seed)
        if not grass_clear(x,y,sc*.76):return
        z=ground(x,y)[0]-.015
        for i in range(5):
            xx=x+rr.uniform(-.5,.5)*sc;yy=y+rr.uniform(-.5,.5)*sc;h=rr.uniform(.24,.55)*sc
            rod(29,(xx,yy,z),(xx+.04,yy,z+h),.035*sc,.025*sc,4)
            a=ring(xx,yy,z+h,.18*sc,.18*sc,5);disk(23,a,(xx,yy,z+h+.06))
    # unique organic curved roof profiles, front doors face south, separate building function from decorative geometry.
    def building(x,y,z,rx,ry,wallh,roofh,kind,rot=0):
        n=16;phase=math.pi/16+rot
        base=ring(x,y,z,rx*1.03,ry*1.03,n,phase,.055);pl=ring(x,y,z+.68,rx,ry,n,phase,.055);top=ring(x,y,z+wallh,rx*.91,ry*.94,n,phase,.055)
        shell(11,base,pl,1,.5)
        # find south-facing facet, use actual black recessed door with carved arch trim, not a wall laid over road.
        door=min(range(n),key=lambda a:(pl[a][1]+pl[(a+1)%n][1])/2)
        for i in range(n):
            j=(i+1)%n
            if i==door:
                # facade split horizontally, doorway wide and raised arched lintel
                a=np.array(pl[i]);b=np.array(pl[j]);aa=np.array(top[i]);bb=np.array(top[j]);f=lambda u,v:tuple((a+(b-a)*u)*(1-v)+(aa+(bb-aa)*u)*v)
                for u,v in [(0,.12),(.88,1)]:q(24,[f(u,0),f(v,0),f(v,1),f(u,1)])
                q(24,[f(.12,.83),f(.88,.83),f(.88,1),f(.12,1)])
                q(12,[f(.12,0),f(.88,0),f(.88,.83),f(.12,.83)])
                for u in [.09,.91]:rod(13,f(u,0),f(u,.85),.115,.115,6)
                rod(17,f(.09,.85),f(.91,.85),.13,.13,6)
            else:
                q(24,[pl[i],pl[j],top[j],top[i]],[(0,0),(1,0),(1,1),(0,1)])
                if i%2==0:
                    a=np.asarray(pl[i]);b=np.asarray(pl[j]);c=np.asarray(top[i]);d=np.asarray(top[j]);normal=np.array([((a+b)*.5)[0]-x,((a+b)*.5)[1]-y,0]);normal/=np.linalg.norm(normal)
                    f=lambda u,v,off=.06:tuple((a+(b-a)*u)*(1-v)+(c+(d-c)*u)*v+normal*off)
                    q(17,[f(.18,.31),f(.82,.31),f(.82,.78),f(.18,.78)])
                    q(14,[f(.27,.38,.09),f(.73,.38,.09),f(.73,.71,.09),f(.27,.71,.09)])
                    rod(13,f(.5,.38,.12),f(.5,.71,.12),.06,.06,4)
        # distinct swooping roof with integrated leaf rib trim
        roof0=ring(x,y,z+wallh-.13,rx*1.14,ry*1.15,n,phase,.065)
        # Leaf-vault roof geometry: different axis, ridge and eave form for each architectural role.
        if kind==-1:
            ratio=(.69,.88,.22,.65);bend=1.05;axis=1
        elif kind==2:
            ratio=(.96,.64,.65,.22);bend=.70;axis=0
        elif kind==1:
            ratio=(.83,.83,.38,.38);bend=.80;axis=0
        else:
            ratio=(.52,.94,.17,.72);bend=1.10;axis=1
        roof1=ring(x+kind*.20,y+.25,z+wallh+roofh*.37,rx*ratio[0],ry*ratio[1],n,phase,.065)
        roof2=ring(x+kind*.55,y+.55,z+wallh+roofh*.78,rx*ratio[2],ry*ratio[3],n,phase,.065)
        roof3=ring(x+kind*.85,y+.75,z+wallh+roofh,rx*(.30 if axis==0 else .055),ry*(.055 if axis==0 else .30),n,phase,.03)
        def sweep(rr,amp):
            return [(p[0],p[1],p[2]+amp*math.cos(2*(phase+math.tau*i/n)+(math.pi if axis else 0))) for i,p in enumerate(rr)]
        roof0=sweep(roof0,.18*bend);roof1=sweep(roof1,.60*bend);roof2=sweep(roof2,.45*bend);roof3=sweep(roof3,.14*bend)
        for a,b in [(roof0,roof1),(roof1,roof2),(roof2,roof3)]:shell(6 if kind!=2 else 7,a,b,1,1)
        disk(7,roof3,(x+kind*.85,y+.8,z+wallh+roofh+.08))
        for i in range(0,n,2):
            for a,b in [(roof0,roof1),(roof1,roof2),(roof2,roof3)]:rod(17,a[i],b[i],.10,.09,5)
        for i in range(n):rod(17,roof0[i],roof0[(i+1)%n],.14,.14,5)
        # doorway landing, approach stairs face open plaza / street
        a=np.array(pl[door]);b=np.array(pl[(door+1)%n]);p=(a+b)/2
        # small exterior wood stoop with supported edge
        box(16,p[0],p[1]-.72,z+.02,max(2.2,np.linalg.norm(b-a)*1.2),1.9,.62)
        box(16,p[0],p[1]-1.95,z,max(2.2,np.linalg.norm(b-a)*1.2),.82,.26)
        return (p[0],p[1],z+.68)
    # Archery hall west; forest apothecary east; stepped Druid hall north.
    building(-23,6,.35,7,5.9,5.5,4.9,-1)
    building(-30,11,.36,4.3,4.7,5.9,4.8,1)
    building(24,6,.35,6.1,5.8,5.4,4.4,2)
    building(29,13,.35,4.3,4.1,6.5,3.6,-1)
    # Solid raised carved podium under the sanctuary; the gallery meets its doorway.
    for xx,yy,rx,ry in [(0,27,8.5,6.3),(-10,29,5.4,4.8)]:
        a=ring(xx,yy,.20,rx*1.05,ry*1.05,16,.196,.055);b=ring(xx,yy,2.48,rx,ry,16,.196,.055);shell(11,a,b,1,1.7);disk(11,b,(xx,yy,2.48))
    building(0,27,2.48,8.3,6.1,7.2,6.8,1)
    building(-10,29,2.48,5.2,4.6,7.5,4.7,-2)
    # attached elevated walkways with timber deck and rail, supported by trussed columns.
    def bridge(p1,p2,width=3.1,rails=True):
        p1=np.asarray(p1,float);p2=np.asarray(p2,float);d=p2-p1;dxy=d.copy();dxy[2]=0;length=np.linalg.norm(dxy);ax=dxy/length;v=np.array([-ax[1],ax[0],0]);n=max(2,int(length/1.3));W=width/2
        for i in range(n):
            a=p1+d*i/n;b=p1+d*(i+1)/n
            q(16,[tuple(a-v*W),tuple(b-v*W),tuple(b+v*W),tuple(a+v*W)],[(0,0),(0,1),(1,1),(1,0)])
            for sig in [-1,1]:
              rod(17,tuple(a+v*W*sig),tuple(b+v*W*sig),.14,.14,5)
              if rails:
                aa=a+v*W*sig;bb=b+v*W*sig;rod(5,tuple(aa),tuple(aa+[0,0,1.2]),.10,.10,5);rod(17,tuple(aa+[0,0,1.2]),tuple(bb+[0,0,1.2]),.10,.10,5)
            if i%3==1 and a[2]>.8:
                for sig in [-1,1]:
                    aa=a+v*W*.72*sig;bot=aa.copy();bot[2]=.18;rod(5,tuple(bot),tuple(aa),.22,.22,7)
                rod(5,tuple(a-v*W*.8+[0,0,-.3]),tuple(a+v*W*.8+[0,0,-.3]),.19,.19,6)
    # Walkway around the western and northern upper tree gallery: start low at plaza then rise gently.
    bridge((-17,-2,.32),(-18,8,2.55),3.2)
    bridge((-18,8,2.55),(-16,17,3.15),3.2)
    bridge((-16,17,3.15),(-8,20,3.15),3.2)
    bridge((-8,20,3.15),(0,20,3.15),3.2)
    bridge((0,20,3.15),(9,20,3.15),3.2)
    bridge((9,20,3.15),(15,15,3.15),3.2)
    bridge((15,15,3.15),(18,7,2.7),3.2)
    bridge((18,7,2.7),(17,-3,.32),3.2)
    # Solid connector landings visually unite the north temple podium with its raised main gallery.
    bridge((-5.5,20,3.15),(-5.5,22,3.15),4.5,False)
    bridge((0,20,3.15),(0,22,3.15),4.8,False)
    bridge((-8,20,3.15),(-10,24,3.15),3.2,False)
    # shared shaded annex connectors, with simple curved timber arches and roofed leaf-vault shelter.
    def passage(x,y,z,dx,dy):
        box(16,x,y,z,dx,dy,.23)
        for sx in [-1,1]:
          for sy in [-1,1]:
            a=(x+sx*dx*.40,y+sy*dy*.40,z+.20);b=(a[0],a[1],z+3.45);rod(5,a,b,.18,.16,7)
        aa=(x-dx*.55,y-dy*.52,z+3.32);bb=(x+dx*.55,y-dy*.52,z+3.32);cc=(x+dx*.55,y+dy*.52,z+3.32);dd=(x-dx*.55,y+dy*.52,z+3.32)
        mid1=(x,y-dy*.58,z+4.35);mid2=(x,y+dy*.58,z+4.35)
        q(7,[aa,mid1,mid2,dd]);q(7,[mid1,bb,cc,mid2])
        for pa,pb in [(aa,mid1),(mid1,bb),(dd,mid2),(mid2,cc),(mid1,mid2)]:rod(17,pa,pb,.13,.13,5)
    passage(-27.6,7.9,.25,4.4,3.1)
    passage(27.7,9.3,.25,3.8,3.0)
    # Grand tree inhabited on its north side: raised timber observation platform hugging the trunk, open south arrival.
    # A real narrow half-ring balcony with handrails, and two gentle supported access approaches.
    def tree_gallery():
        angles=[math.pi*.12+i*math.pi*.76/16 for i in range(17)]
        A=[(math.cos(a)*4.8,math.sin(a)*4.8,3.0) for a in angles]
        C=[(math.cos(a)*7.2,math.sin(a)*7.2,3.0) for a in angles]
        for i in range(16):
            q(16,[A[i],C[i],C[i+1],A[i+1]],[(0,0),(1,0),(1,1),(0,1)])
            for seq in [A,C]:
                a=np.array(seq[i]);b=np.array(seq[i+1]);rod(17,tuple(a),tuple(b),.14,.14,5);rod(5,tuple(a),tuple(a+[0,0,1.16]),.105,.105,5);rod(17,tuple(a+[0,0,1.16]),tuple(b+[0,0,1.16]),.105,.105,5)
            if i%4==0:
                a=np.array(C[i]);rod(5,tuple(a-[0,0,2.75]),tuple(a),.24,.20,7)
                rod(5,tuple(a+[0,0,-.25]),tuple(np.array(A[i])+[0,0,-1.80]),.20,.14,7)
        bridge((-15,5,.34),(-6.15,2.65,3),2.8)
        bridge((15,5,.34),(6.15,2.65,3),2.8)
    tree_gallery()
    # gallery decks alongside front of north hall, supporting roots and stairs
    # Druid sacred standing stones east of the arrival approach, curved crescent ritual circle.
    for i in range(7):
        a=math.pi*.2+i*math.pi*1.6/6;x=22+math.cos(a)*5.2;y=-23+math.sin(a)*4.2
        boulder(x,y,.18,.74,.62,1.8+(i%3)*.55,27,6)
        rod(13,(x,y,.6),(x,y,1.78+(i%3)*.36),.055,.055,4)
    # altar is decorative stone; not an interactive marker
    boulder(22,-23,.16,1.8,1.4,.72,11,9)
    # faceted softly luminous crystal geometry, with actual little ground clusters.
    def crystal(x,y,z,h,rx=.36):
        a=ring(x,y,z,rx*.75,rx*.75,5,.2);b=ring(x+.12,y,z+h*.38,rx,rx,5,.2);c=(x+.20,y+.04,z+h)
        shell(20,a,b)
        for i in range(5):tr(20,[b[i],b[(i+1)%5],c])
    for x,y in [(20,-24),(23,-24),(24,-21),(-6,-32),(6,-32),(-13,13),(13,13),(-10,-10),(10,-10)]:
        boulder(x,y,.22,.65,.55,.25,18);crystal(x,y,.35,1.1,.36);crystal(x+.4,y+.15,.38,.72,.21)
    # entrance portal as living roots, silhouette clearly centered on road; no fake campaign access.
    for sg in [-1,1]:
        x=sg*4.8;y=-39
        rod(4,(x,y,.18),(sg*4.0,y,5.4),1.15,.66,9)
        rod(4,(sg*4.0,y,5.4),(sg*2.4,y,7.2),.66,.46,9)
        rod(4,(sg*2.4,y,7.2),(0,y,8.0),.46,.22,9)
        boulder(x,y,.2,1.8,1.5,.65,11)
    # entrance secondary living ribs and stone-lantern details.
    for sg in [-1,1]:
        rod(15,(sg*6.0,-39,.25),(sg*4.8,-39,2.8),.55,.31,7)
        rod(15,(sg*4.8,-39,2.8),(sg*3.8,-39,5.0),.31,.17,7)
        crystal(sg*5.7,-38,.55,1.75,.44)
    # Ground trees in perimeter, intentionally outside road radial intersections, avoid building footprints.
    for i in range(0,N,4):
        if min(abs(i-k) for k in [0,18,36,54,72])<4:continue
        a=theta(i);rr=41.8+(i%3)*.7;x=math.cos(a)*rr;y=math.sin(a)*rr*.92
        tree(x,y,.83,8.5+(i%4)*.6,3.9+(i%3)*.4,100+i)
    for x,y,h,w in [(-37,-11,9,4.2),(-30,-11,12,4.5),(-37,20,10,4.5),(35,-12,10,4.7),(37,19,9,4.9),(14,33,10,4.5),(-11,37,11,4),(-18,35,10,4.5),(-14,-31,8,4.3)]:
        # keep left shore natural; trees on grass only
        tree(x,y,.28,h,w,int(abs(x*17+y*23)))
    for i in range(56):
        a=rng.uniform(0,math.tau);rad=rng.uniform(15.8,40);x=math.cos(a)*rad;y=math.sin(a)*rad*.92
        if abs(x)<5 or abs(y)<5 or 23<rad<30 or (y>0 and abs(x)<35) or (x<0 and y<-5):continue
        if (x-22)**2+(y+23)**2<42:continue
        fern(x,y,.35,.85+rng.random()*.35,i)
        flowers(x+.6,y-.5,.35,.9,i)
    # flowering grove understory and distinct natural herb beds, away from central axis.
    for i,(x,y) in enumerate([(-11,-17),(-14,-19),(-15,-21),(12,-18),(15,-18),(12,-25),(13,-27),(31,-8),(35,-8),(36,0),(-36,0),(-39,5),(36,8),(35,25),(-34,25),(14,39),(-17,39)]):
        fern(x,y,.32,1.35,i+200);flowers(x+.7,y+.2,.32,1.25,i+400)
        if grass_clear(x-.65,y+.50,.60):boulder(x-.65,y+.50,ground(x-.65,y+.50)[0]-.04,.55,.40,.35,18)
    # Clusters around pond land edge, not in the paths or submerged.
    for x,y in [(-34,-14),(-36,-12),(-35,-25),(-25,-35),(-22,-36),(-12,-34),(-13,-24)]:
        fern(x,y,.30,1.25,int(abs(x+y)));flowers(x+.8,y,.25,1.0,int(abs(x-y)))
    # benches and timber props at natural activity spaces, no usable objects or stock.
    for x,y in [(-16,-10),(16,-10),(-9,16),(9,16)]:
        box(16,x,y,.73,2.7,.65,.22)
        for sx in [-.85,.85]:box(5,x+sx,y,.2,.26,.54,.55)
    # archery target (decor) on west lawn, native-material carved wood and dark outline.
    for y in [-2,1]:
        x=-29;rod(5,(x-.7,y,.2),(x,y,2.4),.11,.1,6);rod(5,(x+.7,y,.2),(x,y,2.4),.11,.1,6)
        for rad,slot in [(1,17),(.78,13),(.55,12),(.29,23)]:
            # face east toward plaza
            ps=[(x+(.003*(1-rad)),y+math.cos(i*math.tau/16)*rad,2.4+math.sin(i*math.tau/16)*rad) for i in range(16)]
            for i in range(16):tr(slot,[ps[i],ps[(i+1)%16],(x+.003*(1-rad),y,2.4)])
    # walkway preview waypoints, no campaign links and no functional objects.
    points=[(0,-39),(0,-29),(0,-15),(0,-9),(13,0),(29,0),(0,15),(0,22),(-13,0),(-29,0)]
    r.waypoints=np.array([[round(x*256),round(y*256)] for x,y in points]);n=len(points);r.routes=np.zeros((n,n),int);r.links=[(0,1),(1,2),(2,3),(3,4),(3,8),(4,5),(4,6),(8,9),(8,6),(6,7)]
    for i in range(n):
        for j in range(n):r.routes[i,j]=j
    r=B.finish();
    for i,t in enumerate(r.tris):
        if len(t)==0:r.names[i]=b'\0'*8;r.flags[i]=0
    assert r.triangles()<50000 and len(r.verts)<60000
    return r

if __name__=="__main__":
    import argparse
    from pathlib import Path
    from sfpipe import srf
    p=argparse.ArgumentParser();p.add_argument("template",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    assert a.template.resolve()!=a.output.resolve()
    room=srf.decode(a.template.read_bytes(),str(a.template));a.output.write_bytes(srf.encode(create_grove(room,srf)))
