"""Light: what the engine does with it, and a prototype of more.

A room gets its light once, when it is loaded: room_setup_lighting() in room.c
writes one byte into every vertex, from its normal, one fixed sun and a fixed
amount of light from everywhere. No file holds these numbers. What an author
can change without the engine is told by explain(); sun() and lamp() only try,
inside of sfpreview, what a small addition to the engine would look like.
"""
from pathlib import Path

import numpy as np

from . import inventory, native, preview, room_preview, roomworld, srf
from .errors import AssetError
from .materials import PLAY
from .room_export import texture_file

SUN, AMBIENT = (1.0, 0.5, -1.0), 0.25


def explain(source, name):
    """Who gives the light in one room, slot by slot."""
    room = srf.decode(source.read(name), name)
    aliases, slots = inventory.room_aliases(source), []
    for i in range(srf.SLOTS):
        if not len(room.tris[i]):
            continue
        flags = srf.flag_names(room.flags[i])
        # What the drawing code multiplies the texture with.
        how = 'none, always bright' if i >= srf.WATER else \
            'half of it' if 'PAPERDOLL' in flags else \
            'corners only, soft' if 'SMOOTH' in flags else \
            'corners and faces'
        slots.append({
            'slot': i, 'triangles': len(room.tris[i]),
            'material': texture_file(source, aliases, room.texture(i)) or
            room.texture(i),
            'light': how,
            'material_flags': [f for f in flags if f not in PLAY],
            'geometry_flags': [f for f in flags if f in PLAY]})
    outside = roomworld.context(source, name)['outside']
    return {
        'room': name, 'slots': slots,
        'material': 'texture, NOLINE, ALPHATRANS, NOSHADOW, PAPERDOLL, '
        'SMOOTH: "material apply"',
        'geometry': 'normals and corners: export the room and edit it in '
        'Blender; they give the light of the faces',
        'global_light': {
            'sun': SUN, 'from_everywhere': AMBIENT, 'fixed_in': 'room.c',
            'daylight_colour': 'the engine, only in TOWN000'
            if name == 'TOWN000.SRF' else 'no', 'sky': outside},
        'not_possible_in_files': [
            'another sun or strength for one room', 'lamps',
            'coloured light', 'light painted on corners'],
        'prototype': 'light preview --sun X,Y,Z,AMBIENT --lamp X,Y,Z,FEET,'
        'LIGHT (only in sfpreview)'}


def orders(suns, lamps):
    out = []
    for s in suns:
        if len(s) != 4 or not 0 <= s[3] <= 1 or not np.linalg.norm(s[:3]) > 0:
            raise AssetError('E_UNSUPPORTED', '--sun X,Y,Z,AMBIENT: a '
                             'direction and 0 to 1; the game has '
                             '1,0.5,-1,0.25')
        out.append('sun ' + ' '.join(f'{v:.4f}' for v in s))
    for p in lamps:
        if len(p) != 5 or p[3] <= 0 or not -255 <= p[4] <= 255:
            raise AssetError('E_UNSUPPORTED', '--lamp X,Y,Z,FEET,LIGHT: a '
                             'place, how far it reaches, and -255 to 255')
        out.append('lamp ' + ' '.join(f'{v:.4f}' for v in p))
    return out


def prototype(source, program, folder, name, suns=(), lamps=(), cameras=(),
              size=512):
    """The room as it is, and with the light of the prototype."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    size = max(size, 64) // 4 * 4
    views = dict(map(room_preview.parse_camera, cameras)) or \
        room_preview.cameras(srf.decode(source.read(name), name))
    more, rows, states = orders(suns, lamps), [], []
    for label, extra in (('before', []), ('after', more)):
        stem = (folder / f'{name[:-4]}-light-{label}').resolve()
        plan = room_preview.orders(source, name, stem, views)
        plan[1:1] = extra           # right after the room was loaded
        native.run(program, source.path, plan, (size, size * 3 // 4))
        states.append(Path(f'{stem}.state').read_text())
        for kind in ('state', 'map'):
            Path(f'{stem}.{kind}').unlink()
        row = []
        for view in views:
            path = Path(f'{stem}-{view}.png')
            native.picture(f'{stem}-{view}').convert('RGB').save(path)
            row.append(path)
        rows.append(row)
    sheet = folder / f'{name[:-4]}-light.png'
    preview.sheet(rows, sheet, ['game', 'prototype'])
    for row in rows:
        for path in row:
            path.unlink()
    return {'room': name, 'sheet': str(sheet), 'orders': more,
            'plays_the_same': states[0] == states[1],
            'note': 'a prototype in sfpreview; the game cannot load it, see '
            'docs/MATERIALS-PIPELINE.md'}
