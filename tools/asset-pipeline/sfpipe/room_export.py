"""Native room to GLB, with a manifest for what glTF cannot hold.

Written into one folder:
  NAME.glb            geometry by texture slot, and markers for the logic
  NAME.room.json      the manifest: hash, scale, slots, walls, objects, ...
  NAME.native.SRF     the untouched original
  textures/*.png      every texture of the room, to edit

Nodes are found again by their names and their `sf_` properties:
  s08.mesh LAWN       triangles of texture slot 8
  obj0.07 PSHOP.RUN   object 7 of group 0; move and turn it
  wall03 boss door    the end of outer wall 3
  way02               waypoint 2
  ref.*               made by the game from other files; ignored on import
"""
import json
import math
from pathlib import Path

import numpy as np

from . import gltf, inventory, rig, roomworld, srf, textures
from .assembly import resolve_texture
from .errors import AssetError
from .glb_export import (GENERATOR, extract_texture, linear, load_texture,
                         png_bytes)
from .sdf import sha256

SCHEMA, VERSION = 'sfpipe-room', 1
GROUPS = ('solid', 'decor', 'invisible', 'off', 'water', 'objects', 'walls',
          'waypoints', 'ref.game')
MARKS = {'character': (0.1, 0.45, 1.0), 'particle': (0.9, 0.2, 0.9),
         'unknown': (0.5, 0.5, 0.5), 'wall': (0.55, 0.55, 0.55),
         'door': (1.0, 0.55, 0.05), 'waypoint': (0.1, 0.8, 0.2)}
SKY = [f'SKYBOX1{i}' for i in range(1, 7)]


def texture_file(source, aliases, short):
    """The file that a texture name of a room means, or None."""
    if not short:
        return None
    stem = aliases.get(short, short)
    found = resolve_texture(source, f'{stem}.RGB')
    return found if found in source else None


def object_id(group, number):
    return f'obj{group}.{number:02}'


def facing_turn(facing):
    """Quaternion of a facing byte; facing 0 looks along native +Y."""
    half = -facing * math.pi / 256
    return [0.0, math.sin(half), 0.0, math.cos(half)]


class _Materials:
    def __init__(self, w, room, files, source):
        self.w, self.room, self.files = w, room, files
        self.source, self.made, self.images = source, {}, {}

    def image(self, name):
        if name not in self.images:
            tex = load_texture(self.source, name)
            view = self.w.view(png_bytes(textures.engine_view(tex)))
            image = self.w.add('images', {'name': tex.stem, 'bufferView': view,
                                          'mimeType': 'image/png'})
            if 'samplers' not in self.w.doc:
                self.w.add('samplers', {'magFilter': 9729, 'minFilter': 9987,
                                        'wrapS': 10497, 'wrapT': 10497})
            self.images[name] = self.w.add('textures', {'sampler': 0,
                                                        'source': image})
        return self.images[name]

    def slot(self, n):
        if n in self.made:
            return self.made[n]
        room, file = self.room, self.files[n]
        flags, role = room.flags[n], room.role(n)
        look, mode = {'metallicFactor': 0.0, 'roughnessFactor': 1.0}, 'OPAQUE'
        if role in ('invisible', 'off'):
            look['baseColorFactor'], mode = [1.0, 0.05, 0.05, 0.35], 'BLEND'
        elif role == 'water':
            tint = {1: (1, 0.05, 0), 2: (0.6, 0.5, 0.2)}.get(
                room.head[1], (0.05, 0.2, 0.8))
            look['baseColorFactor'], mode = [*tint, 0.5], 'BLEND'
        elif file:
            look['baseColorTexture'] = {'index': self.image(file)}
            if flags & srf.FLAGS['ALPHATRANS']:
                mode = 'BLEND'
            elif flags & srf.FLAGS['PAPERDOLL']:
                mode = 'MASK'
        short = room.texture(n)
        material = {
            'name': f's{n:02} {short or "?"}', 'pbrMetallicRoughness': look,
            'alphaMode': mode, 'doubleSided': False,
            'extras': {'sf_slot': n, 'sf_texture': short,
                       'sf_flags': ' '.join(srf.flag_names(flags)),
                       'sf_role': role}}
        self.made[n] = self.w.add('materials', material)
        return self.made[n]

    def mark(self, kind):
        if kind not in self.made:
            colour = [round(linear(c), 5) for c in MARKS[kind]]
            self.made[kind] = self.w.add('materials', {
                'name': f'marker {kind}', 'extras': {'sf_marker': kind},
                'pbrMetallicRoughness': {
                    'baseColorFactor': [*colour, 1.0], 'metallicFactor': 0.0,
                    'roughnessFactor': 1.0}, 'doubleSided': True})
        return self.made[kind]


