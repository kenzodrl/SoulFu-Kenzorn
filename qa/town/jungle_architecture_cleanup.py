"""Authored-mesh cleanup for native jungle masonry surfaces.
Removes exact/reversed duplicate triangles and partitions coplanar overlaps in
quantized coordinates. Only explicitly listed architecture slots are touched.
Not runtime code; collision/topology outside the authored faces is untouched.
"""
import math
import numpy as np

def clean_architecture(B,priority):
    # Priority is visible tread/cap/detail first, then stone sides. For each
    # exact plane, retain the first surface once, subtract overlap from later.
    groups={};order={s:i for i,s in enumerate(priority)};stats={"duplicates":0,"overlaps":0,"before":0,"after":0}
    for s in priority:
        for t in B.t[s]:
            pts=[B.v[v] for v,u in t]
            p=np.asarray(pts,dtype=np.int64);nn=np.cross(p[1]-p[0],p[2]-p[0])
            gcd=math.gcd(math.gcd(abs(int(nn[0])),abs(int(nn[1]))),abs(int(nn[2])))
            if gcd==0:continue
            normal=tuple(int(x)//gcd for x in nn)
            if next(x for x in normal if x)!=abs(next(x for x in normal if x)):normal=tuple(-x for x in normal)
            key=(*normal,sum(a*b for a,b in zip(normal,pts[0])))
            groups.setdefault(key,[]).append((s,t));stats["before"]+=1
        B.t[s]=[]
    def area(poly,axes):
        return .5*sum(a[axes[0]]*b[axes[1]]-b[axes[0]]*a[axes[1]] for a,b in zip(poly,np.roll(poly,-1,axis=0))) if len(poly)>=3 else 0.
    def split(poly,a,b,axes,sign):
        iv=[];ov=[];u=b[axes[0]]-a[axes[0]];v=b[axes[1]]-a[axes[1]]
        def f(x):return sign*(u*(x[axes[1]]-a[axes[1]])-v*(x[axes[0]]-a[axes[0]]))
        for p,q in zip(poly,np.roll(poly,-1,axis=0)):
            x,y=f(p),f(q);ip=x>=-1.e-8;iq=y>=-1.e-8
            (iv if ip else ov).append(p)
            if ip!=iq:
                r=p+(q-p)*x/(x-y);iv.append(r);ov.append(r)
        return iv,ov
    def bounds(poly,axes):
        a=np.asarray(poly)[:,axes]
        return np.min(a,axis=0),np.max(a,axis=0)
    for key,ts in groups.items():
        drop=int(np.argmax(np.abs(key[:3])));axes=tuple(i for i in range(3)if i!=drop)
        accepted=[];seen=set()
        for s,t in ts:
            canonical=tuple(sorted(B.v[v] for v,u in t))
            if canonical in seen:stats["duplicates"]+=1;continue
            seen.add(canonical)
            poly=[np.array([*B.v[v],*B.uv[u]],float) for v,u in t]
            remaining=[poly];changed=False
            lo,hi=bounds(poly,axes)
            for other,olo,ohi in accepted:
                if np.any(hi<=olo+1e-8) or np.any(ohi<=lo+1e-8):continue
                sign=1 if area(other,axes)>0 else -1
                new=[]
                for cand in remaining:
                    active=cand;outer=[]
                    for a,b in zip(other,np.roll(other,-1,axis=0)):
                        if len(active)<3:break
                        active,out=split(active,a,b,axes,sign)
                        if abs(area(out,axes))>.15:outer.append(out)
                    overlap=abs(area(active,axes))
                    if overlap>.15:
                        stats["overlaps"]+=1;changed=True;new.extend(outer)
                    else:new.append(cand)
                remaining=new
                if not remaining:break
            if not changed:
                B.t[s].append(t);accepted.append((poly,lo,hi));stats["after"]+=1
            else:
                for cand in remaining:
                    for j in range(1,len(cand)-1):
                        p=[cand[0],cand[j],cand[j+1]]
                        if abs(area(p,axes))<.4:continue
                        before=len(B.t[s]);B.tri(s,[tuple(v[:3]/256.)for v in p],[tuple(v[3:]/256.)for v in p])
                        if len(B.t[s])>before:
                            # Use the actual quantized triangle for subsequent comparisons.
                            tr=B.t[s][-1];pp=[np.array([*B.v[v],*B.uv[u]],float)for v,u in tr];l,h=bounds(pp,axes);accepted.append((pp,l,h));stats["after"]+=1
    return stats
