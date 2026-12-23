"""What things cost, against what the game itself is made of.

No promise about frames per second: that needs the computer of a player.
A warning means "more than 99 of 100 like it in the game", a refusal comes
from the limits of the engine that the other checks know.
"""
import re
import statistics
from pathlib import Path

import numpy as np

from . import (ddd, flow, inventory, native, room_preview, roomworld, srf,
               textures)
from .effect_game import textures_memory
from .errors import AssetError


def model(source, name):
    m = ddd.decode(source.read(name), name)
    return {'triangles': max((s.triangles for s in m.shapes), default=0),
            'vertices': max((len(s.verts) for s in m.shapes), default=0),
            'layers': max((sum(len(x.tris) > 0 for x in s.layers)
                           for s in m.shapes), default=0),
            'frames': len(m.frames), 'bytes': len(source.read(name))}


def texture(source, name):
    t = textures.decode(source.read(name), name)
    w, h = t.size
    return {'pixels': w * h, 'video_bytes': textures_memory(name, w, h),
            'bytes': len(source.read(name)), 'size': f'{w}x{h}'}


def room(source, name):
    r = srf.decode(source.read(name), name)
    try:
        loaded = roomworld.loaded_counts(r, roomworld.assemble(
            source, r, name)[0])
    except AssetError as e:
        loaded = {'problem': str(e)}
    aliases = inventory.room_aliases(source)
    from .room_export import texture_file
    names = {texture_file(source, aliases, r.texture(i))
             for i in range(srf.WATER) if len(r.tris[i])} - {None}
    return {'triangles': r.triangles(), 'vertices': len(r.verts),
            'materials': sum(len(t) > 0 for t in r.tris),
            'objects': max(map(len, r.groups), default=0),
            'texture_video_bytes': sum(texture(source, n)['video_bytes']
                                       for n in names),
            'loaded': loaded, 'bytes': len(source.read(name))}


KINDS = {'DDD': model, 'PCX': texture, 'JPG': texture, 'SRF': room}
SKIP = {'bytes', 'size', 'loaded'}


def usual(source):
    """{kind: {measure: [half, 99 of 100, largest]}} of a whole source."""
    found = {}
    for name in source.names():
        kind = name.rsplit('.', 1)[1]
        if kind not in KINDS:
            continue
        try:
            for key, value in KINDS[kind](source, name).items():
                if key not in SKIP:
                    found.setdefault('PCX' if kind == 'JPG' else kind, {}
                                     ).setdefault(key, []).append(value)
        except AssetError:          # faults of the original
            continue
    return {k: {m: [statistics.median(v), float(np.percentile(v, 99)), max(v)]
                for m, v in x.items()} for k, x in found.items()}


def judge(source, names, compare):
    """Costs of some assets, with a warning where they leave the usual."""
    known, out = usual(compare), {}
    for name in names:
        kind = name.rsplit('.', 1)[1]
        if kind not in KINDS:
            raise AssetError('E_UNSUPPORTED', f'{name}: only models, '
                             'textures and rooms; "effect check" is for '
                             'particles')
        found = KINDS[kind](source, name)
        notes = []
        for key, (half, most, top) in known.get(
                'PCX' if kind == 'JPG' else kind, {}).items():
            if found.get(key, 0) > most and not (
                    name in compare and compare.read(name)
                    == source.read(name)):
                notes.append(f'{key}: {found[key]}, more than 99 of 100 in '
                             f'the game ({most:g}; half of them have up to '
                             f'{half:g}, the largest {top:g})')
        if kind in ('PCX', 'JPG'):
            users = flow.shared_use(source, name)
            found['used_by'] = len(users)
            if not users:
                notes.append('nobody uses it')
        out[name] = {**found, 'warnings': notes}
    return {'assets': out, 'usual_in_the_game': known}


def twins(source):
    """Textures with the same pixels under two names: memory for nothing."""
    import hashlib
    seen = {}
    for name in source.names():
        if name.endswith(('.PCX', '.JPG')):
            t = textures.decode(source.read(name), name)
            key = hashlib.sha256(t.rgb.tobytes() + repr(
                (t.size, textures.alpha_rule(name[:-4]))).encode()).digest()
            seen.setdefault(key, []).append(name)
    return [v for v in seen.values() if len(v) > 1]


def bench(program, sources, folder, name, count=40, rounds=3):
    """Milliseconds for one picture, in turns, so that a busy computer slows
    all versions alike. Only the ratio means something elsewhere."""
    folder, times = Path(folder), {k: [] for k in sources}
    folder.mkdir(parents=True, exist_ok=True)
    for _ in range(rounds):
        for label, source in sources.items():
            stem = (folder / f'bench-{label}').resolve()
            plan = room_preview.orders(source, name, stem, {})
            eye, target = room_preview.cameras(srf.decode(
                source.read(name), name))['game']
            plan += ['eye ' + ' '.join(f'{c:.3f}' for c in (*eye, *target)),
                     f'bench {stem}.ms {count}']
            native.run(program, source.path, plan, (320, 240))
            times[label] += [float(x) for x in Path(
                f'{stem}.ms').read_text().split()]
            for kind in ('ms', 'state', 'map'):
                Path(f'{stem}.{kind}').unlink()
    out = {k: {'median_ms': round(statistics.median(v), 3),
               'middle_half_ms': [round(float(np.percentile(v, q)), 3)
                                  for q in (25, 75)]}
           for k, v in times.items()}
    report = {'room': name, 'versions': out, 'pictures': count * rounds,
              'note': 'drawn without a graphics card; compare the versions, '
              'not the numbers with a real computer'}
    if len(out) == 2:
        a, b = (v['median_ms'] for v in out.values())
        report['ratio'] = round(b / a, 3)
    return report