def corners(tris):
    """Distinct vertex and UV pairs, and triangles over them. Two faces with
    the same corners get their own: editors drop the second one."""
    flat = tris.reshape(-1, 2).astype(np.int64)
    key = flat[:, 0] << 16 | flat[:, 1]
    seen, copy = {}, []
    for face in np.sort(tris[..., 0], axis=1).tolist():
        copy.append(seen.get(tuple(face), 0))
        seen[tuple(face)] = copy[-1] + 1
    key += np.repeat(np.array(copy, np.int64), 3) << 32
    unique, inverse = np.unique(key, return_inverse=True)
    return unique >> 16 & 0xFFFF, unique & 0xFFFF, \
        inverse.reshape(-1, 3)[:, [0, 2, 1]]


def uv_normals(verts, tris, count):
    """The engine shades every UV by the faces that share it."""
    out = np.zeros((count, 3))
    p = verts[tris[..., 0]]
    n = rig.normalise(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 1]))
    for k in range(3):
        np.add.at(out, tris[:, k, 1], n)
    out[np.linalg.norm(out, axis=1) < 1e-9] = 0, 0, 1
    return rig.normalise(out)


def _primitive(w, verts, uvs, normals, tris, material, native):
    v, t, faces = corners(tris)
    attributes = {
        'POSITION': w.accessor(rig.to_gltf(verts[v]).astype(np.float32),
                               'VEC3', gltf.VERTICES, True),
        'NORMAL': w.accessor(rig.to_gltf(normals[t]).astype(np.float32),
                             'VEC3', gltf.VERTICES),
        'TEXCOORD_0': w.accessor(uvs[t].astype(np.float32), 'VEC2',
                                 gltf.VERTICES)}
    if native:
        for key, n in (('_NATIVE_V', v), ('_NATIVE_UV', t)):
            attributes[key] = w.accessor(n.astype(np.float32), 'SCALAR',
                                         gltf.VERTICES)
    return {'attributes': attributes, 'mode': 4, 'material': material,
            'indices': w.accessor(faces.astype(np.uint32).reshape(-1),
                                  'SCALAR', gltf.INDICES)}


def _shape(w, name, points, faces, material):
    points = np.array(points, np.float32)
    return w.add('meshes', {'name': name, 'primitives': [{
        'attributes': {'POSITION': w.accessor(points, 'VEC3', gltf.VERTICES,
                                              True)}, 'mode': 4,
        'material': material, 'indices': w.accessor(
            np.array(faces, np.uint32).reshape(-1), 'SCALAR', gltf.INDICES)
    }]})


def _arrow(w, name, material):
    """Looks along glTF +Z, the front of a model; two feet high."""
    return _shape(w, name, [[-.7, 0, -.7], [.7, 0, -.7], [0, 0, 1.6],
                            [0, 2, -.3]],
                  [[0, 1, 2], [0, 3, 1], [1, 3, 2], [2, 3, 0]], material)


def _post(w, name, material, height, size=0.35):
    s = size
    return _shape(w, name, [[-s, 0, -s], [s, 0, -s], [s, 0, s], [-s, 0, s],
                            [0, height, 0]],
                  [[0, 1, 2], [0, 2, 3], [0, 4, 1], [1, 4, 2], [2, 4, 3],
                   [3, 4, 0]], material)


def _floor(grid, x, y, other=0.0):
    column, row = (int((c + 0.125) * 4) + 512 for c in (x, y))
    z = int(grid[min(max(row, 0), 1023), min(max(column, 0), 1023)])
    return other if z == roomworld.EMPTY else z * 40 / 16384


