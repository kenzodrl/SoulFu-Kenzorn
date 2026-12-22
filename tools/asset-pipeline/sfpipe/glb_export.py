"""Native model to GLB, with a JSON sidecar for what glTF cannot hold.

Written next to the GLB:
  NAME.model.json     scale, layers, joints, frame table, texture sets, hash
  NAME.native.DDD     the untouched original, so that nothing is ever lost
  textures/*.png      every texture of the chosen set
"""
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

from . import ddd, gltf, rig, textures
from .errors import AssetError
from .sdf import sha256

GENERATOR = 'SoulFu asset pipeline'
SCHEMA, VERSION = 'sfpipe-model', 1
WHITE = 0xFFFFFF


def channels(colour):
    return [(colour >> 16 & 255) / 255, (colour >> 8 & 255) / 255,
            (colour & 255) / 255]


def linear(c):
    """glTF factors are linear light, colours of the game are sRGB."""
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def load_texture(source, name):
    if not name or name not in source:
        return None
    return textures.decode(source.read(name), name)


def png_bytes(rgba):
    out = io.BytesIO()
    Image.fromarray(rgba).save(out, 'PNG')
    return out.getvalue()


def clip_name(number, action):
    return f'a{number:03}_{ddd.action_name(action)}'


class _Materials:
    """glTF materials for the layers, one per shape and layer."""

    def __init__(self, writer, source, names, colour):
        self.w, self.colour = writer, colour
        self.textures = [load_texture(source, n) for n in names]
        self.names, self.images = names, {}

    def image(self, tex):
        if tex.name not in self.images:
            view = self.w.view(png_bytes(textures.engine_view(tex)))
            image = self.w.add('images', {'name': tex.stem, 'bufferView': view,
                                          'mimeType': 'image/png'})
            if 'samplers' not in self.w.doc:
                self.w.add('samplers', {'magFilter': 9729, 'minFilter': 9987,
                                        'wrapS': 10497, 'wrapT': 10497})
            self.images[tex.name] = self.w.add('textures', {
                'sampler': 0, 'source': image})
        return self.images[tex.name]

    def add(self, shape, number, layer):
        tex = self.textures[number]
        tint = channels(self.colour) if layer.flags & ddd.COLOR else [1.0] * 3
        base, mode = {}, 'OPAQUE'
        if tex is not None:
            rule = textures.alpha_rule(tex.stem)
            if layer.flags & ddd.ENVIRO:
                # The engine looks this texture up by the normal, like a
                # mirror. glTF cannot: show its average colour instead.
                mean = tex.rgb.reshape(-1, 3).mean(axis=0) / 255
                tint = [t * m for t, m in zip(tint, mean)]
            else:
                base['baseColorTexture'] = {'index': self.image(tex)}
                if rule in ('shadow', 'light'):
                    mode = 'BLEND'
                elif rule != 'opaque':
                    mode = 'MASK'
        if layer.alpha < 255:
            mode = 'BLEND'
        base['baseColorFactor'] = [round(linear(c), 6) for c in tint] + [
            round(layer.alpha / 255, 6)]
        base.update(metallicFactor=0.0, roughnessFactor=1.0)
        name = self.names[number]
        material = {
            'name': f's{shape}.L{number} {name.split(".")[0] if name else "?"}',
            'pbrMetallicRoughness': base, 'alphaMode': mode,
            'doubleSided': bool(layer.flags & ddd.NOCULL),
            'extras': {'sf_shape': shape, 'sf_layer': number,
                       'sf_mode': layer.mode, 'sf_flags': layer.flags,
                       'sf_flag_names': ' '.join(ddd.flag_names(layer.flags)),
                       'sf_alpha': layer.alpha, 'sf_texture': name or ''}}
        if mode == 'MASK':
            material['alphaCutoff'] = 0.5
        return self.w.add('materials', material)


