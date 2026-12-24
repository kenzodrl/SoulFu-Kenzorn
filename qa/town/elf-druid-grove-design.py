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
    r=copy.deepcopy(r);r.title=b'Willowheart Grove'.ljust(32,b'\0');r.head=bytes([255,0,124,0,0,0,0,0]);r.verts=np.zeros((0,3),int);r.uvs=np.zeros((0,2),int);r.tris=[np.zeros((0,3,2),int) for _ in range(32)];r.walls=[];r.groups=[[]];r.minimap=np.zeros((0,3),int);r.bridges=(255,b'')
    names=['ELFGRAS','ELFPATH','ELFPAVE','ELFMOSS','ELFBARK','ELFWOOD','ELFROOF','ELFROF2','ELFLEAF','ELFLEA2','ELFLEA3','ELFSTONE','ELFDOOR','ELFGOLD','ELFGLASS','ELFROOT','ELFDECK','ELFTRIM','ELFROCK','ELFPOND','ELFGLOW','ELFSAND','ELFCAP','ELFBLOOM','ELFWALL','ELFBRIM','ELFLEAV','ELFSTAT','ELFDARK','ELFGRN','WATER','WATER']
    r.names=[v.encode().ljust(8,b'\0') for v in names];r.flags=[5,5,5,5,0,0,0,0,34,34,34,0,1,0,1,0,5,0,0,5,35,5,0,35,0,0,35,0,1,35,3,7]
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
    N=96;R=[0,5.2,7,13,14,18,24,29,33,38,45,49,54,58]
    def theta(i):return -math.pi/2+math.tau*i/N
    def pondfactor(i):
        # southwest natural kidney-shaped pool; broad midpoint, tapered ends
        d=min(abs((i%N)-80),N-abs((i%N)-80));return max(0,1-d/11)
    def vertex(j,i):
        a=theta(i);rr=R[j]
        if j==0:return (0,0,.26)
        wav=(.8*math.sin(3*a+.7)+.6*math.cos(7*a))*min(1,max(0,(rr-14)/10))
        rad=rr+wav
        x=rad*math.cos(a);y=rad*math.sin(a)*.92
        z=.16+.12*math.sin(a*3)*min(1,rr/25)
        if j<=2:z=.36
        if j>=10:
            # Rising outer forest berms, with a level axis at the southern arrival.
            south=min(i%N,N-(i%N))
            fade=min(1,max(0,(south-3)/6))
            z=.25+fade*((j-9)*1.20+(.7+.65*math.sin(a*5)+.45*math.cos(a*9)))
        if 5<=j<=9 and pondfactor(i)>0:
            # pool floor irregular tapered shore; center floor -2.1
            f=pondfactor(i);dep={5:0,6:1.8,7:2.4,8:1.5,9:0}[j];z-=dep*min(1,f*2.2)
        return (x,y,z)
    terrain=[]
    for j in range(len(R)-1):
        for i in range(N):
            a=vertex(j,i);b=vertex(j+1,i);c=vertex(j+1,i+1);d=vertex(j,i+1)
            # direct entrance, west/east/north path and concentric promenade
            radial=min(min(abs((i+.5)%N-k),N-abs((i+.5)%N-k)) for k in [0,24,48,72])
            width=2
            ispond=5<=j<=8 and pondfactor(i+.5)>.12
            if ispond:
                s=21 if j in [5,8] or pondfactor(i+.5)<.30 else 19
            elif j==0:s=3
            elif j==1:s=11
            elif j==2:s=2 if i%9 not in (0,1) else 11
            elif j==3:s=11
            elif j in (6,) or (radial<width and j<=8) or (min((i+.5)%N,N-(i+.5)%N)<2.15 and j>8):s=1
            else:s=0
            if j==0:floor(s,[a,b,c],3)
            else:floor(s,[a,b,c,d],3)
            terrain.append((j,i,s))
    # Exact planar triangle support oracle used only for visual placement, before any architecture.
    gt=[];gs=[]
    for s in (0,1,2,3,11,19,21):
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
      for i in range(68,92):
        if pondfactor(i+.5)>.22:
          ps=[vertex(j,i),vertex(j+1,i),vertex(j+1,i+1),vertex(j,i+1)]
          floor(31,[(p[0],p[1],water) for p in ps],5)
    # outer cliff perimeter, gate area south as a scenic closed arch, no campaign transition
    outer=[vertex(len(R)-1,i) for i in range(N)]
    r.walls=[(B.vi(p),2) for p in outer]
    for i in range(N):
        if min(i,N-i)<4:continue
        j=(i+1)%N;a=outer[i];b=outer[j]
        high=[(a[0]*1.015,a[1]*1.015,a[2]+1.0+.60*math.sin(i*1.6)),(b[0]*1.015,b[1]*1.015,b[2]+1.0+.60*math.sin(j*1.6))]
        q(18,[b,a,high[0],high[1]])
    r.minimap=np.array([[B.vi(vertex(0,0)),B.vi(outer[i]),B.vi(outer[(i+1)%N])] for i in range(N)],int)
    # living trees: organically bent trunk, rooted in solid terrain and lush stylized foliage masses
    def canopy(x,y,z,rx,ry,h,seed):
        rr=random.Random(seed);n=10
        a=ring(x,y,z-h*.38,rx*.57,ry*.59,n,.2,.14);b=ring(x,y,z,rx,ry,n,.2,.076);c=ring(x+.18*rx,y-.12*ry,z+h*.62,rx*.77,ry*.75,n,.2,.13);d=ring(x+.1*rx,y,z+h,rx*.25,ry*.25,n,.2,.1)
        for l,u in [(a,b),(b,c),(c,d)]:
            for i in range(n):
                k=(i+1)%n;s=([8,9,9,8,10,8,9][(i+seed)%7] if seed%3 else [8,8,9,8,10,10,9][(i+seed)%7]);q(s,[l[i],l[k],u[k],u[i]],[(0,0),(1,0),(1,1),(0,1)])
        disk(9,d,(x,y,z+h+.15),2)
    def tree(x,y,z,height,spread,seed,roots=True):
        rr=random.Random(seed);type_=seed%3;n=11;radius=height*(.096 if type_!=1 else .082)
        if abs(x)+abs(y)>.1 and not grass_clear(x,y,radius*2.45):return
        at=ground(x,y);z=at[0]-.07 if at is not None else z
        leanx=rr.uniform(-.22,.22)*height;leany=rr.uniform(-.18,.18)*height
        center=[(x,y,z),(x+leanx*.18,y+leany*.18,z+height*.21),(x+leanx*.60,y+leany*.65,z+height*.60),(x+leanx,y+leany,z+height*.92)]
        a=ring(*center[0],radius*1.55,radius*1.37,n,.1,.16)
        b=ring(*center[1],radius*.82,radius*.91,n,.27,.13)
        c=ring(*center[2],radius*.62,radius*.55,n,.13,.12)
        d=ring(*center[3],radius*.24,radius*.27,n,.34,.11)
        for ll,uu in [(a,b),(b,c),(c,d)]:shell(4,ll,uu,1,2)
        if roots:
          for k in range(5):
            an=k*math.tau/5+rr.uniform(-.16,.16);px=x+math.cos(an)*radius*2.43;py=y+math.sin(an)*radius*2.38;hit=ground(px,py)
            p=(px,py,hit[0]+.01 if hit else z);m=(x+math.cos(an)*radius*.88,y+math.sin(an)*radius*.88,z+radius*.67)
            kx=x+math.cos(an)*radius*1.65;ky=y+math.sin(an)*radius*1.64;kh=ground(kx,ky);mid=(kx,ky,(kh[0] if kh else z)+radius*.22)
            rod(15,m,mid,radius*.50,radius*.29,7);rod(15,mid,p,radius*.29,.05,7)
        branches=4 if type_==1 else 5
        for k in range(branches):
            an=k*math.tau/branches+rr.uniform(-.25,.25)
            h=(.57+k*.075 if type_==1 else .72+rr.uniform(-.10,.12))
            a0=np.array(center[2]);run=spread*(.55 if type_==1 else .76)*rr.uniform(.82,1.15)
            xx=x+leanx*.72+math.cos(an)*run;yy=y+leany*.72+math.sin(an)*run;zz=z+height*h
            mid=(x+leanx*.45+math.cos(an)*run*.52,y+leany*.45+math.sin(an)*run*.50,zz-height*.15)
            rod(4,tuple(a0),mid,radius*.37,radius*.24,7);rod(4,mid,(xx,yy,zz),radius*.24,radius*.085,7)
            if type_==1:
                canopy(xx,yy,zz,spread*.42,spread*.42,spread*.63,seed+k+11)
            elif type_==2:
                canopy(xx,yy,zz,spread*.60,spread*.48,spread*.35,seed+k+11)
                # Willow-like drooping boughs at alternating crown tips.
                if k%3==0:
                    for sign in [-1,1]:
                        wx=xx+math.cos(an+sign*.3)*spread*.38;wy=yy+math.sin(an+sign*.3)*spread*.38
                        canopy(wx,wy,zz-spread*.45,spread*.23,spread*.28,spread*.44,seed+k+45)
            else:
                canopy(xx,yy,zz,spread*.58,spread*.52,spread*.43,seed+k+11)
        canopy(x+leanx,y+leany,z+height*.94,spread*(.64 if type_==1 else .80),spread*.70,spread*(.66 if type_==1 else .38),seed+30)
    def ancient_tree():
        x,y,z=0,0,.30;n=15
        trunk=[ring(x,y,z,3.30,2.85,n,.02,.19),ring(-.15,-.2,2.9,2.30,2.05,n,.12,.12),ring(.65,.5,8.3,1.89,1.72,n,.27,.12),ring(-.20,.55,14.0,1.32,1.18,n,.49,.15),ring(.7,1.5,21.8,.55,.58,n,.72,.14)]
        for l,u in zip(trunk,trunk[1:]):shell(4,l,u,1,2)
        for i in range(9):
            a=i*math.tau/9+.08;end=(math.cos(a)*4.6,math.sin(a)*4.6,.34);mid=(math.cos(a)*3.65,math.sin(a)*3.15,.75);start=(math.cos(a)*2.10,math.sin(a)*1.9,2.0)
            rod(15,start,mid,.75,.45,8);rod(15,mid,end,.45,.045,8)
        branches=[(-6.4,1.8,19.5,4.9),(-4.2,6.1,21.0,4.5),(5.8,3.1,20.2,4.4),(6.2,-2.8,18.6,4.3),(-3.2,-5.5,18.0,4.2),(1.0,2.1,24.1,5.7)]
        for i,(xx,yy,zz,w) in enumerate(branches):
            mid=(xx*.52,yy*.52,zz-4.0);rod(4,(.05,.35,12.5+i*.38),mid,.85,.55,9);rod(4,mid,(xx,yy,zz),.55,.15,8)
            canopy(xx,yy,zz,w,w*.81,w*.53,88+i*11)
            if i<5:canopy(xx*.89,yy*.88,zz-2.2,w*.6,w*.65,w*.33,119+i)
    ancient_tree()
    # Ancient central sacred tree rises above a low mossy round foundation.
    # The ancient tree is a bespoke sculpted living core, not a repeated perimeter tree.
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
    # Bespoke leaf-vault structures.  Loft geometry is measured along a curved longitudinal spine; 
    # each named building supplies a different cross-section, facade orientation and roof silhouette.
    def hall(cx,cy,z,sections,halfwidths,heights,ridges,rot,roofslot,door_side,door_index,style):
        n=len(sections);ca,sa=math.cos(rot),math.sin(rot)
        def P(u,v,h):return(cx+u*ca-v*sa,cy+u*sa+v*ca,z+h)
        def row(i,k=1,h=.0):return P(sections[i],halfwidths[i]*k,h)
        # Support masonry plinth follows footprint, above actual terrain.
        for i in range(n-1):
            for side in (-1,1):
                a=row(i,side,.03);b=row(i+1,side,.03);c=row(i+1,side,.66);d=row(i,side,.66)
                if side<0:q(11,[a,b,c,d])
                else:q(11,[b,a,d,c])
        for side,i in [(-1,0),(1,n-1)]:
            low1=row(i,-1,.03);low2=row(i,1,.03);hi1=row(i,-1,.66);hi2=row(i,1,.66)
            q(11,[low2,low1,hi1,hi2] if side==-1 else [low1,low2,hi2,hi1])
        def face(p1,p2,f1,f2,slot=24,door=False,window=True):
            p1,p2,f1,f2=map(lambda p:np.asarray(p,float),(p1,p2,f1,f2))
            W=np.linalg.norm(p2[:2]-p1[:2]);edge=p2-p1;up=f1-p1
            norm=np.cross(edge,up);norm/=np.linalg.norm(norm)
            def f(u,v,o=0):return tuple((p1+u*(p2-p1))*(1-v)+(f1+u*(f2-f1))*v+norm*o)
            if door:
                # Deep dark recessed pointed arch with carved stone/wood trim; no shop interaction.
                L=.11;R=.89;shoulder=.66;peak=.93
                q(slot,[f(0,0),f(L,0),f(L,1),f(0,1)])
                q(slot,[f(R,0),f(1,0),f(1,1),f(R,1)])
                tr(slot,[f(L,shoulder),f(.5,peak),f(L,1)])
                tr(slot,[f(.5,peak),f(R,shoulder),f(R,1)])
                q(slot,[f(L,1),f(.5,peak),f(.5,1),f(L,1)])
                q(slot,[f(.5,peak),f(R,1),f(R,1),f(.5,1)])
                q(12,[f(L,0,-.045),f(R,0,-.045),f(R,shoulder,-.045),f(L,shoulder,-.045)])
                tr(12,[f(L,shoulder,-.045),f(R,shoulder,-.045),f(.5,peak,-.045)])
                for p,q_ in [((L,0),(L,shoulder)),((R,0),(R,shoulder)),((L,shoulder),(.5,peak)),((.5,peak),(R,shoulder))]:
                    rod(17,f(*p,.08),f(*q_,.08),.15,.115,7)
                mid=(p1+p2)/2;land=[f(.02,0,.05),f(.98,0,.05),f(.98,0,1.8),f(.02,0,1.8)];floor(16,land,2.1)
                # Two shallow steps, fully supported by low stone.
                p=mid+norm*.85;q_=mid+norm*1.75
                if z<1:
                    box(11,p[0],p[1],z+.015,max(2.0,W*.94),1.1,.31)
                    box(16,p[0],p[1],z+.31,max(1.9,W*.94),1.1,.30)
            else:
                q(slot,[tuple(p1),tuple(p2),tuple(f2),tuple(f1)])
                if window and W>1.3:
                    # Tall elven pointed amber window, darker native wooden recess, leaf-like mullion.
                    q(17,[f(.20,.21,.055),f(.80,.21,.055),f(.80,.72,.055),f(.20,.72,.055)])
                    tr(17,[f(.20,.72,.055),f(.80,.72,.055),f(.50,.93,.055)])
                    q(14,[f(.27,.27,.095),f(.73,.27,.095),f(.73,.69,.095),f(.27,.69,.095)])
                    tr(14,[f(.27,.69,.095),f(.73,.69,.095),f(.50,.84,.095)])
                    rod(13,f(.5,.27,.13),f(.5,.84,.13),.055,.045,5)
                    rod(13,f(.29,.55,.13),f(.71,.55,.13),.05,.05,5)
            rod(5,tuple(p1),tuple(f1),.15,.12,7)
        # Facade bays face south (or along the entry axis of rotated sanctuary).
        for i in range(n-1):
            for side in (-1,1):
                a,b=row(i,side,.66),row(i+1,side,.66);c,d=row(i,side,heights[i]),row(i+1,side,heights[i+1])
                if side<0:face(a,b,c,d,24,door_side=="side" and i==door_index,style!="open" or i%2==0)
                else:face(b,a,d,c,24,False,i%2==0)
            for side in (-1,1):
                # actual curved rib under the eave, rising at each structural bay
                p0=row(i,side,.66);p1=row(i,side,heights[i]*.60);p2=P(sections[i],halfwidths[i]*side*1.12,heights[i]-.05)
                rod(5,p0,p1,.20,.17,7);rod(17,p1,p2,.17,.12,7)
        for i,isfront in [(0,True),(n-1,False)]:
            a,b=row(i,-1,.66),row(i,1,.66);c,d=row(i,-1,heights[i]),row(i,1,heights[i])
            if isfront:face(b,a,d,c,24,door_side=="end",False)
            else:face(a,b,c,d,24,False,True)
        # Folded asymmetric leaf roof: individual structural slices, flowing spines, tapered ends.
        profiles=[-1.17,-.88,-.56,-.29,0,.29,.56,.88,1.17]
        roof=[]
        for i in range(n):
            h=heights[i];delta=ridges[i]-h;w=halfwidths[i]
            row_=[]
            for k,p in enumerate(profiles):
                ap=abs(p)/1.17
                # S-curving steep local cross section, curled eaves at outer leaf rib.
                shape=max(0,1-ap)**.69
                if ap>.80:shape-=.08*math.sin((ap-.80)/.20*math.pi)
                bow=(.19 if style=="guild" else -.13 if style=="herb" else .08)*p
                row_.append(P(sections[i],w*p,h+delta*shape+bow))
            roof.append(row_)
        for i in range(n-1):
            for k in range(len(profiles)-1):
                q(roofslot if (k<4 or style!="herb") else 7,[roof[i][k],roof[i+1][k],roof[i+1][k+1],roof[i][k+1]],[(0,0),(1,0),(1,1),(0,1)])
                # thin eave underbody only, not a floating tile.
                if k in (0,len(profiles)-2):
                    v=[roof[i][k],roof[i+1][k],roof[i+1][k+1],roof[i][k+1]]
                    q(17,[p[:2]+(p[2]-.085,) for p in v][::-1])
            for k in (0,4,8):
                rod(17,roof[i][k],roof[i+1][k],.12,.10,6)
        for i in (0,n-1):
            # gable closes into the wall and carries a pointed timber tracery pattern.
            for k in range(len(profiles)-1):
                aa,bb=roof[i][k],roof[i][k+1];a0=P(sections[i],halfwidths[i]*profiles[k],heights[i]-.045);b0=P(sections[i],halfwidths[i]*profiles[k+1],heights[i]-.045)
                q(24,[aa,bb,b0,a0] if i==0 else [bb,aa,a0,b0])
            for k in range(8):rod(17,roof[i][k],roof[i][k+1],.135,.115,7)
            if style=="sanctuary":
                low=P(sections[i]-(.055 if i==0 else -.055),0,heights[i]);peak=P(sections[i]-(.06 if i==0 else -.06),0,ridges[i]-.2)
                rod(13,low,peak,.12,.065,6)
                for sig in [-1,1]:rod(13,P(sections[i]-(.07 if i==0 else -.07),sig*.67,heights[i]+.20),peak,.065,.045,6)
        for i in range(n):
            if i in (0,n-1) or i%2==0:
                for k in range(8):rod(17,roof[i][k],roof[i][k+1],.09,.075,5)
        # organic pointed finials rather than generic chimney/polygon cap.
        for i in (0,n-1):
            p=np.array(roof[i][4]);up=p+np.array([ca*(1 if i==n-1 else -1)*.6,sa*(1 if i==n-1 else -1)*.6,1.0 if style=="sanctuary" else .55]);rod(13,tuple(p),tuple(up),.13,.025,6)
        return roof
    # Separate hall profiles: sweeping long archery guild, open leaf apothecary wing, monumental sanctuary nave.
    hall(-27,7,.37,[-9,-6.5,-3.2,.1,3.9,7.0,9],[3.6,5.1,5.45,5.8,5.3,4.4,2.2],[5.1,5.8,6.0,6.3,5.8,5.2,5.0],[9.9,9.5,11.5,12.5,10.8,8.6,8.8],0,6,"side",3,"guild")
    # The guild's extended open target pavilion, roof over a genuine timber colonnade.
    hall(-31,14,.39,[-4.2,-1.4,2.0,4.4],[2.35,3.2,2.9,1.9],[4.6,5.0,5.35,4.8],[7.2,8.5,8.0,6.8],-.12,7,"side",1,"open")
    hall(28,7,.34,[-8.6,-5.0,-1.5,2.6,6.0,8.2],[2.1,3.8,5.5,5.0,3.7,2.4],[4.9,5.1,6.2,6.6,6.2,5.6],[8.4,9.2,10.8,12.0,11.9,10.6],0,7,"side",2,"herb")
    # Apothecary's tilted annex follows the living branch rather than copying the guild.
    hall(32,14,.35,[-4.6,-1.7,2.0,4.0],[2.2,3.0,3.8,1.8],[3.7,4.9,5.8,5.4],[6.5,8.6,9.4,7.6],.32,6,"side",1,"herb")
    # Sanctuary: stone podium contiguous with the raised gallery, two sweeping wings and towering leaf nave.
    for xx,yy,rx,ry in [(0,28,9.6,8.6),(-9.5,29.5,5.0,5.4),(10,29.7,5.0,5.4)]:
        aa=ring(xx,yy,.20,rx*1.04,ry*1.04,16,.196,.055);bb=ring(xx,yy,2.48,rx,ry,16,.196,.055);shell(11,aa,bb,1,1.7);disk(11,bb,(xx,yy,2.48))
    hall(0,28,2.48,[-6.5,-3.6,0,3.2,6.4],[3.8,6.3,6.7,5.7,3.6],[6.3,7.8,8.1,7.4,6.7],[12.9,14.9,15.6,14.1,13.0],math.pi/2,6,"end",0,"sanctuary")
    hall(-9,29,2.48,[-5.0,-2.2,.6,3.5,5.3],[2.1,3.6,4.1,3.4,1.6],[5.2,5.6,6.4,5.6,5.0],[8.1,9.2,10.6,10.0,8.7],.18,7,"side",1,"wing")
    hall(9,29,2.48,[-4.9,-2.3,.4,3.7,5.1],[2.0,3.1,3.9,3.8,1.8],[5.0,5.9,6.1,5.8,4.6],[8.0,9.7,10.9,9.4,7.4],-.32,7,"side",2,"wing")
    # Living tree trunks are literally integrated into both guild and herbalist flanks.
    # Structure rests on a continuous organic column with its own raised balcony and branches rising above the roof.
    def living_column(x,y,base,ht,lean,seed):
        lo=ring(x,y,base,1.85,1.55,10,.2,.14);md=ring(x+lean*.25,y+.3,base+4.4,1.07,.94,10,.43,.12);hi=ring(x+lean*.80,y+.9,base+ht*.78,.64,.58,10,.58,.14);up=ring(x+lean,y+1.1,base+ht,.24,.28,10,.65,.10)
        for l,u in [(lo,md),(md,hi),(hi,up)]:shell(4,l,u,1,2)
        for i in range(5):
            ang=i*math.tau/5+.1;fx=x+math.cos(ang)*2.35;fy=y+math.sin(ang)*2.35;at=ground(fx,fy);end=(fx,fy,(at[0] if at else base)+.02)
            rod(15,(x+math.cos(ang)*.95,y+math.sin(ang)*.95,base+1.6),end,.48,.06,7)
        for i in range(4):
            ang=i*math.tau/4+.25;xx=x+lean*.7+math.cos(ang)*2.9;yy=y+1+math.sin(ang)*2.55;hh=base+ht*.78+(i%3)*.45
            rod(4,(x+lean*.4,y+.5,base+ht*.45),(xx,yy,hh),.43,.13,7);canopy(xx,yy,hh,3.3,3.1,2.1,seed+i)
        canopy(x+lean,y+1.1,base+ht,4.1,3.8,2.5,seed+6)
    living_column(-34,11,.34,15.5,-1.4,232)
    living_column(34,12,.31,15.0,1.6,253)
    living_column(-10,33,.25,19,-1.8,274)
    living_column(10.8,34,.25,18.5,1.6,290)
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
    bridge((-8,20,3.15),(0,20,3.15),3.2,False)
    bridge((0,20,3.15),(9,20,3.15),3.2,False)
    # South rail faces the lower plaza; north side remains open into supported sanctuary landings.
    for xx in range(-8,9):
        rod(5,(xx,18.4,3.15),(xx,18.4,4.35),.105,.105,5)
        rod(17,(xx,18.4,4.35),(xx+1,18.4,4.35),.105,.105,5)
    bridge((9,20,3.15),(15,15,3.15),3.2)
    bridge((15,15,3.15),(18,7,2.7),3.2)
    bridge((18,7,2.7),(17,-3,.32),3.2)
    # Solid connector landings visually unite the north temple podium with its raised main gallery.
    bridge((-5.5,20,3.15),(-5.5,23,3.15),3.8,False)
    bridge((0,20,3.15),(0,22.0,3.15),4.6,False)
    bridge((-8,20,3.15),(-10,24,3.15),3.2,False)
    bridge((8,20,3.15),(10,24,3.15),3.2,False)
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
    passage(-30.0,11.7,.25,5.8,2.7)
    passage(30.8,11.7,.25,5.0,2.7)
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
    # Native water surface stays in slot 31; underwater teal stone material and grounded shore rocks.
    for i in range(70,91,3):
        for j in (5,9):
            p=vertex(j,i);hit=ground(p[0],p[1])
            if hit and hit[0]>water+.45 and hit[1] in (0,3,19,21):
                boulder(p[0],p[1],hit[0]-.04,.75+(i%3)*.12,.61,.40+(i%2)*.27,18)
    # Leaf pads are decorative surface rosettes, not usable objects; placed only inside the actual water basin.
    for i,j in [(75,7),(78,7),(80,7),(82,7),(85,7),(77,6),(83,6)]:
        p=vertex(j,i);hit=ground(p[0],p[1])
        if not hit or hit[0]>water-.18:continue
        xx,yy=p[:2];zz=water+.055;rad=.43+(i%3)*.10
        rr=ring(xx,yy,zz,rad,rad*.86,9,.14)
        for k in range(8):floor(26,[rr[k],rr[k+1],(xx,yy,zz+.018)],1.6)
        if i%2:disk(23,ring(xx,yy,zz+.06,.19,.17,6),(xx,yy,zz+.14),1.1)
    # Ground trees in perimeter, intentionally outside road radial intersections, avoid building footprints.
    for i in range(0,N,4):
        if min(i,N-i)<5:continue
        a=theta(i);rr=49.2+(i%3)*.7;x=math.cos(a)*rr;y=math.sin(a)*rr*.92
        tree(x,y,.83,11.4+(i%5)*.95,4.4+(i%3)*.7,100+i)
    for i in range(4,N-3,8):
        a=theta(i);rr=42.8+(i%3)*.65;x=math.cos(a)*rr;y=math.sin(a)*rr*.92
        tree(x,y,.83,8.7+(i%4)*1.1,4.0+(i%3)*.45,701+i)
    for x,y,h,w in [(-37,-11,9,4.2),(-30,-11,12,4.5),(-37,20,10,4.5),(35,-12,10,4.7),(37,19,9,4.9),(14,33,10,4.5),(-11,37,11,4),(-18,35,10,4.5),(-14,-31,8,4.3)]:
        # keep left shore natural; trees on grass only
        tree(x,y,.28,h,w,int(abs(x*17+y*23)))
    for i in range(110):
        a=rng.uniform(0,math.tau);rad=rng.uniform(15.8,48);x=math.cos(a)*rad;y=math.sin(a)*rad*.92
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
    assert r.triangles()<62500 and len(r.verts)<60000
    return r

if __name__=="__main__":
    import argparse
    from pathlib import Path
    from sfpipe import srf
    p=argparse.ArgumentParser();p.add_argument("template",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    assert a.template.resolve()!=a.output.resolve()
    room=srf.decode(a.template.read_bytes(),str(a.template));a.output.write_bytes(srf.encode(create_grove(room,srf)))
