"""What the engine adds to a room when it is entered, computed without it.

`context` reads from MAPGEN.SRC how the campaign uses a room. `assemble` makes
the outer walls, the doors and the placed models; `heightmap` draws the map
that stops characters. Both follow room_uncompress in source/room.c step by
step, with the same 32-bit numbers, and are compared with the game itself by
tests/test_rooms_game.py.
"""
import re
from dataclasses import dataclass

import numpy as np

from . import ddd, srf
from .errors import AssetError
from .sdf import text

F = np.float32
CEILING, PIT = F(20), F(-3)
SHORTEST = 0.25                 # a wall segment below this is not drawn
MAX_WALL_VERTS = 128
SIZE, PER_FOOT, BORDER = 1024, 4, 64    # the collision map
EMPTY = 32767                   # nothing there: nobody can enter
TILE = F(0.05)                  # wall textures repeat every 20 feet
WALKWAY = 12                    # slot of the walkway in the gate of TOWN000
LIMIT = 65535                   # vertices, UVs and triangles of a loaded room


@dataclass
class Piece:
    """Geometry that is not in the SRF."""
    what: str                   # 'wall' or 'object'
    number: object              # wall number, or (group, object)
    model: str
    verts: np.ndarray           # feet, room space
    uvs: np.ndarray
    tris: list                  # [(slot, (n, 3, 2))]


def context(source, name):
    """Wall set, turn and flags given by the campaign script."""
    out = {'wall_set': 'WALLSET0.DDD', 'outside': False, 'rotation': 0,
           'fixed_place': False, 'used': False}
    if 'MAPGEN.SRC' not in source:
        return out
    for line in text(source.read('MAPGEN.SRC')).split('\n'):
        line = line.split('//')[0]
        if f'"FILE:{name}"' not in line:
            continue
        if 'PlopRoom(' in line:
            out['used'] = True
        call = re.match(r'\s*AddRoom\((.*)\)', line)
        if call:
            words = [w.strip() for w in call[1].split(',')]
            # Words 9 and 10 are RollDice(1, 256), the seed.
            out.update(used=True, fixed_place=True,
                       rotation=int(words[5]),
                       outside='MAP_ROOM_FLAG_OUTSIDE' in line)
            if words[11] != '0':
                out['wall_set'] = 'WALLSET1.DDD'
    return out


def load_model(source, name):
    return ddd.decode(source.read(name), name) if name in source else None


def _length(x, y):
    return F(np.sqrt(float(x * x + y * y)))


def _wall(room, points, i, model, base, last, now, weld, walkway, offset,
          scale):
    """One outer wall, stretched from a model 32 feet long."""
    a, b = points[last], points[now]
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = _length(dx, dy)
    if length < SHORTEST or base >= len(model.shapes):
        return None
    shape = model.shapes[base]
    if len(shape.verts) >= MAX_WALL_VERTS:
        return None
    normal = dy / length, -dx / length
    step = dx * F(0.03125), dy * F(0.03125)
    unit = F(F(model.scale) / F(ddd.SCALE_WEIGHT))
    count = len(room.walls)
    numbers, along, fresh = [], [], []
    for v in shape.verts:
        x, y, z = (F(c) * unit for c in v)
        x = F(-16) if x < F(-15.9) else F(16) if x > F(15.9) else x
        own = x, y, z
        if F(-8.1) < x < F(8.1):
            x = x * (F(32) / length)    # a door keeps its width
        x = x + F(16)
        part = x * F(0.03125)
        z = CEILING if z > F(15.9) else \
            z + (b[2] * part + a[2] * (F(1) - part))
        px = x * step[0] - y * normal[0] + a[0]
        py = x * step[1] - y * normal[1] + a[1]
        along.append(part)
        edge, found = abs(own[0]) > F(15.9), None
        if edge:
            best = F(100)
            for number, segment, theirs in weld:
                if segment != (i + 1) % count and \
                        (segment + 1) % count != i:
                    continue
                gap = own[0] + theirs[0], own[1] - theirs[1], \
                    own[2] - theirs[2]
                if sum(g * g for g in gap) >= F(0.01):
                    continue
                at = points[number]
                far = (px - at[0]) ** 2 + (py - at[1]) ** 2 + \
                    (z - at[2]) ** 2
                if far < best:
                    best, found = far, number
        if found is not None:
            at = points[found]
            points[found] = [(at[0] + px) * F(0.5), (at[1] + py) * F(0.5),
                             (at[2] + z) * F(0.5)]
            weld[:] = [w for w in weld if w[0] != found]
            numbers.append(found)
        else:
            numbers.append(len(points))
            points.append([px, py, z])
            if edge and len(weld) < MAX_WALL_VERTS:
                fresh.append((numbers[-1], i, own))
                weld.append(fresh[-1])
    return {'wall': i, 'shape': shape, 'numbers': numbers, 'along': along,
            'length': length, 'offset': offset, 'scale': scale,
            'low': a[2] < PIT and b[2] < PIT, 'walkway': walkway}


