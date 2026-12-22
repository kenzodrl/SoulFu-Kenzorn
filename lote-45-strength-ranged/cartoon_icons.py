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
    # Same materials/silhouette as the actual new native DDD models.
    # Paint broad black contours around the full handle, collar and blade.
    handle=[(INK,((13,46),(13,50),(17,53),(22,49),(40,30),(43,25),(38,21),(33,25))),
            ((108,60,31),((15,46),(17,50),(20,48),(39,28),(40,25),(38,24))),
            ((191,128,67),((16,46),(18,47),(38,27),(38,25))),
            ((77,40,24),((18,49),(20,48),(33,34),(31,33))),
            ((34,23,17),((25,36),(30,41),(33,38),(28,33))),
            ((116,75,39),((27,35),(31,39),(32,38),(28,34)))]
    if late:
        head=[(INK,((33,29),(37,18),(49,11),(52,10),(53,16),(49,30),(40,36))),
              ((48,93,83),((36,28),(40,19),(50,13),(49,25),(45,30),(40,33))),
              ((105,183,156),((40,20),(50,13),(45,23),(38,28))),
              ((33,65,62),((45,25),(49,16),(47,28),(40,33))),
              ((194,217,177),((43,19),(50,13),(46,18))),
              (INK,((30,25),(35,23),(45,33),(42,39),(31,30))),
              ((175,113,39),((33,26),(35,25),(43,33),(41,36),(33,29))),
              ((240,200,104),((34,26),(42,33),(41,34),(34,28)))]
    else:
        head=[(INK,((34,29),(36,20),(45,13),(52,10),(52,16),(48,27),(43,33),(39,35))),
              ((98,114,125),((36,28),(38,21),(47,15),(50,13),(49,20),(45,27),(42,31),(39,32))),
              ((187,207,217),((38,22),(50,13),(45,23),(37,29))),
              ((63,73,84),((44,25),(49,17),(46,27),(40,32))),
              ((233,240,233),((42,20),(49,14),(46,19))),
              (INK,((31,28),(35,24),(43,32),(40,36),(36,36))),
              ((117,132,134),((34,28),(35,27),(41,32),(39,34),(36,34))),
              ((207,216,202),((35,28),(40,32),(39,33),(35,29)))]
    return handle+head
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
