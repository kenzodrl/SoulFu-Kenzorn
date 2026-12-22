"""Native SoulFu model files (.DDD), read and written field by field.

The layout follows source/dcodeddd.c of the pinned engine. Every number is
big endian. Nothing is dropped: encode(decode(x)) gives back the same bytes
for every model of the original game and of Kenzorn.
"""
from dataclasses import dataclass, field
from struct import Struct, pack

import numpy as np

from .errors import AssetError

SCALE_WEIGHT = 20000.0          # DDD_SCALE_WEIGHT
EXTERNAL_FRAMES = 16384         # DDD_EXTERNAL_BONE_FRAMES
UV_UNIT = 256.0
OFFSET_UNIT = 256.0
JOINT_UNIT = 0.015              # JOINT_COLLISION_SCALE
LAYERS = 4                      # MAX_DDD_TEXTURE
SHADOWS = 4                     # MAX_DDD_SHADOW_TEXTURE
ANCHOR = 128                    # billboard bit of the weight byte

# Counts that the engine can hold. Bone bindings are bytes and 255 means
# "no bone"; the vertex, UV and triangle limits are MAX_* of render.c.
MAX_VERTEX = MAX_TEX_VERTEX = MAX_TRIANGLE = 16384
MAX_BONE = MAX_JOINT = 255
MAX_BASE = 255
MAX_ACTION = 128
MAX_FRAMES = 65534
BUFFER = 4 << 20                # each working buffer of the decoder

LIGHT, COLOR, NOCULL, ENVIRO, CARTOON, EYE, NO_LINE, PAPER = (
    1, 2, 4, 8, 16, 32, 64, 128)
FLAG_NAMES = {LIGHT: 'light', COLOR: 'color', NOCULL: 'nocull',
              ENVIRO: 'enviro', CARTOON: 'cartoon', EYE: 'eye',
              NO_LINE: 'no_line', PAPER: 'paper'}

ACTIONS = '''boning stand walk stun_begin stun stun_end ko_begin ko ko_stun
ko_end bash_left bash_right thrust_left thrust_right slash_left slash_right
attack_fail block_begin block block_end jump_begin jump jump_end ride swim
swim_forward magic fire_begin fire_ready fire fire_end extra special_0
special_1 special_2 special_3 special_4 special_5 special_6 special_7
special_8 special_9 special_10 special_11 special_12 double_begin double
double_end'''.split()
FRAME_EVENTS = {1: 'event1_footstep', 2: 'event2', 4: 'event3', 8: 'event4',
                16: 'left', 32: 'right', 64: 'block', 128: 'combat'}
BONE_IDS = {0: 'body', 1: 'left_grip', 2: 'right_grip', 3: 'left2_grip',
            4: 'right2_grip', 5: 'saddle'}


def action_name(number):
    return ACTIONS[number] if number < len(ACTIONS) else f'action_{number}'


def action_number(name):
    if name in ACTIONS:
        return ACTIONS.index(name)
    if name.startswith('action_') and name[7:].isdigit():
        return int(name[7:])
    raise AssetError('E_ANIM', f'unknown action name {name!r}')


def flag_names(flags):
    return [name for bit, name in FLAG_NAMES.items() if flags & bit]


@dataclass
class Layer:
    """One of the four texture passes of a shape. mode 0 means unused."""
    mode: int = 0
    flags: int = 0
    alpha: int = 255
    tris: np.ndarray = field(          # (n, 3, 2): vertex and UV index
        default_factory=lambda: np.zeros((0, 3, 2), np.uint16))


@dataclass
class Shape:
    """A base model: geometry, bone table and joint sizes."""
    verts: np.ndarray                  # (n, 3) int16
    binds: np.ndarray                  # (n, 2) uint8
    weights: np.ndarray                # (n,) uint8, bit 7 is the anchor flag
    uvs: np.ndarray                    # (m, 2) int16
    layers: list
    joint_sizes: np.ndarray            # (j,) uint8
    bone_ids: np.ndarray               # (b,) uint8
    bone_joints: np.ndarray            # (b, 2) uint16

    @property
    def triangles(self):
        return sum(len(layer.tris) for layer in self.layers)


