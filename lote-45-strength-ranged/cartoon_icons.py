"""Original SoulFu inventory frame and native 64px cartoon rendering."""
from pathlib import Path
from struct import pack_into
from math import hypot
from collections import Counter
N=64
PAPER=(255,0,255)
INK=(20,15,12)
def decode(path):
    raw=path.read_bytes()
    assert raw[:4]==bytes((10,5,1,8)) and raw[8:12]==bytes((63,0,63,0)) and raw[-769]==12
    pix=[];i=128
    while len(pix)<N*N:
        c=raw[i];i+=1
        if c>=192:
            pix.extend([raw[i]]*(c&63));i+=1
        else:pix.append(c)
    assert len(pix)==N*N
    palette=raw[-768:]
    return [tuple(palette[3*c:3*c+3]) for c in pix]
def encode(path,pixels,original):
    # Retain every palette colour used by the frame before adding mixed edge
    # and highlight colours; quantize new colours only if the palette fills.
    unique={PAPER:0}
    for idx,c in enumerate(original):
        y,x=divmod(idx,N)
        if not (12<=x<=51 and 12<=y<=51):
            if c not in unique:unique[c]=len(unique)
    for c,_ in Counter(pixels).most_common():
        if c not in unique and len(unique)<256:unique[c]=len(unique)
    assert len(unique)<=256
    raw=bytearray(128);raw[:4]=bytes((10,5,1,8));raw[65]=1
    pack_into('<6H',raw,4,0,0,63,63,64,64);pack_into('<2H',raw,66,64,1)
    for c in pixels:
        v=unique.get(c)
        if v is None:
            p=min((x for x in unique if x!=PAPER),key=lambda x:sum((a-b)**2 for a,b in zip(c,x)))
            v=unique[p]
        if v>=192:raw.append(193)
        raw.append(v)
    palette=bytes(k for c in unique for k in c)
    path.write_bytes(raw+bytes([12])+palette+bytes(768-len(palette)))
