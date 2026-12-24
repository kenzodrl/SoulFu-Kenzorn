"""Native scoped outline metadata: hard structural masonry edges, not mesh wireframes.

The edge pairs refer to original quantized SRF vertex indices. During native
room assembly those vertices preserve their numbers and are merely transformed.
No collision, texture or triangle additions are required.
"""
import math,struct
import numpy as np

def masonry_edges(room,city=False):
    stone={3,4,6} if city else {4,26,27,29}
    stairs={22} if city else {10}
    vv=room.verts.astype(float)/256.0
    adj={}
    # Only edges with a masonry side are later drawn. Build adjacency using native welded positions,
    # deliberately treat opposite normals of double-faced polygons as the same plane.
    for slot,ts in enumerate(room.tris[:30]):
        for t in ts:
            v=[int(x[0]) for x in t];a,b,c=vv[v]
            n=np.cross(b-a,c-a);ln=np.linalg.norm(n)
            if ln<.00001:continue
            n=n/ln
            for i,j in ((v[0],v[1]),(v[1],v[2]),(v[2],v[0])):
                if i==j:continue
                key=(min(i,j),max(i,j));adj.setdefault(key,[]).append((slot,n))
    out=[]
    for (a,b),faces in adj.items():
        if any(s in stairs for s,_ in faces):continue
        d=vv[b]-vv[a];length=float(np.linalg.norm(d))
        if length<.59:continue
        vertical=abs(d[2])/length>.82
        horizontal=abs(d[2])/length<.12
        if not vertical and not horizontal:continue
        sides=[n for s,n in faces if s in stone and abs(n[2])<.36]
        if not sides:continue
        # Never outline every triangulation edge or subdivided coplanar wall face.
        # A structurally open edge of masonry is normally a rim/base/column jamb.
        boundary=len(faces)==1
        crease=any(abs(float(np.dot(n,m)))<.79 for n in sides for _,m in faces)
        # The second face may be a paved floor/cap outside the authored stone slot.
        rim=horizontal and any(abs(m[2])>.67 for _,m in faces)
        if vertical:
            if not (boundary or crease):continue
            if length<.76:continue
        else:
            if not (boundary or crease or rim):continue
            if length<.70:continue
        out.append((a,b))
    out=sorted(set(out))
    assert len(out)<12000
    return out

def encode_edges(edges):
    return struct.pack(">H",len(edges))+b"".join(struct.pack(">HH",a,b)for a,b in edges)

if __name__=="__main__":
    import argparse
    from pathlib import Path
    from sfpipe import srf
    p=argparse.ArgumentParser();p.add_argument("room",type=Path);p.add_argument("output",type=Path);p.add_argument("--city",action="store_true");a=p.parse_args()
    room=srf.decode(a.room.read_bytes(),str(a.room));a.output.write_bytes(encode_edges(masonry_edges(room,a.city)))
