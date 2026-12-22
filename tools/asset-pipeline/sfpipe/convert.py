"""A mesh from anywhere (GLB) becomes a native model.

The skeleton, animations, events and shadows come from a template: a native
model that already behaves the way the new one should. The mesh is turned,
fitted to the size of the template, bound to its bones and measured in every
frame. The numbers in the report say how well the skin follows; a poor result
is reported as poor, never hidden.
"""
import io

import numpy as np
from PIL import Image

from . import ddd, gltf, rig, textures
from .errors import AssetError
from .glb_import import _Scene

TEXTURE_SIZES = (8, 16, 32, 64, 128, 256, 512)
STRETCH = 2.0                   # an edge this much longer looks broken
SAMPLES = 6                     # points per side of a template triangle


def convert(path, template, name, turn=(0, 0, 0), size=None, fit=True,
            bind='surface', texture_size=256, max_triangles=4000,
            move=(0, 0, 0)):
    """Returns (model, {texture name: bytes}, report)."""
    report = {'name': name, 'warnings': [], 'layers': []}
    if template.link:
        raise AssetError('E_LINK', 'the template takes its frames from '
                         'another file')
    with gltf.reading(path):
        mesh = _read(path, report)
    if len(mesh['faces']) > max_triangles:
        raise AssetError('E_LIMIT', f'{path}: {len(mesh["faces"])} triangles, '
                         f'limit {max_triangles}; use --reduce to simplify it '
                         'or raise --max-triangles', triangles=len(
                             mesh['faces']))
    points = rig.to_native(mesh['points']) @ _turn(turn).T
    lead = _lead_shape(template)
    reference = template.shapes[lead]
    points, factor = _place(points, template, lead, size, fit, report)
    points += np.array(move, float)
    report['scale_factor'] = round(factor, 6)
    layers, files = _materials(mesh, name, texture_size, report)
    scale, unit = template.scale, template.unit
    reach = np.abs(points).max()
    if reach > 32767 * unit:
        raise AssetError('E_RANGE', f'{path}: reaches {reach:.1f}, a model '
                         f'with the scale of the template holds '
                         f'{32767 * unit:.1f}; use a smaller --size')
    shapes, quality = [], []
    for n, old in enumerate(template.shapes):
        spot = points if n == lead or not len(reference.verts) else \
            _follow(points, reference, old, unit, n, report)
        rest = template.frames[rig.bind_frames(template)[n]]
        binds, weights = _bind(spot / unit, old, rest, bind)
        shape = _shape(spot / unit, mesh, layers, binds, weights, old, report)
        shapes.append(shape)
        frames = [f for f in template.frames if f.base == n]
        quality.append((shape, old, rest, frames))
    extra = sum(len(y.tris) for s in template.shapes for y in s.layers[len(
        layers):] if y.mode)
    if extra:
        report['warnings'].append(
            'layers of the template beyond those of the new mesh, such as the '
            'swipe of a weapon, are not carried over')
    report['skin'] = _measure(quality)
    model = ddd.Model(scale, template.flags, template.pad,
                      template.shadow_textures, template.link, shapes,
                      template.frames, template.header_frames,
                      template.trailing)
    ddd.check(model, name)
    report.update(triangles=[s.triangles for s in shapes],
                  vertices=[len(s.verts) for s in shapes],
                  frames=len(model.frames))
    return model, files, report


# ---- the foreign file

