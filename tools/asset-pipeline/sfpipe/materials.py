"""Materials: a texture with a stable name, where it came from, and the flags
a room needs for it. New ones never write over a picture of the game.

A definition is a JSON file. A variant of a PCX changes only its palette: the
pixels, and so the transparent ones, stay the numbers they were.
docs/MATERIALS-PIPELINE.md explains every field.
"""
import colorsys
import json
import re
from pathlib import Path

import numpy as np

from . import (assembly, flow, inventory, paint, patch, room_import, srf,
               staging, textures)
from .effect_game import textures_memory
from .errors import AssetError
from .npc import Checker, read
from .room_export import texture_file
from .sdf import sha256

SCHEMA, VERSION = 'sfpipe-material', 1
FIELDS = {'schema', 'version', 'id', 'name', 'note', 'from', 'file', 'draw',
          'change', 'flags'}
CHANGE = {'hue': 'degrees around the wheel', 'saturation': 'times',
          'brightness': 'times', 'contrast': 'times, around the middle',
          'tint': '["#rrggbb", 0 to 1]: towards a colour, light stays',
          'swap': '{"#from": "#to"}: only colours like the first'}
# What a slot of a room may change without a word about collision.
LOOK = {'NOLINE': 'no dark line around it',
        'ALPHATRANS': 'soft edges of "=" textures',
        'NOSHADOW': 'no shadows of characters on it',
        'PAPERDOLL': 'hardly any light and shade', 'SMOOTH':
        'light of the corners only, no edges between faces'}
PLAY = ('NOHEIGHT', 'NODRAW', 'FLOORTEX')
NAME = re.compile(r'[=\-]?[A-Z0-9_]{2,8}\.(PCX|JPG)')


def load(path, source):
    d, c = read(path), Checker()
    if c.keys('definition', d, FIELDS, ('schema', 'version', 'id', 'name')):
        if d['schema'] != SCHEMA or d['version'] != VERSION:
            c.bad('schema', f'write "schema": "{SCHEMA}", "version": '
                  f'{VERSION}')
        if not isinstance(d['id'], str) or not NAME.fullmatch(d['id']) or \
                len(d['id']) > 12:
            c.bad('id', f'{d["id"]!r}: write a native name such as '
                  'MPSTONE2.PCX, 8 letters and .PCX or .JPG')
        elif textures.alpha_rule(d['id'][:-4]) == 'not_drawn':
            c.bad('id', 'the game never draws a name like this')
        if sum(k in d for k in ('from', 'file', 'draw')) != 1:
            c.bad('definition', 'give one of "from", "file" and "draw"')
        if 'from' in d and str(d['from']).upper() not in source:
            c.bad('from', f'{d["from"]}: is not in the game', 'E_MISSING')
        if 'draw' in d and c.keys('draw', d['draw'], {'draw', *paint.FIELDS},
                                  ('draw',)):
            for text in paint.problems(d['draw']):
                c.bad('draw', text)
        _check_change(c, d)
        for flag in d.get('flags', []):
            if flag not in LOOK:
                c.bad('flags', f'{flag}: there are ' + ', '.join(LOOK)
                      + '; the others change where people can walk')
    if c.found:
        code = c.found[0][0].replace('E_NPC', 'E_MATERIAL')
        raise AssetError(code, f'{path}: ' + '\n  '.join(
            m for _, m in c.found))
    d = {'note': '', 'change': {}, 'flags': [], **d}
    if 'from' in d:
        d['from'] = d['from'].upper()
    if 'file' in d:
        d['file'] = str(Path(path).parent / d['file'])
    return d


def _check_change(c, d):
    change = d.get('change', {})
    if not c.keys('change', change, CHANGE):
        return
    for key, low, high in (('hue', -360, 360), ('saturation', 0, 4),
                           ('brightness', 0, 4), ('contrast', 0, 4)):
        if key in change:
            c.number(f'change.{key}', change[key], low, high)
    good = lambda x: isinstance(x, str) and paint.COLOUR.fullmatch(x)
    if 'tint' in change:
        t = change['tint']
        if not (isinstance(t, list) and len(t) == 2 and good(t[0])
                and isinstance(t[1], (int, float)) and 0 <= t[1] <= 1):
            c.bad('change.tint', '["#rrggbb", 0 to 1]')
    if 'swap' in change:
        s = change['swap']
        if not isinstance(s, dict) or not s or not all(
                good(k) and good(v) for k, v in s.items()):
            c.bad('change.swap', '{"#rrggbb": "#rrggbb"}')


LUMA = np.array([0.299, 0.587, 0.114])


