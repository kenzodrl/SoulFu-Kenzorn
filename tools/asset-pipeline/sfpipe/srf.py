"""SRF, the native format of a room: read, write, check and compare.

Everything is big-endian. The game never keeps this form: room_uncompress in
source/room.c turns it into floats, adds the outer walls and the models of the
object list, and makes the collision map. See docs/MAP-PIPELINE.md.
"""
import struct
from dataclasses import dataclass, field

import numpy as np

from .errors import AssetError

UNIT = 256.0                    # native steps in one foot, and in one UV
SLOTS, WATER = 32, 30           # texture slots; the last two are water
MAX_WAYPOINTS, MAX_DOORS = 128, 5
REMEMBERED = 64                 # objects whose defeat the game remembers
REACH = (512 - 64 - 1) / 4      # the collision map ends here, in feet
FLAGS = {'NOLINE': 1, 'NOHEIGHT': 2, 'FLOORTEX': 4, 'NODRAW': 8,
         'ALPHATRANS': 16, 'NOSHADOW': 32, 'PAPERDOLL': 64, 'SMOOTH': 128}
WALLS = ('wall', 'plain wall', 'no wall', 'door', 'shutter', 'passage',
         'boss door', 'cracked door', 'secret door')
FIRST_DOOR = 3
WATERS = ('water', 'lava', 'sand')
HEAD = ('vert', 'tex', 'tri', 'wall', 'texture', 'height', 'way', 'bridge',
        'mini', 'obj', 'edge')
STORED = ('vert', 'tex', 'tri', 'wall', 'texture', 'way', 'bridge', 'mini',
          'obj')                # the order in the file


@dataclass
class Thing:
    """One of the 22 byte records of an object group."""
    raw: bytes                  # 13 bytes: name, zero, left over bytes
    detail: int                 # chance and subtype, or two texture slots
    team: int                   # team, or two texture slots
    facing: int                 # 256 steps for a full turn
    place: tuple                # three native numbers

    @property
    def name(self):
        return self.raw[:12].split(b'\0')[0].decode('latin-1')

    @property
    def kind(self):
        end = self.name[-4:]
        if end == '.DDD':
            return 'model'
        if end in ('.RUN', '.SRC'):
            return 'particle' if self.name[0] == 'P' else 'character'
        return 'unknown'

    @property
    def slots(self):
        """Room texture slot of each layer of a placed model."""
        return [16 + n for n in (self.detail >> 4, self.detail & 15,
                                 self.team >> 4, self.team & 15)]

    def pack(self):
        return self.raw + struct.pack('>3B3h', self.detail, self.team,
                                      self.facing, *self.place)


@dataclass
class Room:
    title: bytes                # 32 bytes; the last is part of the box item
    head: bytes                 # bytes 32 to 39
    verts: np.ndarray           # (n, 3) int16
    uvs: np.ndarray             # (n, 2) int16
    tris: list                  # per slot (n, 3, 2): vertex and UV numbers
    walls: list                 # (vertex, flags), a closed chain
    flags: list                 # per slot
    names: list                 # per slot, 8 bytes
    waypoints: np.ndarray       # (n, 2) int16
    routes: np.ndarray          # (n, n) next waypoint on the way
    links: list                 # (a, b)
    bridges: tuple = (255, b'')
    minimap: np.ndarray = field(default_factory=lambda: np.zeros((0, 3), int))
    groups: list = field(default_factory=list)
    pad: int = 0                # after the number of waypoints
    spare: tuple = (0, 0, 0)    # header words that the engine does not read

    # ---- header values
    @property
    def label(self):
        return self.title[:31].split(b'\0')[0].decode('latin-1')

    @property
    def water(self):
        return {'type': self.head[1], 'level': self.head[2] * 100 / 255 - 50}

    @property
    def box_item(self):
        return self.head[3] | self.title[31] << 8

    def texture(self, slot):
        return self.names[slot].split(b'\0')[0].decode('latin-1').upper()

    def blocks(self, slot):
        """Does this slot make floors and walls that stop a character?"""
        return slot < WATER and not self.flags[slot] & FLAGS['NOHEIGHT']

    def role(self, slot):
        if slot >= WATER:
            return 'water'
        shown = not self.flags[slot] & FLAGS['NODRAW']
        return {(True, True): 'solid', (True, False): 'decor',
                (False, True): 'invisible', (False, False): 'off'}[
                    shown, self.blocks(slot)]

    def triangles(self):
        return sum(map(len, self.tris))


