"""Native room authoring: genuine arbitrary floor domains and flag-5 gate spans.
A nonconvex polygon is ear-triangulated; intersecting each native terrain face
with its non-overlapping ears preserves the actual plane and coverage. No hole
is filled, no rectangular outside geometry is kept, no runtime code involved.
"""
import math
import numpy as np
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def signed_area(p):return .5*sum(a[0]*b[1]-b[0]*a[1]for a,b in zip(p,p[1:]+p[:1]))
def inside_triangle(p,a,b,c):return min(cross(a,b,p),cross(b,c,p),cross(c,a,p))>=-1e-8
def ear_triangles(poly):
    p=[tuple(map(float,x))for x in poly];assert signed_area(p)>0,"domain must be CCW"
    ids=list(range(len(p)));out=[]
    while len(ids)>3:
        found=False
        for j,i in enumerate(ids):
            a,b,c=ids[j-1],i,ids[(j+1)%len(ids)]
            if cross(p[a],p[b],p[c])<=1e-7:continue
            if any(inside_triangle(p[ix],p[a],p[b],p[c])for ix in ids if ix not in (a,b,c)):continue
            out.append([p[a],p[b],p[c]]);ids.pop(j);found=True;break
        assert found,("self-intersecting/degenerate domain",poly)
    out.append([p[i]for i in ids])
    assert abs(sum(signed_area(t)for t in out)-signed_area(p))<1.e-5
    return out
def clip_face(face,ear):
    poly=[np.array(p,float) for p in face]
    for a,b in zip(ear,ear[1:]+ear[:1]):
        if len(poly)<3:return []
        out=[]
        for p,q in zip(poly,np.roll(poly,-1,axis=0)):
            x=cross(a,b,p);y=cross(a,b,q);ip=x>=-1e-8;iq=y>=-1e-8
            if ip:out.append(p)
            if ip!=iq:out.append(p+(q-p)*x/(x-y))
        poly=out
    return poly
def area_xy(p):
    return abs(sum(a[0]*b[1]-b[0]*a[1]for a,b in zip(p,np.roll(p,-1,axis=0))))*.5 if len(p)>=3 else 0
def contains(p,poly):
    x,y=p;inside=False
    for a,b in zip(poly,poly[1:]+poly[:1]):
        if abs(cross(a,b,p))<1e-6 and min(a[0],b[0])-.0001<=x<=max(a[0],b[0])+.0001 and min(a[1],b[1])-.0001<=y<=max(a[1],b[1])+.0001:return True
        if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:inside=not inside
    return inside
def segments(poly,doors,spacing=5.35):
    """Actual polygon boundary, subdivided forest spans and one native flag5 per named opening."""
    out=[];labels={v:k for k,v in doors.items()}
    for i,(aa,bb)in enumerate(zip(poly,poly[1:]+poly[:1])):
        a=np.asarray(aa,float);b=np.asarray(bb,float);d=b-a;L=np.linalg.norm(d);u=d/L;label=labels.get(i)
        def run(p,q,flag=2,side=None):
            length=np.linalg.norm(q-p)
            if length<.04:return
            n=1 if flag==5 else max(1,int(math.ceil(length/spacing)))
            for j in range(n):out.append((tuple(p+(q-p)*j/n),tuple(p+(q-p)*(j+1)/n),flag,side))
        if label is None:run(a,b)
        else:
            width=min(17.5,L-.14);assert width>=12.0,(label,L)
            p=(a+b)/2-u*width/2;q=(a+b)/2+u*width/2
            run(a,p);run(p,q,5,label);run(q,b)
    return out
