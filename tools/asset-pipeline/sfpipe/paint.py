"""Small cartoon pictures made by numbers: marks for effects, and tiles.

The same recipe gives the same pixels on every computer. Shapes are drawn
large and made small again, with a flat colour, a lighter part and a dark
line around, like the pictures of the game. Tiles fit to themselves on all
four sides.
"""
import re

import numpy as np

from . import textures
from .errors import AssetError

SHARP = 4                       # pixels drawn for one pixel of the result
FIELDS = ('size', 'colour', 'light', 'line', 'thick', 'seed')
COLOUR = re.compile('#[0-9a-fA-F]{6}')
SHAPES = ('ring', 'glow', 'star', 'puff', 'cross', 'leaf', 'spark', 'shard',
          'burst', 'rune')
TILES = ('cobbles', 'planks', 'bricks')
LINES = ('trees', 'hills')       # repeat to the sides, cut out above


def rgb(text):
    return np.array(list(bytes.fromhex(text.lstrip('#'))), float)


def problems(how):
    out = []
    if how['draw'] not in SHAPES + TILES + LINES:
        out.append(f'"draw": {how["draw"]!r}; there are '
                   + ', '.join(SHAPES + TILES + LINES))
    if how.get('size', 32) not in textures.SIZES:
        out.append('"size" is one of ' + ', '.join(map(str, textures.SIZES)))
    for key in ('colour', 'light', 'line'):
        if key in how and not (isinstance(how[key], str)
                               and COLOUR.fullmatch(how[key])):
            out.append(f'"{key}" is a colour such as "#ffcc44"')
    if not 0 <= how.get('thick', 0.1) <= 0.5:
        out.append('"thick" is a part of the size, from 0 to 0.5')
    if not isinstance(how.get('seed', 0), int) or how.get('seed', 0) < 0:
        out.append('"seed" is a whole number')
    return out


def _plane(size):
    c = (np.arange(size * SHARP) + 0.5) / (size * SHARP) * 2 - 1
    x, y = np.meshgrid(c, -c)
    return x, y, np.hypot(x, y), np.arctan2(y, x)


def _shape(name, size, thick, seed):
    """(distance to the edge, in half pictures; positive inside), light."""
    x, y, r, a = _plane(size)
    light = np.clip(0.5 + (y - x) * 0.6, 0, 1)
    if name == 'ring':
        middle = 0.9 - thick
        return thick - np.abs(r - middle), light
    if name == 'glow':
        return 0.95 - r, np.clip(1 - r, 0, 1) ** 1.5
    if name in ('star', 'spark', 'burst'):
        points, deep = {'star': (5, 0.45), 'spark': (4, 0.14),
                        'burst': (9, 0.62)}[name]
        turn = (a - np.pi / 2) % (2 * np.pi / points) / (np.pi / points)
        turn = np.where(turn > 1, 2 - turn, turn)       # 0 tip, 1 notch
        half = np.pi / points
        # The straight side between a tip and a notch.
        px, py = np.cos(turn * half) * r, np.sin(turn * half) * r
        nx, ny = deep * 0.92 * np.cos(half), deep * 0.92 * np.sin(half)
        dx, dy = nx - 0.92, ny
        side = ((px - 0.92) * dy - py * dx) / np.hypot(dx, dy)
        return -side, np.clip(1.2 - r * 1.3, 0, 1)
    if name == 'puff':
        rng = np.random.default_rng(seed)
        at = np.linspace(0, 2 * np.pi, 7)[:-1] + rng.uniform(-.2, .2, 6)
        size_ = rng.uniform(0.34, 0.46, 6)
        d = 0.55 - r
        for t, s in zip(at, size_):
            d = np.maximum(d, s - np.hypot(x - np.cos(t) * 0.45,
                                           y - np.sin(t) * 0.45))
        return d, light
    if name == 'cross':
        wide = 0.16 + thick
        return np.maximum(np.minimum(wide - np.abs(x), 0.88 - np.abs(y)),
                          np.minimum(wide - np.abs(y), 0.88 - np.abs(x))), \
            light
    if name == 'leaf':
        u, v = (x + y) / 2 ** .5, (y - x) / 2 ** .5
        return 0.5 * (1 - u ** 2 / 0.85) - np.abs(v), np.where(
            np.abs(v) < 0.07, 0, np.where(v > 0, 0.9, 0.35))
    if name == 'shard':
        return np.minimum(0.9 - np.abs(y) - np.abs(x) * 1.9, 1), \
            np.where(x < 0, 0.9, 0.2)
    # rune: a ring with a diamond and four marks
    ring = thick / 2 - np.abs(r - 0.86)
    inner = thick / 2 - np.abs(np.abs(x) + np.abs(y) - 0.7) / 2 ** .5
    dots = 0.11 - np.hypot(np.abs(np.abs(x) - 0.5), np.abs(np.abs(y) - 0.5))
    return np.maximum(np.maximum(ring, inner), dots), light


