# Fix only the opening between the clipped source-Wuff torso and the rear skull.
# Remove the two previously hidden caps and join their actual boundary rings.
# All source pose/action data, uv atlas and original weights remain unchanged.
import numpy as np,hashlib,json,sys,math
from pathlib import Path
from sfpipe import ddd
def fix(raw):
    m=ddd.decode(raw,'source-jaguar');s=m.shapes[0];p=s.verts.astype(float)*m.unit
    layer=s.layers[0];old=layer.tris.copy()
    assert len(s.verts)==856 and len(m.frames)==302
    a=sorted(set(int(x)for x in old[:22,:,0].flat))
    b=sorted(set(int(x)for x in old[932:946,:,0].flat))
    assert len(a)==24 and len(b)==16
    def ordered(ids):
        c=p[ids].mean(0)
        return sorted(ids,key=lambda i: math.atan2(p[i,0]-c[0],p[i,2]-c[2])%(2*math.pi))
    a=ordered(a);b=ordered(b)
    # angle correspondence between rings; zipper triangulation without adding vertices.
    # The two interfaces share the native weighted seam; close with true outward winding.
    def seq(ids):
        c=p[ids].mean(0)
        return [(math.atan2(p[i,0]-c[0],p[i,2]-c[2])%(2*math.pi),i)for i in ids]
    A=seq(a);B=seq(b);A.append((A[0][0]+2*math.pi,A[0][1]));B.append((B[0][0]+2*math.pi,B[0][1]))
    # Warm existing coat swatch (not a texture change): cream ventral throat
    # and warmer upper nape, keeping the original rosettes elsewhere.
    uv=s.uvs.tolist()
    def u(q):
        if q not in uv:uv.append(q)
        return uv.index(q)
    def tex(i):
        z=p[i,2]
        return u([8,187] if z>=3.12 else [7,184])
    c=(p[a].mean(0)+p[b].mean(0))*.5
    conn=[]
    def triangle(ids):
        q=p[ids];n=np.cross(q[1]-q[0],q[2]-q[0]);v=q.mean(0)-c;v[1]=0
        if np.dot(n,v)<0:ids=[ids[0],ids[2],ids[1]]
        conn.append([[i,tex(i)]for i in ids])
    i=j=0
    while i<len(A)-1 or j<len(B)-1:
        if j==len(B)-1 or (i<len(A)-1 and A[i+1][0]<B[j+1][0]):
            triangle([A[i][1],B[j][1],A[i+1][1]]);i+=1
        else:
            triangle([A[i][1],B[j][1],B[j+1][1]]);j+=1
    s.uvs=np.array(uv,np.int16)
    layer.tris=np.concatenate((old[22:932],old[946:],np.array(conn,np.uint16)))
    ddd.check(m,'closed-neck')
    return ddd.encode(m)
if __name__=='__main__':
    data=Path(sys.argv[1]).read_bytes()
    Path(sys.argv[2]).write_bytes(fix(data))
