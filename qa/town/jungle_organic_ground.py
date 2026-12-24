"""Organic native terrain material boundaries, with exact geometric partition.
The original terrain triangle planes are retained. Only triangles touching a
different ground material are locally split; strips have shared vertices, no
second overlay and no duplicated water/ground surface. Authoring only.
"""
import math
import numpy as np

def organic_ground(B,slots,scales,path_slots,stone_slots,rock_slots,waterbed_slots):
    adj={};faces=[]
    for slot in slots:
        for t in B.t[slot]:
            ids=[int(x[0]) for x in t]
            ix=len(faces);faces.append((slot,t))
            for i,j in ((0,1),(1,2),(2,0)):
                adj.setdefault(tuple(sorted((ids[i],ids[j]))),[]).append(ix)
        B.t[slot]=[]
    def field(x,y):
        # One continuous asymmetric pattern across the world (not a repeating
        # sawtooth on each polygon edge), with large and little curves.
        return math.tanh(1.13*math.sin(.43*x+.23*y+.68*math.sin(y*.41))+.62*math.sin(.91*x-.63*y+1.70)+.34*math.cos(.28*x+1.18*y+.9))
    def amplitude(a,b):
        if a in waterbed_slots or b in waterbed_slots:return .57
        if a in path_slots or b in path_slots:return .83
        if a in stone_slots or b in stone_slots:return .69
        if a in rock_slots or b in rock_slots:return 1.16
        return .83
    def projected_area(t):
        v=np.asarray([B.v[i] for i,u in t],dtype=np.int64);a=v[1]-v[0];b=v[2]-v[0]
        return abs(int(a[0])*int(b[1])-int(a[1])*int(b[0]))/2/65536.0
    stats={"edges":0,"faces_split":0,"triangles_before":len(faces),"triangles_after":0,"max_shift":0.0,"area_before":sum(projected_area(t)for s,t in faces)}
    edge_keys=set()
    for ix,(slot,t) in enumerate(faces):
        p=[np.array([*(q/256 for q in B.v[v]),*(q/256 for q in B.uv[u])],float)for v,u in t]
        ids=[int(x[0]) for x in t]
        ns=[]
        for i,j in ((0,1),(1,2),(2,0)):
            key=tuple(sorted((ids[i],ids[j])));others=[faces[k][0] for k in adj[key] if k!=ix and faces[k][0]!=slot]
            ns.append(others[0] if others else None)
            if others:edge_keys.add(key)
        if all(n is None for n in ns):
            B.t[slot].append(t);continue
        stats["faces_split"]+=1
        c=np.mean(p,axis=0)
        def tri(s,a,b,c_):
            if s==slot:uv=[tuple(v[3:])for v in (a,b,c_)]
            else:uv=[(v[0]/scales.get(s,3.8),v[1]/scales.get(s,3.8))for v in (a,b,c_)]
            pts=[tuple(v[:3])for v in (a,b,c_)]
            qi=np.rint(np.asarray(pts)*256).astype(np.int64);u=qi[1]-qi[0];v=qi[2]-qi[0]
            if int(u[0])*int(v[1])-int(u[1])*int(v[0])==0:return
            B.tri(s,pts,uv)
        for j,(i0,i1) in enumerate(((0,1),(1,2),(2,0))):
            a,b=p[i0],p[i1];other=ns[j]
            if other is None:tri(slot,a,b,c);continue
            length=float(np.linalg.norm(b[:2]-a[:2]))
            if length<.2:tri(slot,a,b,c);continue
            height=abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/length
            if height<.03:tri(slot,a,b,c);continue
            N=max(3,int(math.ceil(length/1.05)))
            ts=[i/N for i in range(N+1)]
            def F(t):
                d=a+(b-a)*t
                return field(d[0],d[1])
            fs=[F(t) for t in ts]
            # Insert the actual zero crossing if the material tongue changes sides.
            for k in range(N):
                if fs[k]*fs[k+1]<0:
                    l,h=ts[k],ts[k+1];fl=fs[k]
                    for _ in range(13):
                        mid=(l+h)*.5
                        if F(mid)*fl>0:l=mid
                        else:h=mid
                    ts.append((l+h)*.5)
            ts=sorted(set(ts))
            def curve(t):
                v=a+(b-a)*t;f=F(t)
                desired=min(slot,other) if f>=0 else max(slot,other)
                if desired==slot:return v,v
                width=amplitude(slot,other)*abs(f)*math.sin(math.pi*t)**.50
                frac=min(.64,width/max(.01,height))
                stats["max_shift"]=max(stats["max_shift"],frac*height)
                return v,v+(c-v)*frac
            for aa,bb in zip(ts,ts[1:]):
                A,Q=curve(aa);D,R=curve(bb)
                tri(other,A,D,R);tri(other,A,R,Q);tri(slot,Q,R,c)
    stats["edges"]=len(edge_keys);stats["triangles_after"]=sum(len(B.t[s])for s in slots)
    stats["area_after"]=sum(projected_area(t)for s in slots for t in B.t[s])
    assert abs(stats["area_after"]-stats["area_before"])<stats["area_before"]*.001,stats
    return stats