def _down(big, size):
    return big.reshape(size, SHARP, size, SHARP, -1).mean(axis=(1, 3))


def shape(how, stem):
    """RGBA of one mark, as its name wants it: cut out for '=' and '-', on
    black for everything that shines."""
    size = how.get('size', 32)
    base = rgb(how.get('colour', '#ffffff'))
    bright = rgb(how['light']) if 'light' in how else \
        base + (255 - base) * 0.6
    d, light = _shape(how['draw'], size, how.get('thick', 0.1),
                      how.get('seed', 0))
    colour = base + (bright - base) * light[..., None]
    if textures.is_keyed(stem):
        edge = 2.6 / size if size > 16 else 3.2 / size
        if 'line' in how:
            colour = np.where(d[..., None] < edge, rgb(how['line']), colour)
        solid = _down((d > 0)[..., None].astype(float), size)[..., 0] > 0.5
        weight = (d > 0)[..., None] + 1e-6
        paint = _down(colour * weight, size) / _down(weight, size)
        out = np.dstack([paint, np.where(solid, 255, 0)])
        if solid[0].any() or solid[:, 0].any():
            out[0, :, 3] = out[:, 0, 3] = 0
    else:
        soft = np.clip(d * (1 if how['draw'] == 'glow' else size / 3), 0, 1)
        if how['draw'] == 'glow':
            soft = soft ** 1.4
        out = _down(colour * soft[..., None], size)
        out = np.dstack([out, np.full(out.shape[:2], 255.)])
    return out.round().clip(0, 255).astype(np.uint8)


def _wrap(a, b):
    """Distance on a ring of length 1."""
    d = np.abs(a - b) % 1
    return np.minimum(d, 1 - d)


def _grain(size, seed, cells):
    """Smooth noise from -1 to 1 that fits to itself."""
    rng = np.random.default_rng(seed)
    grid = rng.uniform(-1, 1, (cells, cells))
    at = np.arange(size) / size * cells
    i, f = at.astype(int), at % 1
    f = f * f * (3 - 2 * f)
    j = (i + 1) % cells
    top = grid[np.ix_(i, i)] * (1 - f) + grid[np.ix_(i, j)] * f
    low = grid[np.ix_(j, i)] * (1 - f) + grid[np.ix_(j, j)] * f
    return top * (1 - f[:, None]) + low * f[:, None]


def tile(how):
    """RGBA of a floor or wall that repeats without a seam."""
    size, seed = how.get('size', 64), how.get('seed', 0)
    big = size * SHARP
    base, line = rgb(how.get('colour', '#9a9488')), rgb(
        how.get('line', '#4a463e'))
    bright = rgb(how['light']) if 'light' in how else base * 1.25
    rng = np.random.default_rng(seed)
    x, y = np.meshgrid(*[(np.arange(big) + 0.5) / big] * 2)
    gap = how.get('thick', 0.1) / 8
    if how['draw'] == 'cobbles':
        n = 5
        spots = np.array([((i + 0.5 * (j % 2) + 0.25
                            + rng.uniform(-.18, .18)) / n,
                           (j + 0.5 + rng.uniform(-.18, .18)) / (n + 1))
                          for j in range(n + 1) for i in range(n)])
        far = np.stack([np.hypot(_wrap(x, p), _wrap(y, q))
                        for p, q in spots])
        order = np.sort(far, axis=0)[:2]
        which = far.argmin(axis=0)
        inside = (order[1] - order[0]) / 2
        lift = np.clip(1.15 - order[0] * n * 1.5, 0, 1)
    else:
        rows, long = (4, 1) if how['draw'] == 'planks' else (4, 2)
        row = np.floor(y * rows).astype(int)
        shift = rng.uniform(0, 1, rows)[row] if how['draw'] == 'planks' \
            else (row % 2) / (2 * long)
        u = (x + shift) % 1 * long
        which = row * long + np.floor(u).astype(int)
        inside = np.minimum(np.minimum(y * rows % 1, 1 - y * rows % 1)
                            / rows, np.minimum(u % 1, 1 - u % 1) / long)
        lift = np.where(y * rows % 1 < 0.3, 0.9, 0.35)
        if how['draw'] == 'planks':
            grain = np.sin((y * 9 + _grain(big, seed + 1, 4) * 0.25) * 2
                           * np.pi * 2)
            lift = lift * 0.6 + 0.2 * (grain > 0.75)
    tone = rng.uniform(0.86, 1.08, which.max() + 1)[which]
    colour = (base + (bright - base) * lift[..., None]) * tone[..., None]
    colour *= 1 + 0.05 * _grain(big, seed + 2, 8)[..., None]
    colour = np.where((inside < gap)[..., None], line, colour)
    out = _down(colour, size)
    return np.dstack([out, np.full((size, size), 255.)]).round().clip(
        0, 255).astype(np.uint8)


