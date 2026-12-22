"""Inventory card for Tame, using the original SoulFu frame."""
from math import cos, sin
from struct import pack_into

N = 64
INK = (13, 18, 10)
PAPER = (255, 0, 255)

def frame(path):
    pcx = path.read_bytes()
    assert pcx[:4] == bytes((10, 5, 1, 8)) and pcx[-769] == 12
    values = []
    i = 128
    while len(values) < N*N:
        c = pcx[i]
        i += 1
        if c >= 192:
            values.extend([pcx[i]] * (c & 63))
            i += 1
        else:
            values.append(c)
    assert len(values) == N*N
    p = pcx[-768:]
    return [tuple(p[3*i:3*i+3]) for i in values]

def oval(x, y, cx, cy, rx, ry, angle=0):
    dx, dy = x-cx, y-cy
    return ((dx*cos(angle)+dy*sin(angle))/rx)**2 + ((dy*cos(angle)-dx*sin(angle))/ry)**2 <= 1

def form(x, y, inset=0):
    for cx, cy, rx, ry, a in [(17.7,31,5.3,7.1,-.49),(25.4,22.5,5.6,7.2,-.25),
                               (37.0,21.9,5.65,7.5,.21),(46.0,29.8,5.3,7.0,.5)]:
        if oval(x,y,cx,cy,rx-inset,ry-inset,a):
            return True
    # Three curved lobes merge into a single broad central pad.
    return (oval(x,y,31.4,40.5,7.4-inset,8.9-inset) or
            oval(x,y,25.0,43.3,6.7-inset,6.5-inset,.34) or
            oval(x,y,38.5,42.9,7.0-inset,6.8-inset,-.35) or
            oval(x,y,31.7,44.4,10.3-inset,5.4-inset))

def shade(x, y, bg):
    if not form(x,y):
        return bg
    if not form(x,y,2.15):
        return INK
    if not form(x+.75,y+1.50,3.2):
        return (139, 75, 35)
    # A lit upper lip and slightly warmer lower half.
    if not form(x-1.0,y-1.7,3.5):
        return (251, 222, 153)
    if x+y<66:
        return (230, 179, 98)
    return (209, 143, 66)

def write_tame_icon(data):
    original = frame(data/"=ITRIPE.PCX")
    output = []
    for i, bg in enumerate(original):
        y,x = divmod(i,N)
        if bg[0]>220 and bg[1]<35 and bg[2]>205:
            bg = PAPER
        if 14<=x<=49 and 15<=y<=49:
            bg = (202,158,70) if x+y<63 else (150,106,18)
            if 62<=x+y<=64:
                bg=(176,132,44)
            if y>=48:
                bg=(bg[0]-4,bg[1]-4,bg[2])
        # Supersample only the paw; preserve exact colors on the stock frame.
        if 11<=x<=52 and 13<=y<=50:
            samples=[shade(x+(u+.5)/4,y+(v+.5)/4,bg) for u in range(4) for v in range(4)]
            if any(c!=bg for c in samples):
                bg=tuple(min(255,max(0,round(sum(c[k] for c in samples)/128)*8)) for k in range(3))
        output.append(bg)
    entries = {PAPER:0}
    for c in output:
        if c not in entries:
            # Limit new mixed edge colors; do not alter the original border.
            if len(entries) >= 256:
                continue
            entries[c] = len(entries)
    pcx = bytearray(128)
    pcx[:4]=bytes((10,5,1,8));pcx[65]=1
    pack_into("<6H",pcx,4,0,0,63,63,64,64)
    pack_into("<2H",pcx,66,64,1)
    for rgb in output:
        idx=entries.get(rgb)
        if idx is None:
            pick=min((p for p in entries if p!=PAPER),key=lambda p:sum((a-b)**2 for a,b in zip(p,rgb)))
            idx=entries[pick]
        if idx>=192:
            pcx.append(193)
        pcx.append(idx)
    pal=bytes(k for rgb in entries for k in rgb)
    (data/"=ITAME.PCX").write_bytes(pcx+bytes([12])+pal+bytes(768-len(pal)))
