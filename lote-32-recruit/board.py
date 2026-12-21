"""Place the recruitment board at the original TOWN004 post, nowhere else."""
from math import hypot
from pathlib import Path
from struct import pack, pack_into, unpack_from
import sys


def paint(path):
    side=64
    colors=[(255,0,255),(151,111,70),(184,144,91),(209,175,112),
            (224,195,135),(233,211,156),(87,58,39),(104,75,53),(186,152,103),(244,222,165)]
    pic=bytearray([1]*(side*side))
    def cell(x,y,i):
        pic[y*side+x]=i
    def line(x,y,X,Y,i,t=1):
        n=max(abs(X-x),abs(Y-y),1)
        for j in range(n+1):
            a,b=round(x+(X-x)*j/n),round(y+(Y-y)*j/n)
            for dy in range(-t+1,t):
                for dx in range(-t+1,t):
                    if 0<=a+dx<side and 0<=b+dy<side:cell(a+dx,b+dy,i)
    # Texture for two pinned, torn-edged parchment sheets, sized to read
    # by their hand-drawn silhouettes rather than text.
    for ox in (3,34):
        for y in range(3,61):
            left=ox+(1 if y%19 in (0,1) else 0)
            right=ox+25-(1 if y%13 in (0,1) else 0)
            for x in range(left,right+1):
                edge=min(x-left,right-x,y-3,60-y)
                cell(x,y,1 if edge==0 else 2 if edge==1 else 4+((x+2*y)%9>2))
        line(ox+12,7,ox+13,7,6,2)
        for yy in (47,52,55):
            line(ox+6,yy,ox+18-(yy%3),yy,8)
    # Sword and shield on left; a crooked staff and spark on right.
    line(10,39,23,17,6,2);line(14,33,23,17,9)
    line(10,28,17,34,6,2);line(9,40,12,41,6)
    line(20,28,25,28,7);line(25,28,26,34,7)
    line(26,34,23,39,7);line(23,39,20,36,7);line(20,36,20,28,7)
    line(44,42,51,24,6,2);line(51,24,49,20,6,2)
    line(49,20,53,17,6,2);line(53,17,56,21,6,2)
    line(44,14,44,22,7);line(40,18,48,18,7)
    h=bytearray(128);h[:4]=bytes((10,5,1,8))
    pack_into('<HHHH',h,8,63,63,72,72)
    h[65:69]=bytes((1,64,0,1))
    palette=bytes(v for rgb in colors for v in rgb).ljust(768,b'\0')
    path.write_bytes(h+pic+b'\x0c'+palette)