def horizon(how):
    """RGBA of a row of trees or hills, four times as wide as high."""
    high, seed = how.get('size', 64), how.get('seed', 0)
    h, w = high * SHARP, high * SHARP * 4
    base = rgb(how.get('colour', '#4f8440'))
    bright = rgb(how['light']) if 'light' in how else base * 1.35
    line = rgb(how.get('line', '#24421c'))
    x, y = np.meshgrid((np.arange(w) + 0.5) / h, 1 - (np.arange(h) + 0.5) / h)
    rng = np.random.default_rng(seed)
    if how['draw'] == 'hills':
        top = 0.45 + sum(0.22 / k * np.sin(x * np.pi / 2 * k + rng.uniform(
            0, 6.28)) for k in (1, 2, 3))
        d = top - y
        light = np.clip(1 - d * 3, 0, 1)
    else:
        d, light = 0.16 - y, np.zeros_like(x)
        for i, at in enumerate(rng.permutation(14)):
            cx = (at + rng.uniform(-.2, .2)) * 4 / 14
            r = rng.uniform(0.17, 0.25)
            cy = rng.uniform(0.38, 0.92 - r)
            away = np.hypot((x - cx + 2) % 4 - 2, y - cy)
            trunk = np.minimum(0.03 - np.abs((x - cx + 2) % 4 - 2), cy - y)
            crown = r - away
            inside = crown > 0
            tone = np.clip(0.5 + (y - cy) / r * 0.6 - ((
                x - cx + 2) % 4 - 2) / r * 0.3, 0, 1)
            light = np.where(inside, np.where(crown < 0.02, -1, tone), light)
            d = np.maximum(d, np.maximum(crown, trunk))
    colour = base * 0.8 + (bright - base * 0.8) * light.clip(0, 1)[..., None]
    colour = np.where(((d < 0.02) | (light < 0))[..., None], line, colour)
    solid = (d > 0)[..., None].astype(float)

    def small(a):
        return a.reshape(high, SHARP, high * 4, SHARP, -1).mean(axis=(1, 3))
    part = small(solid)
    paint = small(colour * solid) / np.maximum(part, 1e-6)
    return np.dstack([paint, np.where(part[..., 0] > 0.5, 255, 0)]
                     ).round().clip(0, 255).astype(np.uint8)


def draw(how, name):
    """(native bytes, report) of a recipe with "draw"."""
    for text in problems(how):
        raise AssetError('E_TEXTURE', f'{name}: {text}')
    stem = name.rsplit('.', 1)[0]
    if how['draw'] in TILES:
        if textures.is_keyed(stem):
            raise AssetError('E_TEXTURE', f'{name}: a tile covers everything, '
                             'its name cannot start with "=" or "-"')
        return textures.import_rgba(tile(how), name)
    if how['draw'] in LINES:
        if not textures.is_keyed(stem):
            raise AssetError('E_TEXTURE', f'{name}: {how["draw"]} are cut out '
                             'above; the name has to start with "="')
        if how.get('size', 64) > 128:
            raise AssetError('E_TEXTURE', f'{name}: "size" is the height, at '
                             'most 128; the picture is four times as wide')
        return textures.import_rgba(horizon(how), name)
    return textures.import_rgba(shape(how, stem), name)
