"""GLB back to a native model (.DDD), with checks and a full report.

Always needs the sidecar and the native copy made by glb_export: bones, joint
sizes, events, root movement and shadows are not part of glTF. The report says
what was read from the GLB and what was taken from that copy.
"""
import json
import re
from pathlib import Path

import numpy as np

from . import ddd, gltf, rig
from .errors import AssetError
from .glb_export import SCHEMA, VERSION
from .sdf import check_name, sha256

BONE = re.compile(r's(\d+)\.b(\d+)(\.skin)?')
JOINT = re.compile(r's(\d+)\.j(\d+)')
MESH = re.compile(r's(\d+)\.mesh')
LAYER = re.compile(r'(?:s(\d+)\.)?L([0-3])\b')
CLIP = re.compile(r'a(\d{3})_')
SAME_WEIGHT = 0.012             # editors store weights with small errors
LOOSE_WEIGHT = 0.004            # smaller influences are noise
# Largest accepted gap where two bones meet, and at the bind pose, as a part
# of the model size.
JOIN_GAP = 0.01
BIND_GAP = 0.004


class Options:
    """Choices that change the result; all are off unless asked for."""

    def __init__(self, keep_missing=False, new_length=False, rebind=False,
                 rescale=False, add_clips=False, reduce_weights=False):
        self.keep_missing, self.new_length = keep_missing, new_length
        self.rebind, self.rescale = rebind, rescale
        self.add_clips, self.reduce_weights = add_clips, reduce_weights


def load_sidecar(folder, stem):
    """The native model and JSON data that belong to an exported GLB."""
    folder = Path(folder)
    side, copy = folder / f'{stem}.model.json', folder / f'{stem}.native.DDD'
    for path in (side, copy):
        if not path.is_file():
            raise AssetError('E_SIDECAR', f'{path}: missing; export the model '
                             'again and keep the files together')
    try:
        data = json.loads(side.read_text(encoding='utf-8'))
        made = data['schema'], data['version']
        digest, name = data['native_sha256'], check_name(data['name'])
    except (ValueError, KeyError, TypeError) as e:
        raise AssetError('E_SIDECAR', f'{side}: damaged ({e!r})') from e
    if made != (SCHEMA, VERSION):
        raise AssetError('E_SIDECAR', f'{side}: made by another version '
                         f'{made}')
    raw = copy.read_bytes()
    if sha256(raw) != digest:
        raise AssetError('E_SIDECAR', f'{copy}: is not the model described in '
                         f'{side.name}')
    return data, ddd.decode(raw, name)


class _Scene:
    """Nodes of the GLB by their part in the native model."""

    def __init__(self, glb):
        self.glb, self.nodes = glb, glb.group('nodes')
        self.parent = [None] * len(self.nodes)
        for i, node in enumerate(self.nodes):
            for child in node.get('children', ()):
                if not 0 <= child < len(self.nodes):
                    raise AssetError('E_GLB', f'node {i}: bad child {child}')
                self.parent[child] = i
        self.order = self._sort()
        self.bones, self.skins, self.joints = {}, {}, {}
        for i, node in enumerate(self.nodes):
            name = node.get('name', '')
            m = BONE.match(name)
            if m:
                group = self.skins if m[3] else self.bones
                group.setdefault((int(m[1]), int(m[2])), i)
            m = JOINT.match(name)
            if m:
                self.joints.setdefault((int(m[1]), int(m[2])), i)
        self.role = {n: k for k, n in self.bones.items()}
        self.role.update({n: k for k, n in self.skins.items()})
        self.inverse = {}
        for i, skin in enumerate(glb.group('skins')):
            matrices = np.swapaxes(glb.accessor(
                skin['inverseBindMatrices']).reshape(-1, 4, 4), 1, 2) \
                if 'inverseBindMatrices' in skin \
                else np.tile(np.eye(4), (len(skin['joints']), 1, 1))
            for node, m in zip(skin['joints'], matrices):
                self.inverse.setdefault(node, m.astype(float))
        self.rest = [self._local(n) for n in self.nodes]
        # A skeleton without a mesh loses its skin in some editors: the pose
        # stored in the nodes is then the bind pose.
        still = self.world({}, 1)
        for node in list(self.role) + list(self.joints.values()):
            if node not in self.inverse:
                self.inverse[node] = np.linalg.inv(still[node][0])

    def _sort(self):
        order, seen = [], set()
        for i in range(len(self.nodes)):
            path, n = [], i
            while n is not None and n not in seen:
                if n in path:
                    raise AssetError('E_GLB', 'nodes form a loop')
                path.append(n)
                n = self.parent[n]
            for n in reversed(path):
                seen.add(n)
                order.append(n)
        return order

    @staticmethod
    def _local(node):
        if 'matrix' in node:
            m = np.array(node['matrix'], float).reshape(4, 4).T
            size = np.linalg.norm(m[:3, :3], axis=0)
            turn = rig.quaternion((m[:3, :3] / np.maximum(size, 1e-12))[None])
            return m[:3, 3], turn[0], size
        return (np.array(node.get('translation', [0, 0, 0]), float),
                np.array(node.get('rotation', [0, 0, 0, 1]), float),
                np.array(node.get('scale', [1, 1, 1]), float))

    def world(self, tracks, count):
        """World matrices of every node: {node: (count, 4, 4)}."""
        out = {}
        for n in self.order:
            t, q, s = (np.broadcast_to(tracks.get((n, path), base),
                                       (count, len(base)))
                       for path, base in zip(('translation', 'rotation',
                                              'scale'), self.rest[n]))
            local = rig.compose(t, q, s)
            p = self.parent[n]
            out[n] = local if p is None else out[p] @ local
        return out