def write_glb(room, name, path, source, files, context, sky=False):
    w = gltf.Writer(GENERATOR)
    materials = _Materials(w, room, files, source)
    title = name[:-4]
    root = w.add('nodes', {
        'name': title, 'children': [], 'extras': {
            'sf_room': name, 'sf_title': room.label,
            'sf_water_type': room.head[1], 'sf_water_level': room.head[2],
            'sf_box_item': room.box_item,
            'sf_monsters': ' '.join(map(str, room.head[4:8]))}})
    groups = {}

    def add(group, node):
        if group not in groups:
            groups[group] = w.add('nodes', {
                'name': group, 'children': [],
                'extras': {'sf_group': group}})
            w.doc['nodes'][root]['children'].append(groups[group])
        n = w.add('nodes', node)
        w.doc['nodes'][groups[group]]['children'].append(n)
        return n

    verts, uvs = room.verts / srf.UNIT, room.uvs / srf.UNIT
    every = np.concatenate(room.tris) if room.triangles() else \
        np.zeros((0, 3, 2), int)
    normals = uv_normals(verts, every, len(uvs))
    for n, tris in enumerate(room.tris):
        if not len(tris):
            continue
        label = f's{n:02}.mesh {room.texture(n) or "?"}'
        mesh = w.add('meshes', {'name': label, 'primitives': [_primitive(
            w, verts, uvs, normals, tris, materials.slot(n), True)]})
        add(room.role(n), {'name': label, 'mesh': mesh,
                           'extras': {'sf_role': room.role(n)}})

    pieces, _ = roomworld.assemble(source, room, name)
    grid = roomworld.heightmap(room, pieces)
    walls = [p for p in pieces if p.what == 'wall']
    for p in walls:
        made = [_primitive(w, p.verts, p.uvs, uv_normals(p.verts, np.concatenate(
            [t for _, t in p.tris]), len(p.uvs)), t, materials.slot(s), False)
            for s, t in p.tris]
        if made:
            label = f'ref.wall{p.number:02}'
            add('ref.game', {
                'name': label, 'mesh': w.add('meshes', {
                    'name': label, 'primitives': made}),
                'extras': {'sf_reference': 1, 'sf_from': p.model}})
    known = {}
    for g, group in enumerate(room.groups):
        for i, thing in enumerate(group):
            node = {'name': f'{object_id(g, i)} {thing.name}',
                    'translation': rig.to_gltf(
                        np.array(thing.place) / srf.UNIT).tolist(),
                    'rotation': facing_turn(thing.facing),
                    'extras': {'sf_object': f'{g}.{i:02}',
                               'sf_name': thing.name}}
            key = thing.name, thing.kind
            if thing.kind == 'model':
                key = thing.name, tuple(thing.slots)
                node['extras']['sf_slots'] = ' '.join(map(str, thing.slots))
            else:
                node['extras'].update(sf_chance=thing.detail >> 4,
                                      sf_subtype=thing.detail & 15,
                                      sf_team=thing.team)
            if key not in known:
                known[key] = _object_mesh(w, source, thing, materials)
            if known[key] is not None:
                node['mesh'] = known[key]
            add('objects' if len(room.groups) == 1 else f'objects.{g}', node)
    posts = {}
    for i, (v, flags) in enumerate(room.walls):
        kind = 'door' if flags & 15 >= srf.FIRST_DOOR else 'wall'
        if kind not in posts:
            posts[kind] = _post(w, f'marker {kind}', materials.mark(kind), 3)
        add('walls', {'name': f'wall{i:02} {srf.wall_name(flags)}',
                      'mesh': posts[kind],
                      'translation': rig.to_gltf(verts[v]).tolist(),
                      'extras': {'sf_wall': i, 'sf_type': flags}})
    spots = room.waypoints / srf.UNIT
    high = [_floor(grid, x, y) for x, y in spots]
    if len(spots):
        post = _post(w, 'marker waypoint', materials.mark('waypoint'), 1.5)
    for i, (x, y) in enumerate(spots.tolist()):
        near = sorted({b if a == i else a for a, b in room.links
                       if i in (a, b)})
        add('waypoints', {'name': f'way{i:02}', 'mesh': post,
                          'translation': [x, high[i], y],
                          'extras': {'sf_waypoint': i, 'sf_links': ' '.join(
                              map(str, near))}})
    if room.links:
        points = np.array([[spots[i][0], high[i] + 0.4, spots[i][1]]
                           for i in range(len(spots))], np.float32)
        add('ref.game', {'name': 'ref.links', 'extras': {'sf_reference': 1},
                         'mesh': w.add('meshes', {
                             'name': 'ref.links', 'primitives': [{
                                 'mode': 1, 'attributes': {
                                     'POSITION': w.accessor(
                                         points, 'VEC3', gltf.VERTICES, True)},
                                 'material': materials.mark('waypoint'),
                                 'indices': w.accessor(np.array(
                                     room.links, np.uint32).reshape(-1),
                                     'SCALAR', gltf.INDICES)}]})})
    if sky:
        _sky(w, source, materials, add)
    w.doc['scenes'] = [{'name': title, 'nodes': [root]}]
    w.doc['scene'] = 0
    w.save(path)
    return pieces, grid


