"""Native textures (.PCX and .JPG) to PNG and back.

The PNG is the editable picture: full colour, with alpha 0 where the engine
cuts the colour key out. The engine itself decides transparency from the file
NAME and from the top left pixel (source/display.c, display_load_texture):

  '=' or '-'  every pixel close to the top left colour disappears; '=' also
              softens the edge of what stays
  LITE MPLITE alpha is the brightest channel, black is invisible
  SHAD MPSHAD alpha is the darkness, white is invisible
  '+' HITE    never drawn (data for the engine)

`engine_view` repeats these rules, so a PNG can be compared with what the
graphics card receives.
"""
import io
from dataclasses import dataclass, field

import numpy as np
from PIL import Image

from .errors import AssetError
from .sdf import check_name, sha256

SIZES = (8, 16, 32, 64, 128, 256, 512)
KEY_TOLERANCE = 64              # ALPHA_TOLERANCE, sum of the three channels
KEY_BLUR = 75                   # ALPHA_BLUR
HEADER = 128
PALETTE = 769                   # marker byte and 256 colours
JPEG_QUALITY = 95
# Largest accepted average error of a re-encoded JPG, in levels of 0..255.
JPEG_MEAN_ERROR = 4.0
NEIGHBOURS = [(-1, -1, KEY_BLUR // 2), (0, -1, KEY_BLUR), (1, -1, KEY_BLUR // 2),
              (-1, 0, KEY_BLUR), (1, 0, KEY_BLUR),
              (-1, 1, KEY_BLUR // 2), (0, 1, KEY_BLUR), (1, 1, KEY_BLUR // 2)]


def alpha_rule(stem):
    """How the engine gets the transparency of a texture with this name."""
    if stem.startswith('+') or stem.startswith('HITE'):
        return 'not_drawn'
    if stem[:1] == '=':
        return 'key_soft'
    if stem[:1] == '-':
        return 'key_hard'
    if stem.startswith(('SHAD', 'MPSHAD')):
        return 'shadow'
    if stem.startswith(('LITE', 'MPLITE')):
        return 'light'
    return 'opaque'


def is_keyed(stem):
    return alpha_rule(stem) in ('key_soft', 'key_hard')


@dataclass
class Texture:
    name: str                       # with extension, e.g. '=ISWORD.PCX'
    rgb: np.ndarray                 # (h, w, 3) uint8, as the engine decodes it
    indices: np.ndarray = None      # (h, w) uint8, PCX only
    palette: np.ndarray = None      # (256, 3) uint8, PCX only
    raw: bytes = field(default=b'', repr=False)

    @property
    def stem(self):
        return self.name.rsplit('.', 1)[0]

    @property
    def size(self):
        return self.rgb.shape[1], self.rgb.shape[0]


def check_size(width, height, name):
    if width not in SIZES or height not in SIZES:
        raise AssetError('E_TEXTURE', f'{name}: {width}x{height}; each side '
                         'must be 8, 16, 32, 64, 128, 256 or 512')


def decode(raw, name):
    if name.endswith('.PCX'):
        tex = _decode_pcx(raw, name)
    elif name.endswith('.JPG'):
        tex = _decode_jpg(raw, name)
    else:
        raise AssetError('E_UNSUPPORTED', f'{name}: not a texture')
    check_size(*tex.size, name)
    return tex


def _decode_pcx(raw, name):
    if len(raw) < HEADER + PALETTE:
        raise AssetError('E_TRUNCATED', f'{name}: {len(raw)} bytes is too '
                         'short for a PCX')
    if raw[1] != 5 or raw[3] != 8 or raw[65] != 1 or raw[-PALETTE] != 12:
        raise AssetError('E_TEXTURE', f'{name}: only PCX version 5 with one '
                         '8 bit plane and a 256 colour palette is accepted')
    word = lambda at: int.from_bytes(raw[at:at + 2], 'little')
    width, height, stride = word(8) + 1, word(10) + 1, word(66)
    check_size(width, height, name)
    if stride < width:
        raise AssetError('E_TEXTURE', f'{name}: line of {stride} bytes for '
                         f'{width} pixels')
    pixels, at, end = bytearray(), HEADER, len(raw) - PALETTE
    # A run belongs to one line only, exactly like the loop of the engine.
    for _ in range(height):
        line = bytearray()
        while len(line) < stride:
            if at >= end:
                raise AssetError('E_TRUNCATED', f'{name}: picture data ends '
                                 'too early')
            value, count = raw[at], 1
            at += 1
            if value >= 0xC0:
                count, value = value & 0x3F, raw[at]
                at += 1
            line += bytes([value]) * count
        pixels += line[:width]
    indices = np.frombuffer(bytes(pixels), np.uint8).reshape(height, width)
    palette = np.frombuffer(raw[1 - PALETTE:], np.uint8).reshape(256, 3)
    return Texture(name, palette[indices], indices, palette, bytes(raw))


def _decode_jpg(raw, name):
    try:
        with Image.open(io.BytesIO(raw)) as im:
            if im.format != 'JPEG' or im.mode not in ('RGB', 'L'):
                raise AssetError('E_TEXTURE', f'{name}: {im.format} {im.mode}, '
                                 'only RGB or grey JPEG is accepted')
            rgb = np.array(im.convert('RGB'))
    except OSError as e:
        raise AssetError('E_TRUNCATED', f'{name}: {e}') from e
    return Texture(name, rgb, raw=bytes(raw))


def key_mask(rgb):
    """True where the engine's colour key removes the pixel."""
    diff = np.abs(rgb.astype(int) - rgb[0, 0].astype(int)).sum(axis=2)
    return diff < KEY_TOLERANCE


def edit_view(tex):
    """RGBA to edit. Hidden pixels keep their colour under alpha 0."""
    alpha = np.full(tex.rgb.shape[:2], 255, np.uint8)
    if is_keyed(tex.stem):
        alpha[key_mask(tex.rgb)] = 0
    return np.dstack([tex.rgb, alpha])


def engine_view(tex):
    """RGBA that the engine sends to the graphics card.

    Alpha is exact. The colour of invisible pixels in '=' files, which only
    matters for filtering, takes the brightest visible neighbour.
    """
    rule, rgb = alpha_rule(tex.stem), tex.rgb.astype(int)
    alpha = np.full(rgb.shape[:2], 255)
    if rule == 'light':
        alpha = rgb.max(axis=2)
        rgb = np.where(alpha[..., None] > 0,
                       rgb * 255 // np.maximum(alpha, 1)[..., None], rgb)
    elif rule == 'shadow':
        alpha = np.maximum(250 - rgb.sum(axis=2) // 3, 0)
        rgb = np.zeros_like(rgb)
    elif rule in ('key_soft', 'key_hard'):
        hidden = key_mask(tex.rgb)
        rgb[hidden] = 0
        if rule == 'key_soft':
            around = np.pad(hidden, 1)
            for x, y, amount in NEIGHBOURS:
                near = around[1 + y:1 + y + hidden.shape[0],
                              1 + x:1 + x + hidden.shape[1]]
                alpha = np.where(near & (alpha > amount), alpha - amount, alpha)
            shifted = np.pad(rgb, ((1, 1), (1, 1), (0, 0)))
            best = rgb
            for part in (shifted[1:-1, :-2], shifted[1:-1, 2:],
                         shifted[:-2, 1:-1], shifted[2:, 1:-1]):
                better = (part > best).all(axis=2) & hidden
                best = np.where(better[..., None], part, best)
            rgb = best
        alpha = np.where(hidden, 0, alpha)
    return np.dstack([rgb, alpha]).astype(np.uint8)


def metadata(tex):
    """What the PNG cannot say. Needed to import the picture back."""
    info = {'schema': 'sfpipe-texture', 'version': 1, 'name': tex.name,
            'sha256': sha256(tex.raw), 'bytes': len(tex.raw),
            'width': tex.size[0], 'height': tex.size[1],
            'alpha_rule': alpha_rule(tex.stem),
            'key_colour': tex.rgb[0, 0].tolist() if is_keyed(tex.stem)
            else None,
            'format': 'PCX, 8 bit palette' if tex.palette is not None
            else 'JPEG'}
    if tex.palette is not None:
        info['colours_used'] = int(len(np.unique(tex.indices)))
        info['palette'] = [bytes(c).hex() for c in tex.palette]
    return info


def encode_pcx(indices, palette, template=None):
    """Write a PCX. The header comes from `template` when sizes agree."""
    height, width = indices.shape
    head = bytearray(template[:HEADER]) if template else bytearray(HEADER)
    if not template:
        head[0], head[1], head[2], head[3], head[65], head[68] = 10, 5, 1, 8, 1, 1
        head[12:14] = head[14:16] = (72).to_bytes(2, 'little')
    head[4:8] = bytes(4)
    head[8:10] = (width - 1).to_bytes(2, 'little')
    head[10:12] = (height - 1).to_bytes(2, 'little')
    head[66:68] = width.to_bytes(2, 'little')
    out = [bytes(head)]
    for line in indices:
        cuts = np.flatnonzero(np.diff(line)) + 1
        starts = np.concatenate([[0], cuts])
        for start, end in zip(starts, np.append(cuts, width)):
            value, left = int(line[start]), int(end - start)
            while left:
                count = min(left, 63)
                if count > 1 or value >= 0xC0:
                    out.append(bytes([0xC0 | count]))
                out.append(bytes([value]))
                left -= count
    return b''.join(out) + b'\x0c' + palette.astype(np.uint8).tobytes()


def _away_from_key(rgb, solid, key):
    """Move solid colours out of the range that the engine would erase."""
    diff = rgb.astype(int) - key
    near = solid & (np.abs(diff).sum(axis=2) < KEY_TOLERANCE)
    out = rgb.astype(int).copy()
    while True:
        todo = solid & (np.abs(out - key).sum(axis=2) < KEY_TOLERANCE + 2)
        todo &= near
        if not todo.any():
            break
        # Each step moves away from the key, or towards the far end when the
        # channel is already at its limit.
        side = np.where(diff > 0, 1, np.where(diff < 0, -1,
                                              np.where(key > 127, -1, 1)))
        out = np.where(todo[..., None], np.clip(out + side * 4, 0, 255), out)
        stuck = np.clip(key + side * 255, 0, 255) == key
        if stuck.all(axis=2)[todo].any():       # cannot happen for 8 bit keys
            raise AssetError('E_TEXTURE', 'colour too close to the key')
    return out.astype(np.uint8), int(near.sum())


def _to_palette(rgb, solid, palette, original, key_index):
    """Indices for each pixel; keeps the palette when every colour is in it."""
    flat = rgb.reshape(-1, 3).astype(np.uint32)
    codes = flat[:, 0] << 16 | flat[:, 1] << 8 | flat[:, 2]
    table = palette.astype(np.uint32)
    known = table[:, 0] << 16 | table[:, 1] << 8 | table[:, 2]
    visible = solid.reshape(-1)
    if np.isin(codes[visible], known).all():
        order = np.argsort(known, kind='stable')
        found = order[np.clip(np.searchsorted(known[order], codes), 0, 255)]
        indices = found.astype(np.uint8)
        if original is not None and original.size == indices.size:
            same = known[original.reshape(-1)] == codes
            indices = np.where(same, original.reshape(-1), indices)
        changed = False
    else:
        # New colours: a fresh palette, with entry 0 for the key.
        room = 256 if key_index is None else 255
        unique, inverse = np.unique(codes[visible], return_inverse=True)
        if len(unique) > room:
            strip = Image.fromarray(rgb[solid].reshape(1, -1, 3))
            small = strip.quantize(room, Image.Quantize.MEDIANCUT,
                                   dither=Image.Dither.NONE)
            got = np.array(small.getpalette()[:room * 3], np.uint8)
            colours = got.reshape(-1, 3)
            inverse = np.array(small).reshape(-1)
        else:
            colours = np.stack([unique >> 16, unique >> 8 & 255, unique & 255],
                               axis=1).astype(np.uint8)
        first = 0 if key_index is None else 1
        fresh = np.zeros((256, 3), np.uint8)
        fresh[first:first + len(colours)] = colours
        if key_index is not None:
            fresh[0] = palette[key_index]
            key_index = 0
        palette = fresh
        indices = np.zeros(len(codes), np.uint8)
        indices[visible] = inverse + first
        changed = True
    if key_index is not None:
        hidden = ~visible
        if original is not None and not changed:
            stay = original.reshape(-1)
            keyed = key_mask(palette[stay].reshape(rgb.shape)).reshape(-1)
            indices = np.where(hidden, np.where(keyed, stay, key_index),
                               indices)
        else:
            indices = np.where(hidden, key_index, indices)
    return indices.reshape(solid.shape).astype(np.uint8), palette, changed


def open_png(path):
    try:
        with Image.open(path) as im:
            if im.format != 'PNG':
                raise AssetError('E_TEXTURE', f'{path}: not a PNG')
            return np.array(im.convert('RGBA'))
    except OSError as e:
        raise AssetError('E_TEXTURE', f'{path}: {e}') from e


def import_rgba(rgba, name, original=None, resize=False,
                keep_original_bytes=False, quality=JPEG_QUALITY):
    """Native file for an edited picture, and a report of what happened.

    `original` is the Texture being replaced, or None for a new asset. By
    default the picture is always encoded again, so the result shows the real
    conversion; keep_original_bytes returns the old file when no pixel changed.
    """
    check_name(name)
    height, width = rgba.shape[:2]
    check_size(width, height, name)
    report = {'name': name, 'width': width, 'height': height, 'warnings': []}
    if original is not None and original.size != (width, height):
        if not resize:
            raise AssetError('E_TEXTURE', f'{name}: the original has '
                             f'{original.size[0]}x{original.size[1]}, the PNG '
                             f'{width}x{height}; use --allow-resize if the '
                             'model and interface accept another size')
        report['warnings'].append(f'size changed from {original.size}')
    before = edit_view(original) if original is not None else None
    same = before is not None and before.shape == rgba.shape and \
        np.array_equal(before[..., 3] > 127, rgba[..., 3] > 127) and \
        np.array_equal(before[before[..., 3] > 127],
                       rgba[before[..., 3] > 127])
    report['pixels_changed'] = None if before is None or \
        before.shape != rgba.shape else int((before != rgba).any(axis=2).sum())
    if same and keep_original_bytes:
        report['method'] = 'original bytes kept, no pixel changed'
        return original.raw, report
    stem = name.rsplit('.', 1)[0]
    rgb, solid, keyed = rgba[..., :3].copy(), rgba[..., 3] > 127, is_keyed(stem)
    soft = ((rgba[..., 3] > 0) & (rgba[..., 3] < 255)).sum()
    key = None
    if keyed:
        if solid[0, 0]:
            raise AssetError('E_TEXTURE', f'{name}: the top left pixel must be '
                             'transparent, the engine reads its colour as the '
                             'transparent one')
        key = original.rgb[0, 0].astype(int) if original is not None \
            else np.array([255, 0, 255])
        rgb, moved = _away_from_key(rgb, solid, key)
        if moved:
            report['warnings'].append(
                f'{moved} solid pixels were too close to the transparent '
                f'colour {key.tolist()} and moved a little')
        if soft:
            report['warnings'].append(
                f'{int(soft)} half transparent pixels became solid or hidden; '
                'the engine makes its own soft edge')
    elif (rgba[..., 3] < 255).any():
        raise AssetError('E_TEXTURE', f'{name}: has transparent pixels, but '
                         'only names that start with "=" or "-" can be cut '
                         'out; save it without transparency')
    if name.endswith('.PCX'):
        if original is not None and original.palette is not None:
            palette = original.palette
            old = original.indices if original.size == (width, height) else None
            key_index = int(original.indices[0, 0]) if keyed else None
            template = original.raw
        else:
            palette, old, template = np.zeros((256, 3), np.uint8), None, None
            key_index = 0 if keyed else None
            if keyed:
                palette[0] = key
        indices, palette, changed = _to_palette(rgb, solid, palette, old,
                                                key_index)
        raw = encode_pcx(indices, palette, template)
        report['method'] = 'PCX encoded, ' + \
            ('new palette' if changed else 'original palette')
    elif name.endswith('.JPG'):
        if keyed:
            if original is not None:
                # Hidden pixels keep their picture where they were hidden.
                was = ~solid if before.shape != rgba.shape else \
                    ~solid & (before[..., 3] > 127)
                rgb[was] = key
            else:
                rgb[~solid] = key
        out = io.BytesIO()
        Image.fromarray(rgb).save(out, 'JPEG', quality=quality, subsampling=0)
        raw = out.getvalue()
        report['method'] = f'JPEG encoded, quality {quality}, 4:4:4'
    else:
        raise AssetError('E_UNSUPPORTED', f'{name}: only .PCX and .JPG')
    result = decode(raw, name)
    _measure(result, rgb, solid, keyed, report)
    return raw, report


def _measure(result, rgb, solid, keyed, report):
    """Compare what the engine will decode with the picture that was given."""
    shown = result.rgb[solid].astype(int)
    error = np.abs(shown - rgb[solid].astype(int))
    report['mean_error'] = round(float(error.mean()), 3) if len(error) else 0.0
    report['max_error'] = int(error.max()) if len(error) else 0
    if keyed:
        wrong = int((key_mask(result.rgb) == solid).sum())
        report['alpha_pixels_wrong'] = wrong
        if wrong:
            text = f'{wrong} pixels change between solid and transparent'
            if result.name.endswith('.PCX') or wrong > solid.size * 0.01:
                raise AssetError('E_TEXTURE', f'{result.name}: {text}')
            report['warnings'].append(text + ' because of JPEG compression')
    if result.name.endswith('.JPG') and report['mean_error'] > JPEG_MEAN_ERROR:
        raise AssetError('E_TEXTURE', f'{result.name}: JPEG error '
                         f'{report["mean_error"]} is above {JPEG_MEAN_ERROR}')


def compare(a, b):
    """Difference between two textures, as the engine decodes them."""
    if a.size != b.size:
        return {'size': [a.size, b.size], 'same': False}
    error = np.abs(a.rgb.astype(int) - b.rgb.astype(int))
    alpha = np.abs(engine_view(a)[..., 3].astype(int)
                   - engine_view(b)[..., 3].astype(int))
    return {'size': list(a.size), 'same': not error.any(),
            'pixels': int(error.any(axis=2).sum()),
            'mean_error': round(float(error.mean()), 3),
            'max_error': int(error.max()),
            'alpha_pixels': int((alpha > 0).sum())}