def _wall_piece(points, w, name):
    shape = w['shape']
    verts = np.array([points[n] for n in w['numbers']], F).reshape(-1, 3)
    uvs, tris = (shape.uvs / F(256)).astype(F), []
    for k, layer in enumerate(shape.layers):
        if not layer.mode:
            continue
        slot = WALKWAY if w['walkway'] and k == 0 else k
        if slot == 0 and w['low']:
            slot = 7
        if layer.flags & ddd.PAPER:
            slot = 28
        for v, t in layer.tris.reshape(-1, 2):
            if layer.flags & ddd.LIGHT:
                uvs[t, 0] = w['length'] * w['along'][v] * w['scale'] + \
                    w['offset']
            if layer.flags & ddd.COLOR:
                uvs[t, 1] = verts[v, 2] * -TILE
            if layer.flags & ddd.NOCULL:
                uvs[t] = verts[v, 0] * TILE, verts[v, 1] * TILE
        if len(layer.tris):
            tris.append((slot, layer.tris.astype(np.int64)))
    return Piece('wall', w['wall'], name, verts, uvs, tris)


def outer_walls(room, model, name, set_name='WALLSET0.DDD', doors=None):
    """Pieces of the outer walls. doors: numbers of the walls with a room
    behind them, None for all of them."""
    if len(room.walls) < 3 or model is None:
        return []
    points = [[F(c) for c in v] for v in (room.verts / srf.UNIT).tolist()]
    chain = [v for v, _ in room.walls]
    size = [_length(points[v][0] - points[chain[i - 1]][0],
                    points[v][1] - points[chain[i - 1]][1])
            for i, v in enumerate(chain)]
    around = F(0.1)
    for s in size:
        around = around + s
    fits = int(around * TILE) + 1
    done, weld, made = F(0), [], []
    for i, (v, flags) in enumerate(room.walls):
        low = flags & 15
        offset = F(fits) * (done / around)
        offset = offset - F(int(offset))
        done = done + size[i]
        opened = low >= srf.FIRST_DOOR and (doors is None or i in doors)
        base = (4 if low == 8 else 3) if opened else low if low in (1, 2) \
            else 0
        got = _wall(room, points, i, model, base, chain[i - 1], v, weld,
                    base == 3 and name == 'TOWN000.SRF', offset,
                    F(fits) / around)
        if got:
            made.append(got)
    # Welding moves vertices of walls made before: read them at the end.
    return [_wall_piece(points, w, set_name) for w in made]


def place_model(model, thing, number):
    """A model of the object list, turned and moved to its place."""
    shape = model.shapes[0]
    unit = F(F(model.scale) / F(ddd.SCALE_WEIGHT))
    x, y, z = (shape.verts.astype(F) * unit).T
    angle = F((thing.facing << 8) * F(F(2) * F(3.14159265358979) / F(65536)))
    # The engine turns by (-fore x, fore y) of a front made from this angle.
    sine, cosine = F(np.sin(float(angle))), F(np.cos(float(angle)))
    at = [F(c) * F(1 / 256) for c in thing.place]
    verts = np.stack([cosine * x - sine * y + at[0],
                      sine * x + cosine * y + at[1], z + at[2]], 1)
    tris = [(slot, layer.tris.astype(np.int64))
            for slot, layer in zip(thing.slots, shape.layers)
            if layer.mode and len(layer.tris)]
    return Piece('object', number, thing.name, verts,
                 (shape.uvs / F(256)).astype(F), tris)


def assemble(source, room, name, group=0, doors=None, wall_set=None):
    """Everything that is drawn or stops a character besides the SRF's own
    triangles. Returns (pieces, names of missing models)."""
    if wall_set is None:
        wall_set = context(source, name)['wall_set']
    out = outer_walls(room, load_model(source, wall_set), name, wall_set,
                      doors)
    missing, seen = [], {}
    if not room.groups:
        return out, missing
    group %= len(room.groups)
    for i, thing in enumerate(room.groups[group]):
        if thing.kind != 'model':
            continue
        if thing.name not in seen:
            seen[thing.name] = load_model(source, thing.name)
        if seen[thing.name] is None:
            missing.append(thing.name)
        elif seen[thing.name].shapes:
            out.append(place_model(seen[thing.name], thing, (group, i)))
    return out, missing