def recolour(rgb, change):
    """(n, 3) colours, every one on its own; pure arithmetic."""
    c = np.asarray(rgb, float).copy()
    for a, b in change.get('swap', {}).items():
        a, b = paint.rgb(a), paint.rgb(b)
        near = np.clip(1.5 - np.linalg.norm(c - a, axis=1) / 60, 0, 1)
        light = (c @ LUMA) / max(1.0, float(a @ LUMA))
        c += near[:, None] * (b * light[:, None] - c)
        c = c.clip(0, 255)
    if 'hue' in change or 'saturation' in change:
        out = []
        for r, g, b in c.clip(0, 255) / 255:
            h, l, s = colorsys.rgb_to_hls(r, g, b)
            out.append(colorsys.hls_to_rgb(
                (h + change.get('hue', 0) / 360) % 1, l,
                min(1, s * change.get('saturation', 1))))
        c = np.array(out).reshape(-1, 3) * 255
    if 'tint' in change:
        to, part = paint.rgb(change['tint'][0]), change['tint'][1]
        light = (c @ LUMA) / max(1.0, float(to @ LUMA))
        c += part * (to * light[:, None] - c)
    c = (c - 127.5) * change.get('contrast', 1) + 127.5
    return (c * change.get('brightness', 1)).round().clip(0, 255).astype(
        np.uint8)


def make(d, source):
    """(native bytes, report) of a material."""
    name, report = d['id'], {'warnings': []}
    if 'draw' in d:
        raw, report = paint.draw(d['draw'], name)
        how = f'drawn: {d["draw"]["draw"]}'
    elif 'file' in d:
        raw, report = textures.import_rgba(textures.open_png(d['file']), name)
        how = Path(d['file']).name
    else:
        raw, how = source.read(d['from']), d['from']
        if d['from'][-3:] != name[-3:] or textures.alpha_rule(
                d['from'][:-4]) != textures.alpha_rule(name[:-4]):
            raise AssetError('E_MATERIAL', f'{name}: {how} is a '
                             f'{how[-3:]} with the transparency "'
                             f'{textures.alpha_rule(how[:-4])}"; a variant '
                             'has the same ending and the same first letters')
    if d['change']:
        old = textures.decode(raw, name)
        if old.palette is not None:
            palette = recolour(old.palette, d['change'])
            if textures.is_keyed(name[:-4]):
                key = int(old.indices[0, 0])
                palette[key] = old.palette[key]
            raw = textures.encode_pcx(old.indices, palette, old.raw)
            new = textures.decode(raw, name)
            how += ', another palette, the same pixels'
            if textures.is_keyed(name[:-4]) and not np.array_equal(
                    textures.key_mask(old.rgb), textures.key_mask(new.rgb)):
                # A colour came too close to the transparent one.
                view = textures.edit_view(old).copy()
                view[..., :3] = recolour(view[..., :3].reshape(-1, 3),
                                         d['change']).reshape(
                                             view[..., :3].shape)
                raw, report = textures.import_rgba(view, name)
                how = how.replace('the same pixels', 'colours moved away '
                                  'from the transparent one')
        else:
            view = textures.edit_view(old).copy()
            flat = view[..., :3].reshape(-1, 3)
            every, back = np.unique(flat, axis=0, return_inverse=True)
            view[..., :3] = recolour(every, d['change'])[
                back.reshape(-1)].reshape(view[..., :3].shape)
            raw, report = textures.import_rgba(view, name)
            how += ', JPEG encoded again'
    t = textures.decode(raw, name)
    w, h = t.size
    return raw, {'id': name, 'made_from': how, 'size': [w, h],
                 'transparency': textures.alpha_rule(name[:-4]),
                 'mipmaps': bool(re.match('[=-]?MP', name)),
                 'video_bytes': textures_memory(name, w, h),
                 'sha256': sha256(raw), 'warnings': report.get(
                     'warnings', []) + _seams(t, name)}


def _seams(t, name):
    """Does a tile fit to itself? Its last line next to its first one, against
    two lines in the middle."""
    if textures.is_keyed(name[:-4]):
        return []
    out, rgb = [], t.rgb.astype(int)
    for axis, word in ((0, 'top and bottom'), (1, 'left and right')):
        a = np.moveaxis(rgb, axis, 0)
        inside = np.abs(np.diff(a, axis=0)).mean(axis=(1, 2))
        if np.abs(a[0] - a[-1]).mean() > max(12, 2 * inside.max()):
            out.append(f'{name}: {word} do not fit to each other; the seam '
                       'shows where the picture repeats')
    return out


# ---- who uses it