def _object_mesh(w, source, thing, materials):
    if thing.kind != 'model':
        kind = thing.kind
        return _arrow(w, f'marker {thing.name}', materials.mark(kind))
    model = roomworld.load_model(source, thing.name)
    if model is None or not model.shapes:
        return None
    still = srf.Thing(thing.raw, thing.detail, thing.team, 0, (0, 0, 0))
    p = roomworld.place_model(model, still, 0)
    if not p.tris:
        return None
    normals = uv_normals(p.verts, np.concatenate([t for _, t in p.tris]),
                         len(p.uvs))
    return w.add('meshes', {'name': f'ref.{thing.name}', 'primitives': [
        _primitive(w, p.verts, p.uvs, normals, t, materials.slot(s), False)
        for s, t in p.tris]})


def _sky(w, source, materials, add):
    """The box of skybox.c, turned to face inwards."""
    x, y, z = (-200, 200), (-200, 200), (-100, 100)
    v = [(x[i >> 2], y[(i >> 1) & 1], z[i & 1 ^ (i >> 1) & 1])
         for i in range(8)]
    faces = [(1, 2, 6, 5), (5, 4, 0, 1), (3, 0, 4, 7), (6, 7, 4, 5),
             (1, 0, 3, 2), (2, 3, 7, 6)]
    order = [4, 3, 5, 2, 0, 1]          # LoadSkyBoxTextures
    for i, face in enumerate(faces):
        stem = SKY[order[i]]
        file = texture_file(source, {}, stem)
        if not file:
            continue
        look = w.add('materials', {
            'name': f'sky {stem}', 'extras': {'sf_marker': 'sky'},
            'doubleSided': False, 'pbrMetallicRoughness': {
                'baseColorTexture': {'index': materials.image(file)},
                'metallicFactor': 0.0, 'roughnessFactor': 1.0}})
        points = np.array([v[k] for k in face], float)
        mesh = w.add('meshes', {'name': f'ref.sky {stem}', 'primitives': [{
            'mode': 4, 'material': look, 'attributes': {
                'POSITION': w.accessor(rig.to_gltf(points).astype(np.float32),
                                       'VEC3', gltf.VERTICES, True),
                'TEXCOORD_0': w.accessor(np.array(
                    [[0, 0], [0, 1], [1, 1], [1, 0]], np.float32), 'VEC2',
                    gltf.VERTICES)},
            'indices': w.accessor(_inward(points), 'SCALAR', gltf.INDICES)}]})
        add('ref.sky', {'name': f'ref.sky {stem}', 'mesh': mesh,
                        'extras': {'sf_reference': 1}})


def _inward(points):
    p = rig.to_gltf(points)
    n = np.cross(p[1] - p[0], p[2] - p[1])
    faces = [0, 1, 2, 0, 2, 3]
    return np.array(faces if n @ p.mean(axis=0) < 0 else faces[::-1],
                    np.uint32)


def _hashes(source, names):
    return {n: sha256(source.read(n)) for n in sorted(names) if n in source}


