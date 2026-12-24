"""Pictures of a room from the game, and proof that it plays the same.

Every version is loaded with the same seed, turn, object group and camera, so
two pictures only differ where the room does. Before the first picture the
game writes down its own collision map, routes, water, doors and everything
it put into the room.
"""
from pathlib import Path

import numpy as np
from PIL import Image

from . import assembly, native, preview, roomworld, srf
from .errors import AssetError

SEED, TICKS = 7, 30             # steps before a picture; 62.5 are a second
OUTSIDE, FOUND, TOWN = 4, 128, 32


def cameras(room):
    """{name: (eye, target)} in feet, room space."""
    points = np.array([room.verts[v] for v, _ in room.walls] or room.verts
                      ) / srf.UNIT
    low, high = points.min(axis=0), points.max(axis=0)
    x, y = ((low + high) / 2)[:2]
    r = max((high - low)[:2]) / 2
    ways = room.waypoints / srf.UNIT
    a, b = (ways[np.argsort(np.hypot(*(ways - [x, y]).T))[0]]
            if len(ways) else (x, y))
    return {
        'south': ((x, y - 1.5 * r, 1.15 * r), (x, y, 0)),
        'north': ((x, y + 1.5 * r, 1.15 * r), (x, y, 0)),
        'top': ((x, y - 0.02 * r, 2.3 * r), (x, y, 0)),
        # As a player sees it: 35 feet away, looking down.
        'game': ((a, b - 26, 24), (a, b, 2))}


def parse_camera(text):
    """NAME=x,y,z,x,y,z: eye and target."""
    name, _, rest = text.partition('=')
    try:
        n = [float(w) for w in rest.split(',')]
    except ValueError:
        n = []
    if len(n) != 6 or not name.isalnum():
        raise AssetError('E_UNSUPPORTED', f'--camera {text}: write for '
                         'example gate=0,-60,20,0,0,5 (eye, then target)')
    return name, (tuple(n[:3]), tuple(n[3:]))


def area_number(source, name):
    """The part of the campaign, which tints the stone, and its level."""
    world = assembly.open_world(source)
    areas = {'CELLR': 'CELLAR', 'SEWER': 'SEWERS', 'CAVES': 'CAVES',
             'UPPER': 'UPPER', 'LOWER': 'LOWER', 'MINES': 'MINES',
             'ABYSS': 'ABYSS_1', 'BOSS0': 'ABYSS_1'}
    key = f'AREA_{areas.get(name[:5], "SUMMON")}'
    return world.value(key) if key in world.defines else 0


def orders(source, name, stem, views, group=0, ticks=TICKS, doors='all'):
    use = roomworld.context(source, name)
    # Intended exterior for the eighteen standalone native jungle rooms; no campaign links.
    if name in ("ELFTWN0.SRF", "JUNGLE00.SRF", "JUNGLE01.SRF", "JUNGLE02.SRF", "JUNGLE03.SRF", "JUNGLE04.SRF", "JUNGLE05.SRF", "JUNGLE06.SRF", "JUNGLE07.SRF", "JUNGLE08.SRF", "JUNGLE09.SRF", "JUNGLE10.SRF", "JUNGLE11.SRF", "JUNGLE12.SRF", "JUNGBOS0.SRF", "JUNGBOS1.SRF", "JUNGSHRN.SRF", "JUNGCAV0.SRF"):
        use = dict(use, outside=True)
    area = area_number(source, name)
    flags = FOUND | (OUTSIDE | TOWN if use['outside'] else 0)
    if name in ("JUNGLE00.SRF", "JUNGLE01.SRF", "JUNGLE02.SRF", "JUNGLE03.SRF", "JUNGLE04.SRF", "JUNGLE05.SRF", "JUNGLE06.SRF", "JUNGLE07.SRF", "JUNGLE08.SRF", "JUNGLE09.SRF", "JUNGLE10.SRF", "JUNGLE11.SRF", "JUNGLE12.SRF", "JUNGBOS0.SRF", "JUNGBOS1.SRF", "JUNGSHRN.SRF", "JUNGCAV0.SRF"):
        flags = FOUND | OUTSIDE  # independent encounter, not a town
    out = [f'room {name[:-4]} {use["wall_set"][:-4]} {use["rotation"]} '
           f'{group} {SEED} {flags} {area} {int(area > 0)} {doors}',
           f'state {stem}.state', f'heights {stem}.map', f'tick {ticks}']
    for view, (eye, target) in views.items():
        out += ['eye ' + ' '.join(f'{c:.3f}' for c in (*eye, *target)),
                f'view {stem}-{view}']
    return out