def _sample(stamps, values, kind, times, turning):
    """Values of an animation track at the given times."""
    if kind == 'CUBICSPLINE':
        values = values.reshape(len(stamps), 3, -1)
        tangents, values = values[:, [0, 2]], values[:, 1]
    right = np.clip(np.searchsorted(stamps, times), 1,
                    max(len(stamps) - 1, 1))
    left = right - 1
    if len(stamps) == 1:
        return np.repeat(values[:1], len(times), axis=0)
    gap = stamps[right] - stamps[left]
    part = np.clip((times - stamps[left]) / np.maximum(gap, 1e-9), 0, 1)
    # A key within a hundredth of a frame is meant to be exact.
    part[np.abs(part * gap) < 1.6e-4] = 0
    part[np.abs((1 - part) * gap) < 1.6e-4] = 1
    part = part[:, None]
    a, b = values[left], values[right]
    if kind == 'STEP':
        return np.where(part >= 1, b, a)
    if kind == 'CUBICSPLINE':
        p2, p3, g = part ** 2, part ** 3, gap[:, None]
        return (2 * p3 - 3 * p2 + 1) * a + g * (p3 - 2 * p2 + part) * \
            tangents[left][:, 1] + (3 * p2 - 2 * p3) * b + \
            g * (p3 - p2) * tangents[right][:, 0]
    if turning:
        b = np.where((a * b).sum(axis=1, keepdims=True) < 0, -b, b)
        dot = np.clip((a * b).sum(axis=1, keepdims=True), -1, 1)
        angle = np.arccos(dot)
        near = angle < 1e-4
        down = np.where(near, 1, np.sin(angle))
        return np.where(near, a + (b - a) * part,
                        (np.sin((1 - part) * angle) * a
                         + np.sin(part * angle) * b) / down)
    return a + (b - a) * part


class _Clip:
    """One animation of the GLB."""

    def __init__(self, glb, animation):
        self.name = animation.get('name', '')
        m = CLIP.search(self.name)
        extra = animation.get('extras') or {}
        self.run = int(m[1]) if m else extra.get('sf_run')
        self.tracks, low, high = [], np.inf, -np.inf
        for channel in animation['channels']:
            target = channel['target']
            sampler = animation['samplers'][channel['sampler']]
            if target.get('path') not in ('translation', 'rotation', 'scale') \
                    or 'node' not in target:
                continue
            stamps = glb.accessor(sampler['input']).astype(float)
            values = glb.accessor(sampler['output']).astype(float)
            low, high = min(low, stamps[0]), max(high, stamps[-1])
            self.tracks.append((target['node'], target['path'], stamps,
                                values, sampler.get('interpolation',
                                                    'LINEAR')))
        self.start = low if self.tracks else 0.0
        # Half a frame more is only how some editors end a still pose.
        self.frames = int((high - low) * rig.FPS + 0.1) + 1 \
            if self.tracks else 0

    def at(self, times):
        return {(node, path): _sample(stamps - self.start, values, kind,
                                      times, path == 'rotation')
                for node, path, stamps, values, kind in self.tracks}


