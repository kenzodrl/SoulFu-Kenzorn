"""Rigid mechanical parts for the original big-endian SoulFu DDD format.

Each source asset provides the bind skeleton, attachment points and action
frames. Only animated belts and fans keep their original UVs and surfaces.
"""
from math import cos,sin,tau,sqrt
from struct import pack,unpack_from
from collections import Counter

IRON,BRASS,WOOD,ARC=range(4)
X=(1,0,0)
Y=(0,1,0)
Z=(0,0,1)
def cross(a,b):
    x,y,z=a
    i,j,k=b
    return y*k-z*j,z*i-x*k,x*j-y*i
def unit(v):
    r=sqrt(sum(c*c for c in v))
    return tuple(c/r for c in v)

def parts(raw):
    scale,flags,details,n,frames=unpack_from('>HHBBH',raw)
    assert not flags&0x4000 and n and frames
    offset=12
    for index in range(n):
        nv,nt,nj,nb=unpack_from('>4H',raw,offset)
        offset+=8
        verts=raw[offset:offset+9*nv]
        offset+=9*nv
        uvs=raw[offset:offset+4*nt]
        offset+=4*nt
        layers=[]
        for _ in range(4):
            mode=raw[offset]
            if mode:
                mode,flag,alpha,count=unpack_from('>BBBH',raw,offset)
                offset+=5
                layers.append((mode,flag,alpha,[unpack_from('>6H',raw,offset+12*i) for i in range(count)]))
                offset+=12*count
            else:
                layers.append(None)
                offset+=1
        end=offset+nj+5*nb
        yield index,scale,nj,nb,verts,uvs,layers,raw[offset:end],end
        offset=end