def compare_states(a, b):
    """Lines that differ; an empty list means the same to the game."""
    a, b = a.split('\n'), b.split('\n')
    return [f'- {x}' for x in a if x not in b] + \
        [f'+ {x}' for x in b if x not in a]


def campaigns(program, sources, folder):
    """32 campaigns per version, made by the game: links in both directions,
    every room reachable, a real door behind every link."""
    out, texts = {}, []
    for label, source in sources.items():
        path = (Path(folder) / f'campaigns-{label}.txt').resolve()
        native.run(program, source.path, [f'worlds {path}'], (64, 48))
        texts.append(path.read_text())
        if 'PASS 32 generated maps' not in texts[-1]:
            raise AssetError('E_NATIVE', f'{path}: the campaigns are broken')
        out[label] = texts[-1].strip().split('\n')[-1]
    if len(texts) == 2:
        out['the_same'] = texts[0] == texts[1]
    return out


def take(program, sources, folder, name, custom=(), size=640, group=0,
         ticks=TICKS):
    """sources: {label: archive}. Returns a report with the files."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    size = max(size, 64) // 4 * 4
    first = next(iter(sources.values()))
    if name not in first:
        raise AssetError('E_MISSING', f'{name}: no such room')
    # One camera for every version, taken from the first one.
    views = dict(map(parse_camera, custom)) or cameras(
        srf.decode(first.read(name), name))
    stem, texts, maps, made = name[:-4], {}, {}, {}
    for label, source in sources.items():
        at = (folder / f'{stem}-{label}').resolve()
        native.run(program, source.path, orders(
            source, name, at, views, group, ticks), (size, size * 3 // 4))
        texts[label] = at.with_suffix('.state').read_text()
        raw = at.with_suffix('.map')
        maps[label] = np.fromfile(raw, '<i2').reshape(1024, 1024)
        raw.unlink()
        for view in views:
            path = f'{at}-{view}.png'
            native.picture(f'{at}-{view}').convert('RGB').save(path)
            made.setdefault(view, []).append(path)
    report = {'engine_pictures': made, 'views': {
        k: {'eye': [round(float(c), 2) for c in e],
            'target': [round(float(c), 2) for c in t]}
        for k, (e, t) in views.items()},
        'conditions': {'seed': SEED, 'ticks': ticks, 'group': group,
                       'doors': 'all open'},
        'states': {k: str(folder / f'{stem}-{k}.state') for k in texts}}
    if len(sources) == 2:
        (a, b), (p, q) = texts.values(), maps.values()
        lines = compare_states(a, b)
        report['plays_the_same'] = not lines
        report['different_lines'] = lines[:40]
        report['collision_cells_changed'] = int((p != q).sum())
        for view, pair in made.items():
            x, y = (np.asarray(Image.open(f)).astype(int) for f in pair)
            gap = np.abs(x - y).max(axis=2)
            report.setdefault('changed_pixels', {})[view] = \
                round(float((gap > 8).mean()), 4)
    if len(made) > 1 or len(sources) > 1:
        rows = [[made[v][i] for v in views] for i in range(len(sources))]
        report['sheet'] = str(preview.sheet(
            rows, folder / f'{stem}-sheet.png', list(sources)))
    return report