def _read(path, report):
    glb = gltf.Reader(path)
    scene = _Scene(glb)
    world = scene.world({}, 1)
    points, uvs, faces, owner, at = [], [], [], [], 0
    materials, missing_uv = [], False
    if glb.group('skins') or glb.group('animations'):
        report['warnings'].append('the skeleton and animations of the file '
                                  'are ignored, the template gives them')
    for n in scene.order:
        node = scene.nodes[n]
        if 'mesh' not in node:
            continue
        m = world[n][0] if 'skin' not in node else np.eye(4)
        for p in glb.group('meshes')[node['mesh']]['primitives']:
            if p.get('mode', 4) != 4:
                raise AssetError('E_UNSUPPORTED', f'{path}: lines, points or '
                                 'strips; only triangles are supported')
            v = np.atleast_2d(glb.accessor(p['attributes']['POSITION'])
                              ).astype(float)
            f = glb.accessor(p['indices']).astype(int) if 'indices' in p \
                else np.arange(len(v))
            if len(f) % 3 or (len(f) and f.max() >= len(v)):
                raise AssetError('E_INDEX', f'{path}: bad triangle list')
            f = f.reshape(-1, 3)
            if np.linalg.det(m[:3, :3]) < 0:
                f = f[:, ::-1]
            uv = p['attributes'].get('TEXCOORD_0')
            if uv is None:
                missing_uv = True
                uv = np.zeros((len(v), 2))
            else:
                uv = glb.accessor(uv).astype(float)
            points.append(v @ m[:3, :3].T + m[:3, 3])
            uvs.append(uv)
            faces.append(f + at)
            at += len(v)
            key = p.get('material')
            if key not in materials:
                materials.append(key)
            owner.append(np.full(len(f), materials.index(key)))
    if not faces or not sum(len(f) for f in faces):
        raise AssetError('E_GLB', f'{path}: has no triangles')
    points = np.concatenate(points)
    if not np.isfinite(points).all():
        raise AssetError('E_RANGE', f'{path}: a coordinate is not a number')
    if missing_uv:
        report['warnings'].append('some parts have no UV map and take the '
                                  'colour of one texture corner')
    if len(materials) > ddd.LAYERS:
        raise AssetError('E_LIMIT', f'{path}: {len(materials)} materials, the '
                         f'engine has {ddd.LAYERS} layers; join some of them')
    return {'points': points, 'uvs': np.concatenate(uvs),
            'faces': np.concatenate(faces), 'owner': np.concatenate(owner),
            'materials': [_material(glb, m) for m in materials]}


def _material(glb, number):
    data = glb.group('materials')[number] if number is not None else {}
    base = data.get('pbrMetallicRoughness', {})
    image = None
    if 'baseColorTexture' in base:
        t = glb.group('textures')[base['baseColorTexture']['index']]
        raw = glb.image(t['source']) if 'source' in t else None
        if raw is None:
            raise AssetError('E_TEXTURE', 'a texture is outside the GLB or in '
                             'a format that needs an extension; embed a PNG')
        try:
            image = Image.open(io.BytesIO(raw)).convert('RGBA')
        except OSError as e:
            raise AssetError('E_TEXTURE', f'a texture is damaged: {e}'
                             ) from None
    factor = base.get('baseColorFactor', [1, 1, 1, 1])
    # Factors are linear light, native colours are sRGB.
    tint = [12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
            for c in factor[:3]]
    return {'name': data.get('name', 'default'), 'image': image, 'tint': tint,
            'cut': data.get('alphaMode', 'OPAQUE') != 'OPAQUE',
            'double': bool(data.get('doubleSided'))}


def _materials(mesh, name, limit, report):
    """Layer setup and texture files for each material."""
    layers, files = [], {}
    stem = name.rsplit('.', 1)[0]
    several = len(mesh['materials']) > 1
    for i, m in enumerate(mesh['materials']):
        image = m['image'] or Image.new('RGBA', (16, 16), (255,) * 4)
        size = tuple(min(max(min((s for s in TEXTURE_SIZES if s >= side),
                                 default=TEXTURE_SIZES[-1]), 8), limit)
                     for side in image.size)
        if size != image.size:
            if m['image']:
                report['warnings'].append(f'{m["name"]}: picture resized from '
                                          f'{image.size} to {size}')
            image = image.resize(size, Image.Resampling.LANCZOS)
        rgba = np.array(image)
        rgba[..., :3] = np.clip(rgba[..., :3] * np.array(m['tint']) + 0.5, 0,
                                255).astype(np.uint8)
        cut = m['cut'] and (rgba[..., 3] < 128).any()
        body = (stem[:7 if cut else 8] if not several else
                stem[:6 if cut else 7] + str(i))
        file = ('=' if cut else '') + body + '.PCX'
        if cut:
            rgba = _hide_corner(rgba)
        else:
            rgba[..., 3] = 255
        files[file], made = textures.import_rgba(rgba, file)
        flags = ddd.CARTOON | (ddd.NOCULL if m['double'] else 0)
        if cut:
            flags = ddd.PAPER | ddd.NO_LINE | ddd.NOCULL
        layers.append((1, flags, 255))
        report['layers'].append({
            'layer': i, 'material': m['name'], 'texture': file,
            'flags': ddd.flag_names(flags), 'size': list(size),
            'colour_error': made['mean_error']})
        report['warnings'] += made['warnings']
    return layers, files


def _hide_corner(rgba):
    """The engine takes the hidden colour from the top left pixel."""
    rgba = rgba.copy()
    rgba[..., 3] = np.where(rgba[..., 3] > 127, 255, 0)
    rgba[0, 0, 3] = 0
    return rgba


# ---- place and size