def _gather(scene, number, layers_seen):
    """All corners of the meshes of one shape, layer by layer."""
    glb, parts = scene.glb, []
    for node in scene.nodes:
        if 'mesh' not in node:
            continue
        mesh = glb.group('meshes')[node['mesh']]
        joints = glb.group('skins')[node['skin']]['joints'] \
            if 'skin' in node else []
        owner = next((scene.role[j][0] for j in joints if j in scene.role),
                     None)
        if owner is None:
            m = MESH.match(node.get('name', '')) or \
                MESH.match(mesh.get('name', ''))
            if m and int(m[1]) == number:
                raise AssetError('E_RIG', f'mesh {node.get("name")!r} is not '
                                 'bound to the skeleton')
        if owner != number:
            continue
        for p in mesh['primitives']:
            parts.append(_primitive(scene, node, p, joints, layers_seen))
    return parts


def _primitive(scene, node, p, joints, layers_seen):
    glb, name = scene.glb, node.get('name', '')
    if p.get('mode', 4) != 4:
        raise AssetError('E_UNSUPPORTED', f'{name}: only triangles are '
                         'accepted')
    if 'material' not in p:
        raise AssetError('E_GLB', f'{name}: faces without a material; each '
                         'face needs one of the L0 to L3 materials')
    material = glb.group('materials')[p['material']]
    m = LAYER.search(material.get('name', ''))
    extra = material.get('extras') or {}
    layer = int(m[2]) if m else extra.get('sf_layer')
    if layer is None:
        raise AssetError('E_GLB', f'{name}: material {material.get("name")!r} '
                         'is not a layer; rename it to start with L0, L1, L2 '
                         'or L3')
    layers_seen.setdefault(layer, extra)
    a = p['attributes']
    for needed in ('POSITION', 'JOINTS_0', 'WEIGHTS_0'):
        if needed not in a:
            raise AssetError('E_WEIGHT' if needed != 'POSITION' else 'E_GLB',
                             f'{name}: no {needed}; bind every vertex to a '
                             'bone')
    points = glb.accessor(a['POSITION']).astype(float)
    index = glb.accessor(p['indices']).astype(int) if 'indices' in p \
        else np.arange(len(points))
    if len(index) % 3 or (len(index) and index.max() >= len(points)):
        raise AssetError('E_INDEX', f'{name}: bad triangle list')
    uv = glb.accessor(a['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in a \
        else np.zeros((len(points), 2))
    group = [glb.accessor(a['JOINTS_0'])]
    weight = [glb.accessor(a['WEIGHTS_0']).astype(float)]
    if 'JOINTS_1' in a:
        group.append(glb.accessor(a['JOINTS_1']))
        weight.append(glb.accessor(a['WEIGHTS_1']).astype(float))
    group, weight = np.concatenate(group, 1).astype(int), \
        np.concatenate(weight, 1)
    if not np.isfinite(points).all() or not np.isfinite(uv).all():
        raise AssetError('E_RANGE', f'{name}: a position or UV is not a number')
    # Joint number of the skin to bone number of the model.
    table = np.array([scene.role.get(j, (0, -1))[1] for j in joints] or [-1])
    if (group >= len(joints))[weight > LOOSE_WEIGHT].any():
        raise AssetError('E_JOINT', f'{name}: a vertex uses a joint that does '
                         'not exist')
    bones = table[np.minimum(group, len(joints) - 1)]
    if (bones < 0)[weight > LOOSE_WEIGHT].any():
        raise AssetError('E_JOINT', f'{name}: a vertex is bound to something '
                         'that is not a bone of the native model')
    number = lambda key: np.round(glb.accessor(a[key]).astype(float), 4) \
        if key in a else np.full(len(points), -1.0)
    ids, uv_ids = number('_NATIVE_V'), number('_NATIVE_UV')
    anchor = glb.accessor(a['_ANCHOR']) > 0.5 if '_ANCHOR' in a else None
    whole = lambda v: np.where(np.abs(v - np.round(v)) < 0.01, np.round(v),
                               -1).astype(int)
    return {'layer': layer, 'index': index.reshape(-1, 3), 'points': points,
            'uv': uv, 'bones': bones, 'weights': weight, 'ids': whole(ids),
            'uv_ids': whole(uv_ids), 'anchor': anchor, 'name': name}


def _bindings(part, native, unknown_bones, options, report):
    """Native bone pair and weight byte for every GLB vertex."""
    n = len(part['points'])
    dense = np.zeros((n, unknown_bones))
    keep = part['weights'] > LOOSE_WEIGHT
    rows = np.repeat(np.arange(n)[:, None], keep.shape[1], 1)
    np.add.at(dense, (rows[keep], part['bones'][keep]), part['weights'][keep])
    total = dense.sum(axis=1)
    if (total < 0.5).any():
        raise AssetError('E_WEIGHT', f'{part["name"]}: {(total < 0.5).sum()} '
                         'vertices have no bone')
    dense /= total[:, None]
    used = (dense > LOOSE_WEIGHT).sum(axis=1)
    if (used > 2).any():
        if not options.reduce_weights:
            raise AssetError('E_WEIGHT', f'{part["name"]}: {(used > 2).sum()} '
                             'vertices have more than two bones; use '
                             '--reduce-weights to keep the two strongest')
        report['warnings'].append(f'{int((used > 2).sum())} vertices kept only '
                                  'their two strongest bones')
    order = np.argsort(-dense, axis=1, kind='stable')[:, :2]
    if order.shape[1] < 2:
        order = np.repeat(order, 2, axis=1)
    top = np.take_along_axis(dense, order, 1)
    single = top[:, 1] <= LOOSE_WEIGHT
    order[single, 1] = order[single, 0]
    share = top[:, 0] / np.maximum(top.sum(axis=1), 1e-9)
    byte = np.minimum(np.round(share * 127.5), 127).astype(int)
    byte[single] = 127
    pairs = order.copy()
    # Where the GLB says the same as the native vertex, keep its exact bytes:
    # the same weights can be written in more than one way.
    ids = part['ids']
    known = (ids >= 0) & (ids < len(native.verts))
    if known.any():
        old = np.zeros_like(dense)
        b, w = native.binds[ids[known]], rig.weights_of(native)[ids[known]]
        at = np.flatnonzero(known)
        for k in (0, 1):
            np.add.at(old, (at, b[:, k]), w[:, k])
        same = known & (np.abs(old - dense).max(axis=1) < SAME_WEIGHT)
        pairs[same] = native.binds[ids[same]]
        byte[same] = native.weights[ids[same]] & 127
    flag = part['anchor']
    if flag is None:
        flag = np.zeros(n, bool)
        flag[known] = native.weights[ids[known]] >= ddd.ANCHOR
    return pairs, byte | flag.astype(int) << 7


def _number(rows, ids, native_rows, count):
    """Index for each row: native numbers first, then the new ones.

    rows: what makes a vertex (or UV) distinct. ids: native number or -1.
    Returns the index per row, the table of rows and their native numbers.
    """
    unique, first, inverse = np.unique(
        np.column_stack([rows, ids]), axis=0, return_index=True,
        return_inverse=True)
    inverse = inverse.reshape(-1)
    owner = {}
    width = native_rows.shape[1]
    for u, row in enumerate(unique):
        i = int(row[-1])
        if 0 <= i < count:
            gap = int(np.abs(row[:width] - native_rows[i]).sum())
            if i not in owner or gap < owner[i][0]:
                owner[i] = (gap, u)
    chosen = {u: i for i, (_, u) in owner.items()}
    spare, slot = {}, {}
    extra = [u for u in np.argsort(first) if u not in chosen]
    for u in extra:                     # new points: weld equal ones
        spare.setdefault(tuple(unique[u][:-1]), []).append(u)
    return unique, inverse, chosen, spare, slot


def _tables(rows, ids, native_rows, used_native):
    """Final table of vertices or UVs, and the new index of every corner."""
    unique, inverse, chosen, spare, _ = _number(rows, ids, native_rows,
                                                len(native_rows))
    entries = [(i, unique[u][:-1], [u]) for u, i in chosen.items()]
    # Points that no triangle ever used cannot travel in a GLB.
    orphans = [i for i in range(len(native_rows)) if i not in used_native]
    entries += [(i, None, []) for i in orphans if i not in chosen.values()]
    entries.sort(key=lambda e: e[0])
    entries += [(-1, np.array(key), us) for key, us in spare.items()]
    index = np.zeros(len(unique), int)
    for n, (_, _, us) in enumerate(entries):
        index[us] = n
    return entries, index[inverse], len(spare), len(orphans)


def _shape(scene, number, native, unit, options, report):
    seen = {}
    parts = _gather(scene, number, seen)
    layers = [ddd.Layer(y.mode, y.flags, y.alpha) for y in native.layers]
    if not parts:
        if native.triangles:
            raise AssetError('E_GLB', f'shape {number}: its mesh is missing')
        return native, None
    changed = []
    for n, extra in seen.items():
        old = native.layers[n]
        setup = [int(extra.get(k, d)) for k, d in (
            ('sf_mode', old.mode or 1), ('sf_flags', old.flags),
            ('sf_alpha', old.alpha))]
        if not all(0 <= v <= 255 for v in setup):
            raise AssetError('E_RANGE', f'layer {n}: mode, flags and alpha '
                             'go from 0 to 255')
        if setup != [old.mode, old.flags, old.alpha]:
            changed.append(n)
        layers[n] = ddd.Layer(*setup)
    if changed:
        report['warnings'].append(f'shape {number}: setup of layers {changed} '
                                  'comes from the materials')
    points = np.concatenate([p['points'] for p in parts])
    exact = rig.to_native(points) / unit
    if np.abs(exact).max() > 32767:
        raise AssetError('E_RANGE', f'shape {number}: reaches '
                         f'{np.abs(exact).max() * unit:.2f}, this model can '
                         f'hold {32767 * unit:.2f}; use --rescale')
    place = np.round(exact).astype(int)
    pairs, weight = zip(*(_bindings(p, native, len(native.bone_ids), options,
                                    report) for p in parts))
    rows = np.column_stack([place, np.concatenate(pairs),
                            np.concatenate(weight)])
    old_rows = np.column_stack([native.verts, native.binds, native.weights]
                               ).astype(int)
    used = {int(i) for y in native.layers if y.mode
            for i in np.unique(y.tris[..., 0])}
    ids = np.concatenate([p['ids'] for p in parts])
    entries, corner, fresh, orphans = _tables(rows, ids, old_rows, used)
    table = np.array([old_rows[i] if row is None else row
                      for i, row, _ in entries], int)
    uv = np.concatenate([p['uv'] for p in parts]) * ddd.UV_UNIT
    if np.abs(uv).max() > 32767:
        raise AssetError('E_RANGE', f'shape {number}: a UV is outside the '
                         'range -127 to 127')
    old_uv = native.uvs.astype(int)
    used_uv = {int(i) for y in native.layers if y.mode
               for i in np.unique(y.tris[..., 1])}
    uv_entries, uv_corner, fresh_uv, orphan_uv = _tables(
        np.round(uv).astype(int),
        np.concatenate([p['uv_ids'] for p in parts]), old_uv, used_uv)
    uv_table = np.array([old_uv[i] if row is None else row
                         for i, row, _ in uv_entries], int).reshape(-1, 2)
    at = 0
    for p in parts:
        faces = p['index'][:, [0, 2, 1]] + at
        tris = np.stack([corner[faces], uv_corner[faces]], axis=2)
        old = layers[p['layer']].tris
        layers[p['layer']].tris = np.concatenate([old, tris])
        at += len(p['points'])
    if len(table) > ddd.MAX_VERTEX or len(uv_table) > ddd.MAX_TEX_VERTEX:
        raise AssetError('E_LIMIT', f'shape {number}: {len(table)} vertices, '
                         f'{len(uv_table)} UV points; limit {ddd.MAX_VERTEX}')
    for y in layers:
        y.tris = y.tris.astype(np.uint16)
    if fresh:
        report['warnings'].append(f'shape {number}: {fresh} vertices are new '
                                  'or were split')
    if orphans or orphan_uv:
        report['from_native_copy'].append(
            f'shape {number}: {orphans} vertices and {orphan_uv} UV points '
            'that no triangle uses')
    shape = ddd.Shape(table[:, :3].astype(np.int16),
                      table[:, 3:5].astype(np.uint8),
                      table[:, 5].astype(np.uint8), uv_table.astype(np.int16),
                      layers, native.joint_sizes, native.bone_ids,
                      native.bone_joints)
    residue = np.abs(exact - np.round(exact)).max()
    report['rounding'] = max(report.get('rounding', 0.0),
                             round(float(residue * unit), 6))
    return shape, None


def _bone_maps(scene, number, native, world):
    """How each bone moved from the bind pose, in native space."""
    out = []
    for b in range(len(native.bone_ids)):
        node = scene.skins.get((number, b), scene.bones.get((number, b)))
        if node is None:
            raise AssetError('E_RIG', f'shape {number}: bone {b} is missing; '
                             'bones cannot be removed or renamed')
        out.append(world[node] @ scene.inverse[node])
    k = np.stack(out, axis=1)               # frames, bones, 4, 4
    swap = [0, 2, 1, 3]
    return k[:, :, swap][:, :, :, swap]


def _frames(scene, number, native, bind, k, world, unit, sources):
    """Joints and fronts for many frames of one shape.

    sources: native frame that supplies the lean of each new frame, or None.
    Returns joints (n, j, 3), fronts (n, b, 3), the largest gap between bones
    that share a joint, and the bone where it is.
    """
    start, along, front = rig.bone_vectors(native, bind)
    n, bones = k.shape[:2]
    ends = np.stack([start, start + along]) * unit
    moved = np.einsum('fbij,ebj->febi', k[..., :3, :3], ends) \
        + k[:, None, :, :3, 3]              # frame, end, bone, xyz
    joints = np.zeros((n, len(native.joint_sizes), 3))
    count = np.zeros(len(native.joint_sizes))
    for e in (0, 1):
        for b in range(bones):
            j = native.bone_joints[b, e]
            joints[:, j] += moved[:, e, b]
            count[j] += 1
    loose = rig.loose_joints(native)
    used = count > 0
    joints[:, used] /= count[used][:, None]
    gap, where = 0.0, None
    for e in (0, 1):
        away = np.linalg.norm(
            moved[:, e] - joints[:, native.bone_joints[:, e]], axis=2)
        if bones and away.max() > gap:
            gap = float(away.max())
            where = int(np.unravel_index(away.argmax(), away.shape)[1])
    for j in loose:
        node = scene.joints.get((number, j))
        if node is None:
            for i, source in enumerate(sources):
                joints[i, j] = (source or bind).joints[j] * unit
        else:
            joints[:, j] = rig.to_native(world[node][:, :3, 3])
    y0 = rig.normalise(along)
    lean0 = (front * y0).sum(axis=1)
    x0 = rig.normalise(front - lean0[:, None] * y0)
    x = rig.normalise(np.einsum('fbij,bj->fbi', k[..., :3, :3], x0))
    y = rig.normalise(moved[:, 1] - moved[:, 0])
    x = rig.normalise(x - (x * y).sum(axis=2, keepdims=True) * y)
    square, leaning = np.ones((n, bones)), np.zeros((n, bones))
    for i, source in enumerate(sources):
        if source is not None and len(source.fronts) == bones:
            square[i], leaning[i] = rig.lean(native, source)
    fronts = x * square[..., None] + y * leaning[..., None]
    return joints, fronts, gap, where


def _events(native, count):
    """Event bytes for a clip with another number of frames."""
    old = len(native)
    pick = [round(i * (old - 1) / max(count - 1, 1)) for i in range(count)]
    out = [native[p].events & 0xF0 for p in pick]
    for i, f in enumerate(native):
        out[round(i * (count - 1) / max(old - 1, 1))] |= f.events & 0x0F
    return pick, out


def _plan(scene, native, options, report):
    """Which clip and which times give each native frame."""
    clips, extra, runs = {}, [], native.runs()
    for animation in scene.glb.group('animations'):
        clip = _Clip(scene.glb, animation)
        if clip.run is None or clip.run >= len(runs):
            extra.append(clip)
        elif clip.run in clips:
            # Some editors write one animation per object: join them.
            clips[clip.run].tracks += clip.tracks
            clips[clip.run].frames = max(clips[clip.run].frames, clip.frames)
        else:
            clips[clip.run] = clip
    plan, missing, still = [], [], []
    for r, (action, start, count) in enumerate(runs):
        frames = native.frames[start:start + count]
        clip = clips.get(r)
        name = f'a{r:03}_{ddd.action_name(action)}'
        if clip is None:
            if count > 1 and not options.keep_missing:
                missing.append(name)
            else:
                still.append(name)
            plan.append((None, frames, frames, [f.events for f in frames]))
            continue
        # Clips over several shapes end with the last key of their frames.
        if clip.frames == count or (clip.frames <= 1 and count == 1):
            plan.append((clip, frames, frames, [f.events for f in frames]))
            continue
        if not options.new_length:
            raise AssetError('E_ANIM', f'{name}: has {clip.frames} frames at '
                             f'{rig.FPS} per second, the original {count}; '
                             'use --new-length if this is wanted')
        pick, events = _events(frames, clip.frames)
        report['warnings'].append(f'{name}: {count} frames became '
                                  f'{clip.frames}, events were spread again')
        plan.append((clip, [frames[p] for p in pick], frames, events))
    if missing:
        raise AssetError('E_ANIM', f'animations missing in the GLB: '
                         f'{", ".join(missing)}; use --keep-missing to take '
                         'them from the original')
    if still:
        report['from_native_copy'].append('poses of ' + ', '.join(still))
    if extra and not options.add_clips:
        raise AssetError('E_ANIM', 'animations without a native clip: '
                         f'{", ".join(c.name for c in extra)}; rename them, '
                         'delete them or use --add-clips')
    base = native.frames[rig.bind_frames(native)[0]]
    for clip in extra:
        label = re.sub(r'[._]s\d.*|\.\d+$', '', clip.name)
        action = ddd.action_number(label)
        blank = ddd.Frame(action, 0, 0, np.zeros(2, np.int16), base.fronts,
                          base.joints, base.shadows)
        plan.append((clip, [blank] * clip.frames, None, [0] * clip.frames))
        report['warnings'].append(f'{clip.name}: new clip for action '
                                  f'{label}, {clip.frames} frames')
    return plan


def convert(glb_path, native, options=None):
    """Build a model from a GLB. Returns (model, report)."""
    options = options or Options()
    report = {'warnings': [], 'from_native_copy': [
        'bone table, joint sizes, events, root movement, shadows']}
    scene = _Scene(gltf.Reader(glb_path))
    unit, scale = native.unit, native.scale
    if options.rescale:
        unit, scale = _bigger_unit(scene, native, report)
    binds = rig.bind_frames(native)
    shapes = [_shape(scene, n, s, unit, options, report)[0]
              for n, s in enumerate(native.shapes)]
    plan, frames, gaps = _plan(scene, native, options, report), [], {}
    size = max([float(np.ptp(s.verts, axis=0).max()) for s in native.shapes
                if len(s.verts)] + [float(np.ptp(
                    native.frames[0].joints, axis=0).max())]) * native.unit
    for clip, sources, _, events in plan:
        count = len(sources)
        made = [None] * count
        if clip is None:
            for i, f in enumerate(sources):
                made[i] = (f.joints * native.unit, f.fronts / rig.FRONT)
        else:
            world = scene.world(clip.at(np.arange(count) / rig.FPS), count)
            for n in sorted({f.base for f in sources}):
                rows = [i for i, f in enumerate(sources) if f.base == n]
                part = {k: v[rows] for k, v in world.items()}
                k = _bone_maps(scene, n, native.shapes[n], part)
                joints, fronts, gap, where = _frames(
                    scene, n, native.shapes[n], native.frames[binds[n]], k,
                    part, native.unit, [sources[i] for i in rows])
                if gap > gaps.get('gap', 0):
                    gaps = {'gap': gap, 'clip': clip.name, 'bone': where}
                for i, a, b in zip(rows, joints, fronts):
                    made[i] = (a, b)
        for f, (joints, fronts), event in zip(sources, made, events):
            if not (np.isfinite(joints).all() and np.isfinite(fronts).all()):
                raise AssetError('E_RANGE', f'{clip.name}: a key is not a '
                                 'number')
            whole = np.round(joints / unit)
            if np.abs(whole).max(initial=0) > 32767:
                raise AssetError('E_RANGE', 'a joint moves outside what this '
                                 'model can hold; use --rescale')
            shadows = f.shadows if unit == native.unit else [
                (a, None if q is None else np.round(
                    q * native.unit / unit).astype(np.int16))
                for a, q in f.shadows]
            frames.append(ddd.Frame(
                f.action, event, f.base, f.offset,
                np.clip(np.round(fronts * rig.FRONT), -32767, 32767)
                .astype(np.int16), whole.astype(np.int16), shadows))
    if gaps.get('gap', 0) > JOIN_GAP * size:
        raise AssetError('E_RIG', f'{gaps["clip"]}: bone {gaps["bone"]} is '
                         f'{gaps["gap"]:.3f} away from its neighbour; bones '
                         'that share a joint must stay together')
    model = ddd.Model(scale, native.flags, native.pad, native.shadow_textures,
                      native.link, shapes, frames)
    _check_bind(native, model, size, options, report)
    report['largest_joint_gap'] = round(gaps.get('gap', 0.0), 6)
    ddd.check(model, Path(glb_path).stem, native)
    return model, report


def _check_bind(native, model, size, options, report):
    """The engine binds the skin to the first frame of each shape."""
    new, old = rig.bind_frames(model), rig.bind_frames(native)
    for n, shape in enumerate(model.shapes):
        a, b = native.frames[old[n]], model.frames[new[n]]
        gap = np.abs(a.joints * native.unit - b.joints * model.unit).max(
            initial=0)
        turn = np.abs(a.fronts.astype(int) - b.fronts).max(initial=0) / 32767
        if gap <= BIND_GAP * size and turn < 0.02:
            continue
        clip = next(i for i, r in enumerate(model.runs())
                    if r[1] <= new[n] < r[1] + r[2])
        if not options.rebind:
            raise AssetError('E_RIG', f'the first frame of clip a{clip:03} is '
                             f'the bind pose of shape {n} and was changed by '
                             f'{gap:.3f}; restore it or use --rebind')
        if len(shape.verts):
            rest = ddd.Frame(0, 0, 0, a.offset, a.fronts, np.round(
                a.joints * native.unit / model.unit).astype(np.int16), [])
            shape.verts = np.round(rig.pose(shape, rest, b)).astype(np.int16)
        report['warnings'].append(f'shape {n}: skin follows the new bind pose')


def _bigger_unit(scene, native, report):
    """A scale that holds the edited mesh and every animation."""
    reach = 32767 * native.unit
    far = max([float(np.abs(f.joints).max(initial=0)) for f in native.frames]
              ) * native.unit
    for node in scene.nodes:
        if 'mesh' in node:
            for p in scene.glb.group('meshes')[node['mesh']]['primitives']:
                far = max(far, float(np.abs(scene.glb.accessor(
                    p['attributes']['POSITION'])).max(initial=0)))
    if far <= reach:
        return native.unit, native.scale
    scale = int(np.ceil(far * 1.02 / 32767 * ddd.SCALE_WEIGHT))
    if scale > 65535:
        raise AssetError('E_RANGE', f'the model is {far:.1f} wide, more than '
                         'the format can hold')
    report['warnings'].append(f'scale {native.scale} became {scale}; every '
                              'coordinate was rounded again')
    return scale / ddd.SCALE_WEIGHT, scale


def import_glb(glb_path, options=None, folder=None, stem=None):
    """Read NAME.glb with its sidecar. Returns (name, bytes, report)."""
    glb_path = Path(glb_path)
    stem = stem or glb_path.stem
    data, native = load_sidecar(folder or glb_path.parent, stem)
    with gltf.reading(glb_path):
        model, report = convert(glb_path, native, options)
    raw = ddd.encode(model)
    difference = ddd.compare(native, model)
    report.update(
        name=data['name'], native_sha256=data['native_sha256'],
        sha256=sha256(raw), bytes=len(raw),
        same_bytes=sha256(raw) == data['native_sha256'],
        difference=difference,
        totals={'vertices': sum(len(s.verts) for s in model.shapes),
                'triangles': sum(s.triangles for s in model.shapes),
                'frames': len(model.frames)})
    return data['name'], raw, report