@dataclass
class Frame:
    action: int
    events: int
    base: int
    offset: np.ndarray                 # (2,) int16, root movement in 1/256
    fronts: np.ndarray                 # (b, 3) int16
    joints: np.ndarray                 # (j, 3) int16
    shadows: list                      # four of (alpha, (4, 2) int16 or None)


@dataclass
class Model:
    scale: int
    flags: int
    pad: int
    shadow_textures: bytes
    link: bytes                        # eight raw bytes, or b''
    shapes: list
    frames: list
    header_frames: int = 0             # kept as is for linked models
    trailing: bytes = b''

    @property
    def unit(self):
        """Native integer to game unit."""
        return self.scale / SCALE_WEIGHT

    @property
    def link_name(self):
        return self.link.split(b'\0')[0].decode('latin-1')

    def runs(self):
        """Consecutive frames of the same action: [(action, start, count)]."""
        return action_runs(self.frames)


def action_runs(frames):
    out = []
    for i, frame in enumerate(frames):
        if out and out[-1][0] == frame.action:
            out[-1][2] += 1
        else:
            out.append([frame.action, i, 1])
    return [tuple(r) for r in out]


class _Reader:
    def __init__(self, raw, name):
        self.raw, self.at, self.name = raw, 0, name

    def need(self, size, what):
        if self.at + size > len(self.raw):
            raise AssetError('E_TRUNCATED', f'{self.name}: ends inside {what}',
                             offset=self.at, size=len(self.raw))
        self.at += size
        return self.at - size

    def take(self, fmt, what):
        s = Struct('>' + fmt)
        return s.unpack_from(self.raw, self.need(s.size, what))

    def array(self, dtype, count, shape, what):
        dtype = np.dtype(dtype)
        at = self.need(dtype.itemsize * count, what)
        return np.frombuffer(self.raw, dtype, count, at).reshape(shape)


_VERTEX = np.dtype([('p', '>i2', 3), ('b', 'u1', 2), ('w', 'u1')])
_BONE = np.dtype([('id', 'u1'), ('j', '>u2', 2)])


def decode(raw, name='model', strict=True):
    """Parse a DDD file. With strict, extra bytes at the end are an error."""
    r = _Reader(bytes(raw), name)
    scale, flags, pad, n_shapes, n_frames = r.take('HHBBH', 'header')
    shadow_textures = bytes(r.take('4B', 'shadow table'))
    link = b''
    if flags & EXTERNAL_FRAMES:
        link = bytes(r.take('8B', 'linked frame file name'))
    if not n_shapes:
        raise AssetError('E_HEADER', f'{name}: no base model')
    shapes = []
    for s in range(n_shapes):
        nv, nt, nj, nb = r.take('4H', f'shape {s} header')
        v = r.array(_VERTEX, nv, (nv,), f'shape {s} vertices')
        uv = r.array('>i2', nt * 2, (nt, 2), f'shape {s} UVs')
        layers = []
        for i in range(LAYERS):
            mode, = r.take('B', f'shape {s} layer {i}')
            if not mode:
                layers.append(Layer())
                continue
            lf, alpha, count = r.take('BBH', f'shape {s} layer {i} header')
            tris = r.array('>u2', count * 6, (count, 3, 2),
                           f'shape {s} layer {i} triangles')
            layers.append(Layer(mode, lf, alpha, tris.astype(np.uint16)))
        sizes = r.array('u1', nj, (nj,), f'shape {s} joints').copy()
        bones = r.array(_BONE, nb, (nb,), f'shape {s} bones')
        shapes.append(Shape(
            v['p'].astype(np.int16), v['b'].copy(), v['w'].copy(),
            uv.astype(np.int16), layers, sizes, bones['id'].copy(),
            bones['j'].astype(np.uint16)))
    frames = []
    if not link:
        for f in range(n_frames):
            action, events, base = r.take('3B', f'frame {f} header')
            if base >= n_shapes:
                raise AssetError('E_INDEX', f'{name}: frame {f} uses shape '
                                 f'{base}, the file has {n_shapes}')
            offset = np.array(r.take('2h', f'frame {f} offset'), np.int16)
            nb, nj = len(shapes[base].bone_ids), len(shapes[base].joint_sizes)
            fronts = r.array('>i2', nb * 3, (nb, 3), f'frame {f} bones')
            joints = r.array('>i2', nj * 3, (nj, 3), f'frame {f} joints')
            shadows = []
            for i in range(SHADOWS):
                alpha, = r.take('B', f'frame {f} shadow {i}')
                quad = None
                if alpha:
                    quad = r.array('>i2', 8, (4, 2), f'frame {f} shadow {i}'
                                   ).astype(np.int16)
                shadows.append((alpha, quad))
            frames.append(Frame(action, events, base, offset,
                                fronts.astype(np.int16),
                                joints.astype(np.int16), shadows))
    trailing = r.raw[r.at:]
    if trailing and strict:
        raise AssetError('E_TRAILING', f'{name}: {len(trailing)} bytes after '
                         'the last record')
    return Model(scale, flags, pad, shadow_textures, link, shapes, frames,
                 n_frames, trailing)


