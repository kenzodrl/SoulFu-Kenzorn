"""The sky: six pictures on the inside of a box, and one panorama of them.

The engine has a single sky, SKYBOX11 to SKYBOX16, and shows it in rooms that
the campaign script marks as outside. Which picture lies on which side is
copied from DrawSkyBox and LoadSkyBoxTextures; the edges of the pictures lie
exactly on the edges of the box. The box stands still in the world: a camera
24 feet up sees the horizon about 7 degrees lower than the panorama shows.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import flow, native, paint, patch, room_preview, sdf, textures
from .errors import AssetError
from .npc import Checker, read
from .sdf import sha256

SCHEMA, VERSION = 'sfpipe-sky', 1
HALF = np.array([200.0, 200.0, 100.0])      # feet
CORNERS = np.array([[(-1, 1)[i >> 2], (-1, 1)[(i >> 1) & 1],
                     (-1, 1)[(i & 1) ^ ((i >> 1) & 1)]]
                    for i in range(8)]) * HALF
# side: (four corners at (0,0), (0,1), (1,1), (1,0) of the picture, number)
BOX = [((1, 2, 6, 5), 5), ((5, 4, 0, 1), 4), ((3, 0, 4, 7), 6),
       ((6, 7, 4, 5), 3), ((1, 0, 3, 2), 1), ((2, 3, 7, 6), 2)]
FILES = [f'SKYBOX1{k}' for k in range(1, 7)]
FACES = {f'SKYBOX1{k}': c for c, k in BOX}
MEAN, LARGEST = 10.0, 60.0      # difference of an edge that still looks whole


def side_of(name):
    """In words, for people."""
    middle = CORNERS[list(FACES[name])].mean(axis=0)
    k = int(np.abs(middle / HALF).argmax())
    return {(0, 1): '+x', (0, -1): '-x', (1, 1): '+y', (1, -1): '-y',
            (2, 1): 'top', (2, -1): 'bottom'}[k, int(np.sign(middle[k]))]


def directions(name, size, shift=(0, 0)):
    """(size, size, 3) unit vectors from the middle to every pixel."""
    u, w = np.meshgrid(*[np.arange(size) / (size - 1)] * 2)
    u, w = (u + shift[0] / size)[..., None], (w + shift[1] / size)[..., None]
    a, b, c, d = CORNERS[list(FACES[name])]
    p = a * (1 - u) * (1 - w) + b * (1 - u) * w + c * u * w + d * u * (1 - w)
    return p / np.linalg.norm(p, axis=2, keepdims=True)


def angles(d):
    """Degrees around, from +x towards +y, and degrees above the horizon."""
    return np.degrees(np.arctan2(d[..., 1], d[..., 0])) % 360, \
        np.degrees(np.arcsin(d[..., 2].clip(-1, 1)))


def current(source):
    """{name: rgb} of the six pictures of a source."""
    out = {}
    for stem in FILES:
        name = next((f'{stem}.{k}' for k in ('PCX', 'JPG')
                     if f'{stem}.{k}' in source), None)
        if name is None:
            raise AssetError('E_SKY', f'{stem}: is missing, a sky has six '
                             'pictures')
        out[stem] = textures.decode(source.read(name), name).rgb
    return out


# ---- one picture of all around

def panorama(faces, width=1024):
    """Everything around on one picture: to the right as a player turns
    right, up to 90 degrees up and down."""
    height = width // 2
    a = np.radians((np.arange(width) + 0.5) / width * 360)
    e = np.radians(90 - (np.arange(height) + 0.5) / height * 180)
    a, e = np.meshgrid(a, e)
    d = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)],
                 axis=2)
    return look_up(faces, d)


def look_up(faces, d):
    """The colour of the box in some directions, seen from its middle."""
    hit = d / np.abs(d / HALF).max(axis=2, keepdims=True)
    out = np.zeros((*d.shape[:2], 3), np.uint8)
    for name, rgb in faces.items():
        a, b, _, e = CORNERS[list(FACES[name])]
        k = int(np.abs(CORNERS[list(FACES[name])].mean(axis=0) / HALF
                       ).argmax())
        on = np.abs(hit[..., k] - a[k]) < 1e-6
        rel = hit[on] - a
        u = rel @ (e - a) / ((e - a) @ (e - a))
        w = rel @ (b - a) / ((b - a) @ (b - a))
        n = rgb.shape[0] - 1
        out[on] = rgb[(w * n).round().astype(int).clip(0, n),
                      (u * n).round().astype(int).clip(0, n)]
    return out


def from_panorama(picture, size):
    """The six faces of a 2:1 picture made in any program."""
    big = np.asarray(picture.convert('RGB'), float)
    h, w = big.shape[:2]
    if w != 2 * h:
        raise AssetError('E_SKY', f'the panorama is {w}x{h}; it has to be '
                         'twice as wide as high')

    def sample(a, e):
        x, y = a / 360 * w - 0.5, ((90 - e) / 180 * h - 0.5).clip(0, h - 1)
        i, j = np.floor(x).astype(int), np.floor(y).astype(int)
        fx, fy = (x - i)[..., None], (y - j)[..., None]
        k = np.minimum(j + 1, h - 1)
        return (big[j, i % w] * (1 - fx) + big[j, (i + 1) % w] * fx) * (
            1 - fy) + (big[k, i % w] * (1 - fx)
                       + big[k, (i + 1) % w] * fx) * fy
    return render(sample, size)


def render(colour, size, sharp=3):
    """Faces from a function of (degrees around, degrees up). Small steps
    around every pixel are mixed, also over the edge of the picture, so the
    faces meet in the same colour."""
    out = {}
    steps = [(i - (sharp - 1) / 2) / sharp for i in range(sharp)]
    for name in FILES:
        total = sum(colour(*angles(directions(name, size, (x, y))))
                    for x in steps for y in steps)
        out[name] = (total / sharp ** 2).round().clip(0, 255).astype(np.uint8)
    return out


# ---- a landscape made of numbers

DRAW = {'zenith': '#4f86c6', 'horizon': '#cfe6e4', 'cloud': '#fdf8ea',
        'clouds': 0.5, 'seed': 1, 'ground': '#7ba24a',
        'ridges': [], 'sights': []}
SIGHTS = ('castle', 'village', 'windmill', 'tower')


def landscape(how):
    """A function for render(): flat colours with soft light, like the
    pictures of the game."""
    h = {**DRAW, **how}
    c = {k: paint.rgb(h[k]) for k in ('zenith', 'horizon', 'cloud', 'ground')}
    rng = np.random.default_rng(h['seed'])

    def wave(a, count, rough, low=2):
        """A line around the horizon that closes, from -1 to 1."""
        out, total = 0, 0
        for k in range(count):
            f, s = low * (k + 1) + k % 2, 1 / (k + 1) ** rough
            out = out + s * np.sin(np.radians(a) * f + phase[k])
            total += s
        return out / total
    ridges = []
    for r in h['ridges']:
        phase = rng.uniform(0, 2 * np.pi, 12)
        ridges.append((r, phase))
    puffs = [(rng.uniform(0, 360), rng.uniform(16, 46), rng.uniform(9, 20),
              rng.integers(1 << 30)) for _ in range(round(h['clouds'] * 24))]

    def colour(a, e):
        nonlocal phase
        t = (np.clip(e, 0, 70) / 70)[..., None] ** 0.7
        out = c['horizon'] * (1 - t) + c['zenith'] * t
        for at, high, wide, seed in puffs:
            out = _cloud(out, a, e, at, high, wide, seed, c['cloud'])
        for r, phase in ridges:
            top = r['height'] + r.get('rough', 2) * wave(
                a, 6, 1.2, r.get('waves', 3))
            if r.get('trees'):          # round crowns
                u = a / r['trees']
                top = top + r['trees'] * 0.55 * np.sqrt(np.clip(
                    1 - (2 * (u % 1) - 1) ** 2, 0, 1)) * (
                        0.75 + 0.25 * np.sin(np.floor(u) * 2.4))
            inside = np.clip((top - e) * 4, 0, 1)[..., None]
            base, light = paint.rgb(r['colour']), paint.rgb(
                r.get('light', r['colour']))
            near = np.clip(1 - (top - e) / r.get('band', 3), 0, 1)[..., None]
            out = out * (1 - inside) + (base + (light - base) * near) * inside
        for s in h['sights']:
            out = _sight(out, a, e, s)
        # The ground below meets the meadow of the room.
        low = np.clip((-e - 1.5) / 6, 0, 1)[..., None]
        return out * (1 - low) + c['ground'] * low
    phase = None
    return colour


def _around(a, at):
    """Degrees from a point of the horizon, -180 to 180."""
    return (a - at + 180) % 360 - 180


def _cloud(out, a, e, at, high, wide, seed, colour):
    rng = np.random.default_rng(seed)
    x = _around(a, at) * np.cos(np.radians(high))
    y = e - high
    d = np.full(a.shape, -9.0)
    for k in range(5):
        cx, r = (k - 2) * wide * 0.2, wide * rng.uniform(0.13, 0.24)
        d = np.maximum(d, r - np.hypot(x - cx, (y - r * 0.35) * 1.25))
    d = np.minimum(d, y + wide * 0.06)      # a flat bottom
    cover = np.clip(d * 1.6, 0, 1)[..., None] * 0.92
    shade = np.clip(0.55 + y / wide * 2.2, 0, 1)[..., None]
    return out * (1 - cover) + (colour * (0.84 + 0.16 * shade)) * cover


def _sight(out, a, e, s):
    """Something to recognise a direction by."""
    x = _around(a, s['at']) / s.get('size', 12)     # -0.5 to 0.5 is its width
    y = (e - s.get('foot', 0)) / s.get('size', 12)
    if not (np.abs(x) < 1).any():
        return out
    wall, roof = paint.rgb(s.get('colour', '#a9a49a')), paint.rgb(
        s.get('roof', '#b0503a'))
    dark = wall * 0.45
    edge = 0.018

    def put(inside, colour, line=True):
        nonlocal out
        if line:
            cover = np.clip((inside + edge) * 60, 0, 1)[..., None]
            out = out * (1 - cover) + dark * cover
        cover = np.clip(inside * 60, 0, 1)[..., None]
        lit = colour * np.where(x[..., None] % 0.2 < 0.1, 1.0, 0.97)
        out = out * (1 - cover) + lit * cover

    def box(cx, half, low, high):
        return np.minimum(half - np.abs(x - cx),
                          np.minimum(y - low, high - y))

    def cone(cx, half, low, high):
        t = (y - low) / (high - low)
        return np.minimum(half * (1 - t) - np.abs(x - cx),
                          np.minimum(y - low, high - y))

    def tower(cx, half, high, top=True):
        put(box(cx, half, -0.2, high), wall)
        put(box(cx - half * 0.55, half * 0.4, -0.2, high), wall * 0.84, False)
        if top:
            put(cone(cx, half * 1.45, high, high + half * 3.2), roof)
        else:
            for k in (-1, 0, 1):
                put(box(cx + k * half * 0.75, half * 0.25, high,
                        high + half * 0.5), wall)
        put(box(cx, half * 0.14, high * 0.6, high * 0.72), dark, False)
    what = s['what']
    if what == 'castle':
        put(box(0, 0.42, -0.2, 0.2), wall)
        for k in np.linspace(-0.38, 0.38, 9):
            put(box(k, 0.024, 0.2, 0.24), wall)
        put(box(0, 0.05, -0.2, 0.11), dark, False)
        for cx, half, high, top in ((-0.2, 0.06, 0.42, True),
                                    (0.16, 0.075, 0.5, True),
                                    (0.02, 0.05, 0.34, False),
                                    (-0.42, 0.07, 0.3, True),
                                    (0.42, 0.07, 0.33, True)):
            tower(cx, half, high, top)
    elif what == 'tower':
        tower(0, 0.12, 0.7)
    elif what == 'village':
        for cx, half, high in ((-0.38, 0.1, 0.12), (-0.14, 0.12, 0.16),
                               (0.12, 0.1, 0.11), (0.36, 0.11, 0.15)):
            put(box(cx, half, -0.1, high), wall)
            put(cone(cx, half * 1.25, high, high + half * 1.3), roof)
        tower(0.0, 0.05, 0.34)
    else:
        t = np.clip(y / 0.5, 0, 1)
        put(np.minimum(0.13 - 0.05 * t - np.abs(x), np.minimum(
            y + 0.1, 0.5 - y)), wall)
        put(cone(0, 0.11, 0.5, 0.64), roof)
        for turn in np.radians([20, 110, 200, 290]):
            u = x * np.cos(turn) + (y - 0.52) * np.sin(turn)
            v = -x * np.sin(turn) + (y - 0.52) * np.cos(turn)
            put(np.minimum(np.minimum(u - 0.03, 0.42 - u),
                           0.035 - np.abs(v - 0.02)), np.array(
                               [236., 226., 200.]))
    return out


# ---- does it fit

def edges():
    """The 12 edges of the box: ((face, line), (face, line)); a line is a
    function that takes the pixels of the edge out of the picture, from the
    lower corner number to the higher."""
    lines = {}
    for name, corners in FACES.items():
        for (i, j), take in (((0, 1), lambda p: p[:, 0]),
                             ((1, 2), lambda p: p[-1]),
                             ((3, 2), lambda p: p[:, -1]),
                             ((0, 3), lambda p: p[0])):
            a, b = corners[i], corners[j]
            lines.setdefault(tuple(sorted((a, b))), []).append(
                (name, take, a > b))
    return lines


def seams(faces):
    """How well neighbours fit, for all 12 edges, in steps of 255."""
    out = []
    for (name, take, turn), (other, take2, turn2) in edges().values():
        a, b = take(faces[name]).astype(int), take2(faces[other]).astype(int)
        a, b = a[::-1] if turn else a, b[::-1] if turn2 else b
        gap = np.abs(a - b).max(axis=1)
        out.append({'between': f'{name} ({side_of(name)}) and {other} '
                    f'({side_of(other)})', 'mean': round(float(gap.mean()),
                                                         1),
                    'largest': int(gap.max()), 'fits':
                    bool(gap.mean() <= MEAN and gap.max() <= LARGEST)})
    return sorted(out, key=lambda e: -e['mean'])


# ---- definitions and files

def load(path):
    d, c = read(path), Checker()
    if c.keys('definition', d, {'schema', 'version', 'id', 'name', 'note',
                                'size', 'panorama', 'faces', 'draw'},
              ('schema', 'version', 'id', 'name')):
        if d['schema'] != SCHEMA or d['version'] != VERSION:
            c.bad('schema', f'write "schema": "{SCHEMA}", "version": '
                  f'{VERSION}')
        if sum(k in d for k in ('panorama', 'faces', 'draw')) != 1:
            c.bad('definition', 'give one of "panorama", "faces", "draw"')
        if d.get('size', 128) not in (64, 128, 256):
            c.bad('size', 'is 64, 128 (as the game has it) or 256')
        if 'draw' in d and c.keys('draw', d['draw'], DRAW):
            _check_draw(c, d['draw'])
    if c.found:
        raise AssetError('E_SKY', f'{path}: ' + '\n  '.join(
            m for _, m in c.found))
    return {'note': '', 'size': 128, **d, 'folder': str(Path(path).parent)}


def _check_draw(c, h):
    good = lambda v: isinstance(v, str) and paint.COLOUR.fullmatch(v)
    for key in ('zenith', 'horizon', 'cloud', 'ground'):
        if not good(h.get(key, DRAW[key])):
            c.bad(f'draw.{key}', 'a colour such as "#88aacc"')
    c.number('draw.clouds', h.get('clouds', 0), 0, 1)
    for i, r in enumerate(h.get('ridges', [])):
        where = f'draw.ridges[{i}]'
        if c.keys(where, r, {'height', 'rough', 'waves', 'colour', 'light',
                             'band', 'trees'}, ('height', 'colour')):
            c.number(f'{where}.height', r['height'], -10, 40)
            c.number(f'{where}.waves', r.get('waves', 3), 1, 20, True)
            # Crowns have to close around the horizon.
            if 'trees' in r and (not c.number(f'{where}.trees', r['trees'],
                                              1, 20)
                                 or 360 / r['trees'] % 1):
                c.bad(f'{where}.trees', 'degrees of one crown; 360 has to be '
                      'a multiple of it')
            for key in ('colour', 'light'):
                if key in r and not good(r[key]):
                    c.bad(f'{where}.{key}', 'a colour such as "#88aacc"')
    for i, s in enumerate(h.get('sights', [])):
        where = f'draw.sights[{i}]'
        if c.keys(where, s, {'what', 'at', 'size', 'foot', 'colour', 'roof'},
                  ('what', 'at')):
            if s['what'] not in SIGHTS:
                c.bad(where, f'{s["what"]}: there are ' + ', '.join(SIGHTS))
            c.number(f'{where}.at', s['at'], 0, 360)
            c.number(f'{where}.size', s.get('size', 12), 2, 60)


def faces_of(d):
    if 'draw' in d:
        return render(landscape(d['draw']), d['size'])
    folder = Path(d['folder'])
    if 'panorama' in d:
        return from_panorama(Image.fromarray(textures.open_png(
            folder / d['panorama'])[..., :3]), d['size'])
    out = {}
    for name in FILES:
        path = folder / d['faces'] / f'{name}.png'
        if not path.is_file():
            raise AssetError('E_SKY', f'{path}: is missing, a sky has six '
                             'pictures')
        out[name] = textures.open_png(path)[..., :3]
        if out[name].shape[:2] != (d['size'],) * 2:
            raise AssetError('E_SKY', f'{path}: is not {d["size"]}x'
                             f'{d["size"]}')
    return out


def natives(faces, source):
    """{native name: bytes}, with the endings that the game has now."""
    out = {}
    for stem, rgb in faces.items():
        name = f'{stem}.JPG' if f'{stem}.JPG' in source else f'{stem}.PCX'
        # A face that nobody touched keeps the bytes of the game.
        if name in source and np.array_equal(
                textures.decode(source.read(name), name).rgb, rgb):
            out[name] = source.read(name)
            continue
        out[name], _ = textures.import_rgba(np.dstack([rgb, np.full(
            rgb.shape[:2], 255, np.uint8)]), name)
    return out


def check(d, source):
    """Native files, and how they fit after they lost colours to a PCX."""
    raws = natives(faces_of(d), source)
    faces = {n[:-4]: textures.decode(r, n).rgb for n, r in raws.items()}
    found = seams(faces)
    old = seams(current(source)) if all(
        any(f'{s}.{k}' in source for k in ('PCX', 'JPG')) for s in FILES
    ) else []
    # The sky of the game has an edge that would be refused. Who starts from
    # it may leave that as it is, not make it worse.
    before = {e['between']: e for e in old}
    for e in found:
        was = before.get(e['between'])
        if not e['fits'] and was and e['mean'] <= was['mean'] and (
                e['largest'] <= was['largest']):
            e.update(fits=True, as_in_the_game=True)
    return raws, faces, {
        'id': d['id'], 'name': d['name'], 'size': d['size'],
        'fits': all(e['fits'] for e in found), 'edges': found,
        'worst_edge_of_the_game_now': old[0] if old else None,
        'video_bytes': 6 * d['size'] ** 2 * 4,
        'files': {n: {'sha256': sha256(r), 'bytes': len(r),
                      'side': side_of(n[:-4])} for n, r in raws.items()}}


def save(faces, folder, stem):
    """Panorama and a cross of the box as PNG, and the faces to edit."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    wide = Image.fromarray(panorama(faces))
    wide.save(folder / f'{stem}-panorama.png')
    for name, rgb in faces.items():
        Image.fromarray(rgb).save(folder / f'{name}.png')
    n = max(rgb.shape[0] for rgb in faces.values())
    cross = Image.new('RGB', (n * 3 + 8, n * 2 + 44), (40, 44, 52))
    draw = ImageDraw.Draw(cross)
    for i, (name, rgb) in enumerate(faces.items()):
        x, y = i % 3 * (n + 4), i // 3 * (n + 22)
        draw.text((x + 4, y + 4), f'{name} {side_of(name)}', 'white')
        cross.paste(Image.fromarray(rgb).resize((n, n)), (x, y + 20))
    cross.save(folder / f'{stem}-faces.png')
    return {'panorama': str(folder / f'{stem}-panorama.png'),
            'faces': str(folder / f'{stem}-faces.png'),
            'to_edit': str(folder)}


