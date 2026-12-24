#!/usr/bin/env python3
"""Native initial-town road junction reconstruction, visual only."""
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



# Native planar junction reconstruction. No raised road overlays.
import numpy as np,math,copy
def cross2(a,b):return float(a[0]*b[1]-a[1]*b[0])
def area2(p):
    if len(p)<3:return 0.
    return .5*sum(cross2(a[:2],b[:2]) for a,b in zip(p,p[1:]+p[:1]))
def xy(poly):return [np.asarray(p,float) for p in poly]
def ccw(poly):
    p=xy(poly);return p if area2(p)>0 else p[::-1]
def clean(poly):
    out=[]
    for v in poly:
        if not out or np.linalg.norm(v-out[-1])>1e-7:out.append(v)
    if len(out)>1 and np.linalg.norm(out[0]-out[-1])<1e-7:out.pop()
    return out if len(out)>=3 else []
def split(poly,a,b):
    if not poly:return [],[]
    d=b[:2]-a[:2];inn=[];out=[]
    for p,q in zip(poly,poly[1:]+poly[:1]):
        s=cross2(d,p[:2]-a[:2]);t=cross2(d,q[:2]-a[:2])
        if s>=-1e-8:inn.append(p)
        if s<=1e-8:out.append(p)
        if (s>1e-8 and t<-1e-8) or (s<-1e-8 and t>1e-8):
            v=p+(q-p)*(s/(s-t));inn.append(v);out.append(v)
    return clean(inn),clean(out)
def clip(poly,mask):
    left=poly;outs=[]
    for a,b in zip(mask,mask[1:]+mask[:1]):
        left,o=split(left,a,b)
        if o:outs.append(o)
        if not left:break
    return left,outs
def valid(p):return len(p)>=3 and abs(area2(p))>2e-4
def convex(p):
    return all(cross2(b-a,c-b)>=-1e-6 for a,b,c in zip(p,p[1:]+p[:1],p[2:]+p[:2]))
def rect(x0,y0,x1,y1):return ccw([(x0,y0),(x1,y0),(x1,y1),(x0,y1)])
def materialpoly(slot,poly,uv):
    p=ccw(poly);return slot,p,uv
def pointin(p,poly):
    # Point-in-simple-polygon by ray casting; points purposely sampled
    # away from exact boundaries for coverage accounting.
    x,y=p;inside=False
    for a,b in zip(poly,poly[1:]+poly[:1]):
        if ((a[1]>y)!=(b[1]>y)) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:inside=not inside
    return inside
def eartri(poly):
    p=ccw(poly);ids=list(range(len(p)));out=[]
    def triin(q,a,b,c):
        return min(cross2(b-a,q-a),cross2(c-b,q-b),cross2(a-c,q-c))>=-1e-8
    turns=0
    while len(ids)>3:
        found=False
        for j,k in enumerate(ids):
            i=ids[j-1];l=ids[(j+1)%len(ids)];a,b,c0=p[i],p[k],p[l]
            if cross2(b-a,c0-b)<=1e-8:continue
            if any(triin(p[v],a,b,c0) for v in ids if v not in (i,k,l)):continue
            out.append((a,b,c0));ids.pop(j);found=True;break
        if not found:
            # Rounding can produce a truly collinear redundant point;
            # never emit a degenerate face.
            for j,k in enumerate(ids):
                i=ids[j-1];l=ids[(j+1)%len(ids)]
                if abs(cross2(p[k]-p[i],p[l]-p[k]))<1e-7:
                    ids.pop(j);found=True;break
        if not found:raise ValueError(("ear clipping failed",p,ids))
        turns+=1
        assert turns<2*len(p)
    if len(ids)==3 and abs(cross2(p[ids[1]]-p[ids[0]],p[ids[2]]-p[ids[0]]))>1e-8:
        out.append(tuple(p[i] for i in ids))
    return out
