"""Single-room canyon visual layer on the approved native DESERT15.
All native collision triangles, heights, walls, minimap and routes are retained.
Added visible meshes are NOHEIGHT and stay out of approved routes."""
import math,json,copy,random
import numpy as np
from sfpipe import srf
from jungle_room_domain import contains

# Reuse compact quantized native mesh builder from the graybox author.
class StyleMesh:
    def __init__(self,r):
        self.r=r;self.v=[tuple(map(int,p)) for p in r.verts];self.uv=[tuple(map(int,p)) for p in r.uvs]
        self.t=[list(map(lambda t:[tuple(map(int,k)) for k in t],slot))for slot in r.tris]
        self.vm={};self.um={} # never weld visual overlays to physical collision vertices
    def vtx(self,p):
        q=tuple(round(float(x)*256) for x in p)
        if q not in self.vm:self.vm[q]=len(self.v);self.v.append(q)
        return self.vm[q]
    def tex(self,p):
        q=tuple(round(float(x)*256) for x in p)
        if q not in self.um:self.um[q]=len(self.uv);self.uv.append(q)
        return self.um[q]
    def tri(self,s,p,uv=None):
        vi=[self.vtx(x)for x in p]
        if len(set(vi))<3:return
        v=np.array([self.v[i] for i in vi],np.int64)
        if not np.any(np.cross(v[1]-v[0],v[2]-v[0])):return
        if uv is None:uv=[(p[0]/13,p[1]/13) for p in p]
        self.t[s].append([(v,self.tex(u)) for v,u in zip(vi,uv)])
    def quad(self,s,p,uv=None):
        if uv is None:uv=[(0,0),(1,0),(1,1),(0,1)]
        for I in [(0,1,2),(0,2,3)]:self.tri(s,[p[i] for i in I],[uv[i] for i in I])
    def finish(self):
        self.r.verts=np.asarray(self.v,int);self.r.uvs=np.asarray(self.uv,int)
        self.r.tris=[np.array(p,int).reshape(-1,3,2)for p in self.t];return self.r