def build(d, stage):
    source = stage.source()
    raws, _, report = check(d, source)
    if not report['fits']:
        worst = next(e for e in report['edges'] if not e['fits'])
        raise AssetError('E_SKY', f'{d["id"]}: {worst["between"]} differ by '
                         f'{worst["mean"]} on average and {worst["largest"]} '
                         f'at most, of 255 (allowed: {MEAN:g} and '
                         f'{LARGEST:g}); see "sky check"')
    raws = {n: r for n, r in raws.items()
            if n not in source or source.read(n) != r}
    if raws:
        stage.apply_all(raws, f'sky {d["id"]}')
    report['written'] = sorted(raws)
    report['shown_in'] = seen_from(d, source)
    return report


def rooms(source):
    """Rooms under the open sky."""
    from . import roomworld
    return [n for n in source.names() if n.endswith('.SRF')
            and roomworld.context(source, n)['outside']]


def seen_from(d, source):
    """The sky stands still while a room is turned: where its sights are for
    somebody in the room, in degrees from its +x towards its +y."""
    from . import roomworld
    out = {}
    for name in rooms(source):
        turn = roomworld.context(source, name)['rotation'] * 360 / 65536
        out[name] = {'turned_by': round(turn, 1), 'sights': {
            f'{s["what"]} at {s["at"]}': round((s['at'] - turn) % 360)
            for s in d.get('draw', {}).get('sights', [])}}
    return out


