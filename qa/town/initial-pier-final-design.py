#!/usr/bin/env python3
"""Native pier approach width, planter clearance and Magic side apron final visual."""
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
def finalize(room,srf):
    old=copy.deepcopy(room);B=Edit(room)
    assert room.triangles()==64809 and len(room.verts)==46507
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
        half=(math.sqrt(2)*1.73046875)*(1-t)+2.55*t+.30*math.sin(math.pi*t)
        gb=.7071068*(1-t)+.45*t
        if rows:length+=float(np.linalg.norm(q-rows[-1][0]))
        rows.append((q,q-right*half,q+right*half,q-right*(half+gb),q+right*(half+gb),length,half))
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
    out["pier"]["total_approach_end"]=[rows[-1][3].tolist(),rows[-1][4].tolist()]
    assert np.allclose(rows[-1][3],[-51.,43.]) and np.allclose(rows[-1][4],[-45.,43.])

    # Relocate the TWO actual stone planters (all base, rim, top
    # and native foliage faces, as a unit), not just leaf vertices.
    # Placement selected against full footprint + 0.60 grass margin,
    # native bench's stone feet/wood seat and existing deck.
    after_pier=B.finish()
    def ground(pts):
        return sample(after_pier,pts,(7,8,10,12,18,21,26,27))
    planter_specs=[
        ("near",(-37.,40.),(-38.,43.25),3.4,2.4,.3203125,{4:range(1584,1600),5:range(1057,1061),28:range(781,817)}),
        ("far",(-32.,38.),(-30.75,38.75),4.6,2.454,.62890625,{4:range(1568,1584),5:range(1053,1057),28:range(745,781)})
    ]
    for name,origin,dest,w,d,z0,parts in planter_specs:
        samples=[(x,y) for x in np.linspace(dest[0]-w/2-.60,dest[0]+w/2+.60,25) for y in np.linspace(dest[1]-d/2-.60,dest[1]+d/2+.60,19)]
        zz,ss=ground(samples);assert np.all(ss==8),(name,np.unique(ss,return_counts=True))
        fp=[(x,y) for x in np.linspace(dest[0]-w/2,dest[0]+w/2,19) for y in np.linspace(dest[1]-d/2,dest[1]+d/2,15)]
        z,sl=ground(fp);assert np.all(sl==8)
        # Lower stone foundation is buried a little into the lowest
        # lawn point. Highest terrain remains below the rim/foliage.
        newbase=float(z.min())-.035
        assert z.max()-newbase<.56,(name,z.min(),z.max())
        delta=np.array([dest[0]-origin[0],dest[1]-origin[1],newbase-z0])
        bmin=np.full(3,999.);bmax=np.full(3,-999.)
        for slot,inds in parts.items():
            for i in inds:
                t=B.t[slot][i]
                p=np.asarray([B.v[v] for v,u in t],float)/256.
                assert np.max(abs(p[:,:2]-origin),axis=0)[0]<w/2+.2
                assert np.max(abs(p[:,:2]-origin),axis=0)[1]<d/2+.2
                q=p+delta
                B.t[slot][i]=tuple((B.vi(a),u) for a,(v,u) in zip(q,t))
                bmin=np.minimum(bmin,q.min(0));bmax=np.maximum(bmax,q.max(0))
        out[name+"_planter"]=dict(center=dest,old_center=origin,base_height=round(newbase,3),
            terrain_range=[round(float(z.min()),3),round(float(z.max()),3)],
            footprint_margin=.6,grass_samples=int(len(ss)),bounds=[bmin.round(3).tolist(),bmax.round(3).tolist()])
    # Two real original CBARREL records lie on an obsolete detached
    # rectangular gravel slab at (-59.801..-53.5,27.5..33.699).
    # Remove its TOP and original vertical skirt; build a contiguous
    # supported stone side forecourt joined to actual Magic foundation.
    for i in (0,1):
        v=old.verts[old.tris[7][i,:,0]]/256.
        assert v[:,0].min()>=-59.81 and v[:,0].max()<=-53.49 and v[:,1].min()>=27.49 and v[:,1].max()<=33.71
    # Pier patch rebuilt B.t[7], so locate exact unchanged pad face
    # records by their original coordinates/UV rather than assume index.
    padkeys={tuple(tuple(x) for x in old.tris[7][i]) for i in (0,1)}
    n0=len(B.t[7]);B.t[7]=[t for t in B.t[7] if tuple(tuple(x) for x in t) not in padkeys]
    assert n0-len(B.t[7])==2
    for i in range(500,508):
        v=old.verts[old.tris[11][i,:,0]]/256.
        assert v[:,0].min()>=-59.81 and v[:,0].max()<=-53.49 and v[:,1].min()>=27.49 and v[:,1].max()<=33.71
    B.t[11]=[t for i,t in enumerate(B.t[11]) if not 500<=i<508]
    # Original Magic side foundation (native paver slot18) ends at
    # y25.8984 and z.3203. Same exact paver phase on the new annex.
    # The two original barrels at (-56,30),(-58,32) retain positions.
    srows=[(25.8984375,-60.45,-52.85,.3203125),
           (26.55,-60.45,-52.85,.31),
           (29.2,-60.45,-52.85,.28125),
           (33.65,-60.45,-52.85,.28125),
           (34.25,-59.95,-53.35,.28125)]
    border=.64
    for j,(a,b) in enumerate(zip(srows,srows[1:])):
        xa=[a[1],a[1]+border,a[2]-border,a[2]]
        xb=[b[1],b[1]+border,b[2]-border,b[2]]
        for k in range(3):
            p=[(xa[k],a[0],a[3]),(xa[k+1],a[0],a[3]),(xb[k+1],b[0],b[3]),(xb[k],b[0],b[3])]
            if k==1 and j<len(srows)-2:
                uv=[(y/6.,-x/6.) for x,y,z in p];slot=18
            elif k==1:
                uv=[(xa[k]/4.8,0),(xa[k+1]/4.8,0),(xb[k+1]/4.8,1),(xb[k]/4.8,1)];slot=21
            else:
                uv=[(a[0]/4.8,0),(a[0]/4.8,1),(b[0]/4.8,1),(b[0]/4.8,0)];slot=21
            B.quad(slot,p,uv)
        for k in (0,3):
            p0=(xa[k],a[0],a[3]);p1=(xb[k],b[0],b[3])
            z,sl=ground([p0[:2],p1[:2]])
            # Underlying source lawn at y25.9 is slightly below the
            # original foundation, vertical face is genuine footing.
            z0=min(p0[2]-.01,float(z[0]));z1=min(p1[2]-.01,float(z[1]))
            q=[(p0[0],p0[1],z0),(p1[0],p1[1],z1),p1,p0]
            uv=[(a[0]/8.,0),(b[0]/8.,0),(b[0]/8.,.06),(a[0]/8.,.06)]
            if k==0:q=q[::-1];uv=uv[::-1]
            B.quad(25,q,uv)
    a=srows[-1];p0=(a[1],a[0],a[3]);p1=(a[2],a[0],a[3])
    z,sl=ground([p0[:2],p1[:2]])
    B.quad(25,[(p1[0],p1[1],float(z[1])),(p0[0],p0[1],float(z[0])),p0,p1],[(0,0),(1,0),(1,.06),(0,.06)])
    out["barrel_side_apron"]=dict(join_y=25.8984375,outer_y=34.25,footprint_width=7.6,barrels=[[-56,30],[-58,32]])
    room=B.finish()
    assert old.head==room.head and old.walls==room.walls and np.array_equal(old.minimap,room.minimap)
    assert [[o.pack() for o in g] for g in old.groups]==[[o.pack() for o in g] for g in room.groups]
    assert len(room.groups[0])==38
    for k in (0,1,2,3,6,9,12,13,15,16,17,19,20,22,23,24,26,27,29,30,31):assert np.array_equal(room.tris[k],old.tris[k]),k
    assert room.triangles()<65000,room.triangles()
    return room,out

if __name__=="__main__":
    import argparse,hashlib,json
    from pathlib import Path
    from sfpipe import sdf,srf
    ap=argparse.ArgumentParser();ap.add_argument("--source",required=True);ap.add_argument("--out",required=True);args=ap.parse_args()
    a=sdf.open_source(args.source);raw=a.read("TOWN000.SRF")
    assert hashlib.sha256(raw).hexdigest()=="9ce04d5f0e5bfde9f71c68b1494c321747c0146fafb5fc258092cb71b172146d"
    r=srf.decode(raw,"TOWN000.SRF");r,stats=finalize(r,srf)
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True);(out/"TOWN000.SRF").write_bytes(srf.encode(r));print(json.dumps(stats,indent=2))
