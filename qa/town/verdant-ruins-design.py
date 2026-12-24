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

def create_jungle(r,srf):
    r=copy.deepcopy(r);r.title=b'The Verdant Ruins'.ljust(32,b'\0');r.head=bytes([255,0,124,0,0,0,0,0]);r.verts=np.zeros((0,3),int);r.uvs=np.zeros((0,2),int);r.tris=[np.zeros((0,3,2),int) for _ in range(32)];r.walls=[];r.groups=[[]];r.minimap=np.zeros((0,3),int);r.bridges=(255,b'')
    names=['ELRGRASS','ELRPATH','ELRPAVE','ELRSTONE','ELRMOSS','ELRROCK','ELRCAP','ELRDARK','ELRBARK','ELRROOT','ELRLEAF','ELRLEAF2','ELRLEAF3','ELRVINE','ELRFLOW','ELRGLYPH','ELRJADE','ELRSAND','ELRPOND','ELRWOOD','ELRGOLD','ELRSOIL','ELRSTAIR','ELRLEAF4','ELRBLACK','ELRBRICK','ELRWALL','ELRSTN2','ELRBLEND','ELRDECK','WATER','WATER']
    r.names=[n.encode().ljust(8,b'\0') for n in names];r.flags=[5,5,5,0,0,0,0,0,0,0,34,34,34,35,35,0,34,5,5,0,0,5,0,35,1,0,0,0,5,5,3,7]
    B=Edit(r);rng=random.Random(273);species_counts=[0]*5
    def q(s,p,uv=None,double=False):B.quad(s,p,uv,double)
    def tr(s,p,uv=None):B.tri(s,p,uv or [(0,0),(1,0),(.5,1)])
    def floor(s,p,scale=3.4):
        if np.cross(np.asarray(p[1])-p[0],np.asarray(p[2])-p[0])[2]<0:p=p[::-1]
        uv=[(a[0]/scale,a[1]/scale) for a in p]
        if len(p)==3:tr(s,p,uv)
        else:q(s,p,uv)
    def ring(x,y,z,rx,ry,n=10,phase=0,rough=0):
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
        e,f,g,k=[(p[0],p[1],z+h) for p in [a,b,c,d]]
        for p in [(a,b,f,e),(b,c,g,f),(c,d,k,g),(d,a,e,k)]:q(s,p)
        floor(s if top is None else top,[e,f,g,k],2.8)
    def boulder(x,y,z,rx,ry,h,slot=5):
        a=ring(x,y,z,rx*.86,ry*.84,7,.2,.12);b=ring(x+.12,y,z+h*.46,rx,ry,7,.2,.14);c=ring(x-.12,y+.13,z+h,rx*.48,ry*.53,7,.2,.1)
        shell(slot,a,b);shell(slot,b,c);disk(slot,c,(x,y,z+h+.07),2.5)
    # New irregular jungle basin, not a circular plaza. River goes through the full valley and is crossed by the ancient way.
    NX=28;xs=np.linspace(-59,59,NX+1);NY=17
    def river(x):return -18.5+3.3*math.sin(x/16)+1.55*math.cos(x/9)
    def w(x):return 1.0+.20*math.sin(x/12+.3)+.10*math.cos(x/7)
    def rowys(x):
        c=river(x);ww=w(x)
        return [-54,-47,-41,min(-32,c-12*ww),c-9*ww,c-5.5*ww,c-3.5*ww,c,c+3.7*ww,c+6.0*ww,min(-4.5,c+10*ww),-1,7.5,18,29,39,49,55]
    def hterrain(x,y,j):
        c=river(x)
        if j in (6,7,8):return -2.6-(j==7)*.83+.18*math.sin(x/6)
        if j in (5,9):return -.25+.1*math.cos(x*.13)
        if j in (4,10):return .38+.18*math.sin(x*.19)
        if j<4:
            z=.25+.20*math.sin(x/12)+.12*math.cos(y/6)
            # South entrance is level; rugged forest shoulders rise toward the map boundary.
            edge=max(0,(abs(x+4)-39)/20)*3.8+max(0,(-y-44)/12)*2.1
            if abs(x+6)<7:edge*=.14
            return z+edge
        # The city reuses natural higher and lower terraces rather than an artificial round plaza.
        z=1.00+max(0,(y-2)/37)*3.30+.55*math.sin(x/13+y/20)
        if -18<x<7 and -2<y<12:z=1.12+.09*math.sin(x*.13)
        edge=max(0,(abs(x)-43)/15)*4.0+max(0,(y-40)/16)*3.2
        return z+edge
    def vert(i,j):
        x=float(xs[i]);y=rowys(x)[j]
        if i in (0,NX):
            x+= (1 if i==NX else -1)*(.9+2.2*math.sin(j*1.55)+.8*math.cos(j*.8))
        if j in (0,NY):
            y+= (1 if j==NY else -1)*(1.2+2.2*math.sin(i*.73)+.8*math.cos(i*1.4))
        return (x,y,hterrain(x,y,j))
    points=[[vert(i,j) for i in range(NX+1)] for j in range(NY+1)]
    terrain=[]
    for j in range(NY):
      for i in range(NX):
        p=[points[j][i],points[j][i+1],points[j+1][i+1],points[j+1][i]]
        x=sum(a[0] for a in p)/4;y=sum(a[1] for a in p)/4
        if j in (6,7):s=18
        elif j in (5,8):s=17
        elif j in (4,9):s=17 if abs(x+6)>4.5 else 1
        elif j<4:
            axis=-6+1.8*math.sin((y+42)/10)
            s=1 if abs(x-axis)<4.1 else 0
            if abs(x-axis)<2.1 and j>=2:s=2
        else:
            # direct ancient causeway, lower court and readable branching paths.
            axis=-6+1.4*math.sin((y+12)/12)
            if -18<x<7 and -2<y<11:s=2
            elif abs(x-axis)<3.4 and y<17:s=2
            elif -5<y<5 and -41<x<36:s=1
            elif 15<y<23 and -35<x<39:s=1
            elif abs(x+30)<3.7 and -1<y<27:s=1
            elif abs(x-28)<4.0 and -2<y<39:s=1
            elif y>31 and abs(x-(28-.68*(y-31)))<4.6:s=2
            else:s=0
        # Surface triangulated explicitly so water banks, stone/dirt path and jungle have disjoint faces.
        floor(s,p,3.5 if s!=2 else 5.3)
        terrain.append((j,i,s))
    # exact terrain query before props/architecture to seat every stone/tree root.
    gt=[];gs=[]
    for s in (0,1,2,17,18):
        for tri in B.t[s]:
            gt.append([[c/256 for c in B.v[v]] for v,u in tri]);gs.append(s)
    gt=np.array(gt,float);gs=np.array(gs,int);ga=gt[:,0];gu=gt[:,1,:2]-ga[:,:2];gv=gt[:,2,:2]-ga[:,:2];gd=gu[:,0]*gv[:,1]-gu[:,1]*gv[:,0]
    def ground(x,y):
        e=np.array([x,y])-ga[:,:2]
        with np.errstate(invalid='ignore',divide='ignore'):
            b=(e[:,0]*gv[:,1]-e[:,1]*gv[:,0])/gd;c=(gu[:,0]*e[:,1]-gu[:,1]*e[:,0])/gd
        ok=(b>=-1e-7)&(c>=-1e-7)&(b+c<=1.0000001)&(abs(gd)>1e-8);ii=np.flatnonzero(ok)
        if not len(ii):return None
        k=ii[0];return float(ga[k,2]+b[k]*(gt[k,1,2]-ga[k,2])+c[k]*(gt[k,2,2]-ga[k,2])),int(gs[k])
    def clear_grass(x,y,rad,allow_sand=False):
        for a in [None]+[i*math.tau/16 for i in range(16)]:
            h=ground(x if a is None else x+rad*math.cos(a),y if a is None else y+rad*math.sin(a))
            if h is None or h[1] not in ((0,17) if allow_sand else (0,)) or h[0]<-.5:return False
        return True
    organic=organic_ground(B,(0,1,2,17,18),{0:3.5,1:3.5,2:5.3,17:3.5,18:3.5},{1},{2},{5},{18})
    water=r.water['level']
    for j in range(5,9):
      for i in range(NX):
        p=[points[j][i],points[j][i+1],points[j+1][i+1],points[j+1][i]]
        floor(31,[(a[0],a[1],water) for a in p],5.0)
    # Perimeter boundary naturally blends into stone ridges and forest, no fabricated campaign doorway.
    outer=[points[0][i] for i in range(NX+1)]+[points[j][NX] for j in range(1,NY+1)]+[points[NY][i] for i in range(NX-1,-1,-1)]+[points[j][0] for j in range(NY-1,0,-1)]
    r.walls=[(B.vi(p),2) for p in outer]
    for i,a in enumerate(outer):
        b=outer[(i+1)%len(outer)];x=(a[0]+b[0])/2;y=(a[1]+b[1])/2
        if (y<-50 and abs(x+6)<7) or (y>50 and abs(x-13)<7) or (abs(x)>56 and abs(y-river(x))<9):continue
        aa=(a[0]*1.014,a[1]*1.014,a[2]+.6+.7*math.sin(i*1.7));bb=(b[0]*1.014,b[1]*1.014,b[2]+.6+.7*math.sin((i+1)*1.7))
        q(5,[b,a,aa,bb])
    r.minimap=np.array([[B.vi((0,0,1.0)),B.vi(outer[i]),B.vi(outer[(i+1)%len(outer)])] for i in range(len(outer))],int)
    # Ancient bridge spans the actual river; ends follow real terrain; no obstructing midspan pillar.
    bx=-6.0;bc=river(bx);ys=[bc-8.8+i*17.5/16 for i in range(17)]
    left=ground(bx,ys[0])[0];right=ground(bx,ys[-1])[0];wid=6.6
    def bridge_z(i):return left+(right-left)*i/16+.45+1.52*math.sin(math.pi*i/16)
    for i in range(16):
        a,b=ys[i],ys[i+1];z0,z1=bridge_z(i),bridge_z(i+1)
        floor(22,[(bx-wid/2,a,z0),(bx+wid/2,a,z0),(bx+wid/2,b,z1),(bx-wid/2,b,z1)],2.5)
        # Curved stone arch depth and visible block seams on both banks.
        under0=z0-.56-.80*(1-math.sin(math.pi*i/16));under1=z1-.56-.80*(1-math.sin(math.pi*(i+1)/16))
        for side in [-1,1]:
            xx=bx+side*wid/2
            q(3,[(xx,a,under0),(xx,b,under1),(xx,b,z1),(xx,a,z0)] if side==1 else [(xx,b,under1),(xx,a,under0),(xx,a,z0),(xx,b,z1)])
            floor(6,[(xx-side*.37,a,z0+.07),(xx+side*.18,a,z0+.07),(xx+side*.18,b,z1+.07),(xx-side*.37,b,z1+.07)],2.0)
            if i%4==0:box(4,xx-side*.16,a,z0+.06,.55,.57,.67,6)
    for yy in [ys[0]+.4,ys[-1]-.4]:
        zz=ground(bx,yy)[0]
        box(3,bx,yy,zz-.1,wid+1.2,1.8,.70,22)
    # Clipped-corner earthwork platforms with soil-seated foundations and varied ancient blocks.
    def rectpoly(x,y,dx,dy,c=.9,skew=0):
        return [(x-dx/2+c,y-dy/2),(x+dx/2-c,y-dy/2),(x+dx/2,y-dy/2+c),(x+dx/2+skew,y+dy/2-c),(x+dx/2-c+skew,y+dy/2),(x-dx/2+c+skew,y+dy/2),(x-dx/2+skew,y+dy/2-c),(x-dx/2,y-dy/2+c)]
    def terrace(poly,z0,z1,side=3,top=2,base_ground=False):
        low=[]
        for x,y in poly:
            h=ground(x,y);low.append((x,y,min(z0,h[0]-.13) if h and base_ground else z0))
        high=[(x,y,z1) for x,y in poly]
        for i in range(len(poly)):
            j=(i+1)%len(poly);slot=side if i%4 else 4
            L=math.hypot(poly[j][0]-poly[i][0],poly[j][1]-poly[i][1])
            q(slot,[low[i],low[j],high[j],high[i]],[(0,0),(L/3.3,0),(L/3.3,max(.30,(z1-z0)/2)),(0,max(.30,(z1-z0)/2))])
        cx=sum(p[0] for p in high)/len(high);cy=sum(p[1] for p in high)/len(high);disk(top,high,(cx,cy,z1),4.6)
        return high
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
    def steps(x,y1,y2,z1,z2,width,n=7,side=3):
        masonry_stair((x,y1),(x,y2),z1,z2,width,n,22,4,side)
    def side_steps(x1,x2,y,z1,z2,width,n=7):
        masonry_stair((x1,y),(x2,y),z1,z2,width,n,22,4,3)
    # Massive central ruin, preserved stair courts and living tree shrine on top; court at south is not obstructed.
    p0=rectpoly(-6.5,13.0,21.8,15.2,1.85,-1.5);terrace(p0,1.0,3.0,3,2,True)
    p1=rectpoly(-6.5,14.0,16.4,12.1,1.50,-.9);terrace(p1,3.0,5.05,4,2)
    p2=rectpoly(-7.1,15.25,11.9,9.0,1.2,.65);terrace(p2,5.05,7.15,3,6)
    steps(-6.5,.5,5.45,1.04,3.0,7.0,7)
    steps(-6.5,5.45,8.0,3.0,5.05,5.7,6)
    steps(-6.5,8.0,10.75,5.05,7.15,4.5,6)
    # Broader stair cheek stones and continuous ancient side terraces, carved into the earthwork.
    for sg in [-1,1]:
        xx=-6.5+sg*4.25
        for i in range(5):
            yy=.65+i*.96;zz=1.04+i*.36;box(3,xx,yy,1.02,.72,.90,zz-1.02+.53,6)
        xx=-6.5+sg*3.33
        for i in range(4):
            yy=5.60+i*.66;zz=3.0+i*.47;box(4,xx,yy,3.0,.62,.67,zz-3.0+.46,6)
    # A secondary preserved earthwork along the shrine's western shoulder; shared masonry and terrace, not a separate house.
    terrace(rectpoly(-15.1,18.55,9.0,7.8,1.0,-.45),1.55,3.15,3,2,True)
    terrace(rectpoly(-17.0,20.05,6.3,5.3,.7),3.15,4.78,4,6)
    box(6,-16.4,17.6,3.15,4.4,.68,.53,4)
    # Weathered stepped decorative pilasters, not a rectangular slab; side platforms reveal earlier ruin layers.
    for xx,yy in [(-17.2,10.5),(4.0,12.1),(-15.3,19.2),(1.4,20.7)]:
        h=ground(xx,yy)[0];terrace(rectpoly(xx,yy,3.2,4.2,.48,.25),h-.08,3.6,4,6,True)
        box(6,xx,yy,3.6,2.25,3.15,.48,4)
    # Vegetation grows atop exposed older tiers, not on the actual stair line.
    for x,y,z,rx,ry,h in [(-15.5,17.5,3.0,.85,.65,.55),(2.0,17.8,3.0,.75,.65,.50),(-11.9,18.5,5.05,.85,.60,.45),(-1.5,17.4,5.05,.85,.75,.48)]:
        boulder(x,y,z,rx,ry,h,4)
    # Freestanding Druid leaf-stone memorials frame the court and make its gathering role readable.
    for xx,yy in [(-15.35,-.4),(2.35,-.4)]:
        gz=ground(xx,yy)[0]
        terrace(rectpoly(xx,yy,2.8,2.7,.48),gz-.04,gz+.43,4,6,True)
        box(3,xx,yy,gz+.43,1.5,1.30,2.05,6)
        box(6,xx,yy,gz+2.48,1.95,1.65,.34,4)
    # A line of carved sandstone reliefs set in the front face, separated by seams.
    def relief(x,y,z,dx,h,motif):
        # south-facing facade: a recessed dark surround and raised stone/green motif geometry.
        q(7,[(x-dx/2,y-.025,z),(x+dx/2,y-.025,z),(x+dx/2,y-.025,z+h),(x-dx/2,y-.025,z+h)])
        q(15,[(x-dx*.42,y-.065,z+.10),(x+dx*.42,y-.065,z+.10),(x+dx*.42,y-.065,z+h-.10),(x-dx*.42,y-.065,z+h-.10)])
        if motif==0:
            # sculpted leaf emblem cut into a stone plaque
            c=(x,y-.13,z+h*.5);a=(x,y-.13,z+h*.88);b=(x+dx*.26,y-.13,z+h*.57);d=(x,y-.13,z+h*.14);e=(x-dx*.26,y-.13,z+h*.52)
            for tri in [(a,b,c),(b,d,c),(d,e,c),(e,a,c)]:tr(16,tri)
            rod(20,(x,y-.16,z+h*.16),(x,y-.16,z+h*.86),.045,.045,5)
        else:
            for k in range(5):
                a=k*math.tau/5;xx=x+math.cos(a)*dx*.22;zz=z+h*.51+math.sin(a)*h*.29
                box(16,xx,y-.12,zz-.08,.12,.08,.16)
    for xx in [-14.7,-11.9,-1.4,1.7]:
        relief(xx,5.43,1.36,1.8,1.13,int(xx)%2)
    # Ancient partially roofless ruin buildings with thick masonry, deep black arch and believable interiors.
    def arch_face(cx,y,z,width,height,wall_width,wall_top,slot=3):
        # Front faces face south; dark recess is behind jambs, never a billboard blocking the wall.
        L=cx-wall_width/2;R=cx+wall_width/2;left=cx-width/2;right=cx+width/2;spring=z+height*.67;peak=z+height;
        def wf(x0,x1,z0,z1,s=slot):q(s,[(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1)],[(0,0),((x1-x0)/3,0),((x1-x0)/3,(z1-z0)/2),(0,(z1-z0)/2)])
        wf(L,left,z,wall_top);wf(right,R,z,wall_top)
        v=[(left,y,spring),(cx-width*.34,y,spring+height*.20),(cx,y,peak),(cx+width*.34,y,spring+height*.20),(right,y,spring)]
        for i in range(4):
            a,b=v[i],v[i+1];q(slot,[a,b,(b[0],y,wall_top),(a[0],y,wall_top)])
            # Carved keystone band with real thickness.
            u=np.asarray(a);w_=np.asarray(b);delta=(u+w_)*.5-np.array([cx,y,spring]);delta[1]=0;norm=np.linalg.norm(delta)
            out=delta/(norm or 1)*.24
            q(6,[tuple(u+[0,-.10,0]),tuple(w_+[0,-.10,0]),tuple(w_+out+[0,-.10,0]),tuple(u+out+[0,-.10,0])])
        for side in [-1,1]:
            xx=cx+side*width/2;box(6,xx-side*.12,y+.10,z,.36,.62,spring-z,4)
            face=[(xx,y,z),(xx,y+1.35,z),(xx,y+1.35,spring),(xx,y,spring)]
            q(7,face if side<0 else face[::-1],[(0,0),(.45,0),(.45,(spring-z)/2.5),(0,(spring-z)/2.5)])
        q(24,[(left,y+1.35,z),(right,y+1.35,z),(right,y+1.35,spring),(left,y+1.35,spring)])
        for i in range(4):tr(24,[(v[i][0],y+1.35,v[i][2]),(v[i+1][0],y+1.35,v[i+1][2]),(cx,y+1.35,spring)])
        floor(22,[(left,y,z),(right,y,z),(right,y+1.35,z),(left,y+1.35,z)],2.6)
    def carved_pier(x,y,z,w,h,depth=1.0,style=0):
        # Individual stepped cut-stone buttress with weathered cap, in front of actual wall; does not occupy the doorway.
        box(4,x,y,z,w*1.30,depth*1.24,.42,6)
        box(3,x,y,z+.42,w,depth,h-.86,3)
        box(6,x,y,z+h-.44,w*1.17,depth*1.12,.40,4)
        for k in range(3):
            zz=z+.62+(h-1.5)*(k+1)/4
            box(6,x,y-depth*.44,zz,w*.95,.15,.14,6)
        if style:
            relief(x,y-depth*.51,z+h*.36,w*.62,h*.33,style%2)
    def cornice(cx,cy,z,dx,dy,s=6,thick=.24):
        # Continuous projecting bands, broken into large real stone courses.
        for sg in [-1,1]:
            box(s,cx,cy+sg*dy/2,z,dx+.42,.48,thick,4)
            box(s,cx+sg*dx/2,cy,z,.42,dy,thick,4)
    def ruin_building(cx,cy,z,dx,dy,h,door=5.0,wing=False,style=0):
        # Full solid plinth and ancient main mass; front arch, surviving side walls/roof levels.
        p=rectpoly(cx,cy,dx+1.0,dy+1.0,.7,.25);terrace(p,z-.9,z,4,22,True)
        yf=cy-dy/2;xr=cx+dx/2;xl=cx-dx/2;yn=cy+dy/2;top=z+h
        arch_face(cx,yf,z,door,min(h-.42,max(5.75,h*.87)),dx,top,3)
        # Battered stone rear/side volumes with broad weathered block courses and irregular masonry tone.
        # The lower facade remains vertical around its recessed doorway; flanks step inward above a solid plinth.
        outlines=[((xr,yf),(xr,yn)),((xr,yn),(xl,yn)),((xl,yn),(xl,yf))]
        for k,(a,b) in enumerate(outlines):
            a=np.asarray(a,float);b=np.asarray(b,float);n=max(3,int(np.linalg.norm(b-a)/2.3));dxy=b-a
            for m in range(n):
                p=a+dxy*m/n;qq=a+dxy*(m+1)/n
                levels=[0,h*.22,h*.49,h*.77,h]
                for k2 in range(4):
                    h0,h1=levels[k2],levels[k2+1]
                    # Alternating larger courses of ash/ochre sandstone; moss concentrated down low and at corners.
                    slot=4 if (k2==0 and (m+k)%3!=1) or ((m*7+k2*3+k)%8==0) else 3
                    q(slot,[tuple(p)+(z+h0,),tuple(qq)+(z+h0,),tuple(qq)+(z+h1,),tuple(p)+(z+h1,)],[(0,0),(np.linalg.norm(qq-p)/2.6,0),(np.linalg.norm(qq-p)/2.6,(h1-h0)/1.9),(0,(h1-h0)/1.9)])
            # shallow stone projection at two heights, following the remaining continuous side walls.
        # Lower course trim never crosses the dark doorway threshold.
        box(4,cx,cy+dy/2,z+.65,dx+.42,.48,.22,6)
        for sg in [-1,1]:
            box(4,cx+sg*dx/2,cy,z+.65,.42,dy,.22,6)
            span=max(.32,(dx-door)/2-.16)
            box(4,cx+sg*(door/2+span/2+.08),yf,z+.65,span,.48,.22,6)
        cornice(cx,cy,top-.38,dx+.12,dy+.1,6,.25)
        roof=rectpoly(cx,cy,dx+.85,dy+.85,.62);terrace(roof,top-.13,top+.28,6,4)
        # Secondary staggered stone upper ruin, four nonmatching silhouettes.
        if style==0:
            pp=rectpoly(cx+.7,cy+.9,dx*.77,dy*.71,.9,.25);terrace(pp,top+.28,top+1.45,3,4)
            cornice(cx+.7,cy+.9,top+1.10,dx*.76,dy*.70,6,.19)
            pp=rectpoly(cx+1.1,cy+1.0,dx*.50,dy*.48,.72,.12);terrace(pp,top+1.45,top+2.63,4,6)
            pp=rectpoly(cx+1.4,cy+1.2,dx*.32,dy*.30,.42,.1);terrace(pp,top+2.63,top+3.32,3,4)
            # Two carved stone crowns retain the irregular, reinhabited ancient profile.
            for sg in [-1,1]:box(6,cx+sg*dx*.22,cy+dy*.18,top+1.45,1.15,1.0,.87,4)
        elif style==1:
            pp=rectpoly(cx-dx*.24,cy+dy*.13,dx*.48,dy*.63,.72);terrace(pp,top+.28,top+2.2,3,6)
            cornice(cx-dx*.24,cy+dy*.13,top+1.82,dx*.46,dy*.60,6,.24)
            pp=rectpoly(cx-dx*.23,cy+dy*.15,dx*.36,dy*.47,.55);terrace(pp,top+2.2,top+4.15,4,6)
            # Ruined upper chamber intentionally retains three unequal wall fragments, not a solid cubic topper.
            bx=cx-dx*.23;by=cy+dy*.15
            box(3,bx-dx*.12,by,top+4.15,.80,dy*.39,1.7,6);box(3,bx+dx*.12,by+.5,top+4.15,.80,dy*.26,1.05,6);box(4,bx,by+dy*.18,top+4.15,dx*.22,.7,1.3,6)
        elif style==2:
            pp=rectpoly(cx+dx*.19,cy+dy*.11,dx*.59,dy*.69,.9,-.12);terrace(pp,top+.28,top+1.45,3,6)
            pp=rectpoly(cx+dx*.24,cy+dy*.15,dx*.41,dy*.48,.58,-.12);terrace(pp,top+1.45,top+2.80,4,6)
            cornice(cx+dx*.19,cy+dy*.11,top+1.19,dx*.56,dy*.64,6,.22)
            # staggered partial surviving upper wall, adds recognisable silhouette
            box(3,cx+dx*.33,cy+dy*.24,top+2.80,dx*.22,.75,1.6,6)
            box(4,cx+dx*.16,cy+dy*.32,top+2.80,.76,dy*.18,1.0,6)
        elif style==4:
            # Sacred temple itself has a tall recessed stepped central crown and two lateral ruin towers.
            pp=rectpoly(cx,cy+.35,dx*.80,dy*.69,.9);terrace(pp,top+.28,top+1.75,3,6)
            pp=rectpoly(cx,cy+.75,dx*.55,dy*.50,.65);terrace(pp,top+1.75,top+3.65,4,6)
            pp=rectpoly(cx,cy+.84,dx*.34,dy*.34,.43);terrace(pp,top+3.65,top+5.2,3,6)
            cornice(cx,cy+.75,top+3.35,dx*.54,dy*.48,6,.23)
            for sg in [-1,1]:
                box(3,cx+sg*dx*.30,cy+.18,top+1.75,1.6,dy*.28,1.80+(sg>0)*.65,6)
        else:
            pp=rectpoly(cx,cy+.9,dx*.80,dy*.36,.55);terrace(pp,top+.28,top+1.50,3,6)
            box(4,cx-dx*.25,cy+.95,top+1.50,dx*.28,.78,.85,6)
            box(3,cx+dx*.18,cy+.78,top+1.50,dx*.26,.78,1.15,6)
        # Deep carved stone pilasters with projecting block capitals and horizontal lintel trim.
        for sg in [-1,1]:
            xx=cx+sg*(dx*.43);carved_pier(xx,yf-.30,z,.83 if wing else 1.12,h+.05,1.35,style+1)
            if dx>11:
                xx=cx+sg*(door*.5+.36);carved_pier(xx,yf-.27,z,.78,h*.88,1.05,style+1)
        # Large visible relief panel above the doorway (never narrows the actual arch opening).
        doorh=min(h-.42,max(5.75,h*.87));zz=z+doorh+.10
        if top-zz>.24:relief(cx,yf-.055,zz,door*.76,top-zz-.09,0)
        cornice(cx,cy,top+.19,dx+.70,dy+.7,6,.18)
        # tactile lintel decoration on the real stone facade.
        for sign in [-1,1]:
            px=cx+sign*(door/2+.88);relief(px,yf,z+h*.22,1.12,h*.34,0 if style!=1 else 1)
        return (cx,yf,z)
    # West market: two connected volumes, open south thresholds, remains of a large stepped wall.
    ruin_building(-31.4,4.3,2.10,13.6,9.4,7.0,5.0,False,0)
    ruin_building(-40.3,8.3,2.65,7.7,8.0,7.15,3.8,True,2)
    terrace(rectpoly(-35,4.7,19.1,11.4,1.1,.3),1.2,1.64,4,2,True)
    steps(-31.4,-4.4,-.55,ground(-31.4,-4.4)[0],2.10,5.4,4)
    # Western raised archery precinct, connected ruins and an open target court.
    terrace(rectpoly(-31.7,24,22.2,14.4,1.2,-.7),2.15,4.0,3,2,True)
    ruin_building(-32.5,26.0,4.0,15.8,9.2,7.6,5.4,False,1)
    steps(-31.8,14.3,16.8,ground(-31.8,14.3)[0],4.0,6.3,6)
    # West ruined passage between levels, low wall, actual visible broad stairs.
    side_steps(-22.1,-17.0,21.6,4.0,3.2,4.0,6)
    # The east market reoccupies a different older temple wing; broad market courtyard, different height and roof silhouette.
    terrace(rectpoly(24.7,6.1,19.0,12.5,1.55,.65),1.1,2.35,4,2,True)
    ruin_building(25.8,7.2,2.35,12.6,8.8,7.0,5.2,False,2)
    ruin_building(34.7,12.0,3.0,7.0,8.4,7.2,3.9,True,3)
    steps(25.9,-4.4,-.25,ground(25.9,-4.4)[0],2.35,5.6,5)
    # Northeast druid sanctuary, open upper sacred platform and old masonry room behind it.
    terrace(rectpoly(24.4,26.2,21.0,15.0,2.0,-.9),2.55,5.10,3,2,True)
    terrace(rectpoly(27.4,31.0,15.2,8.4,1.5,-1.0),5.10,6.75,4,22)
    ruin_building(27.4,31.7,6.75,13.0,7.0,8.0,5.7,False,4)
    steps(24.3,15.4,19.05,ground(24.3,15.4)[0],5.10,5.6,8)
    steps(27.0,23.7,26.65,5.10,6.75,5.2,5)
    # Connecting raised stone causeway between central and northeastern precincts (short, not blocked by decorative trees).
    terrace(rectpoly(.0,21.4,9.0,3.1,.42),1.5,3.0,4,22,True)
    side_steps(4.3,10.0,22.0,3.0,3.9,4.5,6)
    terrace(rectpoly(14.0,22.0,8.1,4.4,.45),3.25,3.92,4,22,True)
    side_steps(18.0,20.1,22.0,3.92,5.10,4.5,4)
    # Two mostly ruined stone cloisters with surviving lintels create habitable market bays,
    # independent of the main closed structures. They mark actual pedestrian courtyards.
    for xx,yy,zz in [(-42.1,-1.9,1.64),(-39.2,-1.9,1.64),(-36.3,-1.9,1.64),(34.9,-.0,2.35),(37.8,-.0,2.35)]:
        g=ground(xx,yy);base=zz if g is None else min(zz,g[0])
        box(4,xx,yy,base,.95,.95,zz-base+.44,6);box(3,xx,yy,zz+.44,.73,.73,5.1,6)
    box(3,-40.65,-1.9,7.18,4.0,1.0,.65,6)
    box(4,36.35,-.0,7.90,4.0,1.03,.68,6)
    # The remains of thick ancient walls form coherent courtyards, broken masonry at the perimeter rather than repeated houses.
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
    def broken_wall(x1,y1,x2,y2,z0,levels,width=1.0,slot=4):
        masonry_wall(x1,y1,x2,y2,z0,levels,width,slot,3,6,slot)
    broken_wall(-45,13,-44,32,2.20,[3.9,4.4,2.3,3.1,1.7,3.6],1.5)
    broken_wall(-42,35,-18,37,3.15,[4.9,4.2,2.1,3.6,4.6,2.75,3.2],1.65)
    broken_wall(15,39,19.0,39.3,3.75,[3.4,2.2],1.4)
    broken_wall(28.5,39.3,41,39.6,3.75,[2.7,4.2,3.6],1.4)
    broken_wall(43,12,43,29,2.05,[2.4,3.6,3.2,1.7,2.5],1.45)
    # Ancient main passage gate, realistic thickness and stone lintel; enter on the exact bridge axis.
    gy=-42.5;gz=ground(bx,gy)[0]
    for sg in [-1,1]:
        xx=bx+sg*4.5;terrace(rectpoly(xx,gy,3.2,3.3,.45),gz-.08,gz+.7,4,6,True)
        box(3,xx,gy,gz+.70,2.2,2.6,5.3,6)
        box(6,xx,gy,gz+5.9,2.7,3.0,.55,4)
        relief(xx,gy-1.31,gz+1.55,1.25,2.9,0)
    box(3,bx,gy,gz+6.45,10.4,2.5,1.0,6)
    box(4,bx,gy,gz+7.45,8.9,2.25,.55,6)
    # Second, distinct stone gateway to the next jungle room, on the raised northeast trail.
    nx=17.7;ny=46.0;nz=ground(nx,ny)[0]
    for sg in [-1,1]:
        xx=nx+sg*4.05;g=ground(xx,ny)[0]
        terrace(rectpoly(xx,ny,3.0,3.15,.45),g-.06,nz+.60,4,6,True)
        box(3,xx,ny,nz+.60,2.1,2.45,5.20,6)
        box(6,xx,ny,nz+5.80,2.55,2.9,.55,4)
        relief(xx,ny-1.25,nz+1.38,1.20,2.8,0)
    box(3,nx,ny,nz+6.35,9.8,2.35,.95,6)
    box(4,nx,ny,nz+7.30,8.25,2.08,.5,6)
    # A memorial row near entrance: substantial age, broken asymmetrically and overgrown.
    boulder(-11.8,gy+2.4,ground(-11.8,gy+2.4)[0]-.08,1.55,1.25,1.05,4)
    boulder(1.7,gy-1.2,ground(1.7,gy-1.2)[0]-.08,1.25,1.00,.64,4)
    # Tree/canopy system, Amazon-like broad buttressed crowns and palms, not repeated fir trees.
    def canopy(x,y,z,rx,ry,h,seed):
        gen=random.Random(seed);n=10
        a=ring(x,y,z-h*.31,rx*.54,ry*.56,n,.16,.15)
        b=ring(x,y,z,rx,ry,n,.16,.13)
        c=ring(x+rx*.14,y-ry*.12,z+h*.63,rx*.77,ry*.74,n,.16,.10)
        d=ring(x+rx*.08,y,z+h,rx*.24,ry*.27,n,.16,.11)
        for ll,uu in [(a,b),(b,c),(c,d)]:
            for i in range(n):
                j=(i+1)%n;slot=[10,10,11,11,12,10,11,12][(i+seed)%8];q(slot,[ll[i],ll[j],uu[j],uu[i]],[(0,0),(1,0),(1,1),(0,1)])
        disk(11,d,(x,y,z+h+.08),2.4)
    def fern(x,y,z,sc=1,seed=0,check=True):
        if check:
            if not clear_grass(x,y,sc*.95,False):return
            z=ground(x,y)[0]-.012
        gen=random.Random(seed)
        for k in range(7):
            a=k*math.tau/7+gen.uniform(-.1,.1);u=np.array([math.cos(a),math.sin(a),0]);v=np.array([-u[1],u[0],0]);p=np.array([x,y,z]);m=p+u*.55*sc+[0,0,.85*sc];e=p+u*1.05*sc+[0,0,.35*sc]
            q(23,[tuple(p),tuple(m+v*.25*sc),tuple(e),tuple(m-v*.25*sc)],double=True)
            rod(13,tuple(p),tuple(m),.045*sc,.023*sc,4)
    def palm(x,y,z,h,spread,seed):
        rad=h*.045
        if not clear_grass(x,y,rad*1.8):return
        z=ground(x,y)[0]-.05;gen=random.Random(seed);lean=gen.uniform(-.7,.7)
        p0=(x,y,z);p1=(x+lean*.3,y+.20,z+h*.34);p2=(x+lean*.67,y+1.0,z+h*.70);p3=(x+lean,y+1.55,z+h)
        for a,b,r1,r2 in [(p0,p1,rad,rad*.78),(p1,p2,rad*.78,rad*.66),(p2,p3,rad*.66,rad*.42)]:rod(8,a,b,r1,r2,8)
        for i in range(8):
            ang=i*math.tau/8+.22;u=np.array([math.cos(ang),math.sin(ang),0]);v=np.array([-u[1],u[0],0]);a=np.array(p3);b=a+u*spread*.45+[0,0,spread*.40];c=a+u*spread+[0,0,-spread*.19]
            q(23,[tuple(a),tuple(b+v*spread*.21),tuple(c),tuple(b-v*spread*.21)],double=True)
            for side in [-1,1]:
                rod(13,tuple(a),tuple(b+v*spread*.11*side),.04,.025,4)
    def jungle_tree(x,y,z,h,spread,seed,forced=False):
        gen=random.Random(seed);rad=h*.10;form=seed%3
        if not forced:
            if not clear_grass(x,y,rad*2.0):return
            z=ground(x,y)[0]-.07
        leanx=gen.uniform(-.16,.16)*h;leany=gen.uniform(-.13,.13)*h
        centers=[(x,y,z),(x+leanx*.12,y+leany*.11,z+h*.24),(x+leanx*.58,y+leany*.61,z+h*.60),(x+leanx,y+leany,z+h*.94)]
        n=10;rs=[rad*1.55,rad*.83,rad*.55,rad*.24]
        rr=[ring(*p,rs[i],rs[i]*(.91 if i%2 else 1.0),n,.13+i*.17,.17 if i==0 else .1) for i,p in enumerate(centers)]
        for a,b in zip(rr,rr[1:]):shell(8,a,b,1,2)
        # broad grounded tropical buttresses rather than airborne roots
        if not forced:
          for i in range(6):
            a=i*math.tau/6+.16;xx=x+math.cos(a)*rad*1.94;yy=y+math.sin(a)*rad*1.90;g=ground(xx,yy);p=(xx,yy,g[0]+.025 if g else z)
            rod(9,(x+math.cos(a)*rad*.64,y+math.sin(a)*rad*.64,z+rad*1.40),p,rad*.46,.05,7)
        for i in range(5):
            a=i*math.tau/5+gen.uniform(-.23,.23);xx=x+leanx*.65+math.cos(a)*spread*gen.uniform(.68,.87);yy=y+leany*.65+math.sin(a)*spread*gen.uniform(.61,.85);zz=z+h*(.73+gen.uniform(-.06,.13))
            mid=(x+leanx*.33+math.cos(a)*spread*.40,y+leany*.30+math.sin(a)*spread*.38,zz-h*.14)
            rod(8,centers[2],mid,rad*.33,rad*.20,6);rod(8,mid,(xx,yy,zz),rad*.20,rad*.075,6)
            canopy(xx,yy,zz,spread*(.58 if form==0 else .64),spread*.49,spread*(.37 if form==2 else .27),seed+i)
        canopy(x+leanx,y+leany,z+h*.93,spread*.76,spread*.68,spread*.31,seed+9)
    # Keep already-approved compact portal flanking trees, and diversify the rest at the identical rooted centers.
    classic_portal_tree=jungle_tree
    classic_palm=palm
    def jungle_tree(x,y,z,h,spread,seed,forced=False):
        if forced and seed>=1900:return classic_portal_tree(x,y,z,h,spread,seed,forced)
        rad=h*.10
        if not forced:
            if not clear_grass(x,y,rad*2.0):return
            z=ground(x,y)[0]-.07
        kind=0 if seed==1024 else seed%5
        species_counts[kind]+=1
        paint_tree(x,y,z,h,spread,seed,kind,(8,9,10,11,12,23,13),(q,tr,rod,shell,disk,ring),ground,rad,False,forced)
    def edge_laurel(x,y,z,h,spread,seed):
        if not clear_grass(x,y,h*.045*1.8):return
        z=ground(x,y)[0]-.05;species_counts[1]+=1
        paint_tree(x,y,z,h,spread*1.12,seed,1,(8,9,10,11,12,23,13),(q,tr,rod,shell,disk,ring),ground,h*.045,False,False)
    # The monumental tree has real stone-root contact, trunk and irregular boughs rising from the reclaimed central shrine.
    tx,ty,tz=-7.15,15.4,7.15
    jungle_tree(tx,ty,tz,22.5,9.0,1024,True)
    for i in range(8):
        a=i*math.tau/8+.12;mid=(tx+math.cos(a)*3.2,ty+math.sin(a)*2.65,tz+.10)
        x=tx+math.cos(a)*5.7;y=ty+math.sin(a)*4.0
        # roots follow each stepped stone tier; never spill onto the main staircase/front door.
        if math.sin(a)<-.60 and abs(math.cos(a))<.63:continue
        end=(x,y,5.16);rod(9,(tx+math.cos(a)*1.45,ty+math.sin(a)*1.25,tz+2.5),mid,.76,.40,8);rod(9,mid,end,.40,.09,7)
    # Older fig trees grew between the abandoned piers; their trunks are grounded and roots deliberately
    # climb the side of existing masonry, rather than passing through pedestrian gates.
    for k,(xx,yy,hh,sp,sg) in enumerate([(-43.0,15.6,21.0,6.0,1),(41.0,21.4,22.3,6.1,-1),(-15.8,28.1,23.0,6.5,1),(14.2,34.5,19.2,5.4,1)]):
        zz=ground(xx,yy)[0]-.06;jungle_tree(xx,yy,zz,hh,sp,1400+k,True)
        for i in range(5):
            a=i*math.tau/5+.11;px=xx+math.cos(a)*2.5;py=yy+math.sin(a)*2.5;g=ground(px,py)
            if not g:continue
            rod(9,(xx+math.cos(a)*.95,yy+math.sin(a)*.9,zz+2.2),(px,py,g[0]+.025),.55,.06,7)
        # A thick climbing root lies against an older lateral stone face, then anchors back into ground.
        root_mid=(xx+sg*2.0,yy+.15,zz+1.8);rod(9,(xx,yy,zz+3.3),root_mid,.50,.31,7)
        rod(9,root_mid,(xx+sg*3.2,yy+.5,zz+.55),.31,.085,7)
    for i,(x,y,h,sp) in enumerate([(-21.8,-10.0,13,3.8),(11,-9.2,13.5,4.0),(-21.5,9.5,15.2,4.0),(11.8,9.8,14,4.1),(-40.2,-9.0,15.2,4.4),(40.2,-9,16,4.3)]):
        jungle_tree(x,y,0,h,sp,1510+i)
    # Thick vine roots and hanging rainforest tendrils following genuine ruined stone wall faces.
    def vine(x,y,z,h,seed,face=-1):
        gen=random.Random(seed);n=max(3,int(h/.55));p=(x,y,z)
        for i in range(1,n+1):
            q_=(x+.25*math.sin(seed+i*.63),y+face*.065*math.sin(i*.9),z-h*i/n)
            rod(13,p,q_,.052,.040,5)
            if i%2==0:
                s=-1 if i%4 else 1;u=np.array(q_);q(23,[tuple(u),tuple(u+[s*.23,-.07,.12]),tuple(u+[s*.48,-.09,-.12]),tuple(u+[s*.20,-.07,-.24])],double=True)
            p=q_
    for i,(x,y,z,h) in enumerate([(-36.8,-.43,7.38,3.0),(-28.8,-.43,7.35,2.1),(-42.2,4.3,8.5,3.7),(-38.1,21.37,10.15,3.8),(-28.2,21.38,10.1,2.3),(21.2,2.78,7.27,3.0),(30.9,2.78,7.27,2.2),(36.5,7.78,8.85,3.4),(21.6,28.18,13.45,3.8),(33.2,28.18,13.45,2.6),(-12.9,5.37,3.02,1.4),(-.1,5.37,3.02,1.4),(-10.8,-43.75,6.2,3.6),(-1.5,-43.77,6.2,3.5)]):
        vine(x,y,z,h,43+i)
    # Tropical epiphytes rooted on exposed stone caps, beside rather than within pedestrian routes.
    def stone_support(x,y):
        best=None
        for slot in (3,4,6):
            for t in B.t[slot]:
                p=np.asarray([B.v[v] for v,u in t],float)/256.;a,b,c=p
                det=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
                if det<=.0002:continue
                u=((x-a[0])*(c[1]-a[1])-(y-a[1])*(c[0]-a[0]))/det;v=((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/det
                if min(u,v)>=-1e-4 and u+v<=1.0001:
                    z=a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])
                    if best is None or z>best:best=z
        return best
    for i,(x,y,z,sc) in enumerate([(-37.3,8.5,7.73,1.2),(-29.8,7.3,9.94,.98),(-38.2,26.2,10.34,1.15),(-34.0,28.4,13.44,.93),(24.4,9.4,7.49,1.2),(31.0,9.2,10.19,1.0),(23.0,31.6,13.69,.95),(29.6,32.8,16.14,.85),(-13.9,14.8,3.0,1.25),(-.3,15.9,3.0,1.15),(-11.7,17.5,5.05,.98),(-3.1,18.5,5.05,1.0)]):
        h=stone_support(x,y)
        if h is not None:fern(x,y,h-.02,sc,i+1320,False)
    # Small forest-grove and Druid sacred stones on the upper courtyard, sculpted ancient altar.
    for i in range(7):
        a=math.pi*.18+i*math.pi*1.65/6;xx=25.3+math.cos(a)*4.7;yy=23.0+math.sin(a)*2.4
        boulder(xx,yy,5.10,.60,.48,1.35+(i%3)*.48,4)
    boulder(25.3,23.1,5.10,1.65,1.1,.75,6)
    def crystal(x,y,z,h,rad=.30):
        a=ring(x,y,z,rad*.65,rad*.70,5,.1);b=ring(x+.08,y,z+h*.35,rad,rad,5,.1);tip=(x+.14,y+.04,z+h)
        shell(16,a,b)
        for i in range(5):tr(16,[b[i],b[(i+1)%5],tip])
    for xx,yy,zz in [(-11.7,1.3,1.13),(.3,2.1,1.13),(24.9,23.1,5.86),(27.0,23.1,5.1),(-34,17.7,4.0),(-24.2,17.8,4.0),(-11,18.2,7.15),(-3.6,17.7,7.15)]:
        boulder(xx,yy,zz,.43,.36,.22,4);crystal(xx,yy,zz+.21,1.03,.27)
    # Distinct future trading sites: stone-cloister market fitting, actual decorative bow target; no invented stock.
    for x,y,z in [(-37.7,-1.9,1.64),(-25.6,-1.9,1.64),(20.1,-.1,2.35),(31.9,-.35,2.35)]:
        box(19,x,y,z+.5,2.1,.66,.19,19)
        for sg in [-1,1]:box(4,x+sg*.78,y,z,.27,.56,.50,4)
    for x,y in [(-38.6,18.2),(-35.9,18.0),(-33.1,17.8)]:
        z=4.0;rod(19,(x-.6,y,z),(x,y,z+2.4),.12,.10,5);rod(19,(x+.6,y,z),(x,y,z+2.4),.12,.10,5)
        for rad,slot in [(1,6),(.78,20),(.53,7),(.28,15)]:
            ps=[(x+math.cos(i*math.tau/18)*rad,y-.012*(1-rad),z+2.4+math.sin(i*math.tau/18)*rad) for i in range(18)]
            for i in range(18):tr(slot,[ps[i],ps[(i+1)%18],(x,y-.012*(1-rad),z+2.4)])
    # Closed native rainforest perimeter. The older scattered outer ellipse is replaced by a continuous,
    # low-detail living forest belt; preserve the detailed interior landmark trees and both trail clearings.
    # The perimeter is the actual authored native SRF boundary, not a circular approximation.
    rim_specs=[]
    def rim_crown(x,y,z,rx,ry,h,seed):
        gen=random.Random(seed);n=8;phase=gen.uniform(0,math.tau)
        a=ring(x,y,z-h*.39,rx*.51,ry*.56,n,phase,.17)
        b=ring(x,y,z,rx,ry,n,phase,.18)
        c=ring(x+rx*.11,y-ry*.08,z+h*.72,rx*.68,ry*.63,n,phase,.15)
        tip=(x+rx*.14,y-ry*.06,z+h*1.01)
        for lo,hi in [(a,b),(b,c)]:
            for i in range(n):
                j=(i+1)%n;slot=10 if i%4!=1 else 12 if lo is a else 11
                q(slot,[lo[i],lo[j],hi[j],hi[i]])
        for i in range(n):
            j=(i+1)%n;tr(11,[c[i],c[j],tip]);tr(12,[a[j],a[i],(x,y,z-h*.43)])
    def rim_tree(x,y,z,h,spread,seed,inside):
        gen=random.Random(seed);ang=gen.uniform(0,math.tau);r=1.0+gen.uniform(.0,.48)
        dx=gen.uniform(-1.0,1.0);dy=gen.uniform(-.80,.80);n=7
        a=ring(x,y,z,r*1.35,r*1.20,n,ang,.13)
        b=ring(x+dx*.30,y+dy*.3,z+h*.36,r*.72,r*.68,n,ang+.12,.11)
        c=ring(x+dx,y+dy,z+h*.88,r*.27,r*.25,n,ang+.21,.14)
        shell(8,a,b,1,2);shell(8,b,c,1,2)
        # Small real buttress roots remain inside the supported native terrain.
        for j in range(3):
            an=ang+j*math.tau/3;xx=x+math.cos(an)*r*1.70;yy=y+math.sin(an)*r*1.70;g=ground(xx,yy)
            if g and g[0]>-.35 and g[1] in (0,17):rod(9,(x+math.cos(an)*r*.50,y+math.sin(an)*r*.50,z+1.30),(xx,yy,g[0]+.015),r*.39,.045,5)
        off=np.array([-inside[1],inside[0]])*(spread*.35*(1 if seed%2 else -1))
        p=(x+dx+off[0],y+dy+off[1],z+h*.84)
        rod(8,(x+dx*.27,y+dy*.27,z+h*.53),p,r*.36,.10,5)
        rim_crown(*p,spread,spread*.90,2.7+gen.random()*.7,seed+14)
        # Vary tall narrow, spreading two-crown and multi-height tree silhouettes.
        if seed%3!=1:
            off2=-off*.85;p2=(x+dx+off2[0],y+dy+off2[1],z+h*.65)
            rod(8,(x+dx*.13,y+dy*.13,z+h*.40),p2,r*.30,.09,5)
            rim_crown(*p2,spread*.82,spread*.78,2.4+gen.random()*.7,seed+128)
        # Dense low shrub leaf bank behind trunks closes ground level, leaving the actual city paths untouched.
        p=np.array([x,y])-inside*.62
        rim_crown(p[0],p[1],z+2.6+gen.random()*.55,3.35,2.9,2.1,seed+421)
        rim_specs.append((x,y,z,h,spread))
    def is_gate(x,y):
        return (y<-45 and abs(x+6.0)<13.1) or (y>44 and abs(x-13.0)<13.1)
    lengths=[math.dist(a[:2],outer[(i+1)%len(outer)][:2]) for i,a in enumerate(outer)]
    cum=np.cumsum([0]+lengths);perim=cum[-1];count=int(perim/5.45)
    for j in range(count):
        d=(j+.5)*perim/count;i=min(len(outer)-1,int(np.searchsorted(cum,d,side="right")-1))
        a=np.array(outer[i]);b=np.array(outer[(i+1)%len(outer)]);vec=b[:2]-a[:2];L=np.linalg.norm(vec)
        u=vec/L;inside=np.array([-u[1],u[0]]);mid=a[:2]+vec*((d-cum[i])/L)
        if is_gate(*mid):continue
        # Riverside canopy is handled by grounded bank trees below, never rooted in the river.
        if abs(mid[0])>54 and abs(mid[1]-river(mid[0]))<8.9:continue
        gen=random.Random(7130+j*13)
        p=mid+inside*(1.45+gen.uniform(.0,.72));g=ground(*p)
        if not g or g[1] not in (0,17) or g[0]<-.20:continue
        rim_tree(p[0],p[1],g[0]-.06,12.8+gen.uniform(0,5.3),3.9+gen.uniform(0,.85),7130+j*13,inside)
    # Each outlet retains real water and its clear bank passage. Above it, large branch-supported
    # canopy sections touch from both dry banks so the river disappears into dense forest.
    for sign in (-1,1):
        xx=sign*56.8;cy=river(xx);ww=w(xx);inside=np.array([-sign,0.0])
        for sg in (-1,1):
            pos=None
            for delta in (9.9,10.7,11.8,12.8):
                yy=cy+sg*delta*ww;g=ground(xx,yy)
                if g and g[0]>=-.20 and g[1] in (0,17):pos=(xx,yy,g[0]-.06);break
            if pos is None:continue
            x,y,z=pos;h=15.0+(sg>0)*1.8;seed=8290+sign*10+sg
            rim_tree(x,y,z,h,4.6,seed,inside)
            e=(x+sign*.58,cy+sg*2.5,z+13.4);m=(x,y+(cy-y)*.55,z+11.7)
            rod(8,(x,y,z+h*.57),m,.85,.42,7);rod(8,m,e,.42,.17,7)
            rim_crown(*e,5.35,5.0,3.03,seed+26)
            rim_crown(x+sign*.90,y+(cy-y)*.53,z+15.1,4.35,4.4,2.65,seed+58)
    # Interior and mid-distance forest retained at prior authored positions, using original broadleaf forms.
    forest=[(-40,-30,22,6.1,821),(-27,-32,17,5.4,822),(-16,-32,19,5.5,823),(15,-34,20,5.4,824),(31,-34,23,6.0,825),(43,-30,18,5.4,826),(-48,2,19,5.4,827),(43,0,21,5.9,828),(-19,39,21,6.2,829),(1,40,24,6.2,830),(13,39,19,5.4,831),(-12,-38,15,4.6,832),(17,1,16,4.5,833)]
    for x,y,h,sp,se in forest:
        if (y>0 and -44<x<43 and -5<y<39) or (y>32 and abs(x-(28-.68*(y-31)))<8.8):continue
        jungle_tree(x,y,0,h,sp*1.10,se)
    # Natural riverside vegetation, rooted rock and reeds only on actual green/sandy banks, not roads.
    for i in range(18):
        xx=-51+i*6.0
        if abs(xx-bx)<8:continue
        for sg in [-1,1]:
            yy=river(xx)+sg*8.0*w(xx);g=ground(xx,yy)
            if not g or g[1] not in (0,17) or g[0]<-.2:continue
            boulder(xx,yy,g[0]-.07,.75+(i%3)*.22,.65,.46+(i%2)*.35,5)
            if clear_grass(xx+1.0,yy+.5,1.15):fern(xx+1.0,yy+.5,0,1.15,i+620)
        # real native water surface with a few floating leaf rosettes, no gameplay
        if i%2==0:
            yy=river(xx)-1.0;g=ground(xx,yy)
            if g and g[0]<water-.3:
                p=ring(xx,yy,water+.055,.55,.42,8,.18)
                for k in range(7):floor(23,[p[k],p[k+1],(xx,yy,water+.07)],1.4)
    # Dense understory beyond the old stone courtyards.  Avoid architecture footprints and roads.
    for i in range(220):
        x=rng.uniform(-52,52);y=rng.uniform(-47,48)
        if y>0 and -44<x<43 and y<40:continue
        if not clear_grass(x,y,1.2):continue
        fern(x,y,0,1.0+rng.random()*.45,i+711)
        if i%4==0:
            h=ground(x,y)[0];boulder(x+.4,y+.6,h-.03,.64,.42,.44,5)
    # Broader rainforest understory along the ruined stone sides; no green on paths. 
    for i,(x,y) in enumerate([(-44,-3),(-43,-1),(-45,8),(-43,11),(-22,4),(-22,6),(-20,13),(-22,16),(-39,14),(-40,15),(-45,21),(-44,26),(-18,31),(-13,30),(-12,34),(11,5),(12,8),(16,4),(16,7),(36,-3),(39,3),(41,6),(42,17),(42,24),(42,32),(10,36),(12,40)]):
        fern(x,y,0,1.3+(.17*(i%4)),i+2210)
    # Mossy shrubs and plant beds restricted to clear soil corners near inhabited ruin walls.
    for i,(x,y,z) in enumerate([(-44,-2,0),(-42,-4,0),(-24,-9,0),(16,-7,0),(37,-4,0),(41,5,0),(-48,17,0),(44,33,0),(-15,38,0),(12,38,0)]):
        fern(x,y,z,1.25,i+811)
    # Basic route placeholders for visualization only; no campaign or playable behavior.
    coords=[(-6,-45),(-6,-32),(-6,river(-6)-8),(-6,river(-6)+8),(-6,-2),(-6,4),(-30,0),(25,0),(-31,18),(24,19),(14,22),(0,19),(25,37),(17.7,46),(13,54)]
    r.waypoints=np.asarray([[round(x*256),round(y*256)] for x,y in coords],int);n=len(coords);r.routes=np.array([[j for j in range(n)]for i in range(n)],int);r.links=[(0,1),(1,2),(2,3),(3,4),(4,5),(4,6),(4,7),(6,8),(7,9),(9,10),(10,11),(5,11),(8,11),(9,12),(12,13),(13,14)]
    # Only the two reserved outward forest trails acquire natural dark thresholds; all approved ruin geometry,
    # paths, masonry gates inside the city and room object/route data remain unchanged.
    r.names[28]=b'ELRBLACK';r.flags[28]=35
    for j,(cx,cy,sg) in enumerate([(-6.0,-52.6,-1),(13.0,52.2,1)]):
        at=ground(cx,cy);base=at[0] if at else 1.2
        # Pure dark non-height plane behind the open tree gap; does not change collision or campaign linking.
        yy=cy+sg*2.35
        P=[(cx-4.8,yy,base-.45),(cx+4.8,yy,base-.45),(cx+4.6,yy,base+4.9),(cx+3.65,yy,base+6.3),(cx+.35,yy,base+7.12),(cx-2.75,yy,base+6.65),(cx-4.55,yy,base+5.3)]
        center=(cx,yy,base+3.2)
        for k in range(len(P)):
            a,b=P[k],P[(k+1)%len(P)];tr(28,[center,b,a] if sg<0 else [center,a,b])
        for side in [-1,1]:
            xx=cx+side*7.4;y=cy-sg*.65;g=ground(xx,y);z=(g[0] if g else base)-.08
            jungle_tree(xx,y,z,15.4+(side>0)*1.2,4.5,1920+j*13+side,True)
            for k in range(4):
                a=k*math.tau/4+.20;dv=np.array([math.cos(a),math.sin(a)]); 
                if dv[0]*side<-.20:continue
                px=xx+dv[0]*2.3;py=y+dv[1]*2.3;hit=ground(px,py)
                rod(9,(xx+dv[0]*.8,y+dv[1]*.8,z+1.9),(px,py,(hit[0] if hit else z)+.02),.48,.055,7)
            rod(8,(xx,y,z+10.5),(cx+side*2.75,cy+sg*.1,base+14.2),.52,.19,7)
        canopy(cx,cy+sg*.12,base+14.1,6.1,3.55,2.6,1980+j)
        # Lateral leafbanks mask the black backdrop's physical edge; actual passage silhouette is the living tree gap.
        for side in [-1,1]:
            px=cx+side*11.5;py=cy-sg*.85;g=ground(px,py);gz=g[0] if g else base
            rod(8,(px,py,gz-.07),(px+side*.3,py,gz+12.6),.82,.35,8)
            canopy(px,py,gz+4.8,3.5,2.8,2.1,2130+j*11+side)
            canopy(px+side*.15,py,gz+10.7,3.6,3.0,2.5,2170+j*13+side)
            canopy(px,py,gz+15.0,3.9,3.1,2.2,2210+j*15+side)
        # Smaller black silhouette concealed by living low boughs, not a large freestanding panel.
        for side in [-1,1]:
            rod(8,(cx+side*7.4,cy-sg*.6,base+6.8),(cx+side*1.8,cy+sg*.35,base+8.75),.52,.18,7)
            rod(8,(cx+side*7.4,cy-sg*.5,base+3.7),(cx+side*5.85,cy+sg*.72,base+4.4),.27,.09,5)
            canopy(cx+side*5.85,cy+sg*.65,base+5.45,2.15,1.75,1.6,2360+j*13+side)
            canopy(cx+side*6.0,cy+sg*.83,base+2.55,1.85,1.55,1.4,2390+j*13+side)
        canopy(cx,cy+sg*.65,base+8.12,5.45,2.85,2.1,2420+j)
    # Architecture uses explicit real depth-tested edges, never the extruded native silhouette shell.
    for i in (2,3,4,6,7,22,25,26,27,29):r.flags[i]|=1
    cleanup=clean_architecture(B,[22,6,2,3,4,7,25,26,27,29])
    r=B.finish()
    r._cleanup=cleanup
    r._organic=organic
    for i,t in enumerate(r.tris):
        if not len(t):r.names[i]=b'\0'*8;r.flags[i]=0
    r._species_counts=species_counts
    r._rim_specs=rim_specs
    assert len(r.walls)<128 and r.triangles()<63500 and len(r.verts)<63000
    return r