def _turn(degrees):
    """Turn about the native axes: X side, Y front, Z up, in that order."""
    out = np.eye(3)
    for axis, angle in enumerate(degrees):
        c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
        a, b = [(1, 2), (2, 0), (0, 1)][axis]
        m = np.eye(3)
        m[a, a] = m[b, b] = c
        m[a, b], m[b, a] = -s, s
        out = m @ out
    return out


def _lead_shape(template):
    """Shape that the new mesh is fitted to: in the hand, for a weapon."""
    used = [f.base for f in template.frames]
    return used[1] if len(used) == 3 and len(set(used)) == 3 else used[0]


def _place(points, template, lead, size, fit, report):
    shape = template.shapes[lead]
    low, high = points.min(axis=0), points.max(axis=0)
    extent = high - low
    if extent.max() <= 0:
        raise AssetError('E_RANGE', 'the mesh has no size')
    if len(shape.verts):
        spots = shape.verts * template.unit
    else:
        spots = template.frames[rig.bind_frames(template)[lead]].joints * \
            template.unit
    a, b = spots.min(axis=0), spots.max(axis=0)
    if size:
        factor = size / extent.max()
    elif fit:
        factor = (b - a).max() / extent.max()
    else:
        return points, 1.0
    if fit:
        # Same axis for the longest side, or the skin cannot match.
        if extent.argmax() != (b - a).argmax():
            report['warnings'].append(
                'the longest side of the mesh is '
                f'{"XYZ"[extent.argmax()]}, of the template '
                f'{"XYZ"[(b - a).argmax()]}: check the preview, --turn may be '
                'needed')
        middle = (a + b) / 2
        spot = (points - (low + high) / 2) * factor + middle
        spot[:, 2] += a[2] - spot[:, 2].min()   # same floor or handle end
        return spot, factor
    return points * factor, factor


def _follow(points, reference, other, unit, number, report):
    """Move the mesh as the template moves between two of its shapes."""
    n = min(len(reference.verts), len(other.verts))
    if n:
        # Same form in the same place, perhaps with a swipe added?
        a, b = reference.verts.astype(float), other.verts.astype(float)
        gap = np.sqrt(((a[:, None] - b[None]) ** 2).sum(2)).min(axis=1)
        if np.median(gap) < 0.01 * np.ptp(a, axis=0).max():
            return points
    a, b = (s.verts[:n] * unit for s in (reference, other))
    if n < 4:
        report['warnings'].append(f'shape {number}: same place as the first')
        return points
    ca, cb = a.mean(axis=0), b.mean(axis=0)
    u, _, vt = np.linalg.svd((a - ca).T @ (b - cb))
    flip = np.diag([1, 1, np.sign(np.linalg.det(vt.T @ u.T)) or 1])
    turn = vt.T @ flip @ u.T
    gap = np.linalg.norm((a - ca) @ turn.T + cb - b, axis=1)
    if np.median(gap) > 0.05 * np.ptp(a, axis=0).max():
        report['warnings'].append(
            f'shape {number}: the template changes form there, the new mesh '
            'keeps its place of the first shape')
        return points
    return (points - ca) @ turn.T + cb


# ---- skin

def _bind(points, old, rest, how):
    bones = len(old.bone_ids)
    if how == 'surface' and len(old.verts) and bones > 1:
        dense = _from_surface(points, old)
    else:
        dense = _from_bones(points, old, rest)
    order = np.argsort(-dense, axis=1, kind='stable')[:, :2]
    if order.shape[1] < 2:
        order = np.repeat(order, 2, axis=1)
    top = np.take_along_axis(dense, order, 1)
    single = (top[:, 1] < 0.05 * top[:, 0]) | (order[:, 0] == order[:, 1])
    order[single, 1] = order[single, 0]
    share = top[:, 0] / np.maximum(top.sum(axis=1), 1e-12)
    byte = np.minimum(np.round(share * 127.5), 127).astype(np.uint8)
    byte[single] = 127
    return order.astype(np.uint8), byte


def _from_surface(points, old):
    """Weights of the nearest point on the skin of the template."""
    weight = np.zeros((len(old.verts), len(old.bone_ids)))
    own = rig.weights_of(old)
    for k in (0, 1):
        np.add.at(weight, (np.arange(len(own)), old.binds[:, k]), own[:, k])
    tris = np.concatenate([y.tris[..., 0].astype(int) for y in old.layers
                           if y.mode and len(y.tris)])
    grid = np.array([(i, j, SAMPLES - i - j) for i in range(SAMPLES + 1)
                     for j in range(SAMPLES + 1 - i)]) / SAMPLES
    spots = np.einsum('gk,tkx->tgx', grid, old.verts[tris].astype(float)
                      ).reshape(-1, 3).astype(np.float32)
    out = np.zeros((len(points), weight.shape[1]))
    points = points.astype(np.float32)
    for i in range(0, len(points), 256):
        part = points[i:i + 256]
        far = (part ** 2).sum(1)[:, None] - 2 * part @ spots.T + \
            (spots ** 2).sum(1)
        t, g = np.divmod(far.argmin(axis=1), len(grid))
        out[i:i + 256] = np.einsum('nk,nkb->nb', grid[g], weight[tris[t]])
    return out


