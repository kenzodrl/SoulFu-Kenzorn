"""Exact visible architectural creases for the native jungle edge pass.
Never emit a coplanar triangulation diagonal or a line hidden by a neighboring
coplanar face. Native foliage/whole-rock silhouettes remain separate.
"""
import math,struct
import numpy as np
def masonry_edges(room,city=False):
    stone={3,4,6,7,25,26,27,29} if city else {4,26,27,29}
    # The forest city sign panels are decorative; retain original masonry edges.
    if city and room.texture(25)=="ELRSIGN":stone.discard(25)
    stairs={22} if city else {10}
    vv=room.verts.astype(float)/256.;adj={};planes={};face_id=0
    for slot,ts in enumerate(room.tris[:30]):
        for t in ts:
            v=[int(x[0]) for x in t];a,b,c=vv[v]
            n=np.cross(b-a,c-a);ln=np.linalg.norm(n)
            if ln<.00001:continue
            n=n/ln
            raw=room.verts[v].astype(np.int64);nraw=np.cross(raw[1]-raw[0],raw[2]-raw[0])
            g=math.gcd(math.gcd(abs(int(nraw[0])),abs(int(nraw[1]))),abs(int(nraw[2])))
            if not g:continue
            pn=tuple(int(q)//g for q in nraw)
            if next(q for q in pn if q)<0:pn=tuple(-q for q in pn)
            plane=(*pn,sum(int(x)*int(y) for x,y in zip(pn,raw[0])))
            f=(slot,n,face_id,plane);face_id+=1
            if slot in stone or slot in stairs:planes.setdefault(plane,[]).append((f,np.array([a,b,c])))
            for i,j in ((v[0],v[1]),(v[1],v[2]),(v[2],v[0])):
                if i!=j:adj.setdefault((min(i,j),max(i,j)),[]).append(f)
    def covered(mid,face):
        # Reject false boundary edges made by T-junctions/coplanar polygon cuts.
        for other,t in planes.get(face[3],()):
            if other[2]==face[2] or np.any(mid<np.min(t,axis=0)-.002) or np.any(mid>np.max(t,axis=0)+.002):continue
            a,b,c=t;u=b-a;v=c-a;p=mid-a
            uu=np.dot(u,u);uv=np.dot(u,v);vv_=np.dot(v,v);up=np.dot(u,p);vp=np.dot(v,p)
            det=uu*vv_-uv*uv
            if det<1e-9:continue
            s=(up*vv_-vp*uv)/det;t_=(vp*uu-up*uv)/det
            if min(s,t_)>=-.0003 and s+t_<=1.0003:return True
        return False
    out=[]
    for (a,b),faces in adj.items():
        d=vv[b]-vv[a];length=float(np.linalg.norm(d))
        if length<.52:continue
        vert=abs(d[2])/length>.82;horiz=abs(d[2])/length<.14
        if not (vert or horiz):continue
        sides=[f for f in faces if f[0] in stone and abs(f[1][2])<.40]
        tread=[f for f in faces if f[0] in stairs and abs(f[1][2])>.60]
        if tread:
            # Only actual stair nosings/horizontal tread side edges. No interior
            # stair diagonals and no riser side triangulation seams.
            if horiz and length>.82 and any(abs(float(np.dot(f[1],g[1])))<.65 for f in tread for g in faces if g[2]!=f[2] and g[0] in stone|{6}):out.append((a,b))
            continue
        if not sides:continue
        crease=any(abs(float(np.dot(f[1],g[1])))<.78 for f in sides for g in faces if g[2]!=f[2])
        # No exposed face gets outlined merely because it was tessellated. A
        # single real architectural boundary may form a jamb/rim; first exclude
        # any coplanar neighboring face (including T-junctions).
        boundary=len(faces)==1 and length>.90 and not covered((vv[a]+vv[b])*.5,sides[0])
        if not (crease or boundary):continue
        if vert and length<.76:continue
        if horiz and length<.76:continue
        out.append((a,b))
    out=sorted(set(out));assert len(out)<12000
    return out
def encode_edges(edges):
    return struct.pack(">H",len(edges))+b"".join(struct.pack(">HH",a,b)for a,b in edges)
if __name__=="__main__":
    import argparse
    from pathlib import Path
    from sfpipe import srf
    p=argparse.ArgumentParser();p.add_argument("room",type=Path);p.add_argument("output",type=Path);p.add_argument("--city",action="store_true");a=p.parse_args()
    room=srf.decode(a.room.read_bytes(),str(a.room));a.output.write_bytes(encode_edges(masonry_edges(room,a.city)))