def style_room(before,cfg):
    r=copy.deepcopy(before);B=StyleMesh(r)
    # Keep native physics faces byte-for-byte; hide their placeholder skins.
    for s in (0,1,2,3,4,5,6,7,8,9,10,11,12,25,28,29):r.flags[s]|=8
    for s,name,f in [(13,'DSSAND',7),(14,'DSGRIT',7),(15,'DSROCK',2),(16,'DSCAP',7),(17,'DSRUIN',3),(18,'DSDRY',2),(19,'DSLEAF',2),(20,'DSINK',35),(21,'DSROCK',2),(22,'DSRUIN',2),(23,'DSCAP',2),(24,'DSGRIT',7)]:
        r.names[s]=name.encode().ljust(8,b'\0');r.flags[s]=f
    P=[tuple(x)for x in cfg['poly']]
    gates={s:tuple((np.array(P[i])+np.array(P[(i+1)%len(P)]))/2)for s,i in cfg['doors'].items()}
    paths=[[(*gates[p],0.) if isinstance(p,str) else tuple(p)for p in line]for line in cfg['paths']]
    pathsegs=[(np.array(a[:2]),np.array(b[:2]))for line in paths for a,b in zip(line,line[1:])]
    def path_distance(x,y):
        p=np.array([x,y]);ans=999.
        for a,b in pathsegs:
            v=b-a;t=np.clip(np.dot(p-a,v)/np.dot(v,v),0,1)
            ans=min(ans,float(np.linalg.norm(p-a-v*t)))
        return ans
    def ink(a,b,delta=(0,0,.12),width=.12):
        a=np.asarray(a,float);b=np.asarray(b,float);d=np.asarray(delta,float)
        B.quad(20,[tuple(a),tuple(b),tuple(b+d),tuple(a+d)])
        B.quad(20,[tuple(a+d),tuple(b+d),tuple(b),tuple(a)])
    def ground_uv(p,scale=14):
        return [(x/scale,y/scale)for x,y,z in p]
    def stone_uv(p,scale=16):
        v=np.asarray(p);d=np.ptp(v[:,:2],axis=0)
        if d[0]>=d[1]:return [(x/scale,z/15.)for x,y,z in p]
        return [(y/scale,z/15.)for x,y,z in p]
    def ground_color(p,oldslot):
        x,y,z=np.asarray(p).mean(axis=0);d=path_distance(x,y)
        # Coherent non-linear boundaries with broad, natural sand tongues
        # rather than tile rectangles; no changed collision triangle.
        border=d+1.5*math.sin(x*.24+y*.14)+.8*math.cos(y*.31-x*.17)+.45*math.sin(x*.52+y*.39)
        if oldslot==9:
            # Worked stone staircase treads; natural sandstone plateau.
            return 17 if ((14<=x<=26 and -32<=y<=-9) or (10<=x<=22 and 13<=y<=31)) else 16
        if border<4.8:return 13
        if border<8.0:return 14
        return 16 if oldslot==8 and z>2.8 else 14
    # Repaint same physical floor planes in a separate no-height visual mesh,
    # splitting only coarse transition faces into four pieces.
    for oldslot in (7,8,9,10,11):
      for t in before.tris[oldslot]:
        p=np.array(before.verts[t[:,0]],float)/256
        dz=abs(float(np.cross(p[1]-p[0],p[2]-p[0])[2]))
        if oldslot in (10,11):
            x,y,z=p.mean(axis=0)
            stepped=(14-.1<=x<=26+.1 and -32-.1<=y<=-9+.1) or (10-.1<=x<=22+.1 and 13-.1<=y<=31+.1)
            B.tri(22 if stepped else 15,list(map(tuple,p)),stone_uv(p,19. if stepped else 15.5));continue
        lens=[math.dist(p[a],p[b])for a,b in [(0,1),(1,2),(2,0)]]
        # Preserve tread and top flatness: use exact planar interpolation.
        pieces=[p]
        if max(lens)>2.3 and oldslot!=9:
            a,b,c=p;ab=(a+b)/2;bc=(b+c)/2;ca=(c+a)/2
            pieces=[np.array(q)for q in ((a,ab,ca),(ab,b,bc),(ca,bc,c),(ab,bc,ca))]
        for q in pieces:
            slot=ground_color(q,oldslot);B.tri(slot,list(map(tuple,q)),ground_uv(q,15 if slot==13 else 12 if slot==14 else 18))
    # Actual approved ground height from native upward collision faces.
    gt=[]
    for s in (7,8,9):
      for tr in before.tris[s]:
        p=np.asarray(before.verts[tr[:,0]],float)/256
        if np.cross(p[1]-p[0],p[2]-p[0])[2]>1e-7:gt.append(p)
    gt=np.array(gt);ga=gt[:,0];gu=gt[:,1,:2]-ga[:,:2];gv=gt[:,2,:2]-ga[:,:2];gdet=gu[:,0]*gv[:,1]-gu[:,1]*gv[:,0]
    def ground(x,y):
        t=np.array([x,y])-ga[:,:2]
        with np.errstate(divide='ignore',invalid='ignore'):
            b=(t[:,0]*gv[:,1]-t[:,1]*gv[:,0])/gdet;c=(gu[:,0]*t[:,1]-gu[:,1]*t[:,0])/gdet
        ok=(b>=-1e-6)&(c>=-1e-6)&(b+c<=1.000001)&(gdet>1e-8)
        if not np.any(ok):return None
        return float(np.max(ga[ok,2]+b[ok]*(gt[ok,1,2]-ga[ok,2])+c[ok]*(gt[ok,2,2]-ga[ok,2])))
    # Continuous irregular sandstone canyon rim from real SRF boundary; no
    # scenery in the gate interiors. Inner faces point at the room, outer caps
    # have a fractured silhouette. The near wall backface can be culled just
    # like the original wall meshes; all cliff art is noncolliding preview.
    ring=[np.array(before.verts[v],float)/256 for v,f in before.walls];flags=[f&15 for v,f in before.walls]
    count=len(ring);profiles=[];arc=[0.]
    for i in range(count):
        p=ring[i];u0=p[:2]-ring[i-1][:2];u1=ring[(i+1)%count][:2]-p[:2]
        n0=np.array([u0[1],-u0[0]])/np.linalg.norm(u0);n1=np.array([u1[1],-u1[0]])/np.linalg.norm(u1);out=n0+n1;out/=max(np.linalg.norm(out),.01)
        theta=math.atan2(p[1],p[0]);h=16.4+3*math.sin(theta*3+.9)+2.4*math.sin(p[0]*.12+p[1]*.07)+1.6*math.cos(p[1]*.21)
        if flags[i]==5 or flags[(i+1)%count]==5:h=max(h,14.0)
        top=min(30.5,max(p[2]+10.0,h+p[2]*.37))
        z=[p[2]-.55,p[2]+(top-p[2])*.25,p[2]+(top-p[2])*.52,p[2]+(top-p[2])*.79,top]
        offsets=[-.60,.7+.35*math.cos(theta*9),1.55+.45*math.sin(theta*8+.5),1.2+.55*math.cos(theta*6),3.0+.8*math.sin(theta*7)]
        inside=[tuple(p[:2]+out*d)+(float(zz),)for d,zz in zip(offsets,z)]
        far=tuple(p[:2]+out*(7.0+1.1*math.sin(theta*5)))+(top-2.2,)
        profiles.append((inside,far))
        if i:arc.append(arc[-1]+math.dist(ring[i-1][:2],p[:2]))
    wallspans=0
    for i in range(count):
        j=(i-1)%count
        if flags[i]==5:continue
        lo,far0=profiles[j];hi,far1=profiles[i];A=arc[j];L=math.dist(ring[j][:2],ring[i][:2])
        for k in range(4):
            q=[lo[k],hi[k],hi[k+1],lo[k+1]]
            uv=[(A/18.,q[0][2]/14),( (A+L)/18.,q[1][2]/14),((A+L)/18.,q[2][2]/14),(A/18.,q[3][2]/14)]
            B.quad(21,q[::-1],uv[::-1])
        q=[lo[-1],hi[-1],far1,far0]
        if np.cross(np.array(q[1])-q[0],np.array(q[2])-q[0])[2]<0:q=q[::-1]
        B.quad(23,q,ground_uv(q,18))
        # Back face closes the outer rock volume, not a thin black billboard.
        q=[far0,far1,(far1[0],far1[1],ring[i][2]-3),(far0[0],far0[1],ring[j][2]-3)]
        B.quad(21,q[::-1],stone_uv(q[::-1],20))
        ink(lo[-1],hi[-1],(0,0,.18))
        wallspans+=1
    # Recessed black exits integrated into uneven, layered sandstone fissures.
    gate_info=[]
    for i in range(count):
      if flags[i]!=5:continue
      j=(i-1)%count;a0,b0=ring[j],ring[i];u=b0[:2]-a0[:2];L=np.linalg.norm(u);u/=L;n=np.array([-u[1],u[0]]);m=(a0[:2]+b0[:2])*.5
      def Q(x,y,z):return tuple(m+u*x+n*y)+(float(z),)
      # actual opening width ~11.4; remains aligned with the native flag-5 wall
      inner=[(-5.7,0),(5.7,0),(5.5,5.6),(3.5,7.5),(.3,8.2),(-3.3,7.4),(-5.6,5.6)]
      outer=[(-L/2-.4,0),(L/2+.4,0),(L/2+.4,12.7),(7.1,17.8),(0.2,21.2),(-7.2,17.5),(-L/2-.4,12.4)]
      black=[Q(x,0,z)for x,z in inner];ctr=Q(0,0,3.9)
      for k in range(7):B.tri(20,[ctr,black[(k+1)%7],black[k]]);B.tri(20,[ctr,black[k],black[(k+1)%7]])
      for k in range(1,7):
        q=[Q(*[inner[k][0],-.06,inner[k][1]]),Q(inner[(k+1)%7][0],-.06,inner[(k+1)%7][1]),Q(outer[(k+1)%7][0],1.2,outer[(k+1)%7][1]),Q(outer[k][0],1.2,outer[k][1])]
        if k==6:pass
        B.quad(21,q,stone_uv(q,14.0))
        # stone thickness inward opening perimeter; keeps black exactly framed
        if k!=6:
          B.quad(21,[black[k],black[(k+1)%7],Q(inner[(k+1)%7][0],-2.4,inner[(k+1)%7][1]),Q(inner[k][0],-2.4,inner[k][1])],stone_uv([black[k],black[(k+1)%7],Q(inner[(k+1)%7][0],-2.4,inner[(k+1)%7][1]),Q(inner[k][0],-2.4,inner[k][1])],14))
      # Connect tops and jamb side to adjoining native wall profiles.
      for sign,idx in [(-1,j),(1,i)]:
        lo,far=profiles[idx];x=sign*L/2
        q=[Q(x,-.35,0),Q(x,-.35,7.5),lo[3],lo[0]]
        B.quad(21,q if sign<0 else q[::-1],stone_uv(q if sign<0 else q[::-1]))
        q=[Q(sign*5.0,-.35,11.8),Q(x,-.35,7.5),lo[3],lo[-1]]
        B.quad(21,q if sign<0 else q[::-1],stone_uv(q if sign<0 else q[::-1]))
      # Thick sandstone lintel encloses the original rendered door prop on all sides.
      for k in range(1,7):
        x,z=outer[k];xx,zz=outer[(k+1)%7];q=[Q(x,1.2,z),Q(xx,1.2,zz),Q(xx,-6.0,zz-.5),Q(x,-6.0,z-.5)]
        B.quad(21,q,ground_uv(q,16));B.quad(21,q[::-1],ground_uv(q[::-1],16))
        if k in (2,3,4,5):ink(Q(x,1.2,z),Q(xx,1.2,zz),(0,0,.14))
      for sign,idx in [(-1,j),(1,i)]:
        lo,far=profiles[idx];x=sign*(L/2+.4);q=[Q(x,1.2,12.4),Q(sign*7.1,1.2,17.8),lo[-1],lo[2]]
        B.quad(21,q,stone_uv(q));B.quad(21,q[::-1],stone_uv(q[::-1]))
      for k in range(1,7):
        a=np.asarray(black[k]);b=np.asarray(black[(k+1)%7]);d=(np.asarray(ctr)-(a+b)/2);d/=max(.01,np.linalg.norm(d));ink(tuple(a),tuple(b),tuple(d*.17))
      gate_info.append(dict(wall=i,center=list(m),span=float(L)))
    rng=random.Random(80881);props=[]
    def ringpts(x,y,z,rx,ry,n,phase,rough):
        return[(x+math.cos(phase+k*math.tau/n)*rx*(1+rough*math.sin(k*2.65)),y+math.sin(phase+k*math.tau/n)*ry*(1+rough*math.cos(k*1.9)),z+rough*.4*math.sin(k*1.4))for k in range(n)]
    def shell(lo,hi,slot=15):
        for k in range(len(lo)):
            j=(k+1)%len(lo);q=[lo[k],lo[j],hi[j],hi[k]];B.quad(slot,q,stone_uv(q,15.5))
    def topdisk(rr,c,slot=23):
        for k in range(len(rr)):
            q=[rr[k],rr[(k+1)%len(rr)],c]
            if np.cross(np.array(q[1])-q[0],np.array(q[2])-q[0])[2]<0:q=q[::-1]
            B.tri(slot,q,ground_uv(q,14))
    def rock(x,y,rx,ry,h,force=False):
        z=ground(x,y)
        if z is None:return False
        if not force and path_distance(x,y)<max(rx,ry)+3.8:return False
        if not all(contains((x+math.cos(t)*rx,y+math.sin(t)*ry),P) for t in np.linspace(0,math.tau,9)):return False
        p=rng.random()*math.tau;n=7
        a=ringpts(x,y,z-.2,rx*.88,ry*.83,n,p,.10)
        b=ringpts(x+.25,y,z+h*.36,rx,ry,n,p,.16)
        c=ringpts(x-.3,y+.1,z+h*.82,rx*.72,ry*.76,n,p,.18)
        e=ringpts(x-.1,y-.2,z+h,rx*.45,ry*.52,n,p,.13)
        for lo,hi in [(a,b),(b,c),(c,e)]:shell(lo,hi)
        for k in range(n):ink(e[k],e[(k+1)%n],(0,0,.12))
        topdisk(e,(x-.1,y-.2,z+h+.13))
        props.append(('rock',x,y,z,h));return True
    for x,y,rx,ry,h in [(-34,-23,5.2,4.0,7.8),(-25,-29,4.5,3.7,6.5),(-35,2,3.5,3.0,5.8),(-24,28,3.6,3.0,6.1),(40,19,3.4,2.8,6.8),(32,-27,4.7,3.7,5.5),(36,4,3.2,3.1,5.9),(-6,-31,3.3,2.8,4.7),(-3,23,2.8,2.5,4.0)]:
        rock(x,y,rx,ry,h)
    # Wear along real high cliff faces. Layered broad projecting sandstone
    # tongues lie beside the stair openings rather than intruding into them.
    for x0,x1,y,sign in [(8.2,13.6,-9,-1),(26.4,36.6,-9,-1),(8.2,9.8,13,1),(22.4,36.6,13,1)]:
        width=x1-x0
        if width<1.1:continue
        for j in range(3):
            z=2.1+j*3.7;ex=.22+.18*math.sin(j*1.7+x0);xL=x0+.18*(j%2);xR=x1-.2*(j%2)
            p=[(xL,y,z-.2),(xR,y,z-.35),(xR-.23,y+sign*ex,z+1.0),(xL+.24,y+sign*ex,z+1.18)]
            B.quad(15,p if sign<0 else p[::-1],stone_uv(p if sign<0 else p[::-1],17))
    # Lost civilization: two broken columns and broad weathered fallen slabs
    # deliberately positioned on the upper shelf away from the stair route.
    def prism(x,y,z,rx,ry,h,slot=22,n=4,phase=math.pi/4):
        a=ringpts(x,y,z,rx,ry,n,phase,.04);b=ringpts(x,y,z+h,rx*.95,ry*.95,n,phase,.055);shell(a,b,slot);topdisk(b,(x,y,z+h),23)
    def column(x,y,h):
        z=ground(x,y)
        if z is None or path_distance(x,y)<4.6:return
        prism(x,y,z-.07,1.9,1.6,.45,22);prism(x,y,z+.38,1.5,1.4,.52,22)
        a=ringpts(x,y,z+.8,1.05,1.02,8,.22,.07)
        b=ringpts(x+.08,y-.1,z+h,1.0,.95,8,.22,.27)
        shell(a,b,22);topdisk(b,(x+.08,y-.1,z+h-.13),23)
        props.append(('broken-column',x,y,z,h))
    for x,y,h in [(30,-1,6.2),(32,8,4.4),(10.6,9.5,3.2)]:column(x,y,h)
    for x,y,rx,ry,h in [(28,7,1.8,1.0,.75),(31,-4,1.5,.8,.8),(-30,24,2.2,1.1,1.0),(-32,20,1.4,.8,.8)]:
        z=ground(x,y)
        if z is not None and path_distance(x,y)>rx+3.5:prism(x,y,z-.07,rx,ry,h,22,5,.3);props.append(('ruin-fragment',x,y,z,h))
    # Large sun-ray relief carved into the plateau face, not a label or modern prop.
    center=np.array([31.2,-9.08,8.1]);rr=[tuple(center+[math.cos(i*math.tau/10)*1.0,0,math.sin(i*math.tau/10)*1.0])for i in range(10)]
    for k in range(10):
        B.tri(22,[tuple(center),rr[k],rr[(k+1)%10]],[(.5,.5),(0,0),(1,0)])
        ang=(k+.5)*math.tau/10
        p0=center+[math.cos(ang)*1.05,0,math.sin(ang)*1.05]
        p1=center+[math.cos(ang+.10)*1.7,0,math.sin(ang+.10)*1.7]
        p2=center+[math.cos(ang-.10)*1.7,0,math.sin(ang-.10)*1.7]
        B.tri(22,[tuple(p0),tuple(p1),tuple(p2)],[(.5,0),(1,1),(0,1)])
    # Sparse dry scrub silhouette (no palms). Little branches and olive points
    # are rooted on real ground, never in the route corridor.
    def rod(a,b,r0,r1):
        a=np.asarray(a,float);b=np.asarray(b,float);d=b-a
        if np.linalg.norm(d)<.001:return
        d/=np.linalg.norm(d);u=np.cross(d,[0,0,1])
        if np.linalg.norm(u)<.03:u=np.cross(d,[0,1,0])
        u/=np.linalg.norm(u);v=np.cross(d,u)
        lo=[tuple(a+(u*math.cos(k*math.tau/4)+v*math.sin(k*math.tau/4))*r0)for k in range(4)]
        hi=[tuple(b+(u*math.cos(k*math.tau/4)+v*math.sin(k*math.tau/4))*r1)for k in range(4)]
        shell(lo,hi,18)
    for x,y in [(-31,-10),(-27,-20),(-38,7),(-22,-31),(-35,24),(-24,30),(31,-31),(39,-14),(41,6),(34,29),(4,34),(-6,-35),(25,30),(4,-22),(-7,22)]:
        z=ground(x,y)
        if z is None or path_distance(x,y)<4.2:continue
        h=.9+rng.random()*.7
        for j in range(5):
            ang=j*math.tau/5+rng.uniform(-.25,.25);a=(x,y,z-.03);mid=(x+math.cos(ang)*.4,y+math.sin(ang)*.4,z+h*.6);end=(x+math.cos(ang)*.9,y+math.sin(ang)*.9,z+h*(.75+rng.random()*.3))
            rod(a,mid,.065,.045);rod(mid,end,.045,.017)
            u=np.array([math.cos(ang),math.sin(ang),.5]);v=np.array([-math.sin(ang),math.cos(ang),.2]);p=np.array(end)
            q=[tuple(p-u*.28),tuple(p+v*.16),tuple(p+u*.31),tuple(p-v*.14)]
            B.quad(19,q);B.quad(19,q[::-1])
        props.append(('dry-scrub',x,y,z,h))
    r=B.finish();srf.check(r,'DESERT15')
    assert len(r.verts)<58000 and r.triangles()<58000
    return r,{'wall_spans':wallspans,'gate_frames':gate_info,'props':props,'triangles_before':before.triangles(),'triangles_after':r.triangles(),'vertices':len(r.verts),'approved_collision_unchanged':True}

if __name__=='__main__':
 from pathlib import Path
 import sys
 old=srf.decode(Path(sys.argv[1]).read_bytes(),'DESERT15')
 cfg=next(s for s in json.loads(Path(__file__).with_name('basic-layout-specs.json').read_text()) if s['stem']=='DESERT15')
 r,meta=style_room(old,cfg);Path(sys.argv[2]).write_bytes(srf.encode(r));print(json.dumps(meta))