def manifest(source, room, raw, name, context, files, pieces, grid):
    placed, outer = {}, {}
    for p in pieces:
        for slot, tris in p.tris:
            into = placed if p.what == 'object' else outer
            into[slot] = into.get(slot, 0) + len(tris)
    borrowed = {s for g in room.groups for t in g if t.kind == 'model'
                for s in t.slots}
    slots = [{
        'slot': n, 'texture': room.texture(n), 'file': files[n],
        'native_name': room.names[n].hex(),
        'flags': srf.flag_names(room.flags[n]), 'role': room.role(n),
        'stops_characters': room.blocks(n), 'triangles': len(room.tris[n]),
        'outer_wall_triangles': outer.get(n, 0),
        'placed_model_triangles': placed.get(n, 0),
        'lent_to_models': n in borrowed} for n in range(srf.SLOTS)]
    walls = []
    for i, (v, flags) in enumerate(room.walls):
        a, b = room.walls[i - 1][0], v
        walls.append({
            'id': f'wall{i:02}', 'type': srf.wall_name(flags), 'flags': flags,
            'vertices': [a, b],
            'from': (room.verts[a] / srf.UNIT).tolist(),
            'to': (room.verts[b] / srf.UNIT).tolist(),
            'can_be_a_door': flags & 15 >= srf.FIRST_DOOR})
    things = [{
        'id': object_id(g, i), 'group': g, 'number': i, 'name': t.name,
        'kind': t.kind, 'place': [c / srf.UNIT for c in t.place],
        'facing': t.facing, 'native': t.pack().hex(),
        **({'slots': t.slots} if t.kind == 'model' else
           {'chance': t.detail >> 4, 'subtype': t.detail & 15,
            'team': t.team})}
        for g, group in enumerate(room.groups) for i, t in enumerate(group)]
    used = {f for f in files if f} | {
        t.name for g in room.groups for t in g if t.kind == 'model'} | {
        context['wall_set'], 'MAPGEN.SRC'}
    out = {
        'schema': SCHEMA, 'version': VERSION, 'name': name,
        'native_sha256': sha256(raw), 'bytes': len(raw),
        'made_from': Path(source.path).name,
        'coordinates': {
            'unit': 'one GLB unit is one foot of the game',
            'native_steps_per_unit': srf.UNIT,
            'native_steps_per_uv': srf.UNIT,
            'native_to_glb': 'x, z, y (Z is up in the game, Y in glTF); the '
            'swap mirrors, so the order of the corners is turned around',
            'native_to_glb_matrix': [[1, 0, 0], [0, 0, 1], [0, 1, 0]],
            'blender': 'x, -y, z of the game',
            'largest': 32767 / srf.UNIT},
        'campaign': context,
        'header': {
            'title': room.label, 'native': (room.title + room.head).hex(),
            'room_flags': room.head[0], 'water_type': room.head[1],
            'water_level': room.water['level'], 'box_item': room.box_item,
            'monsters': list(room.head[4:8])},
        'counts': srf.describe(room),
        'after_loading': roomworld.loaded_counts(room, pieces),
        'collision': {
            'map_sha256': sha256(grid.astype('<i2').tobytes()),
            'floor_square_feet': roomworld.reach(grid),
            'note': 'object group 0, every door open, room not turned'},
        'slots': slots, 'walls': walls,
        'waypoints': [{'id': f'way{i:02}', 'place': (p / srf.UNIT).tolist(),
                       'routes': room.routes[i].tolist()}
                      for i, p in enumerate(room.waypoints)],
        'links': [list(x) for x in room.links],
        'minimap': room.minimap.tolist(),
        'bridges': [room.bridges[0], room.bridges[1].hex()],
        'objects': things,
        'gameplay': ['invisible', 'solid', 'objects', 'walls', 'waypoints'],
        'visual': ['decor', 'water', 'textures', 'UVs', 'flags other than '
                   'NOHEIGHT'],
        'files': _hashes(source, used),
        'game_textures': sorted({n.rsplit('.', 1)[0] for n in source.names()
                                 if n.endswith(('.PCX', '.JPG'))}),
        'game_objects': sorted(n for n in source.names()
                               if n.endswith(('.DDD', '.SRC'))),
        'aliases': inventory.room_aliases(source)}
    if context['outside']:
        out['sky'] = [t for t in (texture_file(source, {}, s) for s in SKY)
                      if t]
        out['files'].update(_hashes(source, out['sky']))
    return out


def export(source, name, folder, sky=False):
    """Write everything for one room. Returns a report."""
    raw = source.read(name)
    room = srf.decode(raw, name)
    if srf.encode(room) != raw:
        raise AssetError('E_HEADER', f'{name}: has data that this tool would '
                         'lose')
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    stem = name[:-4]
    aliases = inventory.room_aliases(source)
    files = [texture_file(source, aliases, room.texture(n))
             if n < srf.WATER else None for n in range(srf.SLOTS)]
    context = roomworld.context(source, name)
    pieces, grid = write_glb(room, name, folder / f'{stem}.glb', source,
                             files, context, sky)
    side = manifest(source, room, raw, name, context, files, pieces, grid)
    (folder / f'{stem}.room.json').write_text(
        json.dumps(side, indent=1) + '\n', encoding='utf-8')
    (folder / f'{stem}.native.SRF').write_bytes(raw)
    wanted = sorted({f for f in files if f} | set(side.get('sky', ())))
    for file in wanted:
        extract_texture(source, file, folder / 'textures')
    lost = [room.texture(n) for n in range(srf.WATER)
            if room.texture(n) and not files[n] and len(room.tris[n])]
    report = {'name': name, 'folder': str(folder),
              'glb': str(folder / f'{stem}.glb'),
              'manifest': str(folder / f'{stem}.room.json'),
              **srf.describe(room), 'textures': wanted,
              'after_loading': side['after_loading'],
              'floor_square_feet': side['collision']['floor_square_feet']}
    if lost:
        report['missing_textures'] = sorted(set(lost))
    return report
