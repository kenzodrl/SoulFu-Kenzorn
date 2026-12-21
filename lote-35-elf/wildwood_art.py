"""Produce native Wildwood art from the stock left-hand rig and indexed format."""
from math import sin, tau
from pathlib import Path
from struct import pack_into, unpack_from
import sys

data = Path(sys.argv[1]) / 'datadir'
stock = (data / 'LBOW.DDD').read_bytes()
model = bytearray(stock)
assert unpack_from('>HHBBH4B', stock) == (4, 0xbfff, 0, 3, 3, 0, 1, 2, 3)
off = 12
for expected in ((70, 39), (70, 41), (80, 56)):
    nv, nuv, nj, nb = unpack_from('>4H', stock, off)
    assert (nv, nuv) == expected and (nj, nb) == (2, 1)
    first = off + 8
    # Validate all references while preserving the native animation positions.
    off = first + nv * 9 + nuv * 4
    for material in range(4):
        enabled = stock[off]
        off += 1
        if enabled:
            assert enabled == 1
            ntri, = unpack_from('>H', stock, off + 2)
            off += 4
            for i in range(ntri * 3):
                v, uv = unpack_from('>HH', stock, off + i * 4)
                assert v < nv and uv < nuv
            off += ntri * 12
    off += 7
assert off < len(stock)
# Preserve stock silhouette, animation, outline and collision data; the
# Wildwood limbs use their own banded timber texture and inventory palette.
(data / 'KZWILDBW.DDD').write_bytes(model)

icon = bytearray((data / '=ILBOW.PCX').read_bytes())
assert icon[:4] == bytes([10, 5, 1, 8]) and icon[-769] == 12
for n in range(256):
    p = len(icon) - 768 + 3*n
    r,g,b = icon[p:p+3]
    if r > g > b and r - b >= 22 and g - b >= 7:
        icon[p:p+3] = bytes((min(255,int(r*.82)), min(255,int(g*1.13+15)), min(255,int(b*.72+9))))
assert icon != (data / '=ILBOW.PCX').read_bytes()
(data / '=IWILD.PCX').write_bytes(icon)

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
        pix.append((32 if (x // 8) % 4 == 2 else 12) + round(5*wav))
palette = bytearray(768)
for i in range(1,64):
    k = i % 20
    rgb = (42+3*k,64+3*k,24+2*k) if i < 24 else (94+3*k,78+3*k,27+2*k)
    palette[3*i:3*i+3] = bytes(rgb)
(data / 'KZWILD.PCX').write_bytes(header + pix + bytes([12]) + palette)
print('ELF_WILDWOOD art: indexed mosswood limbs, bronze bands and recolored 64px inventory icon')
