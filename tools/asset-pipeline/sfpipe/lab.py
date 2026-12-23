"""An empty hall to look at one thing in: the same floor, light and camera
every time. It is made in memory and lives only in a temporary data file."""
import tempfile
from contextlib import contextmanager
from pathlib import Path

import numpy as np

from . import patch, sdf, srf
from .errors import AssetError

RADIUS, CELL = 64, 8            # feet
# {name: texture of the floor}; what a player has below the feet.
FLOORS = {'grass': 'LAWN', 'stone': 'FLOOR', 'light': 'WHITE',
          'dark': 'DBLACK'}
ROOMS = {k: f'KZLAB{i}' for i, k in enumerate(FLOORS)}
# {name: feet from the camera to the target}. The game keeps 35 by default,
# and goes further away when the players of one screen spread.
DISTANCES = {'near': 18, 'game': 35, 'far': 60}
SLOPE = 0.72                    # height of the camera for a foot of distance


def hall(texture):
    """An eight-sided floor of small squares, so that a lamp has corners to
    light, and plain outer walls."""
    ring = [(RADIUS * np.cos(a), RADIUS * np.sin(a))
            for a in np.pi / 4 * (np.arange(8) + 0.5)]
    n = 2 * RADIUS // CELL
    grid = [(x * CELL - RADIUS, y * CELL - RADIUS, 0)
            for y in range(n + 1) for x in range(n + 1)]
    points = grid + [(x, y, 0) for x, y in ring]
    floor = []
    for y in range(n):
        for x in range(n):
            a = y * (n + 1) + x
            b, c, d = a + 1, a + n + 2, a + n + 1
            floor += [[a, b, c], [a, c, d]]
    first = len(grid)
    tris = [np.zeros((0, 3, 2), np.int64) for _ in range(srf.SLOTS)]
    tris[8] = np.repeat(np.array(floor)[..., None], 2, axis=2)
    names, flags = [b''] * srf.SLOTS, [0] * srf.SLOTS
    names[8], flags[8] = texture.encode(), srf.flag_value(
        ['NOLINE', 'FLOORTEX'])
    ways = np.array([[-2560, 0], [2560, 0]])
    room = srf.Room(
        b'Laboratory'.ljust(32, b'\0'), bytes([0, 255, 0, 0, 0, 0, 0, 0]),
        np.array([[round(v * srf.UNIT) for v in p] for p in points]),
        np.array([[round(p[0] * 25.6), round(p[1] * 25.6)] for p in points]),
        tris, [(first + i, 0) for i in range(8)], flags,
        [k.ljust(8, b'\0') for k in names], ways,
        srf.build_routes(ways, [(0, 1)]), [(0, 1)], groups=[[]])
    room.minimap = srf.build_minimap(room)
    return room


def rooms():
    return {f'{ROOMS[k]}.SRF': srf.encode(hall(t)) for k, t in FLOORS.items()}


@contextmanager
def archive(source, extra=()):
    """A data file with the halls and `extra`, gone afterwards."""
    if not any(n.endswith('.RUN') for n in source.names()):
        raise AssetError('E_UNSUPPORTED', 'the preview needs compiled '
                         'scripts: use the datafile.sdf of a build')
    with tempfile.TemporaryDirectory(prefix='sfpipe-') as folder:
        path = Path(folder) / 'datafile.sdf'
        sdf.write_archive(patch.Overlay(source, {**rooms(), **dict(extra)}),
                          path)
        yield sdf.open_source(path)


def eye(distance, at=(0, 0, 2), turn=0):
    """The order for the camera, `distance` feet from the target."""
    a = np.radians(turn)
    flat = distance / np.hypot(1, SLOPE)
    where = (at[0] - np.sin(a) * flat, at[1] - np.cos(a) * flat,
             at[2] + flat * SLOPE)
    return 'eye ' + ' '.join(f'{c:.3f}' for c in (*where, *at))


def load(floor):
    """The order that loads one hall, with the seed that rooms use."""
    from .room_preview import FOUND, SEED
    return f'room {ROOMS[floor]} WALLSET0 0 0 {SEED} {FOUND} 0 0 all'
