"""A complete character in one GLB: body, equipment and animations.

Every piece keeps its own model file. The base model gives the skeleton, the
pieces are skinned to its bones by number, and held items hang from the grip
bones, exactly as character_draw_all does. This file is for looking at the
whole and for checking an edit in place; edit a piece in its own package.
"""
import json
from pathlib import Path

import numpy as np

from . import ddd, gltf, rig
from .assembly import GRIP_OF
from .errors import AssetError
from .glb_export import (GENERATOR, _clip, _Materials, _primitives, _skeleton,
                         extract_texture, preview_difference)
from .sdf import sha256

HELD_FRAME = 1                  # 0 on the back, 1 in the hand, 2 attacking


def _named(w, first, part, piece):
    for material in w.doc.get('materials', [])[first:]:
        material['name'] = f'{part}.{material["name"][3:]}'
        material['extras'].update(sf_part=part, sf_model=piece['model'])


def _mesh(w, model, n, shape, piece, source, images, part):
    first = len(w.doc.get('materials', []))
    materials = _Materials(w, source, piece['textures'], piece['colour'])
    materials.images = images
    made = _primitives(w, shape, n, model, materials)
    _named(w, first, part, piece)
    if not made:
        return None
    for p in made:              # numbers of single models, no use here
        for name in ('_NATIVE_V', '_NATIVE_UV', '_ANCHOR'):
            p['attributes'].pop(name, None)
    return w.add('meshes', {'name': f'{part}.{piece["model"][:-4]}',
                            'primitives': made})


def _held(w, model, piece, source, images, grip, length, part, frame):
    """A held item: a still mesh under the grip bone's stretching node."""
    frame = model.frames[frame if frame < len(model.frames) else 0]
    shape = model.shapes[frame.base]
    bind = model.frames[rig.bind_frames(model)[frame.base]]
    still = ddd.Shape(**{**shape.__dict__,
                         'verts': rig.pose(shape, bind, frame)})
    mesh = _mesh(w, model, frame.base, still, piece, source, images, part)
    if mesh is None:
        return
    for p in w.doc['meshes'][mesh]['primitives']:
        p['attributes'].pop('JOINTS_0')
        p['attributes'].pop('WEIGHTS_0')
    # Side, up and front of the item are -Z, Y and X of the bone. The engine
    # also multiplies its height by the length of the grip bone.
    node = w.add('nodes', {
        'name': f'{part}.{piece["model"][:-4]}', 'mesh': mesh,
        'rotation': [0, 2 ** -0.5, 0, 2 ** -0.5], 'scale': [1, length, 1],
        'extras': {'sf_part': part, 'sf_model': piece['model']}})
    w.doc['nodes'][grip].setdefault('children', []).append(node)