def encode(m):
    """Write the native file. Call check() first for data you did not read."""
    n_frames = m.header_frames if m.link else len(m.frames)
    out = [pack('>HHBBH', m.scale, m.flags, m.pad, len(m.shapes), n_frames),
           bytes(m.shadow_textures), m.link]
    for s in m.shapes:
        out.append(pack('>4H', len(s.verts), len(s.uvs), len(s.joint_sizes),
                        len(s.bone_ids)))
        v = np.zeros(len(s.verts), _VERTEX)
        v['p'], v['b'], v['w'] = s.verts, s.binds, s.weights
        out += [v.tobytes(), s.uvs.astype('>i2').tobytes()]
        for layer in s.layers:
            if not layer.mode:
                out.append(b'\0')
                continue
            out.append(pack('>BBBH', layer.mode, layer.flags, layer.alpha,
                            len(layer.tris)))
            out.append(layer.tris.astype('>u2').tobytes())
        bones = np.zeros(len(s.bone_ids), _BONE)
        bones['id'], bones['j'] = s.bone_ids, s.bone_joints
        out += [s.joint_sizes.astype('u1').tobytes(), bones.tobytes()]
    if not m.link:
        for f in m.frames:
            out.append(pack('>3B2h', f.action, f.events, f.base, *f.offset))
            out.append(f.fronts.astype('>i2').tobytes())
            out.append(f.joints.astype('>i2').tobytes())
            for alpha, quad in f.shadows:
                out.append(bytes([alpha]))
                if alpha:
                    out.append(quad.astype('>i2').tobytes())
    out.append(m.trailing)
    return b''.join(out)