def _corners(layer):
    """Distinct vertex and UV pairs of a layer, and triangles over them.

    A face drawn twice gets corners of its own the second time: editors throw
    away a face that repeats the corners of another one.
    """
    flat = layer.tris.reshape(-1, 2).astype(np.int64)
    key = flat[:, 0] << 16 | flat[:, 1]
    seen, copy = {}, []
    for face in np.sort(key.reshape(-1, 3), axis=1).tolist():
        copy.append(seen.get(tuple(face), 0))
        seen[tuple(face)] = copy[-1] + 1
    key += np.repeat(np.array(copy, np.int64), 3) << 32
    unique, inverse = np.unique(key, return_inverse=True)
    # A mirrored space needs the other winding.
    faces = inverse.reshape(-1, 3)[:, [0, 2, 1]]
    return unique >> 16 & 0xFFFF, unique & 0xFFFF, faces


def _primitives(w, shape, number, model, materials):
    points = rig.to_gltf(shape.verts * model.unit).astype(np.float32)
    normals = rig.to_gltf(rig.smooth_normals(shape)).astype(np.float32)
    weights = rig.weights_of(shape).astype(np.float32)
    # Two influences of one bone are not allowed: join them.
    twice = shape.binds[:, 0] == shape.binds[:, 1]
    weights[twice] = [1, 0]
    joints = np.zeros((len(shape.verts), 4), np.uint8)
    joints[:, :2] = shape.binds
    joints[twice, 1] = 0
    out = []
    for i, layer in enumerate(shape.layers):
        if not layer.mode or not len(layer.tris):
            continue
        v, t, faces = _corners(layer)
        wide = np.zeros((len(v), 4), np.float32)
        wide[:, :2] = weights[v]
        attributes = {
            'POSITION': w.accessor(points[v], 'VEC3', gltf.VERTICES, True),
            'NORMAL': w.accessor(normals[v], 'VEC3', gltf.VERTICES),
            'TEXCOORD_0': w.accessor((shape.uvs[t] / ddd.UV_UNIT)
                                     .astype(np.float32), 'VEC2',
                                     gltf.VERTICES),
            'JOINTS_0': w.accessor(joints[v], 'VEC4', gltf.VERTICES),
            'WEIGHTS_0': w.accessor(wide, 'VEC4', gltf.VERTICES),
            '_NATIVE_V': w.accessor(v.astype(np.float32), 'SCALAR',
                                    gltf.VERTICES),
            '_NATIVE_UV': w.accessor(t.astype(np.float32), 'SCALAR',
                                     gltf.VERTICES)}
        if (shape.weights & ddd.ANCHOR).any():
            attributes['_ANCHOR'] = w.accessor(
                (shape.weights[v] >> 7).astype(np.float32), 'SCALAR',
                gltf.VERTICES)
        out.append({'attributes': attributes, 'mode': 4,
                    'indices': w.accessor(faces.astype(np.uint32).reshape(-1),
                                          'SCALAR', gltf.INDICES),
                    'material': materials.add(number, i, layer)})
    return out


def bone_name(shape_number, b, bone_id):
    label = ddd.BONE_IDS.get(int(bone_id), f'id{bone_id}')
    return f's{shape_number}.b{b:02} {label}'


def local_tracks(shape, frames, bind, unit):
    """Local position, turn and stretch of every bone in every frame."""
    up = rig.parents(shape)
    world, length = zip(*(rig.bone_matrices(shape, f, unit) for f in frames))
    world, length = np.array(world), np.array(length)
    _, rest = rig.bone_matrices(shape, bind, unit)
    local = world.copy()
    for b, p in enumerate(up):
        if p is not None:
            local[:, b] = rig.rigid_inverse(world[:, p]) @ world[:, b]
    n, bones = local.shape[:2]
    turn = rig.quaternion(local[..., :3, :3].reshape(-1, 3, 3)
                          ).reshape(n, bones, 4)
    # q and -q are the same turn; keep neighbours close for editors.
    for i in range(1, n):
        flip = (turn[i] * turn[i - 1]).sum(axis=1) < 0
        turn[i][flip] *= -1
    return up, local[..., :3, 3], turn, length / rest