def uses(source, name):
    """Everything that shows a texture, with the places in rooms."""
    name = flow.full_name(source, name.upper(), ('PCX', 'JPG'))
    users = flow.shared_use(source, name)
    aliases, rooms = inventory.room_aliases(source), []
    short = sorted(k for k in aliases
                   if texture_file(source, aliases, k) == name)
    for room in source.names():
        if room.endswith('.SRF'):
            r = srf.decode(source.read(room), room)
            rooms += [{'room': room, 'slot': i, 'name_there': r.texture(i),
                       'triangles': len(r.tris[i])} for i in range(srf.SLOTS)
                      if texture_file(source, aliases, r.texture(i)) == name]
    return {'texture': name, 'names_in_rooms': short or [name[:-4]],
            'used_by': len(users),
            'rooms': rooms,
            'rooms_that_show_it': sorted({r['room'] for r in rooms
                                          if r['triangles']}),
            'models': [u for u in users if u.endswith('.DDD')],
            'scripts': [u for u in users if u.endswith('.SRC')],
            'other': [u for u in users if not u.endswith(
                ('.SRF', '.DDD', '.SRC'))]}


# ---- test tree

def build(found, stage, replace=False):
    source, out = stage.source(), []
    mine = {c['name'] for c in stage.changes if c['before'] is None}
    for d in found:
        raw, report = make(d, source)
        name = d['id']
        if name in source and source.read(name) != raw:
            if name not in mine:
                raise AssetError('E_COLLISION', f'{name}: belongs to the '
                                 'game; a material needs a name of its own. '
                                 'To change it for everybody use "material '
                                 'replace"')
            if not replace:
                raise AssetError('E_COLLISION', f'{name}: the test tree has '
                                 'another version; use --replace')
        if name not in source or source.read(name) != raw:
            stage.apply(name, raw, f'material {d["name"]}')
        out.append({'schema': 'sfpipe-material-manifest', 'version': 1,
                    'name': d['name'], **report, 'flags': d['flags'],
                    'definition_sha256': sha256(json.dumps(
                        {k: v for k, v in d.items() if k not in (
                            'note', 'file')}, sort_keys=True).encode()),
                    'used_by': flow.shared_use(stage.source(), name)})
    return out


def shared_everywhere(d, stage, target, allow=()):
    """Put the picture in the place of one of the game, for all its users."""
    source = stage.source()
    target = flow.full_name(source, target.upper(), ('PCX', 'JPG'))
    raw, report = make({**d, 'id': target}, source)
    found = uses(source, target)
    if found['used_by'] > 1 and 'shared' not in allow:
        raise AssetError('E_PERMIT', f'{target}: {found["used_by"]} users '
                         'would change: ' + ', '.join(
                             (found['rooms_that_show_it'] + found['models']
                              + found['scripts'])[:8])
                         + '...; make a variant with "material build", or '
                         'accept it with --allow shared')
    old = textures.decode(source.read(target), target)
    if textures.decode(raw, target).size != old.size:
        report['warnings'].append(f'{target}: had the size {old.size}')
    stage.apply(target, raw, f'material {d["name"]} for everybody', True)
    return {**report, 'changed_for': found}


# ---- rooms

def set_slot(source, name, slot, material, flags=None, area=None, to=None):
    """(old bytes, new bytes, report): a room that shows another material in
    one slot, or only inside a circle (x, y, radius) in feet. What stops
    people, doors, routes and objects are compared, and have to be equal."""
    if name not in source:
        raise AssetError('E_MISSING', f'{name}: no such room')
    raw = source.read(name)
    old, room = srf.decode(raw, name), srf.decode(raw, name)
    if not 0 <= slot < srf.WATER or not len(room.tris[slot]):
        raise AssetError('E_MATERIAL', f'{name}: slot {slot} shows nothing; '
                         'there are ' + ', '.join(
                             f'{i} ({room.texture(i)}, {len(room.tris[i])})'
                             for i in range(srf.WATER) if len(room.tris[i])))
    stem = material.rsplit('.', 1)[0].upper()
    if texture_file(source, inventory.room_aliases(source), stem) is None:
        raise AssetError('E_MISSING', f'{material}: is not in the test tree; '
                         'build it first')
    where, moved = slot, len(room.tris[slot])
    if area:
        x, y, r = area
        middle = room.verts[room.tris[slot][..., 0]][..., :2].mean(axis=1
                                                                   ) / 256
        inside = np.hypot(*(middle - [x, y]).T) <= r
        if not inside.any():
            raise AssetError('E_MATERIAL', f'{name}: slot {slot} has no '
                             f'triangle within {r:g} feet of {x:g}, {y:g}')
        where = to if to is not None else next(
            (i for i in free_slots(room)), None)
        if where is None or where in room_import.KEPT_SLOTS or \
                len(room.tris[where]):
            raise AssetError('E_LIMIT', f'{name}: no free slot; free are '
                             f'{free_slots(room)}')
        room.tris[where] = room.tris[slot][inside]
        room.tris[slot] = room.tris[slot][~inside]
        room.flags[where] = room.flags[slot]
        moved = int(inside.sum())
    elif slot in room_import.KEPT_SLOTS and slot != 7:
        raise AssetError('E_MATERIAL', f'{name}: the engine picks the '
                         f'texture of slot {slot} itself')
    room.names[where] = stem.encode().ljust(8, b'\0')
    if flags is not None:
        for flag in flags:
            if flag not in LOOK:
                raise AssetError('E_MATERIAL', f'{flag}: a material changes '
                                 'only ' + ', '.join(LOOK))
        keep = room.flags[where] & srf.flag_value(PLAY)
        room.flags[where] = keep | srf.flag_value(flags)
    new = srf.encode(room)
    found = room_import.guard(old, srf.decode(new, name), (), source, name)
    return raw, new, {
        'room': name, 'slot': where, 'from_slot': slot, 'triangles': moved,
        'texture_before': old.texture(slot), 'texture_after': stem,
        'flags_before': srf.flag_names(old.flags[slot]),
        'flags_after': srf.flag_names(room.flags[where]),
        'plays_the_same': found['gameplay_same'],
        'collision': 'the same', 'other_rooms': 'not touched'}