def poly(x,y,vs):
    hit=False;a=vs[-1]
    for b in vs:
        if (a[1]>y)!=(b[1]>y) and x < (b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:hit=not hit
        a=b
    return hit
def distance_segment(x,y,a,b):
    dx=b[0]-a[0];dy=b[1]-a[1]
    t=max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
    return hypot(x-a[0]-dx*t,y-a[1]-dy*t)
def spear_art(late):
    # One exact shared centreline: axis distance (t) and perpendicular
    # offset (w). Blade, grip, crosspiece and collar are mirror-symmetric
    # about w=0; only lighting is asymmetric.
    q=2**-0.5
    def shape(color,points):
        return color,tuple((15+(t+w)*q,49+(-t+w)*q) for t,w in points)
    art=[
      shape(INK,((0,-2.0),(2,-3.2),(31,-3.2),(33,-2.8),(33,2.8),(31,3.2),(2,3.2),(0,2.0))),
      shape((105,57,30),((1.7,-1.7),(3,-2.3),(31,-2.3),(31,2.3),(3,2.3),(1.7,1.7))),
      shape((188,125,66),((3,-2.2),(30,-2.2),(30,-.3),(3,-.3))),
      shape((67,38,24),((3,1.1),(31,1.1),(31,2.3),(3,2.3))),
      shape((33,23,18),((16,-3.2),(22,-3.2),(22,3.2),(16,3.2))),
      shape((115,76,41),((17,-2.2),(21,-2.2),(21,2.2),(17,2.2))),
      shape((175,119,64),((17,-2.2),(21,-2.2),(21,-.6),(17,-.6)))
    ]
    if late:
        # Broad pointed blade with a symmetrical central gold crosspiece.
        art += [
          shape(INK,((29,-2.8),(34,-6.2),(38,-7.0),(51,0),(38,7.0),(34,6.2),(29,2.8))),
          shape((46,94,80),((31,-2.0),(35,-4.8),(38,-5.2),(48.4,0),(38,5.2),(35,4.8),(31,2.0))),
          shape((111,192,160),((31,0),(35,-4.8),(38,-5.2),(48.4,0))),
          shape((27,61,57),((31,0),(48.4,0),(38,5.2),(35,4.8))),
          shape((205,232,190),((38,-4.4),(48.4,0),(41,-1.1),(36,-2.4))),
          shape(INK,((27,-3.7),(29,-7.7),(33,-7.7),(35,-3.7),(35,3.7),(33,7.7),(29,7.7),(27,3.7))),
          shape((180,119,42),((29,-3.0),(30,-5.8),(32,-5.8),(33,-3.0),(33,3.0),(32,5.8),(30,5.8),(29,3.0))),
          shape((249,205,105),((29,-3.0),(30,-5.8),(32,-5.8),(31,0),(29,0)))
        ]
    else:
        # Narrow steel blade, centered on a short symmetric metal collar.
        art += [
          shape(INK,((30,-2.7),(35,-5.8),(38,-5.0),(51,0),(38,5.0),(35,5.8),(30,2.7))),
          shape((99,116,128),((31.7,-1.9),(35.5,-4.1),(38,-3.6),(48.5,0),(38,3.6),(35.5,4.1),(31.7,1.9))),
          shape((188,209,218),((31.7,0),(35.5,-4.1),(38,-3.6),(48.5,0))),
          shape((63,76,90),((31.7,0),(48.5,0),(38,3.6),(35.5,4.1))),
          shape((235,241,237),((38,-3.0),(48.5,0),(40,-.6),(36,-1.8))),
          shape(INK,((27,-3.5),(30,-4.7),(34,-4.7),(35,-3.5),(35,3.5),(34,4.7),(30,4.7),(27,3.5))),
          shape((116,137,141),((29,-2.8),(31,-3.0),(33,-3.0),(33,3.0),(31,3.0),(29,2.8))),
          shape((195,215,214),((29,-2.8),(31,-3.0),(33,-3.0),(33,-.9),(29,-.9)))
        ]
    return art
def paint_shapes(bg,shapes):
    pix=[]
    for idx,c in enumerate(bg):
        y,x=divmod(idx,N)
        if 14<=x<=49 and 15<=y<=49:
            c=(202,158,70) if x+y<63 else (150,106,18)
            if 62<=x+y<=64:c=(176,132,44)
            if y>=48:c=(c[0]-4,c[1]-4,c[2])
        if 12<=x<=53 and 10<=y<=53:
            samples=[]
            for sy in range(4):
                for sx in range(4):
                    px=x+(sx+.5)/4;py=y+(sy+.5)/4;value=c
                    for color,vs in shapes:
                        if poly(px,py,vs):value=color
                    samples.append(value)
            if any(p!=c for p in samples):
                c=tuple(min(255,max(0,round(sum(v[k] for v in samples)/128)*8)) for k in range(3))
        pix.append(c)
    return pix
def mark_throw(original):
    # Exact original axe sprite, with a small curved motion stroke carved
    # into the otherwise empty corner. Do not change the original weapon art.
    points=[(16,28),(16.5,23.5),(19,20),(23.5,18)]
    arrow=((22,15),(27,18),(23,22))
    result=[]
    for i,c in enumerate(original):
        y,x=divmod(i,N)
        if 13<=x<=29 and 14<=y<=30:
            samples=[]
            for dy in range(4):
                for dx in range(4):
                    px=x+(dx+.5)/4;py=y+(dy+.5)/4
                    dist=min(distance_segment(px,py,a,b) for a,b in zip(points,points[1:]))
                    # Occupy background only, never cover the axe's dark outline.
                    if c[0]>135 and c[1]>85 and c[2]<100:
                        if dist<.85 or poly(px,py,arrow):col=(255,226,142)
                        elif dist<1.7:col=(83,47,16)
                        else:col=c
                    else:col=c
                    samples.append(col)
            if any(v!=c for v in samples):
                c=tuple(round(sum(v[k] for v in samples)/16) for k in range(3))
        result.append(c)
    return result
def write_cartoon_icons(data):
    data=Path(data)
    for src,output in (("=IHATCHT","=KZAXE1"),("=IBAXE","=KZAXE2")):
        original=decode(data/(src+".PCX"));pix=mark_throw(original)
        encode(data/(output+".PCX"),pix,original)
    original=decode(data/"=ITRIPE.PCX")
    for late,output in ((False,"=KISPEAR"),(True,"=KILANCE")):
        pix=paint_shapes(original,spear_art(late))
        encode(data/(output+".PCX"),pix,original)
        assert all(pix[i]==original[i] for i in range(N*N) if (i%N<10 or i%N>53 or i//N<10 or i//N>53))