def loaded_counts(room, pieces):
    """Vertices, UVs and triangles after loading."""
    return {'vertices': len(room.verts) + sum(len(p.verts) for p in pieces),
            'uvs': len(room.uvs) + sum(len(p.uvs) for p in pieces),
            'triangles': room.triangles() + sum(
                len(t) for p in pieces for _, t in p.tris)}


def check_loaded(source, room, name, known=None):
    """Limits that only show after the engine has put the room together."""
    for g in range(max(1, len(room.groups))):
        pieces, missing = assemble(source, room, name, g)
        old = {t.name for x in known.groups for t in x} if known else ()
        for model in missing:
            if model not in old:
                raise AssetError('E_MISSING', f'{name}: object group {g} '
                                 f'places {model}, which is not in the game')
        for what, count in loaded_counts(room, pieces).items():
            if count > LIMIT:
                raise AssetError('E_LIMIT', f'{name}: {count} {what} after '
                                 f'loading, at most {LIMIT}')
        for slot, points in blocking(room, pieces):
            far = np.abs(points).max(axis=(0, 1))
            if far[0] >= 128 or far[1] >= 128 or far[2] >= 80:
                raise AssetError('E_RANGE', f'{name}: slot {slot} stops '
                                 'characters and reaches '
                                 f'{[round(float(x), 1) for x in far]} feet; '
                                 'the collision map ends at 128, 128 and 80. '
                                 'Scenery farther away needs a NOHEIGHT slot')


# ---- the collision map

def blocking(room, pieces):
    """(slot, (n, 3, 3) positions) of all triangles that stop characters."""
    for slot in range(srf.WATER):
        if not room.blocks(slot):
            continue
        if len(room.tris[slot]):
            yield slot, (room.verts[room.tris[slot][..., 0]]
                         / srf.UNIT).astype(F)
        for p in pieces:
            for s, tris in p.tris:
                if s == slot:
                    yield slot, p.verts[tris[..., 0]]


def _cut(a, b):
    """C division, towards zero."""
    return int(a / b) if b else 0


def _draw(grid, tri):
    pos = np.trunc(np.stack([
        tri[:, 0] * F(PER_FOOT) + F(SIZE // 2),
        tri[:, 1] * F(PER_FOOT) + F(SIZE // 2),
        tri[:, 2] * F(16384) / F(40)], 1)).astype(np.int64)
    pos = ((pos + 32768) % 65536 - 32768)
    y = tri[:, 1]
    order = [int(y[1] < y[0]) + int(y[2] < y[0]),
             int(not y[1] < y[0]) + int(y[2] < y[1]),
             int(not y[2] < y[0]) + int(not y[2] < y[1])]
    p = [None] * 3
    for k in range(3):
        p[order[k]] = [int(c) for c in pos[k]]
    if None in p:
        return
    full = p[2][1] - p[0][1]
    for top, low in ((0, 1), (1, 2)):
        part = p[low][1] - p[top][1]
        for row in range(max(p[top][1], BORDER + 1),
                         min(p[low][1], SIZE - BORDER - 1)):
            s, t = row - p[top][1], row - p[0][1]
            lx = _cut(s * (p[low][0] - p[top][0]), part) + p[top][0]
            rx = _cut(t * (p[2][0] - p[0][0]), full) + p[0][0]
            lz = _cut(s * (p[low][2] - p[top][2]), part) + p[top][2]
            rz = _cut(t * (p[2][2] - p[0][2]), full) + p[0][2]
            if rx < lx:
                lx, rx, lz, rz = rx, lx, rz, lz
            line = grid[row]
            first, end = max(lx, BORDER + 1), min(rx, SIZE - BORDER - 1)
            if end > first:
                steps = np.arange(first - lx, end - lx) * (rz - lz)
                z = np.sign(steps) * (np.abs(steps) // (rx - lx)) + lz
                old = line[first:end]
                line[first:end] = np.where((z > old) | (old == EMPTY), z, old)
            if 0 <= rx < SIZE and (rz > line[rx] or line[rx] == EMPTY):
                line[rx] = rz


def heightmap(room, pieces):
    """1024 by 1024 heights, four per foot; 409.6 steps are one foot."""
    grid = np.full((SIZE, SIZE), EMPTY, np.int16)
    for _, triangles in blocking(room, pieces):
        for tri in triangles:
            _draw(grid, tri)
    return grid


def reach(grid):
    """Size in square feet of the floor that has a height at all."""
    return int((grid != EMPTY).sum()) / PER_FOOT ** 2
