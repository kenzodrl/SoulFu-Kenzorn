"""Scenery that is only looked at: a ring of upright cards around a room.

The cards lie in a slot of their own with NOHEIGHT, so no one stands on them
or runs into them, and outside of the outer walls, where nobody gets. The
room is compared before it is written: collision, walls, doors, routes,
objects and the minimap have to be equal.
"""
import numpy as np

from . import materials, patch, room_import, srf
from .errors import AssetError
from .npc import Checker, read

SCHEMA, VERSION = 'sfpipe-backdrop', 1
# Not ALPHATRANS: that is drawn last and would cover the outer walls, which
# are often made with it.
FLAGS = ['NOLINE', 'NOHEIGHT', 'NOSHADOW', 'PAPERDOLL']
FAR = 127.0                     # feet that the numbers of a room can hold


def load(path, source):
    d, c = read(path), Checker()
    if c.keys('definition', d, {'schema', 'version', 'id', 'name', 'note',
                                'room', 'texture', 'radius', 'foot', 'height',
                                'cards', 'repeat', 'middle'},
              ('schema', 'version', 'id', 'name', 'room', 'texture')):
        if d['schema'] != SCHEMA or d['version'] != VERSION:
            c.bad('schema', f'write "schema": "{SCHEMA}", "version": '
                  f'{VERSION}')
        d = {'note': '', 'radius': 100, 'foot': -4, 'height': 16, 'cards': 24,
             'repeat': 8, 'middle': None, **d}
        c.number('radius', d['radius'], 10, FAR)
        c.number('foot', d['foot'], -40, 60)
        c.number('height', d['height'], 1, 80)
        c.number('cards', d['cards'], 6, 64, True)
        c.number('repeat', d['repeat'], 1, 64, True)
        t = d['texture']
        if c.keys('texture', t, {'id', 'draw', 'file', 'from', 'change'},
                  ('id',)):
            if not isinstance(t['id'], str) or not materials.NAME.fullmatch(
                    t['id']) or t['id'][0] != '=':
                c.bad('texture.id', 'a native name that starts with "=", '
                      'such as =MPKXWOD.PCX')
    if c.found:
        raise AssetError('E_SKY', f'{path}: ' + '\n  '.join(
            m for _, m in c.found))
    d['room'] = d['room'].upper().removesuffix('.SRF') + '.SRF'
    d['texture'] = {'name': d['name'], 'note': '', 'change': {}, 'flags': [],
                    **d['texture']}
    return d


def ring(d, room):
    """(vertices, UVs, triangles) in native numbers, seen from inside."""
    points = np.array([room.verts[v] for v, _ in room.walls]) / srf.UNIT
    low, high = points.min(axis=0), points.max(axis=0)
    x, y = d['middle'] or ((low + high) / 2)[:2]
    r, n = d['radius'], d['cards']
    at = np.radians(np.arange(n) * 360 / n)
    around = np.stack([x + r * np.cos(at), y + r * np.sin(at)], axis=1)
    if np.abs(around).max() > FAR:
        raise AssetError('E_LIMIT', f'{d["room"]}: a ring of {r:g} feet '
                         f'reaches {np.abs(around).max():.0f} feet, a room '
                         f'holds {FAR:g}; make it smaller')
    walls = np.hypot(*(points[:, :2] - [x, y]).T).max()
    # The middle of a card is nearer than its ends.
    if r * np.cos(np.pi / n) <= walls:
        raise AssetError('E_LIMIT', f'{d["room"]}: the outer walls reach '
                         f'{walls:.0f} feet; the ring has to stay outside')
    verts, uvs, tris = [], [], []
    for i in range(n):
        a, b = around[i], around[(i + 1) % n]
        k = len(verts)
        for (px, py), u in ((a, i), (b, i + 1)):
            # A little inside of the picture, which repeats up and down too.
            for z, v in ((d['foot'], 0.98), (d['foot'] + d['height'], 0.03)):
                verts.append((px, py, z))
                uvs.append((u * d['repeat'] / n, v))
        # 0 low left, 1 high left, 2 low right, 3 high right, from inside.
        tris += [[k, k + 1, k + 3], [k, k + 3, k + 2]]
    return np.round(np.array(verts) * srf.UNIT).astype(int), \
        np.round(np.array(uvs) * 256).astype(int), np.array(tris)


def make(d, source):
    """({name: bytes}, report)"""
    name = d['room']
    if name not in source:
        raise AssetError('E_MISSING', f'{name}: no such room')
    raw, texture = materials.make(d['texture'], source)
    picture = d['texture']['id']
    if picture in source and source.read(picture) != raw:
        raise AssetError('E_COLLISION', f'{picture}: is in the game already '
                         'and looks different; choose another name')
    stem = picture[:-4]
    old = srf.decode(source.read(name), name)
    room = srf.decode(source.read(name), name)
    slot = next((i for i in range(4, srf.WATER)
                 if room.texture(i) == stem), None)
    if slot is None:
        free = materials.free_slots(room)
        if not free:
            raise AssetError('E_LIMIT', f'{name}: no free slot for scenery')
        slot = free[0]
    elif len(room.tris[slot]):
        raise AssetError('E_COLLISION', f'{name}: has a ring of {stem} '
                         'already; undo it first')
    verts, uvs, tris = ring(d, room)
    n, t = len(room.verts), len(room.uvs)
    room.verts = np.concatenate([room.verts, verts])
    room.uvs = np.concatenate([room.uvs, uvs])
    room.tris[slot] = np.stack([tris + n, tris + t], axis=2)
    room.names[slot] = stem.encode().ljust(8, b'\0')
    room.flags[slot] = srf.flag_value(FLAGS)
    new = srf.encode(room)
    after = patch.Overlay(source, {picture: raw})
    srf.check(srf.decode(new, name), name, old)
    found = room_import.guard(old, srf.decode(new, name), (), after, name)
    return {picture: raw, name: new}, {
        'id': d['id'], 'room': name, 'slot': slot, 'triangles': len(tris),
        'texture': texture, 'plays_the_same': found['gameplay_same'],
        'flags': FLAGS}


def build(d, stage):
    files, report = make(d, stage.source())
    source = stage.source()
    files = {n: r for n, r in files.items()
             if n not in source or source.read(n) != r}
    stage.apply_all(files, f'backdrop {d["id"]}')
    return {**report, 'written': sorted(files)}