def _skeleton(w, shape, number, model, frames, rest):
    """Nodes of one shape. Returns (root, joints, animated nodes)."""
    up, place, turn, stretch = local_tracks(shape, frames, rest, model.unit)
    first = next(i for i, f in enumerate(frames) if f is rest)
    root = w.add('nodes', {'name': f's{number}.rig', 'children': []})
    bones, skins = [], []
    for b in range(len(shape.bone_ids)):
        bones.append(w.add('nodes', {
            'name': bone_name(number, b, shape.bone_ids[b]),
            'translation': place[first, b].tolist(),
            'rotation': turn[first, b].tolist(), 'children': [],
            'extras': {'sf_shape': number, 'sf_bone': b,
                       'sf_id': int(shape.bone_ids[b]),
                       'sf_joints': shape.bone_joints[b].tolist()}}))
    for b in range(len(shape.bone_ids)):
        skins.append(w.add('nodes', {
            'name': f's{number}.b{b:02}.skin', 'scale': [1, 1, 1],
            'extras': {'sf_shape': number, 'sf_skin': b}}))
        w.doc['nodes'][bones[b]]['children'].append(skins[b])
    for b, p in enumerate(up):
        w.doc['nodes'][root if p is None else bones[p]]['children'].append(
            bones[b])
    loose = rig.loose_joints(shape)
    spots = []
    for j in loose:
        at = rig.to_gltf(rest.joints[j] * model.unit)
        spots.append(w.add('nodes', {
            'name': f's{number}.j{j:03}', 'translation': at.tolist(),
            'extras': {'sf_shape': number, 'sf_joint': j}}))
        w.doc['nodes'][root]['children'].append(spots[-1])
    for n in bones + skins:
        if not w.doc['nodes'][n].get('children', True):
            del w.doc['nodes'][n]['children']
    world, _ = rig.bone_matrices(shape, rest, model.unit)
    inverse = [rig.rigid_inverse(world)] * 2
    if loose:
        still = np.tile(np.eye(4), (len(loose), 1, 1))
        still[:, :3, 3] = -rig.to_gltf(rest.joints[loose] * model.unit)
        inverse.append(still)
    matrices = np.swapaxes(np.concatenate(inverse), 1, 2).reshape(-1, 16)
    # The stretching nodes come first: JOINTS_0 is then the bone number.
    skin = w.add('skins', {
        'name': f's{number}.skin', 'skeleton': root,
        'joints': skins + bones + spots,
        'inverseBindMatrices': w.accessor(
            np.concatenate([matrices[len(bones):2 * len(bones)],
                            matrices[:len(bones)], matrices[2 * len(bones):]]
                           ).astype(np.float32), 'MAT4')})
    return root, skin, (bones, skins, loose, spots, place, turn, stretch)


def _clip(w, model, number, action, start, count, rigs):
    """One glTF animation: a run of frames with the same action."""
    samplers, tracks, times = [], [], {}

    def track(node, path, values, kind, pick):
        key = tuple(pick)
        if key not in times:
            stamps = (np.array(pick) / rig.FPS).astype(np.float32)
            times[key] = w.accessor(stamps, 'SCALAR', bounds=True)
        samplers.append({'input': times[key], 'interpolation': 'LINEAR',
                         'output': w.accessor(values.astype(np.float32),
                                              kind)})
        tracks.append({'sampler': len(samplers) - 1,
                       'target': {'node': node, 'path': path}})

    frames = model.frames[start:start + count]
    for base in sorted({f.base for f in frames}):
        # A shape holds its pose while another one is on screen, so that all
        # tracks of a clip have the same length.
        pick = list(range(count))
        order, parts = rigs[base]
        shown = [i for i in pick if frames[i].base == base]
        held = [max([i for i in shown if i <= p], default=shown[0])
                for p in pick]
        rows = [order[start + i] for i in held]
        bones, skins, loose, spots, place, turn, stretch = parts
        for b, node in enumerate(bones):
            track(node, 'translation', place[rows, b], 'VEC3', pick)
            track(node, 'rotation', turn[rows, b], 'VEC4', pick)
        for b, node in enumerate(skins):
            size = np.ones((len(rows), 3))
            size[:, 1] = stretch[rows, b]
            if np.ptp(size[:, 1]) > 1e-7 or abs(size[0, 1] - 1) > 1e-7:
                track(node, 'scale', size, 'VEC3', pick)
        for j, node in zip(loose, spots):
            spot = np.array([frames[i].joints[j] for i in held], float)
            track(node, 'translation', rig.to_gltf(spot * model.unit), 'VEC3',
                  pick)
    w.add('animations', {
        'name': clip_name(number, action), 'samplers': samplers,
        'channels': tracks,
        'extras': {'sf_run': number, 'sf_action': ddd.action_name(action),
                   'sf_start': start, 'sf_count': count}})