def _from_bones(points, old, rest):
    start, along, _ = rig.bone_vectors(old, rest)
    away = points[:, None] - start
    t = np.clip((away * along).sum(2) / np.maximum((along ** 2).sum(1), 1e-9),
                0, 1)
    far = np.linalg.norm(away - t[..., None] * along, axis=2)
    size = max(float(np.ptp(points, axis=0).max()), 1.0)
    return 1 / (far + 0.01 * size) ** 4


def _shape(points, mesh, layers, binds, weights, old, report):
    place = np.round(points).astype(int)
    rows = np.column_stack([place, binds, weights])
    table, corner = np.unique(rows, axis=0, return_inverse=True)
    corner = corner.reshape(-1)
    uv = mesh['uvs'] * ddd.UV_UNIT
    # Whole turns of the picture do not show; bring each part near zero.
    if np.abs(uv).max() > 32767:
        raise AssetError('E_RANGE', 'a UV is outside the range -127 to 127')
    uv_table, uv_corner = np.unique(np.round(uv).astype(int), axis=0,
                                    return_inverse=True)
    uv_corner = uv_corner.reshape(-1)
    out, lost = [ddd.Layer() for _ in range(ddd.LAYERS)], 0
    for i, setup in enumerate(layers):
        faces = mesh['faces'][mesh['owner'] == i][:, [0, 2, 1]]
        spots = place[faces]
        flat = np.zeros(len(faces), bool)
        for a, b in ((0, 1), (1, 2), (0, 2)):
            flat |= (spots[:, a] == spots[:, b]).all(axis=1)
        lost += int(flat.sum())
        faces = faces[~flat]
        out[i] = ddd.Layer(*setup, np.stack(
            [corner[faces], uv_corner[faces]], axis=2).astype(np.uint16))
    if lost and not any('smaller than' in w for w in report['warnings']):
        report['warnings'].append(f'{lost} triangles smaller than the native '
                                  'grid were dropped')
    if len(table) > ddd.MAX_VERTEX or len(uv_table) > ddd.MAX_TEX_VERTEX:
        raise AssetError('E_LIMIT', f'{len(table)} vertices, {len(uv_table)} '
                         f'UV points; limit {ddd.MAX_VERTEX}')
    return ddd.Shape(table[:, :3].astype(np.int16),
                     table[:, 3:5].astype(np.uint8),
                     table[:, 5].astype(np.uint8), uv_table.astype(np.int16),
                     out, old.joint_sizes, old.bone_ids, old.bone_joints)


def edge_stretch(shape, rest, frames, limit=120):
    """Part of the edges that grow beyond STRETCH, worst case per frame."""
    tris = [y.tris[..., 0].astype(int) for y in shape.layers
            if y.mode and len(y.tris)]
    if not tris or not len(shape.verts):
        return {'broken_edges': 0.0, 'worst_frame': None}
    tris = np.concatenate(tris)
    edges = np.unique(np.sort(np.concatenate(
        [tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [0, 2]]]), axis=1), axis=0)

    def lengths(points):
        return np.linalg.norm(points[edges[:, 0]] - points[edges[:, 1]],
                              axis=1)
    still = lengths(rig.pose(shape, rest, rest))
    floor = 0.02 * max(float(np.ptp(shape.verts, axis=0).max()), 1.0)
    worst, where = 0.0, None
    for frame in frames[::max(1, len(frames) // limit)]:
        now = lengths(rig.pose(shape, rest, frame))
        bad = float((now > STRETCH * np.maximum(still, floor)).mean())
        if bad > worst:
            worst, where = bad, ddd.action_name(frame.action)
    return {'broken_edges': round(worst, 4), 'worst_frame': where}


def _measure(quality):
    """Compare the new skin with the skin of the template."""
    out = []
    for shape, old, rest, frames in quality:
        new = edge_stretch(shape, rest, frames)
        new['template_broken_edges'] = edge_stretch(
            old, rest, frames)['broken_edges']
        extra = new['broken_edges'] - new['template_broken_edges']
        new['verdict'] = 'good' if extra <= 0.01 else \
            'check the preview' if extra <= 0.05 else 'poor'
        out.append(new)
    return out
