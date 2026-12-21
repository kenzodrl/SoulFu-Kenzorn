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

# The inventory glyph is a miniature of the actual bow mesh, inside the
# exact stock SoulFu inventory frame. Only the item's artwork is replaced.
def inventory_icon(model):
    from math import cos,sin,pi,sqrt
    n=64
    ic=bytearray(128)
    ic[:4]=bytes([10,5,1,8])
    pack_into('<6H',ic,4,0,0,63,63,64,64)
    ic[65]=1
    pack_into('<2H',ic,66,64,1)
    colors=[(255,0,255),(20,12,8),(51,25,11),(104,52,21),
            (157,80,26),(219,135,36),(242,180,67),(255,220,120)]
    colors += [(101+i*3,68+i*3,35+i*2) for i in range(16)]
    colors += [(43+i*7,43+i*7,17+i*3) for i in range(16)]
    colors += [(26+i*7,54+i*10,28+i*6) for i in range(16)]
    colors += [(75+i*10,44+i*9,16+i*5) for i in range(16)]
    pixels=bytearray(64*64)
    rgb_frame=[]
    depth_buf=[-1e30]*(64*64)

    # Tripe uses the stock weapon card and its small central glyph does
    # not touch either the border or the thin bevel around the inset.
    card=(data/'=ITRIPE.PCX').read_bytes()
    assert card[:4]==bytes([10,5,1,8]) and card[-769]==12
    raw=[]
    j=128
    while len(raw)<4096:
        code=card[j];j+=1
        if code>=192:
            raw.extend([card[j]]*(code&63));j+=1
        else:raw.append(code)
    assert len(raw)==4096
    palette=card[-768:]
    for i,c in enumerate(raw):
        y,x=divmod(i,64)
        color=tuple(palette[3*c:3*c+3])
        if color[0]>220 and color[1]<35 and color[2]>205:
            color=(255,0,255)
        if 14<=x<=49 and 15<=y<=49:
            diagonal=x+y
            color=(202,158,70) if diagonal<63 else (150,106,18)
            if 62<=diagonal<=64:
                color=(176,132,44)
            if y>=48:
                color=(color[0]-4,color[1]-4,color[2])
        rgb_frame.append(color)

    off=12
    for pose in range(2):
        nv,nuv,_,_=unpack_from('>4H',model,off);off+=8
        v=[unpack_from('>3h',model,off+i*9) for i in range(nv)];off+=nv*9
        uv=[unpack_from('>2h',model,off+i*4) for i in range(nuv)];off+=nuv*4
        layers=[]
        for _ in range(4):
            enabled=model[off];off+=1
            if enabled:
                _,_,num=unpack_from('>BBH',model,off);off+=4
                layers.append([unpack_from('>6H',model,off+i*12) for i in range(num)])
                off+=num*12
            else: layers.append([])
        off+=7

    # Consistent silhouette with the wooden limbs swept away from the string.
    theta=-pi*.24
    points=[]
    for x,y,z in v:
        tx,ty=z+.24*y,.84*x-.47*y
        points.append((tx*cos(theta)-ty*sin(theta),tx*sin(theta)+ty*cos(theta),y+.58*x))
    ids={idx for f in layers[0] for idx in f[::2]} | {66,67,68,69}
    mn=[min(points[i][j] for i in ids) for j in (0,1)]
    mx=[max(points[i][j] for i in ids) for j in (0,1)]
    zoom=min(51/(mx[0]-mn[0]),51/(mx[1]-mn[1]))
    p=[(31.5+(x-(mx[0]+mn[0])*.5)*zoom,31.5+(y-(mx[1]+mn[1])*.5)*zoom,z) for x,y,z in points]

    def wire(a,b,r,c):
        dx,dy=b[0]-a[0],b[1]-a[1]
        for y in range(4,60):
            for x in range(4,60):
                t=max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
                if (x-a[0]-t*dx)**2+(y-a[1]-t*dy)**2<=r*r:
                    pixels[y*n+x]=c
    colors[7]=(218,214,190)
    # Pick the upper edge of each model nock for the icon's string.
    # The in-game model/rig and its actual string data stay untouched.
    nock_a = (p[66][0]+1,p[66][1]-2.4,p[66][2])
    nock_b = (p[69][0]+1,p[69][1]-2.4,p[69][2])
    wire(nock_a,nock_b,1.21,1)
    wire(nock_a,nock_b,.63,7)

    for f in layers[0]:
        ia,ib,icv=f[::2]
        a,b,c=p[ia],p[ib],p[icv]
        den=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(den)<.001:continue
        rgb_base=24
        texel=uv[f[1]]
        if texel in [(32,16),(32,32)]:rgb_base=40
        elif texel==(48,16):rgb_base=56
        elif texel in [(16,16),(16,32)]:rgb_base=56
        normal=cross(vec(v[ib],v[ia]),vec(v[icv],v[ia]))
        if not dot(normal,normal):continue
        lit=round(5+10*abs(dot(unit(normal),(.43,.76,.46))))
        if texel == (32,32):lit+=3
        for y in range(max(3,int(min(a[1],b[1],c[1]))),min(61,int(max(a[1],b[1],c[1]))+2)):
            for x in range(max(3,int(min(a[0],b[0],c[0]))),min(61,int(max(a[0],b[0],c[0]))+2)):
                u=((x+.5-a[0])*(c[1]-a[1])-(y+.5-a[1])*(c[0]-a[0]))/den
                t=((b[0]-a[0])*(y+.5-a[1])-(b[1]-a[1])*(x+.5-a[0]))/den
                if u<0 or t<0 or u+t>1:continue
                z=a[2]*(1-u-t)+b[2]*u+c[2]*t
                k=y*n+x
                if z>depth_buf[k]:
                    depth_buf[k]=z
                    pixels[k]=rgb_base+min(15,lit)
    # Native item glyphs use bold ink, with a soft outer transition.
    # Build coverage from the whole silhouette; keep only the outer stroke.
    ink=(2,2,2)
    colors[1]=ink
    coverage={}
    for k,z in enumerate(depth_buf):
        if z<=-1e29:continue
        y,x=divmod(k,64)
        for dy in range(-3,4):
            for dx in range(-3,4):
                xx,yy=x+dx,y+dy
                if not (3<xx<61 and 3<yy<61):continue
                q=yy*64+xx
                if depth_buf[q]>-1e29 or pixels[q]:continue
                opacity=max(0,min(1,3.03-sqrt(dx*dx+dy*dy)))
                if opacity>coverage.get(q,0):coverage[q]=opacity
    for q,opacity in coverage.items():
        if opacity>=.9:
            pixels[q]=1
        elif rgb_frame[q]!=(255,0,255):
            rgb_frame[q]=tuple(max(0,min(255,round(((1-opacity)*a+opacity*b)/6)*6))
                               for a,b in zip(rgb_frame[q],ink))

    rgba=[colors[x] if x else rgb_frame[i] for i,x in enumerate(pixels)]
    entries={(255,0,255):0}
    for rgb in rgba:
        if rgb not in entries:entries[rgb]=len(entries)
    assert len(entries)<=256, len(entries)
    px=bytearray()
    for rgb in rgba:
        i=entries[rgb]
        if i>=192:px.append(193)
        px.append(i)
    palette=bytes(c for rgb in entries for c in rgb)
    return ic+px+bytes([12])+palette+bytes(768-len(palette))


(data/'=IWILD.PCX').write_bytes(inventory_icon(model))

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