class Forge:
    def __init__(self,bone=0):
        self.bone=bone
        self.vertices=[]
        self.palette=[[] for _ in range(4)]

    def spin(self,center,axis,rings,cap,sides=8,oval=1,phase=.5):
        # Ring triples contain axial offset, radius, and the material used
        # to reach the new ring. The final two rings can form a recessed lip.
        start=len(self.vertices)
        axis=unit(axis)
        u=unit(cross(Y if abs(axis[2])>.95 else Z,axis))
        v=cross(axis,u)
        for t,r,mat in rings:
            assert r>0
            base=len(self.vertices)
            for i in range(sides):
                angle=(i+phase)*tau/sides
                self.vertices.append(tuple(center[k]+axis[k]*t+r*(cos(angle)*u[k]+oval*sin(angle)*v[k]) for k in range(3)))
            if base==start:
                for i in range(1,sides-1):
                    self.palette[mat].append((base,base+i+1,base+i))
            else:
                p=base-sides
                for i in range(sides):
                    j=(i+1)%sides
                    self.palette[mat].extend([(p+i,p+j,base+j),(p+i,base+j,base+i)])
        for i in range(1,sides-1):
            self.palette[cap].append((base,base+i,base+i+1))

    def pipe(self,p,q,r,mat,end=None,n=8,tip=None):
        axis=tuple(b-a for a,b in zip(p,q))
        self.spin(p,axis,[(0,r,mat),(sqrt(sum(x*x for x in axis)),r if tip is None else tip,mat)],
                  mat if end is None else end,n)

    def box(self,c,s,mat):
        x,y,z=s
        self.spin(c,Z,[(-z/2,x*.707107,mat),(z/2,x*.707107,mat)],mat,4,y/x)

    def jewel(self,c,r,h,mat=ARC,axis=Z):
        self.spin(c,axis,[(-h*.45,r*.46,mat),(-.14*h,r,mat),(.15*h,r,mat),(.55*h,r*.09,mat)],mat,6)

    def dial(self,c,axis,r,lens=ARC,n=8):
        self.spin(c,axis,[(-.48*r,r*.91,IRON),(-.1*r,r,IRON),(.15*r,r,BRASS),
                          (.22*r,r*.74,BRASS),(.29*r,r*.63,lens)],lens,n)

    def boiler(self,c,r,h,n=8):
        self.spin(c,Z,[(t*h,s*r,m) for t,s,m in [
            (0,.94,IRON),(.13,1,BRASS),(.2,.78,BRASS),(.69,.65,IRON),
            (.87,1.14,IRON),(.99,1.14,BRASS),(1,.83,BRASS),(.8,.60,IRON)]],IRON,n)

    def cog(self,c,axis,r,depth,teeth=7):
        # Two stepped rims, with trapezoidal teeth and a contrasting hub.
        a=unit(axis)
        u=unit(cross(Y if abs(a[2])>.95 else Z,a))
        v=cross(a,u)
        count=teeth*4
        start=len(self.vertices)
        for d in [0,depth]:
            for j in range(count):
                theta=tau*j/count
                rho=r*(1 if j%4 in (1,2) else .76)
                self.vertices.append(tuple(c[k]+d*a[k]+rho*(cos(theta)*u[k]+sin(theta)*v[k]) for k in range(3)))
        for j in range(count):
            k=(j+1)%count
            x,y=start+j,start+k
            self.palette[BRASS].extend([(x,y,y+count),(x,y+count,x+count)])
        for j in (0,1):
            mid=len(self.vertices)
            self.vertices.append(tuple(c[k]+j*depth*a[k] for k in range(3)))
            for i in range(count):
                x=start+j*count+i
                y=start+j*count+(i+1)%count
                self.palette[BRASS].append((mid,x,y) if j else (mid,y,x))
        self.pipe(c,tuple(c[k]+(depth+.09*r)*a[k] for k in range(3)),r*.36,IRON,ARC,6)

    def encode(self,scale,joints,bones,verts,tex,layers,skeleton,keep):
        assert self.bone<bones
        pos=[tuple(round(q*20000/scale) for q in p) for p in self.vertices]
        xyz=bytearray()
        uv=bytearray()
        for p in pos:
            xyz+=pack('>hhhBBB',*p,self.bone,self.bone,63)
            uv+=pack('>hh',round(128+p[0]/256),round(128+p[2]/256))
        edges=Counter()
        groups=bytearray()
        for k,faces in enumerate(self.palette):
            if keep is not None and k==WOOD:
                assert not faces
                mode,fl,al,tri=layers[keep]
                groups+=pack('>BBBH',mode,fl,al,len(tri))
                ix={};it={}
                for row in tri:
                    for i,j in zip(row[::2],row[1::2]):
                        if i not in ix:
                            ix[i]=len(xyz)//9
                            xyz.extend(verts[i*9:i*9+9])
                        if j not in it:
                            it[j]=len(uv)//4
                            uv.extend(tex[j*4:j*4+4])
                        groups+=pack('>HH',ix[i],it[j])
                continue
            if not faces:
                groups+=bytes(1)
                continue
            # Cartoon outlines and classic env maps. Keep magic glass luminous.
            groups+=pack('>BBBH',1,25 if k==ARC else 24,255,len(faces))
            for a,b,c in faces:
                assert any(cross([v-u for u,v in zip(pos[a],pos[b])],[v-u for u,v in zip(pos[a],pos[c])]))
                edges.update([(a,b),(b,c),(c,a)])
                groups+=pack('>6H',a,a,b,b,c,c)
        assert all(count==1 and edges[b,a]==1 for (a,b),count in edges.items())
        vertex_count=len(xyz)//9
        assert 0<vertex_count<2048
        return pack('>4H',vertex_count,len(uv)//4,joints,bones)+xyz+uv+groups+skeleton

def attach(data,source,name,make,keep=None):
    original=(data/(source+'.DDD')).read_bytes()
    out=bytearray(original[:12])
    assert len(name)<=8
    for index,scale,j,b,v,t,l,bind,end in parts(original):
        mesh=make(index)
        out+=mesh.encode(scale,j,b,v,t,l,bind,keep)
    out+=original[end:]
    decoded=list(parts(out))
    assert decoded[-1][-1]+len(original[end:])==len(out)
    for k,_,_,_,v,t,l,_,_ in decoded:
        for layer in l:
            if layer:
                for row in layer[3]:
                    assert max(row[::2])<len(v)//9 and max(row[1::2])<len(t)//4
    print(name,len(decoded),'poses',len(decoded[0][4])//9,'vertices',sum(len(q[3]) for q in decoded[0][6] if q),'triangles')
    (data/(name+'.DDD')).write_bytes(out)