def sidecar(model, raw, name, picked, sets):
    """JSON description of everything that is not in the GLB."""
    shapes = []
    for i, (s, bind) in enumerate(zip(model.shapes, rig.bind_frames(model))):
        shapes.append({
            'shape': i, 'bind_frame': bind, 'vertices': len(s.verts),
            'uvs': len(s.uvs), 'triangles': [len(y.tris) if y.mode else None
                                             for y in s.layers],
            'layers': [{'layer': n, 'mode': y.mode, 'flags': y.flags,
                        'flag_names': ddd.flag_names(y.flags),
                        'alpha': y.alpha} for n, y in enumerate(s.layers)
                       if y.mode],
            'joint_sizes': s.joint_sizes.tolist(),
            'bones': [{'bone': b, 'id': int(s.bone_ids[b]),
                       'joints': s.bone_joints[b].tolist(), 'parent': p}
                      for b, p in enumerate(rig.parents(s))],
            'loose_joints': rig.loose_joints(s)})
    return {
        'schema': SCHEMA, 'version': VERSION, 'name': name,
        'native_sha256': sha256(raw), 'scale': model.scale,
        'unit': model.unit, 'flags': model.flags, 'pad': model.pad,
        'shadow_textures': list(model.shadow_textures),
        'axes': 'glTF (x, y, z) = native (x, z, y); triangles turned around',
        'frames_per_second': rig.FPS, 'shapes': shapes,
        'clips': [{'clip': clip_name(n, a), 'action': ddd.action_name(a),
                   'start': s, 'frames': c}
                  for n, (a, s, c) in enumerate(model.runs())],
        'frames': [{'action': ddd.action_name(f.action), 'shape': f.base,
                    'events': f.events, 'event_names': [
                        t for b, t in ddd.FRAME_EVENTS.items()
                        if f.events & b],
                    'root_offset': (f.offset / ddd.OFFSET_UNIT).tolist(),
                    'shadows': [None if q is None else
                                {'alpha': a, 'corners': (q * model.unit)
                                 .round(5).tolist()} for a, q in f.shadows]}
                   for f in model.frames],
        'textures': picked, 'texture_sets': sets}


def export(source, name, folder, sets=None, choice=0):
    """Write the GLB package of a model. Returns a short report."""
    raw = source.read(name)
    model = ddd.decode(raw, name)
    if model.link:
        raise AssetError('E_LINK', f'{name}: frames live in '
                         f'{model.link_name}.DDD; not supported')
    sets = sets or []
    if sets and not 0 <= choice < len(sets):
        raise AssetError('E_MISSING', f'{name}: has {len(sets)} texture sets')
    picked = sets[choice] if sets else {
        'textures': [None] * 4, 'colour': WHITE, 'part': None, 'from': []}
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    stem = name.rsplit('.', 1)[0]
    report = write_glb(model, folder / f'{stem}.glb', source,
                       picked['textures'], picked['colour'], stem)
    side = sidecar(model, raw, name, picked, sets)
    side['preview_difference'] = report['preview_difference']
    (folder / f'{stem}.model.json').write_text(
        json.dumps(side, indent=1) + '\n', encoding='utf-8')
    (folder / f'{stem}.native.DDD').write_bytes(raw)
    wanted = sorted({t for s in sets for t in s['textures']
                     if t and t in source})
    for t in wanted:
        extract_texture(source, t, folder / 'textures')
    report.update(name=name, folder=str(folder), textures=wanted,
                  texture_sets=len(sets))
    lost = {t for s in sets for t in s['textures'] if t and t not in source}
    if lost:
        report['missing_textures'] = sorted(lost)
    return report


