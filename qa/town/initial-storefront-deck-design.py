#!/usr/bin/env python3
"""Native storefront stone aprons and T-shaped shore deck, visual only."""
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



# Storefront paving and native wooden T deck visual update.
# Input exact approved 4379b36c TOWN000 (64,522 tris).
import math,copy
import numpy as np
PAVERS=18;EDGE=21
def redesign(room,srf):
    old=copy.deepcopy(room);B=Edit(room)
    assert room.triangles()==64522 and len(room.verts)==45598
    room.names[PAVERS]=b"KZSHAPRV"
    room.flags[PAVERS]=5
    room.names[EDGE]=b"KZSHBORD"
    room.flags[EDGE]=5
    # The original raised aprons are a handful of discrete gravel
    # rectangles; continuous real lawn/path lies under all of them.
    # Remove ONLY those exact upper apron faces and old narrow painted
    # approach strips; preserve actual building foundation surfaces.
    upper={12,13,14,15,20,21,22,23,28,29,952,953,954,955}
    old_forge_ramp={956,957}
    old_apron_skirts=set(range(106,118))|set(range(188,200))|set(range(524,532))|set(range(816,828))
    sides=set(range(0,12))|{16,17,18,19,24,25,26,27}
    for i in upper:
        p=old.verts[old.tris[7][i,:,0]]/256.
        assert .20<=p[:,2].min()<=p[:,2].max()<=.33
    # Use actual remaining support terrain as a height sampler.
    ground=copy.deepcopy(old)
    ground.tris[7]=np.asarray([t for i,t in enumerate(old.tris[7]) if i not in upper|old_forge_ramp],dtype=np.int64)
    B.t[7]=[t for i,t in enumerate(B.t[7]) if i not in upper|old_forge_ramp|sides]
    # Exact vertical faces of removed original aprons. Leaving them
    # made thin dark lines on the exposed new grassy margins.
    for i in old_apron_skirts:
        p=old.verts[old.tris[11][i,:,0]]/256.
        assert p[:,2].min()<=.02 and p[:,2].max()<=.33
    B.t[11]=[t for i,t in enumerate(B.t[11]) if i not in old_apron_skirts]
    B.t[13]=[t for i,t in enumerate(B.t[13]) if not 32<=i<124]
    # Retile already-supported adjoining foundation/stock-yard slabs
    # at their exact positions and Z rather than painting over them.
    for i in sorted(sides):
        t=old.tris[7][i];p=old.verts[t[:,0]]/256.
        uv=[(x/6.,y/6.) if i in (0,1,2,3,4,5,6,7,954,955) else (y/6.,-x/6.) for x,y,z in p]
        B.tri(PAVERS,p,uv)
    def floorz(pts):
        z,sl=sample(ground,pts,(7,8,10,12,27))
        assert np.all(z>-20), (pts,z)
        return z,sl
    stats={}
    def forecourt(name,c,t,n,sections,rotation,edgewidth=.72):
        # Sections describe a custom chamfered forecourt tapering
        # into each actual road, with small native cut-stone edging.
        c=np.array(c,dtype=float);t=np.array(t,dtype=float);n=np.array(n,dtype=float)
        det=t[0]*n[1]-t[1]*n[0]
        def XY(x,d):return c+t*x+n*d
        # Keep existing door step (where present) above the new apron;
        # the forecourt follows terrain, not the roof, window or steps.
        rows=[]
        for j,(d,l,r,h) in enumerate(sections):
            xx=[l,l+edgewidth,r-edgewidth,r]
            pts=[XY(x,d) for x in xx]
            support,_=floorz(pts)
            zz=[]
            for x,z in zip(xx,support):
                base=float(z)
                if base>.40:base=h    # native raised smith doorstep remains
                zz.append(max(h,base+.021))
            rows.append((d,xx,pts,zz,support))
        def P(row,k):
            return (float(row[2][k][0]),float(row[2][k][1]),float(row[3][k]))
        def flooruv(p):
            a=np.array(p[:2])-c;u=np.dot(a,t);v=np.dot(a,n)
            if rotation==1:return (v/6.,-u/6.)
            if rotation==2:return (-u/6.,-v/6.)
            return (u/6.,v/6.)
        for j in range(len(rows)-1):
            a,b=rows[j:j+2]
            for k in range(3):
                p=[P(a,k),P(a,k+1),P(b,k+1),P(b,k)]
                if k in (0,2):
                    # Border pattern's U follows the local path length;
                    # V across the narrow edge stone course.
                    uv=[(a[0]/4.8,0),(a[0]/4.8,1),(b[0]/4.8,1),(b[0]/4.8,0)]
                    slot=EDGE
                elif j in (0,len(rows)-2):
                    # Shallow transverse threshold/end course, no step.
                    uv=[(a[1][1]/4.8,0),(a[1][2]/4.8,0),(b[1][2]/4.8,1),(b[1][1]/4.8,1)]
                    slot=EDGE
                else:
                    uv=[flooruv(x) for x in p];slot=PAVERS
                if det<0:p=p[::-1];uv=uv[::-1]
                B.quad(slot,p,uv)
            # At the two open lawn edges, the short matching stone
            # riser extends down to the real underlying terrain, not
            # a painted tile suspended above grass.
            for k in (0,3):
                p0=P(a,k);p1=P(b,k)
                z0=min(p0[2]-.018,float(a[4][k]));z1=min(p1[2]-.018,float(b[4][k]))
                if max(p0[2]-z0,p1[2]-z1)<.055:continue
                q=[(p0[0],p0[1],z0),(p1[0],p1[1],z1),p1,p0]
                uv=[(a[0]/8.,0),(b[0]/8.,0),(b[0]/8.,(p1[2]-z1)/5.),(a[0]/8.,(p0[2]-z0)/5.)]
                if (k==0 and det>0) or (k==3 and det<0):q=q[::-1];uv=uv[::-1]
                B.quad(25,q,uv)
        # End edge is flush into real road; use small return only
        # where the existing terrain under outer shoulders drops.
        a=rows[-1]
        for k in range(3):
            p0,p1=P(a,k),P(a,k+1)
            z0=min(p0[2]-.012,float(a[4][k]));z1=min(p1[2]-.012,float(a[4][k+1]))
            if max(p0[2]-z0,p1[2]-z1)>.055:
                q=[(p0[0],p0[1],z0),(p1[0],p1[1],z1),p1,p0]
                uv=[(0,0),(math.dist(p0[:2],p1[:2])/8.,0),(math.dist(p0[:2],p1[:2])/8.,.07),(0,.07)]
                if det>0:q=q[::-1];uv=uv[::-1]
                B.quad(25,q,uv)
        stats[name]=dict(sections=len(rows),widths=[round(x[2]-x[1],2) for x in sections],door_center=c.tolist(),slope_heights=[[round(z,3) for z in row[3]] for row in rows])
    forecourt("supplies",(-8.,-50.2),(1,0),(0,1),
      [(0,-14.7,14.6,.24),(.6,-14.7,14.6,.24),(3.7,-14.3,14.25,.24),(5.5,-12.5,12.5,.21),(7.2,-7.2,7.2,.08),(7.85,-5.7,5.7,.035),(8.45,-5.7,5.7,.02)],1)
    forecourt("weapons/forge",(-46.2,-18.05),(1,0),(0,1),
      [(0,-13.2,15.55,.32),(.6,-13.2,15.55,.32),(2.7,-13.0,15.15,.32),(4.7,-11.6,14.0,.32),(6.1,-9.2,14.0,.11),(6.8,-8.8,13.0,.045),(7.4,-8.6,13.0,.02)],0)
    # Full existing forge deck frontage to matching new stone apron.
    # Restores the little exposed grass gap without hiding the timber.
    p=[(-42.78,-19.27,.32),(-30.67,-19.27,.32),(-30.67,-18.05,.32),(-42.78,-18.05,.32)]
    B.quad(PAVERS,p,[(x/6.,y/6.) for x,y,z in p])
    for x in (-30.67,-42.78):
        q=[(x,-19.27,0.),(x,-18.05,0.),(x,-18.05,.32),(x,-19.27,.32)]
        if x<-40:q=q[::-1]
        B.quad(25,q,[(0,0),(.15,0),(.15,.06),(0,.06)])
    forecourt("armor",(30.,-34.94),(1,0),(0,1),
      [(0,-9.35,9.55,.24),(.6,-9.35,9.55,.24),(3.9,-9.3,9.3,.24),(5.8,-7.8,7.65,.18),(7.2,-5.7,5.7,.08),(7.9,-5.5,5.5,.035),(8.5,-5.5,5.5,.02)],1)
    forecourt("magic",(-50.19,15.),(0,1),(1,0),
      [(0,-10.9,11.0,.23),(.6,-10.9,11.0,.23),(3.8,-10.6,10.6,.23),(5.25,-9.65,9.65,.21),(6.8,-7.1,7.1,.13),(7.45,-5.12,5.12,.055),(8.05,-5.12,5.12,.02)],2)
    # Native deck: remove exact old smooth extension and its 2 props,
    # plus first two native plank rows to integrate a longer ramp.
    old_planks=set(range(31576,31588))
    extension=set(range(36336,36368))
    for i in old_planks|extension:
        p=old.verts[old.tris[3][i,:,0]]/256.
        assert p[:,0].min()>=-51.5 and p[:,0].max()<=-44.5 and p[:,1].min()>=44.5 and p[:,1].max()<=49.15
    B.t[3]=[t for i,t in enumerate(B.t[3]) if i not in old_planks|extension]
    B.t[26]=[t for i,t in enumerate(B.t[26]) if i<10]
    # All original native stem boards from y49.16 onward stay exact.
    stem_end=49.16015625
    basez=.359375
    y0=43.75;y1=46.85
    z0=1.02734375;z1=1.20703125
    def hcross(y):return z0+(z1-z0)*(y-y0)/(y1-y0)
    def hramp(y):return z1+(basez-z1)*(y-y1)/(stem_end-y1)
    def physical(a,b):
        p=[(a[1],a[0],a[3]),(a[2],a[0],a[3]),(b[2],b[0],b[3]),(b[1],b[0],b[3])]
        B.quad(26,p,[(x/6.,y/.89) for x,y,z in p])
    def planks(a,b,idx):
        # Native SoulFu board atlas coordinates are measured from the
        # original pier's individual boards. Staggered butt joints,
        # not a smooth orange plane. Two dark original-style nails
        # per section, raised by only 0.012.
        w=b[2]-b[1];count=max(1,round(w/4.9))
        cuts=[0.]
        for k in range(1,count):cuts.append(k/count+(.035 if (idx+k)%2 else -.025))
        cuts.append(1.)
        for k,(f0,f1) in enumerate(zip(cuts,cuts[1:])):
            xa=a[1]+(a[2]-a[1])*f0;xb=a[1]+(a[2]-a[1])*f1
            xc=b[1]+(b[2]-b[1])*f1;xd=b[1]+(b[2]-b[1])*f0
            va=.008+.015*((idx+k)%3);vb=va+.047
            p=[(xa+.012,a[0]+.013,a[3]+.039),(xb-.012,a[0]+.013,a[3]+.039),
               (xc-.012,b[0]-.013,b[3]+.039),(xd+.012,b[0]-.013,b[3]+.039)]
            B.quad(3,p,[(.258,va),(.492,va),(.492,vb),(.258,vb)])
            # Nail squares use the same dark native atlas corner.
            yy=(a[0]+b[0])*.5;zz=(a[3]+b[3])*.5+.051
            for x in ((xa+xd)*.5+.17,(xb+xc)*.5-.17):
                B.quad(3,[(x-.052,yy-.052,zz),(x+.052,yy-.052,zz),(x+.052,yy+.052,zz),(x-.052,yy+.052,zz)],[(.008,.008)]*4)
    # Crossbar parallel to shore, slight bevel at its outer corners.
    bar=[]
    for i,y in enumerate(np.linspace(y0,y1,5)):
        inset=.32 if i in (0,4) else 0.
        bar.append((float(y),-55.65+inset,-40.35-inset,hcross(float(y))))
    for i,(a,b) in enumerate(zip(bar,bar[1:])):
        physical(a,b);planks(a,b,i)
    # Short feathered shore approach follows the existing diagonal
    # stone lane into the crossbar, with no abrupt threshold.
    arrival=[(43.0,-47.85,-42.15,.814),(y0,-48.65,-42.65,z0)]
    physical(arrival[0],arrival[1]);planks(arrival[0],arrival[1],9)
    ramp=[]
    for i,y in enumerate(np.linspace(y1,stem_end,4)):
        ramp.append((float(y),-51.0-.11*(i/3.),-45.0-.12*(i/3.),hramp(float(y))))
    for i,(a,b) in enumerate(zip(ramp,ramp[1:])):
        physical(a,b);planks(a,b,5+i)
    # Stem physical collision surface is restored from ramp landing to
    # original tip, same Z and native UV, original board/rail/boat unchanged.
    p=[(-51.,stem_end,basez),(-45.,stem_end,basez),(-45.,60.,basez),(-51.,60.,basez)]
    B.quad(26,p,[(x/12.,y/12.) for x,y,z in p])
    wooduv=[(.016,.016),(.234,.016),(.234,.234),(.016,.234)]
    def fascia(p0,p1,bottom0=None,bottom1=None,reverse=False):
        z0=p0[2]-.25 if bottom0 is None else bottom0;z1=p1[2]-.25 if bottom1 is None else bottom1
        q=[(p0[0],p0[1],z0),(p1[0],p1[1],z1),p1,p0];uv=wooduv
        if reverse:q=q[::-1];uv=uv[::-1]
        B.quad(3,q,uv)
    for a,b in zip(bar,bar[1:]):
        fascia((a[1],a[0],a[3]),(b[1],b[0],b[3]),reverse=True)
        fascia((a[2],a[0],a[3]),(b[2],b[0],b[3]))
    a=bar[0];fascia((a[1],a[0],a[3]),(-48.65,a[0],a[3]))
    fascia((-42.65,a[0],a[3]),(a[2],a[0],a[3]))
    a,b=arrival
    fascia((a[1],a[0],a[3]),(b[1],b[0],b[3]),reverse=True)
    fascia((a[2],a[0],a[3]),(b[2],b[0],b[3]))
    a=bar[-1]
    fascia((a[1],a[0],a[3]),(-51.,a[0],a[3]),reverse=True)
    fascia((-45.,a[0],a[3]),(a[2],a[0],a[3]),reverse=True)
    for a,b in zip(ramp,ramp[1:]):
        fascia((a[1],a[0],a[3]),(b[1],b[0],b[3]),a[3]-.38,b[3]-.38,reverse=True)
        fascia((a[2],a[0],a[3]),(b[2],b[0],b[3]),a[3]-.38,b[3]-.38)
    # Native timber piles extend down into actual shore/sand; no
    # unsupported crossbar ends or floating posts.
    def post(x,y,half,zbot,ztop,top=False):
        p=[(x-half,y-half),(x+half,y-half),(x+half,y+half),(x-half,y+half)]
        for i in range(4):
            j=(i+1)%4;a,b=p[i],p[j]
            B.quad(3,[(a[0],a[1],zbot),(b[0],b[1],zbot),(b[0],b[1],ztop),(a[0],a[1],ztop)],wooduv)
        if top:B.quad(3,[(a,b,ztop) for a,b in p],wooduv)
    supports=[]
    for x in (-55.02,-51.4,-44.6,-40.98):
        for y in (44.13,46.43):
            z,sl=floorz([(x,y)])
            bottom=min(float(z[0])-.18,hcross(y)-.25)
            top=hcross(y)-.04
            post(x,y,.18,bottom,top);supports.append((x,y,round(bottom,3),round(top,3)))
    for x in (-54.95,-41.05):
        y=46.28;post(x,y,.19,hcross(y)-.1,hcross(y)+.58,True)
    # Existing water, boat, shore geometry and foliage remain exact.
    room=B.finish()
    assert room.head==old.head and room.walls==old.walls
    assert np.array_equal(room.minimap,old.minimap)
    assert [[o.pack() for o in g] for g in room.groups]==[[o.pack() for o in g] for g in old.groups]
    assert len(room.groups[0])==38
    for i in (0,1,2,4,5,6,8,9,10,12,14,15,16,17,19,20,22,23,24,27,28,29,30,31):assert np.array_equal(room.tris[i],old.tris[i]),i
    assert room.triangles()<65000,(room.triangles())
    # Check straight physical path from stone road over the new shore
    # deck and down to the original stem's precise retained floor.
    p=[(-48.,y) for y in [42.5,43.5,43.8,44.5,45.5,46.8,47.4,48.2,49.16,50,55,59.5]]
    z,sl=sample(room,p,(7,8,10,12,18,21,26,27))
    assert np.all(z>-1) and np.max(abs(np.diff(z)))<.52,(z,sl)
    stats["deck"]=dict(width=15.30,depth=3.10,ramp_length=round(stem_end-y1,2),support_posts=supports,route_heights=z.round(3).tolist(),route_slots=sl.tolist())
    return room,stats