# ---- in the engine

def views(eye, count=8, pitch=8):
    """Cameras all around, a little up."""
    out = {}
    for i in range(count):
        a, p = np.radians(360 * i / count), np.radians(pitch)
        out[f'turn{round(360 * i / count):03}'] = (eye, (
            eye[0] + 40 * np.cos(a) * np.cos(p),
            eye[1] + 40 * np.sin(a) * np.cos(p), eye[2] + 40 * np.sin(p)))
    return out


def preview(program, sources, folder, room, eye=(17, 12, 14), size=320):
    """The horizon all around as the engine shows it, before and after."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    rows = []
    for label, source in sources.items():
        looks = views(eye)
        looks['up'] = (eye, (eye[0] + 8, eye[1], eye[2] + 40))
        stem = (folder / f'sky-{label}').resolve()
        native.run(program, source.path, room_preview.orders(
            source, room, stem, looks, ticks=1), (size, size * 3 // 4))
        for kind in ('state', 'map'):
            Path(f'{stem}.{kind}').unlink()
        row = []
        for look in looks:
            path = Path(f'{stem}-{look}.png')
            native.picture(f'{stem}-{look}').convert('RGB').save(path)
            row.append(path)
        rows.append(row)
    from . import preview as pictures
    sheet = folder / 'sky-engine.png'
    pictures.sheet(rows, sheet, list(sources))
    for row in rows:
        for path in row:
            path.unlink()
    return str(sheet)


def with_sky(source, raws):
    return patch.Overlay(source, raws)


def export(source, folder):
    faces = current(source)
    out = save(faces, flow.out_folder(folder, source), 'sky')
    size = next(iter(faces.values())).shape[0]
    path = Path(folder) / 'sky.json'
    path.write_text(json.dumps({
        'schema': SCHEMA, 'version': VERSION, 'id': 'mysky', 'name':
        'The sky of the game, to change', 'size': size, 'faces': '.'},
        indent=1) + '\n', encoding='utf-8')
    return {**out, 'definition': str(path), 'edges': seams(faces),
            'shown_in': rooms(source)}


def open_with(source, raws, folder):
    """An archive with other pictures, for a look."""
    path = Path(folder) / 'datafile.sdf'
    sdf.write_archive(with_sky(source, raws), path)
    return sdf.open_source(path)