def flag_names(value):
    return [k for k, v in FLAGS.items() if value & v]


def flag_value(names):
    out = 0
    for name in names:
        if name.upper() not in FLAGS:
            raise AssetError('E_HEADER', f'{name}: not a texture flag; there '
                             'are ' + ', '.join(FLAGS))
        out |= FLAGS[name.upper()]
    return out


def wall_name(flags):
    low = flags & 15
    return WALLS[low] if low < len(WALLS) else f'unknown {low}'


# ---- bytes

class _Cursor:
    def __init__(self, raw, at, name):
        self.raw, self.at, self.name = raw, at, name

    def take(self, count):
        part = self.raw[self.at:self.at + count]
        if len(part) != count:
            raise AssetError('E_TRUNCATED', f'{self.name}: the file ends '
                             f'inside a list, at byte {len(self.raw)}')
        self.at += count
        return part

    def byte(self):
        return self.take(1)[0]

    def word(self):
        return struct.unpack('>H', self.take(2))[0]

    def array(self, kind, *shape):
        count = int(np.prod(shape))
        return np.frombuffer(self.take(count * np.dtype(kind).itemsize),
                             kind).reshape(shape).astype(np.int64)


def decode(raw, name='room'):
    """Bytes to a Room. Refuses what the engine could not follow."""
    if len(raw) < 96:
        raise AssetError('E_TRUNCATED', f'{name}: shorter than the header')
    words = struct.unpack('>14I', raw[40:96])
    at = dict(zip(HEAD, words))
    if at['height'] or at['edge']:
        raise AssetError('E_HEADER', f'{name}: has a stored collision map or '
                         'edge list, which only exist in memory')
    starts = [at[k] for k in STORED]
    if starts[0] != 96 or starts != sorted(starts):
        raise AssetError('E_HEADER', f'{name}: the lists are not in the usual '
                         'order')
    c = _Cursor(raw, 96, name)
    ends = {}

    def section(key):
        if c.at != at[key]:
            raise AssetError('E_HEADER', f'{name}: list "{key}" starts at '
                             f'{at[key]}, but the one before ends at {c.at}')
        ends[key] = c
    section('vert')
    verts = c.array('>i2', c.word(), 3)
    section('tex')
    uvs = c.array('>i2', c.word(), 2)
    section('tri')
    tris = [c.array('>u2', c.word(), 3, 2) for _ in range(SLOTS)]
    section('wall')
    walls = [(c.word(), c.byte()) for _ in range(c.word())]
    section('texture')
    flags = list(c.take(SLOTS))
    names = [c.take(8) for _ in range(SLOTS)]
    section('way')
    n, pad = c.byte(), c.byte()
    waypoints = c.array('>i2', n, 2)
    routes = c.array('u1', n, n)
    links = [(c.byte(), c.byte()) for _ in range(c.word())]
    section('bridge')
    count, kind = c.byte(), c.byte()
    bridges = kind, c.take(8 * count)
    section('mini')
    minimap = c.array('>u2', c.word(), 3)
    section('obj')
    groups = []
    for _ in range(c.word()):
        groups.append([])
        for _ in range(c.word()):
            text = c.take(13)
            groups[-1].append(Thing(text, *c.take(3), struct.unpack(
                '>3h', c.take(6))))
    if c.at != len(raw):
        raise AssetError('E_TRAILING', f'{name}: {len(raw) - c.at} bytes '
                         'after the last object')
    return Room(raw[:32], raw[32:40], verts, uvs, tris, walls, flags, names,
                waypoints, routes, links, bridges, minimap, groups, pad,
                words[11:])


def _numbers(values, kind, what):
    values = np.asarray(values, np.int64)
    low, high = np.iinfo(kind).min, np.iinfo(kind).max
    if values.size and (values.min() < low or values.max() > high):
        raise AssetError('E_RANGE', f'{what}: a value does not fit the 16-bit '
                         'field')
    return values.astype(kind).tobytes()


def _count(values, what, limit=65535):
    if len(values) > limit:
        raise AssetError('E_LIMIT', f'{what}: {len(values)}, at most {limit}')
    return struct.pack('>H' if limit > 255 else '>B', len(values))