def extract_texture(source, name, folder):
    """PNG to edit, PNG as the engine shows it, and metadata."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    tex = textures.decode(source.read(name), name)
    Image.fromarray(textures.edit_view(tex)).save(folder / f'{tex.stem}.png')
    Image.fromarray(textures.engine_view(tex)).save(
        folder / f'{tex.stem}.engine.png')
    (folder / f'{tex.stem}.texture.json').write_text(
        json.dumps(textures.metadata(tex), indent=1) + '\n', encoding='utf-8')
    return tex


def write_glb(model, path, source, names, colour, title):
    w = gltf.Writer(GENERATOR)
    top = []
    binds, rigs, worst = rig.bind_frames(model), {}, 0.0
    materials = _Materials(w, source, list(names) + [None] * 4, colour)
    for n, shape in enumerate(model.shapes):
        rig.check_rig(shape, f'{title} shape {n}')
        rows = [i for i, f in enumerate(model.frames) if f.base == n]
        if not rows:
            raise AssetError('E_UNSUPPORTED', f'{title}: shape {n} has no '
                             'frame')
        frames, rest = [model.frames[i] for i in rows], model.frames[binds[n]]
        root, skin, parts = _skeleton(w, shape, n, model, frames, rest)
        top.append(root)
        rigs[n] = {f: i for i, f in enumerate(rows)}, parts
        made = _primitives(w, shape, n, model, materials)
        if made:
            mesh = w.add('meshes', {'name': f's{n}.mesh', 'primitives': made})
            top.append(w.add('nodes', {'name': f's{n}.mesh', 'mesh': mesh,
                                       'skin': skin,
                                       'extras': {'sf_shape': n}}))
        worst = max(worst, preview_difference(shape, rest, frames))
    for n, (action, start, count) in enumerate(model.runs()):
        _clip(w, model, n, action, start, count, rigs)
    w.doc['scenes'] = [{'name': title, 'nodes': top}]
    w.doc['scene'] = 0
    w.save(path)
    return {'glb': str(path), 'shapes': len(model.shapes),
            'triangles': sum(s.triangles for s in model.shapes),
            'clips': len(model.runs()), 'frames': len(model.frames),
            'preview_difference': round(worst, 5)}


def preview_difference(shape, rest, frames):
    """Largest gap between the GLB pose and the engine's, by model size.

    Not zero only where a front direction leans along its bone, which nodes
    of glTF cannot show. The native value is kept and comes back on import.
    """
    if not len(shape.verts):
        return 0.0
    size = max(float(np.ptp(shape.verts, axis=0).max()), 1.0)
    base, l0 = rig.bone_matrices(shape, rest, 1.0)
    points = np.c_[rig.to_gltf(shape.verts), np.ones(len(shape.verts))]
    weight, worst = rig.weights_of(shape), 0.0
    for frame in frames:
        now, l1 = rig.bone_matrices(shape, frame, 1.0)
        stretch = np.tile(np.eye(4), (len(l0), 1, 1))
        stretch[:, 1, 1] = l1 / l0
        k = now @ stretch @ rig.rigid_inverse(base)
        got = sum(weight[:, i:i + 1] * np.einsum(
            'nij,nj->ni', k[shape.binds[:, i]], points)[:, :3] for i in (0, 1))
        real = rig.to_gltf(rig.pose(shape, rest, frame))
        worst = max(worst, float(np.abs(real - got).max()) / size)
    return worst