def export(source, character, folder, name, held_frame=HELD_FRAME):
    """Write NAME.glb and NAME.character.json for assembly.character()."""
    pieces = {p['part']: p for p in character['pieces']}
    if 'base' not in pieces:
        raise AssetError('E_UNSUPPORTED', f'{name}: has no base model')
    if 'rider' in pieces:
        raise AssetError('E_UNSUPPORTED', f'{name}: has a rider slot')
    models = {part: ddd.decode(source.read(p['model']), p['model'])
              for part, p in pieces.items()}
    base = models['base']
    bases = {f.base for f in base.frames}
    if len(bases) != 1:
        raise AssetError('E_UNSUPPORTED', f'{name}: the base model swaps '
                         'between several shapes; export it alone')
    number = bases.pop()
    body = base.shapes[number]
    rig.check_rig(body, pieces['base']['model'])
    w, images = gltf.Writer(GENERATOR), {}
    rest = base.frames[rig.bind_frames(base)[number]]
    root, skin, parts = _skeleton(w, body, number, base, base.frames, rest)
    bones, skins = parts[:2]
    _, rest_length = rig.bone_matrices(body, rest, base.unit)
    top, notes, worst = [root], [], 0.0
    for part, piece in pieces.items():
        model = models[part]
        if part in GRIP_OF:
            grip = np.flatnonzero(body.bone_ids == GRIP_OF[part])
            if not len(grip):
                notes.append(f'{part}: {piece["model"]} is not drawn, the '
                             'skeleton has no such grip bone')
                continue
            # With two bones of one name the engine uses the last.
            b = int(grip[-1])
            _held(w, model, piece, source, images, skins[b],
                  float(rest_length[b]), part, held_frame)
            continue
        n = model.frames[0].base
        shape = model.shapes[n]
        bind = model.frames[0]
        if not len(shape.verts):
            continue
        used = int(shape.binds.max())
        if used >= len(bones):
            raise AssetError('E_JOINT', f'{piece["model"]}: uses bone {used}, '
                             f'{pieces["base"]["model"]} has {len(bones)}')
        mesh = _mesh(w, model, n, shape, piece, source, images, part)
        if mesh is None:
            continue
        node = {'name': f'{part}.{piece["model"][:-4]}', 'mesh': mesh,
                'extras': {'sf_part': part, 'sf_model': piece['model']}}
        node['skin'] = skin
        if part != 'base':
            node['skin'] = _own_skin(w, skin, shape, bind, model.unit,
                                     rest_length, part)
            worst = max(worst, _part_difference(shape, bind, body,
                                                base.frames))
        else:
            worst = max(worst, preview_difference(body, rest, base.frames))
        top.append(w.add('nodes', node))
    rigs = {number: ({i: i for i in range(len(base.frames))}, parts)}
    for n, (action, start, count) in enumerate(base.runs()):
        _clip(w, base, n, action, start, count, rigs)
    w.doc['scenes'] = [{'name': name, 'nodes': top}]
    w.doc['scene'] = 0
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    w.save(folder / f'{name}.glb')
    manifest = {
        'schema': 'sfpipe-character', 'version': 1, 'name': name,
        'script': character['script'], 'friendly_name': character['name'],
        'values': character['values'], 'glb': f'{name}.glb',
        'pieces': [_describe(p, models[p['part']], source)
                   for p in character['pieces']],
        'clips': [{'action': ddd.action_name(a), 'start': s, 'frames': c}
                  for a, s, c in base.runs()],
        'preview_difference': round(worst, 5), 'notes': notes}
    if character.get('not_interpreted'):
        manifest['engine_calls_not_interpreted'] = character['not_interpreted']
    (folder / f'{name}.character.json').write_text(
        json.dumps(manifest, indent=1, ensure_ascii=False) + '\n',
        encoding='utf-8')
    for piece in character['pieces']:
        for texture in piece['textures']:
            if texture and texture in source:
                extract_texture(source, texture, folder / 'textures')
    return manifest


def _own_skin(w, skin, shape, bind, unit, rest_length, part):
    """The skeleton of the base with the rest pose of this piece."""
    world, length = rig.bone_matrices(shape, bind, unit)
    count = len(rest_length)
    inverse = np.tile(np.eye(4), (count, 1, 1))
    n = min(count, len(world))
    inverse[:n] = rig.rigid_inverse(world)[:n]
    ratio = np.ones(count)
    ratio[:n] = rest_length[:n] / length[:n]
    inverse[:, 1, :] *= ratio[:, None]
    joints = w.doc['skins'][skin]['joints'][:count]
    return w.add('skins', {
        'name': f'{part}.skin', 'skeleton': w.doc['skins'][skin]['skeleton'],
        'joints': joints, 'inverseBindMatrices': w.accessor(
            np.swapaxes(inverse, 1, 2).reshape(-1, 16).astype(np.float32),
            'MAT4')})


def _part_difference(shape, bind, body, frames):
    """preview_difference of a piece that moves with the bones of the base."""
    n = min(len(body.bone_ids), len(shape.bone_ids))
    size = max(float(np.ptp(shape.verts, axis=0).max()), 1.0)
    base, l0 = rig.bone_matrices(shape, bind, 1.0)
    points = np.c_[rig.to_gltf(shape.verts), np.ones(len(shape.verts))]
    weight, worst = rig.weights_of(shape), 0.0
    for frame in frames[::max(1, len(frames) // 40)]:
        now, l1 = rig.bone_matrices(body, frame, 1.0)
        stretch = np.tile(np.eye(4), (n, 1, 1))
        stretch[:, 1, 1] = l1[:n] / l0[:n]
        k = now[:n] @ stretch @ rig.rigid_inverse(base)[:n]
        got = sum(weight[:, i:i + 1] * np.einsum(
            'nij,nj->ni', k[shape.binds[:, i]], points)[:, :3] for i in (0, 1))
        real = rig.to_gltf(rig.pose(shape, bind, frame, body))
        worst = max(worst, float(np.abs(real - got).max()) / size)
    return worst


def _describe(piece, model, source):
    layers = []
    for shape in model.shapes[:1]:
        for i, layer in enumerate(shape.layers):
            if layer.mode and len(layer.tris):
                layers.append({'layer': i, 'texture': piece['textures'][i],
                               'flags': ddd.flag_names(layer.flags),
                               'alpha': layer.alpha,
                               'triangles': len(layer.tris)})
    return {'part': piece['part'], 'model': piece['model'],
            'sha256': sha256(source.read(piece['model'])),
            'colour': f'#{piece["colour"] & 0xFFFFFF:06x}',
            'textures': piece['textures'], 'layers': layers}