def encode(room):
    """A Room to bytes; an untouched one gives back its own file."""
    parts = {
        'vert': _count(room.verts, 'vertices')
        + _numbers(room.verts, '>i2', 'vertices'),
        'tex': _count(room.uvs, 'UVs') + _numbers(room.uvs, '>i2', 'UVs'),
        'tri': b''.join(_count(t, f'triangles of slot {i}')
                        + _numbers(t, '>u2', f'triangles of slot {i}')
                        for i, t in enumerate(room.tris)),
        'wall': _count(room.walls, 'outer walls') + b''.join(
            struct.pack('>HB', *w) for w in room.walls),
        'texture': bytes(room.flags) + b''.join(room.names),
        'way': _count(room.waypoints, 'waypoints', 255) + bytes([room.pad])
        + _numbers(room.waypoints, '>i2', 'waypoints')
        + np.asarray(room.routes).astype(np.uint8).tobytes()
        + _count(room.links, 'waypoint links')
        + bytes(x for link in room.links for x in link),
        'bridge': bytes([len(room.bridges[1]) // 8, room.bridges[0]])
        + room.bridges[1],
        'mini': _count(room.minimap, 'minimap triangles')
        + _numbers(room.minimap, '>u2', 'minimap'),
        'obj': _count(room.groups, 'object groups') + b''.join(
            _count(g, 'objects') + b''.join(t.pack() for t in g)
            for g in room.groups)}
    at, start = 96, dict.fromkeys(HEAD, 0)
    for key in STORED:
        start[key] = at
        at += len(parts[key])
    return b''.join([room.title, room.head, struct.pack(
        '>14I', *start.values(), *room.spare),
        *(parts[key] for key in STORED)])


# ---- what the engine computes when a room is saved in its own editor

def build_routes(waypoints, links):
    """Next waypoint from each to each: room_srf_find_goto_waypoint."""
    n = len(waypoints)
    place = (np.asarray(waypoints, float) / UNIT).astype(np.float32)
    out = np.zeros((n, n), np.int64)
    for start in range(n):
        first, far = [start] * n, [np.float32(99999)] * n
        far[start], state = np.float32(0), [0] * n
        state[start] = 2                # 1 becomes active, 2 active, 3 done
        changed = True
        while changed:
            changed = False
            for i in range(n):
                if state[i] != 2:
                    continue
                for a, b in links:
                    if i not in (a, b):
                        continue
                    j = b if a == i else a
                    if j >= n:
                        continue
                    x, y = place[i] - place[j]
                    way = np.float32(np.sqrt(float(x * x + y * y))) + far[i]
                    if way < far[j]:
                        state[j], far[j] = 1, way
                        first[j] = j if i == start else first[i]
                        changed = True
                state[i] = 3
            state = [2 if s == 1 else s for s in state]
        out[start] = first
    return out


def build_minimap(room):
    """Floor of the map screen, also used to keep rooms apart when a campaign
    is made: room_srf_minimap_build."""
    place = {v: room.verts[v][:2] / UNIT for v, _ in room.walls}
    chain = [v for v, _ in room.walls]

    def cross(a, b, c):
        return float((b[0] - a[0]) * (c[1] - b[1])
                     - (b[1] - a[1]) * (c[0] - b[0]))

    def meets(a, b, c, d):
        def sides(p, q, r, s):
            return [(p[1] - q[1]) * (z[0] - p[0])
                    + (q[0] - p[0]) * (z[1] - p[1]) for z in (r, s)]
        for one, two in (sides(c, d, a, b), sides(a, b, c, d)):
            if (one >= 0 and two >= 0) or (one <= 0 and two <= 0):
                return False
        return True
    left, out, i, tries = list(chain), [], 0, 0
    while len(left) > 2 and tries < 100:
        n = len(left)
        i %= n
        j = (i + 1) % n
        a, b, c = (left[k % n] for k in (i, i + 1, i + 2))
        pa, pb, pc = place[a], place[b], place[c]
        if cross(pa, pb, pc) >= 0 and not any(
                meets(pc, pa, place[chain[k]],
                      place[chain[(k + 1) % len(chain)]])
                for k in range(len(chain))):
            out.append((a, b, c))
            if i > j:
                i -= 1
            del left[j]
            tries = 0
        else:
            i = (i + 1) % n
        tries += 1
    return np.array(out[::-1], np.int64).reshape(-1, 3)     # as inserted


# ---- checks

def check(room, name='room', known=None):
    """Refuse what the engine cannot load. Faults that `known`, the original,
    already has are left alone."""
    n, t = len(room.verts), len(room.uvs)
    for slot, tris in enumerate(room.tris):
        if len(tris) and (tris[..., 0].max() >= n or tris[..., 1].max() >= t):
            bad = int(np.argmax((tris[..., 0] >= n).any(axis=1)
                                | (tris[..., 1] >= t).any(axis=1)))
            raise AssetError('E_INDEX', f'{name}: triangle {bad} of slot '
                             f'{slot} points to a vertex or UV that does not '
                             f'exist (there are {n} and {t})')
        old = known is not None and len(known.tris[slot]) == len(tris) and \
            (known.tris[slot] == tris).all()
        if len(tris) and not old:
            v = np.sort(tris[..., 0], axis=1)
            flat = (v[:, 0] == v[:, 1]) | (v[:, 1] == v[:, 2])
            had = {tuple(x) for x in known.tris[slot].reshape(-1, 6)} \
                if known is not None else ()
            for i in np.flatnonzero(flat):
                if tuple(tris[i].reshape(-1)) not in had:
                    raise AssetError('E_DEGENERATE', f'{name}: triangle {i} '
                                     f'of slot {slot} uses a vertex twice')
    for slot in range(SLOTS):
        if len(room.tris[slot]) and slot < WATER and not room.texture(slot) \
                and not room.flags[slot] & FLAGS['NODRAW'] and not (
                    known is not None and len(known.tris[slot])
                    and not known.texture(slot)):
            raise AssetError('E_TEXTURE', f'{name}: slot {slot} has triangles '
                             'but no texture')
    if len(room.walls) < 3 and not (known and len(known.walls) < 3):
        raise AssetError('E_LIMIT', f'{name}: {len(room.walls)} outer walls, '
                         'the room needs at least 3')
    if len(room.walls) > 255:   # the map keeps door walls in one byte
        raise AssetError('E_LIMIT', f'{name}: {len(room.walls)} outer walls, '
                         'at most 255')
    for i, (v, flags) in enumerate(room.walls):
        if v >= n:
            raise AssetError('E_INDEX', f'{name}: outer wall {i} stands on '
                             f'vertex {v}, there are {n}')
        if flags & 15 >= len(WALLS):
            raise AssetError('E_HEADER', f'{name}: outer wall {i} has the '
                             f'unknown type {flags & 15}')
    stale = known is not None and len(known.minimap) and \
        known.minimap.max() >= len(known.verts)     # BOSS000 came like that
    if len(room.minimap) and room.minimap.max() >= n and not stale:
        raise AssetError('E_INDEX', f'{name}: the minimap points to a vertex '
                         'that does not exist')
    if not len(room.minimap) and not (known and not len(known.minimap)):
        raise AssetError('E_LIMIT', f'{name}: no minimap triangles, campaigns '
                         'would let other rooms overlap this one')
    w = len(room.waypoints)
    if w > MAX_WAYPOINTS:
        raise AssetError('E_LIMIT', f'{name}: {w} waypoints, at most '
                         f'{MAX_WAYPOINTS}')
    if room.routes.shape != (w, w) or (w and room.routes.max() >= w):
        raise AssetError('E_INDEX', f'{name}: the table of routes does not '
                         'match the waypoints')
    for a, b in room.links:
        if a >= w or b >= w or a == b:
            raise AssetError('E_INDEX', f'{name}: waypoint link {a}-{b}, '
                             f'there are {w} waypoints')
    if room.head[1] >= len(WATERS) and room.head[1] != 255 and not (
            known is not None and known.head[1] == room.head[1]):
        raise AssetError('E_HEADER', f'{name}: unknown water type '
                         f'{room.head[1]}')


def _placed(room, slots):
    """Triangles as positions, to compare without the numbers."""
    out = []
    for slot in slots:
        for tri in room.verts[room.tris[slot][..., 0]] if \
                len(room.tris[slot]) else ():
            a = [tuple(p) for p in tri.tolist()]
            k = a.index(min(a))
            out.append(tuple(a[k:] + a[:k]))
    return sorted(out)


def same_collision_faces(a, b):
    return _placed(a, [s for s in range(WATER) if a.blocks(s)]) == \
        _placed(b, [s for s in range(WATER) if b.blocks(s)])


def compare(old, new):
    """What differs. 'visual' never changes how the room plays; every key of
    'gameplay' does, or may."""
    visual, play = {}, {}
    for slot in range(SLOTS):
        diff = {}
        if old.names[slot] != new.names[slot]:
            diff['texture'] = [old.texture(slot), new.texture(slot)]
        change = old.flags[slot] ^ new.flags[slot]
        if change:
            diff['flags'] = [flag_names(old.flags[slot]),
                             flag_names(new.flags[slot])]
        if len(old.tris[slot]) != len(new.tris[slot]):
            diff['triangles'] = [len(old.tris[slot]), len(new.tris[slot])]
        if _placed(old, [slot]) != _placed(new, [slot]):
            diff['shape_changed'] = True
        if _mapped(old, slot) != _mapped(new, slot):
            diff['uv_changed'] = True
        if diff:
            visual[f'slot {slot}'] = diff
    if not same_collision_faces(old, new):
        play['collision'] = 'faces of slots that stop characters changed'
    for key, a, b in (
            ('walls', [(tuple(old.verts[v].tolist()), f)
                       for v, f in old.walls],
             [(tuple(new.verts[v].tolist()), f) for v, f in new.walls]),
            ('minimap', _spots(old), _spots(new)),
            ('waypoints', _ways(old), _ways(new)),
            ('objects', [[t.pack() for t in g] for g in old.groups],
             [[t.pack() for t in g] for g in new.groups]),
            ('header', (old.title, old.head, old.bridges),
             (new.title, new.head, new.bridges))):
        if a != b:
            play[key] = _tell(key, a, b)
    if [bool(len(old.tris[s])) for s in (30, 31)] != \
            [bool(len(new.tris[s])) for s in (30, 31)] or \
            _placed(old, (30, 31)) != _placed(new, (30, 31)):
        visual['water'] = 'the water surface changed; only its look, the ' \
            'level is in the header'
    counts = {k: [a, b] for k, a, b in (
        ('vertices', len(old.verts), len(new.verts)),
        ('uvs', len(old.uvs), len(new.uvs)),
        ('triangles', old.triangles(), new.triangles())) if a != b}
    return {'same': not visual and not play, 'visual': visual,
            'gameplay': play, 'counts': counts}


def _mapped(room, slot):
    t = room.tris[slot]
    if not len(t):
        return []
    both = np.concatenate([room.verts[t[..., 0]], room.uvs[t[..., 1]]], 2)
    out = []
    for tri in both.tolist():
        k = tri.index(min(tri))
        out.append(tri[k:] + tri[:k])
    return sorted(out)


def _spots(room):
    if len(room.minimap) and room.minimap.max() >= len(room.verts):
        return room.minimap.tolist()
    return sorted(tuple(sorted(map(tuple, x)))
                  for x in room.verts[room.minimap][..., :2].tolist())


def _ways(room):
    return (room.waypoints.tolist(), room.routes.tolist(),
            [tuple(x) for x in room.links])


def _tell(key, a, b):
    if key == 'objects':
        out = []
        for g, (x, y) in enumerate(zip(a, b)):
            if len(x) != len(y):
                out.append(f'group {g}: {len(x)} objects became {len(y)}')
            for i, (p, q) in enumerate(zip(x, y)):
                if p != q:
                    out.append(f'{g}.{i:02}')
        if len(a) != len(b):
            out.append(f'{len(a)} groups became {len(b)}')
        return out
    if key == 'walls':
        if len(a) != len(b):
            return [f'{len(a)} outer walls became {len(b)}']
        return [f'wall {i}: ' + (
            f'{wall_name(p[1])} became {wall_name(q[1])}' if p[1] != q[1]
            else 'moved') for i, (p, q) in enumerate(zip(a, b)) if p != q]
    return 'changed'


# ---- summary

def describe(room):
    """The numbers of a room, for people and for the manifest."""
    used = [s for s in range(SLOTS) if len(room.tris[s])]
    return {
        'title': room.label, 'bytes': len(encode(room)),
        'vertices': len(room.verts), 'uvs': len(room.uvs),
        'triangles': room.triangles(), 'slots_with_triangles': used,
        'outer_walls': len(room.walls),
        'doors': [i for i, w in enumerate(room.walls)
                  if w[1] & 15 >= FIRST_DOOR],
        'waypoints': len(room.waypoints), 'links': len(room.links),
        'minimap_triangles': len(room.minimap),
        'objects': [len(g) for g in room.groups],
        'water': room.water, 'box_item': room.box_item,
        'monsters': list(room.head[4:8])}