def graveluv(p):return p[0]/12.,p[1]/12.
def off(poly,w=.70):
    # Bevel an acute corner rather than leaving an overlong miter.
    p=ccw(poly);q=[]
    for i,b in enumerate(p):
        a=p[i-1];c=p[(i+1)%len(p)]
        u=(b-a)/np.linalg.norm(b-a);v=(c-b)/np.linalg.norm(c-b)
        n=np.array([u[1],-u[0]]);m=np.array([v[1],-v[0]])
        bis=n+m;den=np.dot(bis,n)
        if abs(den)<1e-8:q.extend([b+n*w,b+m*w])
        else:
            z=bis*w/den
            if np.linalg.norm(z)>w*1.8:q.extend([b+n*w,b+m*w])
            else:q.append(b+z)
    return ccw(q)
def make_junctions(room,srf):
    old=copy.deepcopy(room);B=Edit(room)
    assert room.triangles()==64784 and len(room.verts)==46080
    # Old diagonal approach, exact native wooden ramp only; retain
    # every board of the T crossbar, stem, underlying support and boat.
    rm3=set(range(36396,36402))|set(range(36436,36444))
    for i in rm3:
        p=old.verts[old.tris[3][i,:,0]]/256.
        assert p[:,1].min()>=42.99 and p[:,1].max()<=43.76
    B.t[3]=[t for i,t in enumerate(B.t[3]) if i not in rm3]
    B.t[26]=[t for i,t in enumerate(B.t[26]) if i not in (18,19)]
    # Original centered T-shape front is y43.75. A perpendicular
    # ramp centered on its actual stem at x=-48 meets new curved lane.
    x0,x1=-51.,-45.;y0,y1=43.,43.75;z0,z1=.8125,1.02734375
    B.quad(26,[(x0,y0,z0),(x1,y0,z0),(x1,y1,z1),(x0,y1,z1)],
           [(x/6.,y/.89) for x,y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]])
    B.quad(3,[(x0+.012,y0+.013,z0+.039),(x1-.012,y0+.013,z0+.039),(x1-.012,y1-.013,z1+.039),(x0+.012,y1-.013,z1+.039)],[(.258,.008),(.492,.008),(.492,.055),(.258,.055)])
    yy=(y0+y1)/2;zz=(z0+z1)/2+.051
    for x in (x0+.17,x1-.17):
        B.quad(3,[(x-.052,yy-.052,zz),(x+.052,yy-.052,zz),(x+.052,yy+.052,zz),(x-.052,yy+.052,zz)],[(.008,.008)]*4)
    uv=[(.016,.016),(.234,.016),(.234,.234),(.016,.234)]
    for a,b in [((-55.328125,y1,z1),(x0,y1,z1)),((x1,y1,z1),(-40.671875,y1,z1)),((x1,y0,z0),(x1,y1,z1)),((x0,y1,z1),(x0,y0,z0))]:
        B.quad(3,[(a[0],a[1],a[2]-.25),(b[0],b[1],b[2]-.25),b,a],uv)
    # Keep a cache of actual terrain height at every new shared vertex.
    # Patch edges match source terrain; no floating or duplicated floor.
    def patch(name,mask,layers,h_override=None):
        mask=ccw(mask);assert convex(mask),name
        bb=np.asarray(mask);mn=bb.min(0);mx=bb.max(0)
        boundpts=[]
        # Cloth, building, vegetation, native water and road outside
        # these very local masks are unchanged. Cut actual terrain
        # records; retain the exact source UVs on their outside pieces.
        affected=(7,8,10,14,18,21,25)
        for slot in affected:
            ts=B.t[slot];keep=[];pending=[]
            for t in ts:
                p=np.array([B.v[v] for v,u in t],dtype=float)/256.
                if p[:,2].max()>2.2 or np.any(p[:,:2].max(0)<mn-1e-7) or np.any(p[:,:2].min(0)>mx+1e-7):
                    keep.append(t);continue
                if slot==25 and p[:,2].min()>.55:keep.append(t);continue
                uu=np.array([B.uv[u] for v,u in t],dtype=float)/256.
                pp=[np.r_[v,u] for v,u in zip(p,uu)]
                inside,outside=clip(pp,mask)
                # For vertical old skirt faces, 3D area can be real
                # even when projected XY area is zero.
                def valid3(poly):
                    if len(poly)<3:return False
                    a=poly[0][:3];return any(np.linalg.norm(np.cross(poly[j][:3]-a,poly[j+1][:3]-a))>1e-5 for j in range(1,len(poly)-1))
                if not valid3(inside):keep.append(t);continue
                for v in inside:
                    for a,b in zip(mask,mask[1:]+mask[:1]):
                        if abs(cross2(b-a,v[:2]-a))<1e-5:boundpts.append(v[:2]);break
                pending.extend(o for o in outside if valid3(o))
            B.t[slot]=keep
            for o in pending:
                for j in range(1,len(o)-1):
                    a=[o[k] for k in (0,j,j+1)]
                    B.tri(slot,[v[:3] for v in a],[v[3:5] for v in a])
        # Direct disjoint planar regions with shared edge vertices:
        # explicit continuous road polygons, narrow bevel gravel and
        # court border and the surrounding lawn, no layer stacking.
        assigned=layers
        A=sum(area2(p) for _,p,_ in assigned)
        assert abs(A-area2(mask))<.06,(name,A,area2(mask))
        # Dense direct coverage check, away from triangle edges.
        samplepts=[(x,y) for x in np.arange(mn[0]+.173,mx[0],.47) for y in np.arange(mn[1]+.219,mx[1],.47)]
        checked=0
        for v in samplepts:
            if not pointin(v,mask):continue
            k=sum(pointin(v,p) for _,p,_ in assigned);assert k==1,(name,v,k)
            checked+=1
        graph=[v for _,p,_ in assigned for v in p]+boundpts
        graph=np.asarray(list({tuple(np.round(v,6)) for v in graph}),float)
        def subdivide(a,b):
            d=b-a;dd=np.dot(d,d)
            if dd<1e-6:return [a]
            t=((graph-a)@d)/dd
            off0=np.linalg.norm((graph-a)-t[:,None]*d,axis=1)
            cuts=list(t[(off0<1e-5)&(t>1e-5)&(t<1-1e-5)])
            return [a+d*t for t in sorted({0.,*map(lambda x:round(float(x),9),cuts)})]
        pieces=[];allpts={}
        for slot,p,uvf in assigned:
            ed=[v for a,b in zip(p,p[1:]+p[:1]) for v in subdivide(a,b)]
            ed=clean(ed)
            for t in eartri(ed):
                # A few long terrain ears get an interior sample,
                # preserving native slope without excess geometry.
                if abs(area2(list(t)))>20 and max(np.linalg.norm(t[i]-t[(i+1)%3]) for i in range(3))>9:
                    q=np.mean(t,axis=0);tt=[(t[i],t[(i+1)%3],q) for i in range(3)]
                else:tt=[t]
                for q in tt:
                    for v in q:allpts[tuple(np.round(v,7))]=v
                    pieces.append((slot,q,uvf))
        points=list(allpts.values())
        z,ss=sample(old,points,(7,8,10,18,21,27))
        assert np.all(z>-20),(name,np.asarray(points)[z<-20])
        H={}
        for v,h in zip(points,z):
            if h_override is not None:h=h_override(v,float(h),mask)
            H[tuple(np.round(v,7))]=float(h)
        for slot,t,uvf in pieces:
            pp=[(float(v[0]),float(v[1]),H[tuple(np.round(v,7))]) for v in t]
            B.tri(slot,pp,[uvf(v) for v in t])
        return dict(area=round(A,2),regions=len(assigned),vertices=len(H),faces=len(pieces),coverage_samples=checked,bounds=[mn.tolist(),mx.tolist()])
    out={}
    # Supply court: tail and roadside border end at the precise old
    # 10ft paving/0.7ft gravel road edges, no transverse curb on road.
    genmask=rect(-18.,-43.,0.,-37.)
    roaduv=lambda p:((p[1]+42.9)/12.,-(p[0]+8.)/12.)
    cuv=lambda p:((p[1]+50.2)/6.,-(p[0]+8.)/6.)
    def genedge(p):
        f=np.clip((p[1]+43.)/.75,0,1);left=-15.2+1.5*f;right=-.8-1.5*f
        return ((p[1]+50.2)/4.8,(p[0]-left)/.72 if p[0]<-8 else (p[0]-(right-.72))/.72)
    gen=[materialpoly(10,rect(-13,-42.25,-3,-37),roaduv),
        materialpoly(18,[(-14.48,-43),(-1.52,-43),(-3,-42.25),(-13,-42.25)],cuv),
        materialpoly(21,[(-15.2,-43),(-14.48,-43),(-13,-42.25),(-13.7,-42.25)],genedge),
        materialpoly(21,[(-1.52,-43),(-.8,-43),(-2.3,-42.25),(-3,-42.25)],genedge),
        materialpoly(7,rect(-13.7,-42.25,-13,-37),graveluv),
        materialpoly(7,rect(-3,-42.25,-2.3,-37),graveluv),
        materialpoly(8,[(-18,-43),(-15.2,-43),(-13.7,-42.25),(-13.7,-37),(-18,-37)],graveluv),
        materialpoly(8,[(-.8,-43),(0,-43),(0,-37),(-2.3,-37),(-2.3,-42.25)],graveluv)]
    out["supplies"]=patch("supplies",genmask,gen)
    # Magic court: east-facing native pavers joining the exact road,
    # gravel border follows the same direction and terminates at edge.
    magmask=rect(-44.94140625,4.75,-33.,25.25)
    roadm=lambda p:(-p[0]/12.-.6667,-p[1]/12.+1.25)
    cuvm=lambda p:(-(p[1]-15.)/6.,-(p[0]+50.19)/6.)
    def medge(p):
        f=np.clip((p[0]+44.94140625)/2.79140625,0,1);l=5.3515625+(9.35-5.3515625)*f;r=24.6484375+(20.65-24.6484375)*f
        return ((p[0]+50.19)/4.8,(p[1]-l)/.72 if p[1]<15 else (p[1]-(r-.72))/.72)
    mag=[materialpoly(10,rect(-42.15,10.05,-33,19.95),roadm),
        materialpoly(18,[(-44.94140625,6.0703125),(-42.15,10.05),(-42.15,19.95),(-44.94140625,23.9296875)],cuvm),
        materialpoly(21,[(-44.94140625,5.3515625),(-42.15,9.35),(-42.15,10.05),(-44.94140625,6.0703125)],medge),
        materialpoly(21,[(-44.94140625,23.9296875),(-42.15,19.95),(-42.15,20.65),(-44.94140625,24.6484375)],medge),
        materialpoly(7,rect(-42.15,9.35,-33,10.05),graveluv),
        materialpoly(7,rect(-42.15,19.95,-33,20.65),graveluv),
        materialpoly(8,[(-44.94140625,4.75),(-33,4.75),(-33,9.35),(-42.15,9.35),(-44.94140625,5.3515625)],graveluv),
        materialpoly(8,[(-44.94140625,24.6484375),(-42.15,20.65),(-33,20.65),(-33,25.25),(-44.94140625,25.25)],graveluv)]
    out["magic"]=patch("magic",magmask,mag)
    # Raised forge patio merges into the broad west-east lane. The
    # old sharp gravel wedge at the outside bend is paved/grass anew.
    wepmask=rect(-59.,-13.35,-28.,-5.8)
    roadw=lambda p:(-p[0]/12.-.6667,-p[1]/12.-1.0326)
    cw=lambda p:((p[0]+46.2)/6.,(p[1]+18.05)/6.)
    def wedge(p):
        f=np.clip((p[1]+13.35)/2.6,0,1);l=-57.8+3.2*f;r=-32.2-1.*f
        return ((p[1]+18.05)/4.8,(p[0]-l)/.72 if p[0]<-46.2 else (p[0]-(r-.72))/.72)
    wt=-11.9+(-13.35+11.9)*((-33.1+46.5)/(-32.2+46.5))
    wl=[
      materialpoly(10,[(-54.8,-11.9),(-46.5,-11.9),(-32.2,-13.35),(-28,-13.35),(-28,-7.45),(-46.25,-7.45),(-52.7,-9.65),(-54.8,-10.75)],roadw),
      materialpoly(18,[(-57.08,-13.35),(-32.92,-13.35),(-33.1,wt),(-46.5,-11.9),(-54.8,-11.9)],cw),
      materialpoly(21,[(-57.8,-13.35),(-57.08,-13.35),(-54.8,-11.9),(-55.5,-11.9)],wedge),
      materialpoly(21,[(-32.92,-13.35),(-32.2,-13.35),(-33.1,wt)],wedge),
      materialpoly(7,[(-55.5,-11.9),(-54.8,-11.9),(-54.8,-10.75),(-52.7,-9.65),(-46.25,-7.45),(-28,-7.45),(-28,-6.75),(-46.36,-6.75),(-53.,-9.),(-55.5,-10.45)],graveluv),
      materialpoly(8,[(-59,-13.35),(-57.8,-13.35),(-55.5,-11.9),(-55.5,-10.45),(-53.,-9.),(-46.36,-6.75),(-28,-6.75),(-28,-5.8),(-59,-5.8)],graveluv)]
    out["weapons"]=patch("weapons",wepmask,wl)
    # Armor junction: preserve western lane, reconstruct its
    # curved branching node from non-overlapping native paving
    # polygons. One UV transform for all road pieces in the crossing.
    armmask=rect(17.,-30.,44.5,-21.)
    roada=lambda p:(p[0]/12.+.67,p[1]/12.+2.42)
    ca=lambda p:((p[1]+34.94)/6.,-(p[0]-30.)/6.)
    def aedge(p):
        f=np.clip((p[1]+30.)/1.8,0,1);l=21.55+2.1*f;r=38.35-2.1*f
        return ((p[1]+34.94)/4.8,(p[0]-l)/.72 if p[0]<30 else (p[0]-(r-.72))/.72)
    artop=-29.15+(1.1/4.5)*(35.3-31.5)
    edgeright=36.+2.35*(.70/1.95)
    al=[
      materialpoly(10,[(17,-30),(21.55,-30),(24,-29.15),(31.5,-29.15),(36,-28.05),(43.25,-28.05),(44.5,-28.25),(44.5,-21),(34,-21),(34,-23.3),(33.3,-24),(17,-24)],roada),
      materialpoly(18,[(22.27,-30),(37.63,-30),(35.3,artop),(31.5,-29.15),(24.72,-29.15)],ca),
      materialpoly(21,[(21.55,-30),(22.27,-30),(24.72,-29.15),(24,-29.15)],aedge),
      materialpoly(21,[(37.63,-30),(38.35,-30),(36,-28.05),(35.3,artop)],aedge),
      materialpoly(7,[(17,-24),(33.3,-24),(34,-23.3),(34,-21),(33.3,-21),(33.3,-22.6),(32.6,-23.3),(17,-23.3)],graveluv),
      materialpoly(8,[(17,-23.3),(32.6,-23.3),(33.3,-22.6),(33.3,-21),(17,-21)],graveluv),
      materialpoly(7,[(36,-28.05),(43.25,-28.05),(44.5,-28.25),(44.5,-29),(43.25,-28.75),(edgeright,-28.75)],graveluv),
      materialpoly(8,[(38.35,-30),(44.5,-30),(44.5,-29),(43.25,-28.75),(edgeright,-28.75)],graveluv)]
    out["armor"]=patch("armor",armmask,al)
    # Pierce the old diagonal lane at an exact existing road/gravel
    # cross-section. Curve its centerline smoothly to end perpendicular
    # to the T crossbar, same center x=-48 and native boat location.
    pmask=ccw([(-36.73046875,31.26953125),(-32.26953125,35.73046875),(-38.5,43.75),(-53.4,43.75),(-53.4,34.3)])
    P0=np.array([-34.5,33.5]);P1=np.array([-39.7,38.7]);P2=np.array([-48.,37.6]);P3=np.array([-48.,43.])
    rows=[];length=0.
    for i,t in enumerate(np.linspace(0,1,8)):
        q=(1-t)**3*P0+3*(1-t)**2*t*P1+3*(1-t)*t*t*P2+t**3*P3
        tang=3*(1-t)**2*(P1-P0)+6*(1-t)*t*(P2-P1)+3*t*t*(P3-P2)
        tang=tang/np.linalg.norm(tang);right=np.array([tang[1],-tang[0]])
        half=(math.sqrt(2)*1.73046875)*(1-t)+3.*t
        if rows:length+=float(np.linalg.norm(q-rows[-1][0]))
        rows.append((q,q-right*half,q+right*half,q-right*(half+.7071068),q+right*(half+.7071068),length,half))
    def quad_uv(quad,uvs):
        p=np.array(quad,float);u=np.array(uvs,float)
        mats=[]
        for idx in ((0,1,2),(0,2,3)):
            a=p[list(idx)];v=u[list(idx)];M=np.c_[a,np.ones(3)]
            trans=np.linalg.solve(M,v);mats.append((a,trans))
        def fn(q):
            q=np.array(q,float)
            for a,m in mats:
                if all(cross2(b-a0,q-a0)>=-1e-5 for a0,b in zip(a,np.roll(a,-1,axis=0))):
                    return tuple(np.r_[q,1]@m)
            return tuple(np.r_[q,1]@mats[0][1])
        return fn
    pl=[];gr=[]
    # Original anchor transform U=0.53, V=0 at center, increasing
    # along rail axis and decreasing to right, exact native tile scale.
    for a,b in zip(rows,rows[1:]):
        quad=[a[1],a[2],b[2],b[1]]
        uv=[(.53+a[5]/12.,a[6]/12.),(.53+a[5]/12.,-a[6]/12.),(.53+b[5]/12.,-b[6]/12.),(.53+b[5]/12.,b[6]/12.)]
        pl.append(materialpoly(10,quad,quad_uv(quad,uv)))
        gr.append(materialpoly(7,[a[3],a[1],b[1],b[3]],graveluv));gr.append(materialpoly(7,[a[2],a[4],b[4],b[2]],graveluv))
    def pierheight(p,h,mask):
        # From the last third of the curved path, rise unobtrusively
        # to exact native approach ramp start. Existing grass/sand
        # levels at patch perimeter still match the source terrain.
        x,y=p
        if y>41.1 and abs(x+48)<3.71 and y<=43.0+1e-6:
            desired=.8125-max(0.,43.-y)*.13
            h=max(h,desired)
        return h
    lf=[r[3] for r in rows];rt=[r[4] for r in rows]
    topL=np.array([lf[-1][0],43.75]);topR=np.array([rt[-1][0],43.75])
    pgrass=[
       materialpoly(8,lf+[topL,np.array([-53.4,43.75]),np.array([-53.4,34.3])],graveluv),
       materialpoly(8,[rt[0],np.array([-38.5,43.75]),topR]+rt[:0:-1],graveluv),
       materialpoly(8,[lf[-1],rt[-1],topR,topL],graveluv)]
    out["pier"]=patch("pier",pmask,pl+gr+pgrass,pierheight)
    out["pier"]["centerline"]=[r[0].round(3).tolist() for r in rows]
    out["pier"]["road_end"]=[rows[-1][1].tolist(),rows[-1][2].tolist()]
    # Exact obsolete gravel sliver just north of the forge remesh.
    # Its source plane is already lawn-level; retile the original
    # triangle, not an overlay or a new patch.
    key=sorted([(-11708,-1485,0),(-12032,-1024,0),(-12032,-1485,0)])
    # Quantized source intersection x is -45.734375 = -11708.
    rem=[]
    for i,t in enumerate(B.t[7]):
        pts=sorted(tuple(B.v[v]) for v,u in t)
        if pts==key:rem.append(i)
    assert len(rem)==1,rem
    idx=rem[0];tri=B.t[7][idx];p=np.asarray([B.v[v] for v,u in tri],float)/256.
    B.t[7].pop(idx);B.tri(8,p,[(x/12.,y/12.) for x,y,z in p])
    out["weapons"]["retiled_old_gravel_slivers"]=1
    # The native assembled-room index is 16-bit. Re-tessellate only
    # fully surrounded vertices on exactly flat, affine-textured
    # terrain fans. Their outer silhouette, plane, UVs and collision
    # are unchanged. No building, prop or vegetation polygon removed.
    from collections import defaultdict,Counter
    def collapse_flat(slot,target):
        done=0;passes=0
        while sum(len(x) for x in B.t)>target and passes<12:
            passes+=1
            ts=B.t[slot];inc=defaultdict(list)
            for j,t in enumerate(ts):
                for vi,ui in t:inc[tuple(B.v[vi])].append(j)
            dead=set();add=[]
            for center,indices in inc.items():
                if sum(len(x) for x in B.t)-len(dead)+len(add)<=target:break
                if len(indices)<4 or any(i in dead for i in indices):continue
                if not all(all(B.v[vi][2]==center[2] for vi,ui in ts[i]) for i in indices):continue
                adj=defaultdict(list);attr={};areas=0.;good=True
                for i in indices:
                    tt=ts[i];coords=[tuple(B.v[vi]) for vi,ui in tt];uvs=[B.uv[ui] for vi,ui in tt]
                    if coords.count(center)!=1:good=False;break
                    p=np.asarray(coords,float)/256.
                    ar=cross2(p[1,:2]-p[0,:2],p[2,:2]-p[0,:2])*.5
                    if ar<=1e-7:good=False;break
                    areas+=ar
                    for q,vu in zip(coords,tt):
                        if q in attr and B.uv[attr[q][1]]!=B.uv[vu[1]]:good=False;break
                        attr[q]=vu
                    if not good:break
                    a,b=[q for q in coords if q!=center]
                    adj[a].append(b);adj[b].append(a)
                if not good or len(adj)<4 or any(len(v)!=2 for v in adj.values()):continue
                # Every original UV lies on a single affine mapping to
                # within one native 1/256 UV integer (original rounding).
                Q=np.array(list(attr),float);U=np.array([B.uv[vu[1]] for vu in attr.values()],float)
                mat=np.c_[Q[:,:2],np.ones(len(Q))]
                ll=np.linalg.lstsq(mat,U,rcond=None)[0]
                if np.max(abs(mat@ll-U))>0.8:continue
                start=min(adj);loop=[start];prev=None;at=start
                while True:
                    nxt=next((x for x in adj[at] if x!=prev),None)
                    if nxt is None:good=False;break
                    if nxt==start:break
                    if nxt in loop:good=False;break
                    loop.append(nxt);prev,at=at,nxt
                    if len(loop)>len(adj):good=False;break
                if not good or len(loop)!=len(adj):continue
                poly=ccw([np.asarray(q[:2],float)/256. for q in loop])
                if abs(area2(poly)-areas)>.0005:continue
                try:tri=eartri(poly)
                except ValueError:continue
                if len(tri)>=len(indices) or abs(sum(area2(list(q)) for q in tri)-areas)>.0005:continue
                for t in tri:
                    rawkey=[(round(v[0]*256),round(v[1]*256),center[2]) for v in t]
                    add.append(tuple(attr[q] for q in rawkey))
                dead.update(indices);done+=len(indices)-len(tri)
            if not dead:break
            B.t[slot]=[t for j,t in enumerate(ts) if j not in dead]+add
        return done
    target=64810
    opt={}
    for slot in (8,7,10,18,21):
        if sum(len(x) for x in B.t)<=target:break
        n=collapse_flat(slot,target)
        if n:opt[slot]=n
    out["mesh_equivalence"]=dict(removed_faces=sum(opt.values()),by_slot=opt,exact_flat_affine_fans=True)
    room=B.finish()
    assert room.head==old.head and room.walls==old.walls
    assert np.array_equal(room.minimap,old.minimap)
    assert [[o.pack() for o in g] for g in room.groups]==[[o.pack() for o in g] for g in old.groups]
    assert len(room.groups[0])==38
    for i in (0,1,2,4,5,6,9,11,12,13,15,16,17,19,20,22,23,24,27,28,29,30,31):
        assert np.array_equal(room.tris[i],old.tris[i]),i
    assert room.triangles()<65000,room.triangles()
    return room,out

if __name__=="__main__":
    import argparse,hashlib,json
    from pathlib import Path
    from sfpipe import sdf,srf
    ap=argparse.ArgumentParser();ap.add_argument("--source",required=True);ap.add_argument("--out",required=True);args=ap.parse_args()
    a=sdf.open_source(args.source);raw=a.read("TOWN000.SRF")
    assert hashlib.sha256(raw).hexdigest()=="fed60ce27c1d011470d136f7b739ca78f407ed3dcac9b7b9ce916fa66ba51bd9"
    r=srf.decode(raw,"TOWN000.SRF");r,stats=make_junctions(r,srf)
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True);(out/"TOWN000.SRF").write_bytes(srf.encode(r));print(json.dumps(stats,indent=2))
