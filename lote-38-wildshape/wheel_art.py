"""Build the native indexed Wildshape wheel glyphs (no dependencies)."""
from pathlib import Path

SIZE = 32
PALETTE = bytes.fromhex(
    "ff00ff 201c1c e4d3a3 9e7847 563a31 463f46 958b8d d9c9b6 "
    "e3ad4c 523455 b86572 c08b57 80543c e9b981"
)

# Each shape starts with its near-black outline. Large flat fills and one
# highlight survive at the same small screen size as a stock Priest rite.
WOLF = (
    (1, ((4,15),(4,3),(12,9),(17,8),(22,4),(24,12),(27,17),(30,21),
         (29,25),(23,25),(19,29),(12,28),(7,25),(2,25),(6,22),(3,22),(6,18))),
    (5, ((6,14),(6,7),(12,11),(18,10),(21,7),(22,13),(25,17),(28,21),
         (27,23),(22,23),(18,27),(12,26),(6,24),(8,21),(6,21),(9,17))),
    (6, ((6,14),(7,8),(12,12),(18,11),(21,9),(22,14),(25,17),(23,20),
         (17,21),(13,25),(8,24),(11,17))),
    (7, ((17,19),(24,18),(28,21),(27,23),(22,23),(18,26),(13,25))),
    (1, ((26,19),(29,20),(28,23),(25,22))),
    (1, ((18,15),(23,14),(22,18),(18,18))),
    (8, ((19,15),(22,15),(21,17),(19,17))),
)
SPIDER = (
    # Four legs on either side, kept separate from the bulbous abdomen.
    (1, ((12,12),(6,5),(3,6),(2,13),(3,15),(5,9),(7,9),(11,16))),
    (1, ((12,14),(4,10),(1,13),(1,19),(3,20),(4,14),(10,19))),
    (1, ((12,17),(5,17),(1,22),(3,26),(5,25),(4,22),(11,21))),
    (1, ((13,19),(7,22),(4,28),(6,30),(9,25),(14,24))),
    (1, ((20,12),(26,5),(29,6),(30,13),(29,15),(27,9),(25,9),(21,16))),
    (1, ((20,14),(28,10),(31,13),(31,19),(29,20),(28,14),(22,19))),
    (1, ((20,17),(27,17),(31,22),(29,26),(27,25),(28,22),(21,21))),
    (1, ((19,19),(25,22),(28,28),(26,30),(23,25),(18,24))),
    (1, ((10,6),(15,3),(19,3),(23,7),(24,12),(22,17),(23,21),
         (20,26),(17,27),(16,25),(14,27),(11,26),(9,22),(10,17),(8,12))),
    (9, ((11,8),(15,5),(19,5),(21,8),(22,12),(20,16),(12,16),(10,12))),
    (10, ((13,9),(16,7),(20,8),(19,12),(17,13),(13,12))),
    (5, ((12,17),(19,17),(21,20),(19,23),(13,23),(11,20))),
    (8, ((12,19),(15,19),(15,21),(12,21))),
    (8, ((17,19),(20,19),(20,21),(17,21))),
    (7, ((12,22),(14,23),(13,25))),
    (7, ((18,23),(20,22),(19,25))),
)
BEAR = (
    (1, ((3,8),(4,4),(8,2),(12,3),(14,6),(19,6),(21,3),(25,2),(29,4),
         (30,8),(28,12),(29,19),(26,24),(22,28),(17,30),(11,29),(7,26),
         (3,23),(2,18),(4,12))),
    (12, ((5,8),(6,5),(8,4),(11,5),(12,8),(20,8),(22,5),(25,4),(28,6),
          (28,8),(26,11),(27,18),(24,23),(21,26),(17,28),(12,27),(8,24),
          (5,22),(4,18),(6,11))),
    (11, ((6,8),(7,6),(9,6),(10,10),(13,9),(20,9),(22,11),(23,6),(26,6),
          (27,8),(24,12),(25,17),(21,19),(12,19),(7,17),(8,12))),
    (1, ((8,13),(13,14),(12,17),(9,17))),
    (1, ((19,14),(24,13),(23,17),(20,17))),
    (13, ((9,21),(12,16),(19,16),(23,20),(22,24),(18,26),(12,25))),
    (1, ((12,17),(20,17),(19,20),(17,21),(17,23),(20,23),(20,24),
         (12,24),(12,23),(15,23),(15,21),(12,20))),
)

def inside(x, y, vertices):
    result = False
    x, y = x + .5, y + .5
    ax, ay = vertices[-1]
    for bx, by in vertices:
        if (ay > y) != (by > y) and x < ax + (bx-ax)*(y-ay)/(by-ay):
            result = not result
        ax, ay = bx, by
    return result

def render(shapes):
    pixels = bytearray(SIZE*SIZE)
    for y in range(SIZE):
        for x in range(SIZE):
            # Keep the border restrained, like the beveled inventory frames.
            r = (x-15.5)**2+(y-15.5)**2
            if r <= 240:
                pixels[y*SIZE+x] = 1 if r > 213 else 3 if r > 180 else 4
            if 184 < r <= 207 and y < 13:
                pixels[y*SIZE+x] = 2
    # Fit a 32×32 design into a 28×28 region to keep the round frame visible.
    for y in range(2, 30):
        for x in range(2, 30):
            px, py = (x-2)*SIZE/28, (y-2)*SIZE/28
            for color, vertices in shapes:
                if inside(px, py, vertices):
                    pixels[y*SIZE+x] = color

    header = bytearray(128)
    header[:4] = bytes((10,5,1,8))
    header[8] = header[10] = SIZE-1
    header[12] = header[14] = 72
    header[65:69] = bytes((1,SIZE,0,1))
    # All color indices are below 0xC0, so literal bytes are valid PCX RLE.
    assert pixels[0] == 0 and max(pixels) < 192
    assert all(pixels.count(c) > 2 for c in (1,3,4))
    return header + pixels + bytes((12,)) + PALETTE + bytes(768-len(PALETTE))

def write_icons(datadir):
    datadir = Path(datadir)
    for name, shapes in (("KDWWOLF",WOLF),("KDWSPID",SPIDER),("KDWBEAR",BEAR)):
        output = render(shapes)
        assert len(output) == 1921 and output[-769:-765] == bytes((12,255,0,255))
        (datadir/f"={name}.PCX").write_bytes(output)
