"""Produce native Wildwood art from the stock left-hand rig and indexed format."""
from math import sin, tau
from pathlib import Path
from struct import pack, pack_into, unpack_from
import sys

data = Path(sys.argv[1]) / 'datadir'
def plus(a,b): return tuple(x+y for x,y in zip(a,b))
def scale(a,k): return tuple(x*k for x in a)
def vec(a,b): return plus(a,scale(b,-1))
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def unit(a): return scale(a,1/(dot(a,a)**0.5))
def cross(a,b):
    x,y,z=a
    r,s,t=b
    return y*t-z*s,z*r-x*t,x*s-y*r

def forked_bow(stock):
    assert unpack_from('>HHBBH4B', stock) == (4, 0xbfff, 0, 3, 3, 0, 1, 2, 3)
    out = bytearray(stock[:12])
    off = 12
    for pose, expected in enumerate(((70,39),(70,41),(80,56))):
        nv,nuv,nj,nb = unpack_from('>4H', stock, off)
        assert (nv,nuv) == expected and (nj,nb) == (2,1)
        off += 8
        v = [stock[off+9*i:off+9*(i+1)] for i in range(nv)]
        off += nv*9
        uv = [stock[off+4*i:off+4*(i+1)] for i in range(nuv)]
        off += nuv*4
        layers = []
        for mat in range(4):
            enabled = stock[off]
            off += 1
            if not enabled:
                layers.append((b'',[]))
                continue
            assert enabled == 1
            mode,alpha,ntri = unpack_from('>BBH',stock,off)
            off += 4
            tri = [list(unpack_from('>6H',stock,off+12*i)) for i in range(ntri)]
            assert all(0 <= p < nv and 0 <= t < nuv for face in tri for p,t in zip(face[::2],face[1::2]))
            layers.append((bytes([enabled,mode,alpha]),tri))
            off += ntri*12
        stock_bones = stock[off:off+7]
        off += 7
        # Match both animated limbs, not the string or arrow material. Add
        # living-wood forks with six emerald leaves, and a chunky golden grip.
        limb0 = tuple(range(17))
        limb1 = tuple(range(17,34)) if pose < 2 else tuple(range(41,48))+tuple(range(60,70))
        axial = (.94,0,.34) if pose==0 else (0,0,1)
        facing = (-.34,0,.94) if pose==0 else (-1,0,0)
        depth = (0,1,0)
        material, tris = layers[0]
        assert material
        def textel(x,y):
            uv.append(pack('>hh',x,y))
            return len(uv)-1
        bark,edge,leaf,vein,metal=(textel(*p) for p in ((16,16),(16,32),(32,16),(32,32),(48,16)))
        def vtx(p):
            v.append(pack('>hhh3B',*(round(x) for x in p),0,0,63))
            return len(v)-1
        def tri(a,b,c,t):
            tris.append([a,t,b,t,c,t])
        def mesh_leaf(root, direction, length, width, accent):
            d = unit(direction)
            side = unit(cross(d,depth))
            bottom = vtx(root)
            left = vtx(plus(root,plus(scale(d,length*.40),scale(side,width))))
            point = vtx(plus(root,scale(d,length)))
            right = vtx(plus(root,plus(scale(d,length*.45),scale(side,-width))))
            spine = plus(root,scale(d,length*.44))
            fore = vtx(plus(spine,scale(depth,width*.43)))
            back = vtx(plus(spine,scale(depth,-width*.43)))
            for i,(u,w) in enumerate(((bottom,left),(left,point),(point,right),(right,bottom))):
                tri(u,w,fore,accent if i%2 else vein)
                tri(w,u,back,accent)
        def tube(points,radii):
            prev = None
            for i,(pos,radius) in enumerate(zip(points,radii)):
                d = unit(vec(points[min(len(points)-1,i+1)],points[max(0,i-1)]))
                left = unit(cross(d,depth))
                ring = [vtx(plus(pos,scale(x,radius))) for x in (depth,left,scale(depth,-1),scale(left,-1))]
                if prev:
                    for j in range(4):
                        k=(j+1)%4
                        tri(prev[j],prev[k],ring[k],bark if j%2 else edge)
                        tri(prev[j],ring[k],ring[j],bark if j%2 else edge)
                else:
                    tri(ring[0],ring[2],ring[1],edge);tri(ring[0],ring[3],ring[2],edge)
                prev=ring
            tri(ring[0],ring[1],ring[2],bark);tri(ring[0],ring[2],ring[3],bark)
        for indexes in (limb0,limb1):
            pts = [unpack_from('>3h',v[i]) for i in indexes]
            sign = 1 if sum(dot(p,axial) for p in pts)>len(pts)*1800 else -1
            direction = scale(axial,sign)
            projected=sorted(pts,key=lambda p: dot(p,direction))
            center=lambda q: tuple(sum(row[k] for row in q)/len(q) for k in range(3))
            root=center(projected[6:10])
            mid=plus(root,plus(scale(direction,1850),scale(facing,1150)))
            flare=plus(mid,plus(scale(direction,1550),scale(facing,1800)))
            tip=plus(flare,plus(scale(direction,1700),scale(facing,470)))
            tube([root,mid,flare,tip],[620,530,380,90])
            mesh_leaf(mid,plus(direction,scale(facing,1.15)),2700,720,leaf)
            mesh_leaf(flare,plus(direction,scale(facing,.76)),2750,900,leaf)
            mesh_leaf(flare,plus(scale(direction,-.28),facing),2100,620,leaf)
        grip = (1040,1320,2200) if pose==0 else (0,0,1540)
        for sgn in (1,-1):
            mesh_leaf(plus(grip,scale(facing,1100)),plus(facing,scale(axial,.7*sgn)),2310,820,metal)
        out += pack('>4H',len(v),len(uv),nj,nb)
        out += b''.join(v)+b''.join(uv)
        for flags,faces in layers:
            if not flags:
                out += bytes([0])
                continue
            out += flags+pack('>H',len(faces))
            out += b''.join(pack('>6H',*f) for f in faces)
        out += stock_bones
    assert off < len(stock)
    out += stock[off:]
    return out

