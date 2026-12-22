"""Pictures and posed vertices from the game's own renderer.

native/build.py makes `sfpreview`, a copy of the game that carries out a list
of orders and leaves. It needs an X display; xvfb-run is used when there is
none. The player's saves are out of reach: HOME is an empty folder.
"""
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from .assembly import PARTS
from .errors import AssetError

ITEM_FIRST, ITEM_HIGH = 224, 616      # see KZ_ITEM_HIGH in the game
SMOOTH = 2          # pictures are drawn this much larger, then reduced
VIEWS = {'front': (0, 8), 'side': (90, 8), 'back': (180, 8), '3-4': (35, 18)}


def bare(name):
    return name.rsplit('.', 1)[0].upper() if name else '-'


def scene_of_pieces(pieces, frames=(0, 0, 0, 0, 0)):
    orders = ['clear']
    for piece in pieces:
        names = [bare(piece['model'])] + [bare(t) for t in piece['textures']]
        orders.append('slot {} {} {}'.format(
            PARTS.index(piece['part']), ' '.join(names), piece['colour']))
    return orders + [frame_order(frames)]


def frame_order(frames):
    return 'frames ' + ' '.join(str(int(f)) for f in frames)


def scene_of_script(world, script, **values):
    """Same arguments as assembly.character, but the game runs the script."""
    orders = ['clear']
    for name, value in {'team': 1, **values}.items():
        if name.startswith('byte_'):
            orders.append(f'byte {name[5:]} {int(value)}')
            continue
        key = name.rstrip('_').upper()
        if key not in world.offsets:
            raise AssetError('E_MISSING', f'{name}: not a property of a '
                             'character')
        at, kind = world.offsets[key], world.kinds[key]
        size = {'B': 1, 'E': 1, 'W': 2, 'I': 4}.get(kind)
        if kind == 'E' and value > 255:     # items above 255 keep their high byte apart
            orders.append(f'byte {ITEM_HIGH + at - ITEM_FIRST} '
                          f'{int(value) >> 8}')
        if size is None:
            raise AssetError('E_UNSUPPORTED', f'{name}: kind {kind}')
        raw = int(value).to_bytes(4, 'little')
        orders += [f'byte {at + i} {raw[i]}' for i in range(size)]
    return orders + [f'setup {bare(script)}']


def run(preview, archive, orders, size=(320, 320), timeout=600):
    """Carry out orders on an archive; the paths in them must be absolute."""
    preview, archive = Path(preview).resolve(), Path(archive).resolve()
    if not preview.is_file():
        raise AssetError('E_TOOL', f'{preview}: not found, run '
                         'native/build.py first')
    if any(c.isspace() for c in str(tempfile.gettempdir())):
        raise AssetError('E_TOOL', 'the temporary folder has a space')
    with tempfile.TemporaryDirectory(prefix='sfpipe-') as folder:
        folder = Path(folder)
        (folder / 'home').mkdir()
        (folder / 'datafile.sdf').symlink_to(archive)
        (folder / 'job').write_text('\n'.join(
            [f'size {size[0] * SMOOTH} {size[1] * SMOOTH}', *orders]) + '\n')
        command = [str(preview)]
        if not os.environ.get('DISPLAY'):
            if not shutil.which('xvfb-run'):
                raise AssetError('E_TOOL', 'no display, and xvfb-run is not '
                                 'installed')
            command = ['xvfb-run', '-a', '-s',
                       '-screen 0 2048x2048x24'] + command
        done = subprocess.run(
            command, cwd=folder, capture_output=True, timeout=timeout,
            text=True, errors='replace',
            env={**os.environ, 'HOME': str(folder / 'home'),
                 'SFPIPE_JOB': str(folder / 'job'), 'SDL_AUDIODRIVER':
                 'dummy', 'LIBGL_ALWAYS_SOFTWARE': '1'})
    log = done.stderr + done.stdout
    problem = re.search(r'SFPIPE ERROR (.*)', log)
    if problem:
        raise AssetError('E_NATIVE', problem[1])
    if done.returncode or 'SFPIPE DONE gl=0' not in log:
        raise AssetError('E_NATIVE', f'the game stopped with code '
                         f'{done.returncode}: {log[-600:]}')


def picture(stem):
    """Join the shots over black and over white into one with alpha."""
    black, white = (np.asarray(Image.open(f'{stem}.{k}.ppm'), np.float32)
                    for k in ('black', 'white'))
    alpha = np.clip(255 - (white - black).max(2), 0, 255)
    # Averages must be taken before the division by alpha.
    h, w = (n // SMOOTH for n in alpha.shape)
    def small(a):
        return a.reshape(h, SMOOTH, w, SMOOTH, -1).mean((1, 3))
    black, alpha = small(black), small(alpha[:, :, None])
    colour = black * 255 / np.maximum(alpha, 1)
    out = np.concatenate([np.clip(colour, 0, 255), alpha], 2)
    for k in ('black', 'white'):
        os.remove(f'{stem}.{k}.ppm')
    return Image.fromarray((out + 0.5).astype(np.uint8), 'RGBA')


def read_dump(path):
    """Pieces and posed vertices that the game used."""
    parts = []
    for line in Path(path).read_text().split('\n'):
        words = line.split()
        if words and words[0] == 'part':
            parts.append({'part': PARTS[int(words[1])],
                          'model': words[2] + '.DDD',
                          'colour': int(words[3]), 'textures': words[4:8],
                          'vertices': []})
        elif words:
            parts[-1]['vertices'].append([float(w) for w in words])
    for part in parts:
        part['vertices'] = np.array(part['vertices'], float).reshape(-1, 3)
    return parts