from PIL import Image,ImageOps
import io
def paving_textures(source):
    base=Image.open(io.BytesIO(source.read("KZPAVING.JPG"))).convert("RGB")
    assert base.size==(256,256)
    def enc(im):
        b=io.BytesIO();im.convert("RGB").save(b,"JPEG",quality=96,subsampling=0);return b.getvalue()
    # Exact native/approved stone contours and bevels, warmer small
    # pavers whose repeat is half the broader main road scale.
    stone=ImageOps.colorize(ImageOps.grayscale(base),(26,25,23),(193,179,160),(110,104,94),midpoint=125)
    # Native row of four authentic cut stones, subtly darker curb
    # course. Its long UV direction follows each shaped apron edge.
    band=base.crop((0,0,256,64))
    band=ImageOps.colorize(ImageOps.grayscale(band),(22,20,18),(165,142,108),(86,76,62),midpoint=120)
    return {"KZSHAPRV.JPG":enc(stone),"KZSHBORD.JPG":enc(band)}

def main():
    import argparse,hashlib,json
    from pathlib import Path
    from sfpipe import sdf,srf
    ap=argparse.ArgumentParser()
    ap.add_argument("--source",required=True);ap.add_argument("--out",required=True)
    args=ap.parse_args()
    a=sdf.open_source(args.source);raw=a.read("TOWN000.SRF")
    assert hashlib.sha256(raw).hexdigest()=="7840655ca5a1290eb466f47039bae3b9c0dff47e90a0f441a681a77e3a35ef9d"
    room=srf.decode(raw,"TOWN000.SRF")
    room,stats=redesign(room,srf)
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    (out/"TOWN000.SRF").write_bytes(srf.encode(room))
    for name,data in paving_textures(a).items():(out/name).write_bytes(data)
    print(json.dumps(stats,indent=2))
if __name__=="__main__":main()