stock=(data/'LBOW.DDD').read_bytes()
model=forked_bow(stock)
assert len(model)>1.5*len(stock)
(data/'KZWILDBW.DDD').write_bytes(model)

# Own cartoony glyph: split limbs, broad curling leaf shapes and gilt grip.
n=64
h=bytearray(128)
h[:4]=bytes([10,5,1,8])
pack_into('<6H',h,4,0,0,63,63,64,64)
h[65]=1
pack_into('<2H',h,66,64,1)
colors=bytes.fromhex("ff00ff 191416 443226 795237 bc8e4a ffce77 24342e 426048 668461 506e4d 1b694b 49a167 b3df8f c3ab76")
pixels=bytearray(4096)
def polygon(ps,c):
    for y in range(max(0,min(p[1] for p in ps)),min(64,max(p[1] for p in ps)+1)):
        for x in range(max(0,min(p[0] for p in ps)),min(64,max(p[0] for p in ps)+1)):
            inside=False
            j=ps[-1]
            for i in ps:
                if (i[1]>y+.5)!=(j[1]>y+.5):
                    if x+.5 < (j[0]-i[0])*(y+.5-i[1])/(j[1]-i[1])+i[0]:
                        inside=not inside
                j=i
            if inside: pixels[y*64+x]=c
def line(ps,r,c):
    for (ax,ay),(bx,by) in zip(ps,ps[1:]):
        dx,dy=bx-ax,by-ay
        for y in range(max(0,int(min(ay,by)-r)),min(64,int(max(ay,by)+r+1))):
            for x in range(max(0,int(min(ax,bx)-r)),min(64,int(max(ax,bx)+r+1))):
                t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)))
                if (x-ax-t*dx)**2+(y-ay-t*dy)**2<=r*r: pixels[y*64+x]=c
def badge(a,b,k,c):
    polygon([(a+k,a),(b-k,a),(b,a+k),(b,b-k),(b-k,b),(a+k,b),(a,b-k),(a,a+k)],c)
badge(3,61,7,1);badge(5,59,6,3);badge(6,58,6,4);badge(9,55,5,6);badge(12,53,6,9)
for x,y in ((9,9),(51,9),(9,51),(51,51)):
    polygon([(x,y+2),(x+3,y),(x+6,y+2),(x+3,y+5)],5)
bow=[(17,49),(13,42),(15,33),(21,26),(28,19),(38,15),(44,17),(49,14)]
line([(17,49),(49,14)],1.45,1);line([(18,48),(49,14)],.59,13)
line(bow,4.0,1);line(bow,3.0,3);line(bow,1.25,4)
for branch in [[(14,40),(9,39),(10,31)],[(42,16),(42,12),(37,9)]]:
    line(branch,2.7,1);line(branch,1.6,4)
for leaf in [[(12,39),(9,34),(12,27),(17,31),(18,36),(15,41)],
             [(14,42),(17,34),(24,29),(23,37),(17,43)],
             [(42,19),(36,17),(31,11),(39,11),(43,14)],
             [(43,19),(47,11),(55,8),(54,15),(49,19)],
             [(29,21),(31,15),(37,12),(38,18),(34,23)]]:
    polygon(leaf,10)
    x,y=leaf[0];u,v=leaf[len(leaf)//2]
    line([(x,y),((x+u)/2,(y+v)/2)],1.2,12)
polygon([(15,32),(16,26),(21,21),(26,23),(28,28),(22,34)],1)
polygon([(16,31),(17,26),(21,22),(25,24),(26,28),(21,33)],4)
polygon([(18,29),(23,24),(25,26),(20,31)],5)
(data/'=IWILD.PCX').write_bytes(h+pixels+bytes([12])+colors+bytes(768-len(colors)))

side = 64
header = bytearray(128)
header[:4] = bytes([10,5,1,8])
pack_into('<6H', header, 4, 0,0,side-1,side-1,side,side)
header[65] = 1
pack_into('<2H', header, 66, side, 1)
pix = bytearray()
for y in range(side):
    for x in range(side):
        wav = sin(tau * (y / 16 + .18 * sin(tau * x / 64)))
        v = (32 if (x // 8) % 4 == 2 else 12) + round(5*wav)
        if y < 12:
            if x < 6: v = 42 if y < 6 else 43
            elif x < 10: v = 44 if y < 6 else 45
            elif x < 15: v = 46
        pix.append(v)
palette = bytearray(768)
for i in range(1,64):
    k = i % 20
    rgb = (42+3*k,64+3*k,24+2*k) if i < 24 else (94+3*k,78+3*k,27+2*k)
    palette[3*i:3*i+3] = bytes(rgb)
for i,rgb in {42:(119,79,43),43:(166,113,68),44:(61,158,88),45:(165,224,118),46:(205,148,57)}.items():
    palette[3*i:3*i+3]=bytes(rgb)
(data / 'KZWILD.PCX').write_bytes(header + pix + bytes([12]) + palette)
print('ELF_WILDWOOD art: forked living-wood geometry, gold grip and 64px inventory icon')