def map_board(data):
    b=bytearray(data)
    fields=tuple(range(40,84,4))
    offsets={f:unpack_from('>I',b,f)[0] for f in fields}
    assert offsets[40]==96 and offsets[80]==0
    v,uv,tr,outer,tex,objs=(offsets[f] for f in (40,44,48,52,56,76))
    points=unpack_from('>H',b,v)[0]; coords=unpack_from('>H',b,uv)[0]
    assert v+2+6*points==uv and uv+2+4*coords==tr
    q=b.index(b'PSHOP.RUN',objs)
    assert b.count(b'PSHOP.RUN',objs)==1 and b[q+13]&15==14
    cx,cy,oldz=unpack_from('>hhh',b,q+16)
    assert (cx,cy,oldz)==(-6073,-5380,4164), (cx,cy,oldz)
    base=unpack_from('>hhh',b,v+2+209*6)
    nxt=unpack_from('>hhh',b,v+2+210*6)
    assert points==217 and base==(-6269,-5533,76)
    dx,dy=nxt[0]-base[0],nxt[1]-base[1]; d=hypot(dx,dy)
    ux,uy=dx/d,dy/d
    # Reuse the exact post footprint center, base level and facing.
    pack_into('>h',b,q+20,base[2])
    textures=[bytes(b[tex+32+i*8:tex+40+i*8]).rstrip(b'\0') for i in range(32)]
    assert textures[16]==b'FENCE' and not textures[19] and not textures[20]
    for slot,name in ((19,b'MPFENCE'),(20,b'=KZREC')):
        b[tex+slot]=3  # no outlined diagonals or collision for roof and paper
        b[tex+32+slot*8:tex+40+slot*8]=name.ljust(8,b'\0')
    add_v=[];add_uv=[];faces=[[] for _ in range(32)]
    def vertex(x,y,z):
        add_v.append(pack('>hhh',round(cx+256*(ux*x-uy*y)),round(cy+256*(uy*x+ux*y)),round(base[2]+256*z)))
        return points+len(add_v)-1
    def quad(slot,p,t=((0,0),(256,0),(256,256),(0,256)),both=False):
        ids=[vertex(*x) for x in p]
        tm=[]
        for a in t:
            tm.append(coords+len(add_uv));add_uv.append(pack('>hh',*a))
        for order in ([(0,1,2),(0,2,3),(2,1,0),(3,2,0)] if both else [(0,1,2),(0,2,3)]):
            faces[slot].append(pack('>6H',*[k for j in order for k in (ids[j],tm[j])]))
    def box(x0,x1,y0,y1,z0,z1):
        a,b,c,d=(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0)
        A,B,C,D=(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)
        for p in [(a,b,B,A),(b,c,C,B),(c,d,D,C),(d,a,A,D),(A,B,C,D),(d,c,b,a)]:
            quad(16,p)
    for x,lift in ((-1.28,0.),(1.28,.02)):
        box(x-.15,x+.15,-.17,.17,0,2.78+lift)
    box(-1.46,1.46,-.12,.12,1.06,2.57)
    box(-1.50,1.50,-.18,.18,.99,1.12)
    box(-1.50,1.50,-.18,.18,2.54,2.67)
    # Indoor room: carved timber cap, paper on both approach sides.
    for sign in (-1,1):
        y=.61*sign
        roof=[(-1.67,y,2.76),(1.67,y,2.76),(1.67,0,3.21),(-1.67,0,3.21)]
        quad(19,roof if sign<0 else roof[::-1],((0,0),(512,0),(512,220),(0,220)))
        y=.135*sign
        lo,hi=(-1.17,1.17) if sign<0 else (1.17,-1.17)
        quad(20,[(lo,y,1.19),(hi,y,1.19),(hi,y,2.47),(lo,y,2.47)],both=False)
    p=tr;removed=0
    for i in range(32):
        n=unpack_from('>H',b,p)[0];p+=2
        kept=[]
        for _ in range(n):
            tri=bytes(b[p:p+12]);p+=12
            indices=unpack_from('>6H',tri)[::2]
            if any(j>=209 for j in indices):
                assert i==16 and all(209<=j<=216 for j in indices)
                removed+=1
            else:kept.append(tri)
        faces[i]=kept+faces[i]
    assert p==outer and removed==12
    new_v=pack('>H',points+len(add_v))+b[v+2:uv]+b''.join(add_v)
    new_uv=pack('>H',coords+len(add_uv))+b[uv+2:tr]+b''.join(add_uv)
    new_tr=b''.join(pack('>H',len(a))+b''.join(a) for a in faces)
    for f,o in offsets.items():
        if not o:continue
        shift=(len(add_v)*6 if o>=uv else 0)+(len(add_uv)*4 if o>=tr else 0)+(len(new_tr)-(outer-tr) if o>=outer else 0)
        pack_into('>I',b,f,o+shift)
    result=bytes(b[:v]+new_v+new_uv+new_tr+b[outer:])
    newobj=unpack_from('>I',result,76)[0]
    old_obj=bytearray(data[objs:])
    pack_into('>h',old_obj,q-objs+20,base[2])
    assert result[newobj:]==old_obj
    print(f'TOWN004: replaced {removed} post faces; recreated native-wood board at the same ground coordinates')
    return result


if __name__=='__main__':
    datadir=Path(sys.argv[1]); room=datadir/'TOWN004.SRF'
    room.write_bytes(map_board(room.read_bytes()))
    paint(datadir/'=KZREC.PCX')