def check(m, name='model', known=None):
    """Refuse a model that the engine could not load or draw.

    `known` is the native model being replaced: faults that it already has
    (such as triangles without area) are not blamed on the new one.
    """
    if not 1 <= len(m.shapes) <= MAX_BASE:
        raise AssetError('E_LIMIT', f'{name}: {len(m.shapes)} shapes, '
                         f'limit {MAX_BASE}')
    if not 1 <= m.scale <= 65535:
        raise AssetError('E_RANGE', f'{name}: scale {m.scale} does not fit')
    if not m.link and not 1 <= len(m.frames) <= MAX_FRAMES:
        raise AssetError('E_LIMIT', f'{name}: {len(m.frames)} frames')
    for i, s in enumerate(m.shapes):
        where = f'{name} shape {i}'
        for what, count, limit in (
                ('vertices', len(s.verts), MAX_VERTEX),
                ('UV points', len(s.uvs), MAX_TEX_VERTEX),
                ('triangles', s.triangles, MAX_TRIANGLE),
                ('bones', len(s.bone_ids), MAX_BONE),
                ('joints', len(s.joint_sizes), MAX_JOINT)):
            if count > limit:
                raise AssetError('E_LIMIT', f'{where}: {count} {what}, limit '
                                 f'{limit}')
        if len(s.bone_joints) and s.bone_joints.max() >= len(s.joint_sizes):
            raise AssetError('E_JOINT', f'{where}: a bone uses joint '
                             f'{s.bone_joints.max()}, there are '
                             f'{len(s.joint_sizes)}')
        if (s.bone_joints[:, 0] == s.bone_joints[:, 1]).any():
            raise AssetError('E_JOINT', f'{where}: a bone has no length')
        if len(s.binds) and s.binds.max() >= max(len(s.bone_ids), 1):
            raise AssetError('E_JOINT', f'{where}: a vertex uses bone '
                             f'{s.binds.max()}, there are {len(s.bone_ids)}')
        flat = 0
        for n, layer in enumerate(s.layers):
            if not layer.mode or not len(layer.tris):
                continue
            v, t = layer.tris[..., 0], layer.tris[..., 1]
            if v.max() >= len(s.verts) or t.max() >= len(s.uvs):
                raise AssetError('E_INDEX', f'{where} layer {n}: a triangle '
                                 f'uses vertex {v.max()} of {len(s.verts)}, '
                                 f'UV {t.max()} of {len(s.uvs)}')
            flat += _flat(s, layer)
        before = 0
        if known is not None and i < len(known.shapes):
            before = sum(_flat(known.shapes[i], y) for y in
                         known.shapes[i].layers if y.mode)
        if flat > before:
            raise AssetError('E_DEGENERATE', f'{where}: {flat} triangles have '
                             'no area; delete them or merge their corners')
    for i, f in enumerate(m.frames):
        where = f'{name} frame {i}'
        if f.base >= len(m.shapes):
            raise AssetError('E_INDEX', f'{where}: shape {f.base}')
        if f.action >= MAX_ACTION:
            raise AssetError('E_ANIM', f'{where}: action {f.action}')
        s = m.shapes[f.base]
        if len(f.fronts) != len(s.bone_ids) or \
                len(f.joints) != len(s.joint_sizes):
            raise AssetError('E_RIG', f'{where}: bones or joints missing')
        ends = f.joints[s.bone_joints].astype(int)
        if len(ends) and (ends[:, 0] == ends[:, 1]).all(axis=1).any():
            raise AssetError('E_JOINT', f'{where}: a bone has no length')
    size = memory_estimate(m)
    if size > BUFFER:
        raise AssetError('E_LIMIT', f'{name}: needs about {size} bytes in the '
                         f'engine, its buffer has {BUFFER}')
    decode(encode(m), name)
    return m


def _flat(shape, layer):
    """Triangles that use one vertex twice, or whose corners coincide."""
    p = shape.verts[layer.tris[..., 0].astype(int)].astype(np.int64)
    same = [(p[:, a] == p[:, b]).all(axis=1) for a, b in
            ((0, 1), (1, 2), (0, 2))]
    return int((same[0] | same[1] | same[2]).sum())


def memory_estimate(m):
    """Bytes of the decoded model: 64 per vertex, floats per frame."""
    size = 1024
    for s in m.shapes:
        size += 8 + 64 * len(s.verts) + 8 * len(s.uvs) + 20 * s.triangles
        size += 24 * len(s.bone_ids) + 4 * len(s.joint_sizes)
    for f in m.frames:
        size += 11 + 24 * len(f.fronts) + 12 * len(f.joints) + 4 * 33
    return size