def free_slots(room):
    """Slots for scenery: nothing in them, and not lent to placed models."""
    return [i for i in range(4, srf.WATER) if not len(room.tris[i])
            and i not in room_import.KEPT_SLOTS and not (
                16 <= i <= 28 and _lent(room, i))]


def _lent(room, slot):
    return any(slot in t.slots for g in room.groups for t in g
               if t.kind == 'model')


def apply(d, stage, name, slot, flags=None, area=None, to=None):
    source = stage.source()
    if flags is None and d['flags']:
        flags = d['flags']
    _, new, report = set_slot(source, name, slot, d['id'], flags, area, to)
    change = stage.apply(name, new, f'material {d["id"]} in slot '
                         f'{report["slot"]}', True)
    return {**report, 'sha256_before': change['before'],
            'sha256_after': change['after']}


# ---- pictures

def preview(d, source, program, folder, room=None, slot=None, area=None,
            model=None, words=(), instead=None, cameras=(), size=512,
            in_blender=False):
    """Before and after, with the same camera, light, size and seed."""
    import tempfile

    from . import room_preview, sdf
    folder = flow.out_folder(folder, source)
    raw, report = make(d, source)
    extra = {d['id']: raw}
    base = d.get('from') or instead
    report['picture'] = flow.texture_sheet(
        source.read(base) if base and base[-3:] == d['id'][-3:] else None,
        raw, d['id'], folder / f'{d["id"][:-4]}-texture.png')
    after = patch.Overlay(source, extra)
    if room:
        _, new, report['room'] = set_slot(after, room, slot, d['id'],
                                          d['flags'] or None, area)
        extra[room] = new
    if model:
        if not base:
            raise AssetError('E_MATERIAL', 'which texture of the model does '
                             'it stand in for? Give --instead')
        base = flow.full_name(source, base, ('PCX', 'JPG'))
        shown, _ = make({**d, 'id': base}, source)
        extra[base] = shown
    with tempfile.TemporaryDirectory(prefix='sfpipe-') as temp:
        path = Path(temp) / 'datafile.sdf'
        sdf.write_archive(patch.Overlay(source, extra), path)
        both = {'before': source, 'after': sdf.open_source(path)}
        if room:
            report['in_room'] = room_preview.take(program, both, folder,
                                                  room, cameras, size)
        if model:
            report['on_model'] = flow.engine_preview(
                program, both, folder, model, words, size // 2)
        if in_blender:
            report['blender'] = _blender(both['after'], folder, room or model)
    return report


def _blender(source, folder, name):
    from . import blender
    if '.' not in name:
        name += '.DDD'
    if name not in source or not name.endswith(('.DDD', '.SRF')):
        return 'only rooms and models: give --room, or --model FILE.DDD'
    made = flow.export(source, folder / 'edit', [name], blend=True)
    out = {}
    for item in made['exported']:
        shots = folder / 'blender'
        blender.bridge('render', Path(item['blend']).resolve(),
                       shots.resolve(), 0)
        out[item['name']] = {'blend': item['blend'], 'pictures': sorted(
            str(p) for p in shots.glob('*.png'))}
    return out


def layers(source, name):
    """The materials of a model: flags of its layers, and the textures that
    scripts give them."""
    from . import ddd
    name = flow.full_name(source, name.upper(), ('DDD',))
    model = ddd.decode(source.read(name), name)
    world = assembly.open_world(source)
    sets = inventory.model_bindings(world).get(name) or \
        inventory.static_bindings(source).get(name) or []
    found = {}
    for shape in model.shapes:
        for i, layer in enumerate(shape.layers):
            if layer.mode or len(getattr(layer, 'strips', ())):
                found.setdefault(i, {'mode': layer.mode, 'alpha': layer.alpha,
                                     'flags': ddd.flag_names(layer.flags)})
    return {'model': name, 'layers': found, 'texture_sets': sets}