def compare(a, b):
    """What differs between two models, in terms an artist understands."""
    out = {'same': False, 'counts': {}, 'shapes': [], 'clips': []}

    def count(what, x, y):
        if x != y:
            out['counts'][what] = [x, y]
    count('scale', a.scale, b.scale)
    count('flags', a.flags, b.flags)
    count('shapes', len(a.shapes), len(b.shapes))
    count('frames', len(a.frames), len(b.frames))
    count('shadow_textures', list(a.shadow_textures), list(b.shadow_textures))
    unit = a.unit
    for i, (s, t) in enumerate(zip(a.shapes, b.shapes)):
        d = {'shape': i}
        for what, x, y in (('vertices', len(s.verts), len(t.verts)),
                           ('uvs', len(s.uvs), len(t.uvs)),
                           ('triangles', s.triangles, t.triangles),
                           ('bones', len(s.bone_ids), len(t.bone_ids)),
                           ('joints', len(s.joint_sizes),
                            len(t.joint_sizes))):
            if x != y:
                d[what] = [x, y]
        if len(s.verts) == len(t.verts) and len(s.verts):
            gap = np.abs(s.verts * unit - t.verts * b.unit)
            moved = (gap > unit * 0.5).any(axis=1)
            if moved.any():
                d['vertices_moved'] = int(moved.sum())
                d['largest_move'] = round(float(gap.max()), 5)
            bound = (s.binds != t.binds).any(axis=1) | (s.weights != t.weights)
            if bound.any():
                d['weights_changed'] = int(bound.sum())
        if len(s.uvs) == len(t.uvs) and (s.uvs != t.uvs).any():
            d['uvs_moved'] = int((s.uvs != t.uvs).any(axis=1).sum())
        for n, (x, y) in enumerate(zip(s.layers, t.layers)):
            if (x.mode, x.flags, x.alpha) != (y.mode, y.flags, y.alpha):
                d[f'layer_{n}_setup'] = [[x.mode, x.flags, x.alpha],
                                         [y.mode, y.flags, y.alpha]]
            if surface(s, x, unit) != surface(t, y, b.unit):
                d[f'layer_{n}_surface'] = 'changed'
        if not np.array_equal(s.joint_sizes, t.joint_sizes) or \
                not np.array_equal(s.bone_ids, t.bone_ids) or \
                not np.array_equal(s.bone_joints, t.bone_joints):
            d['skeleton'] = 'changed'
        if len(d) > 1:
            out['shapes'].append(d)
    if len(a.frames) == len(b.frames):
        for n, (action, start, size) in enumerate(a.runs()):
            joints = fronts = 0.0
            other = 0
            for f, g in zip(a.frames[start:start + size],
                            b.frames[start:start + size]):
                if f.joints.shape == g.joints.shape and len(f.joints):
                    joints = max(joints, float(np.abs(
                        f.joints * unit - g.joints * b.unit).max()))
                if f.fronts.shape == g.fronts.shape and len(f.fronts):
                    fronts = max(fronts, float(np.abs(
                        f.fronts.astype(int) - g.fronts).max()) / 32767)
                other += (f.action, f.events, f.base) != (
                    g.action, g.events, g.base) or \
                    not np.array_equal(f.offset, g.offset) or \
                    _shadow_key(f) != _shadow_key(g)
            if joints > unit * 0.5 or fronts > 1e-4 or other:
                out['clips'].append({
                    'clip': f'a{n:03}_{action_name(action)}',
                    'largest_joint_move': round(joints, 5),
                    'largest_front_turn': round(fronts, 5),
                    'frames_with_other_data': other})
    out['same'] = not (out['counts'] or out['shapes'] or out['clips'])
    return out


def _shadow_key(frame):
    return [(alpha, None if quad is None else quad.tolist())
            for alpha, quad in frame.shadows]


def surface(shape, layer, unit=1.0):
    """Triangles of a layer by position and UV, whatever their order."""
    if not layer.mode or not len(layer.tris):
        return []
    v, t = layer.tris[..., 0].astype(int), layer.tris[..., 1].astype(int)
    rows = np.concatenate([np.round(shape.verts[v] * unit * 1e4),
                           shape.uvs[t]], axis=2).astype(np.int64)
    # Start each triangle at its smallest corner, keeping its direction.
    out = []
    for corners in rows.tolist():
        k = corners.index(min(corners))
        out.append((*corners[k], *corners[(k + 1) % 3], *corners[(k + 2) % 3]))
    return sorted(out)
