"""Small invented assets, so that most tests need no game file."""
import struct
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from sfpipe import ddd, gltf, textures  # noqa: E402


def worm():
    """Two shapes on a chain of three bones, three clips, a loose joint."""
    joints = np.array([[0, 0, 0], [0, 0, 4000], [0, 0, 8000], [0, 0, 12000],
                       [3000, 0, 9000]], np.int16)
    bones = np.array([[0, 1], [1, 2], [2, 3]], np.uint16)
    fronts = np.tile(np.array([[0, 32767, 0]], np.int16), (3, 1))

    def tube(radius):
        ring = [(radius, 0), (0, radius), (-radius, 0), (0, -radius)]
        verts, binds, weights, uvs = [], [], [], []
        for level in range(5):
            for k, (x, y) in enumerate(ring):
                verts.append((x, y, level * 3000))
                b = min(level * 3000 // 4000, 2)
                near = level * 3000 % 4000 < 1500 and b
                binds.append((b, b - 1) if near else (b, b))
                weights.append(80 if near else 127)
                uvs.append((k * 64, level * 64))
        faces = []
        for level in range(4):
            for k in range(4):
                a, b = level * 4 + k, level * 4 + (k + 1) % 4
                faces += [(a, b, b + 4), (a, b + 4, a + 4)]
        both = np.array(faces, np.uint16)
        side = ddd.Layer(1, ddd.LIGHT | ddd.CARTOON, 255,
                         np.stack([both, both], axis=2))
        shine = ddd.Layer(1, ddd.ENVIRO, 128,
                          np.stack([both[:6], both[:6]], axis=2))
        return ddd.Shape(np.array(verts, np.int16), np.array(binds, np.uint8),
                         np.array(weights, np.uint8), np.array(uvs, np.int16),
                         [side, ddd.Layer(), shine, ddd.Layer()],
                         np.array([9, 8, 7, 6, 5], np.uint8),
                         np.array([0, 1, 5], np.uint8), bones)

    def frame(action, base, bend, events=0):
        moved = joints.copy()
        moved[2:4, 0] += bend
        quad = np.array([[-900, -900], [900, -900], [900, 900], [-900, 900]],
                        np.int16)
        return ddd.Frame(ddd.action_number(action), events, base,
                         np.array([0, bend // 10], np.int16), fronts.copy(),
                         moved, [(200, quad)] + [(0, None)] * 3)
    frames = [frame('stand', 0, 0)] + [frame('stand', 0, 30 * i)
                                       for i in range(1, 4)]
    frames += [frame('walk', 0, int(900 * np.sin(i)), 1 if i == 3 else 32)
               for i in range(8)]
    frames += [frame('slash_right', 1 if i else 0, 500 * i, 128 | (i == 2) * 4)
               for i in range(5)]
    return ddd.Model(5, 0, 0, bytes(4), b'', [tube(1500), tube(2200)],
                     frames)


def indexed(keyed=True, size=(32, 64)):
    """A PCX with a palette; the corner is the transparent colour."""
    width, height = size
    palette = np.zeros((256, 3), np.uint8)
    palette[:5] = [[255, 0, 255], [200, 40, 30], [20, 180, 60], [30, 60, 200],
                   [250, 240, 200]]
    y, x = np.mgrid[:height, :width]
    index = (1 + (x // 5 + y // 9) % 4).astype(np.uint8)
    if keyed:
        index[(x < 3) | (y < 3)] = 0
    return textures.encode_pcx(index, palette)


def jpeg(size=(64, 64)):
    y, x = np.mgrid[:size[1], :size[0]]
    rgba = np.stack([x * 3, y * 3, (x + y) * 2, np.full_like(x, 255)],
                    axis=2).clip(0, 255).astype(np.uint8)
    return textures.import_rgba(rgba, 'SKIN.JPG')[0]


def folder(path):
    """A tiny invented game folder."""
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    (path / 'WORM.DDD').write_bytes(ddd.encode(worm()))
    (path / '=ICON.PCX').write_bytes(indexed())
    (path / 'FLAT.PCX').write_bytes(indexed(False))
    (path / 'SKIN.JPG').write_bytes(jpeg())
    (path / 'NOTES.TXT').write_bytes(b'first\nsecond\n')
    return path


class Glb:
    """Edits numbers of a GLB in place, like an editor would."""

    def __init__(self, path):
        self.path = Path(path)
        r = gltf.Reader(path)
        self.doc, self.data = r.doc, bytearray(r.binary)

    def array(self, i):
        a = self.doc['accessors'][i]
        view = self.doc['bufferViews'][a['bufferView']]
        dtype = np.dtype(gltf.COMPONENTS[a['componentType']])
        width = gltf.TYPES[a['type']]
        return np.ndarray((a['count'], width), dtype, self.data,
                          view.get('byteOffset', 0) + a.get('byteOffset', 0),
                          (view.get('byteStride', dtype.itemsize * width),
                           dtype.itemsize))

    def mesh(self, shape, primitive=0):
        mesh = next(m for m in self.doc['meshes'] if m['name'] ==
                    f's{shape}.mesh')
        return mesh['primitives'][primitive]

    def clip(self, word):
        return next(a for a in self.doc['animations'] if word in a['name'])

    def track(self, word, node, path):
        """Values of one track of a clip."""
        clip = self.clip(word)
        for c in clip['channels']:
            name = self.doc['nodes'][c['target']['node']]['name']
            if name.startswith(node) and c['target']['path'] == path:
                return self.array(clip['samplers'][c['sampler']]['output'])
        raise KeyError(node)

    def save(self, path=None):
        w = gltf.Writer('test')
        w.doc, w.data = self.doc, bytearray(self.data)
        w.save(path or self.path)


def pack_glb(doc, binary):
    import json
    text = json.dumps(doc).encode()
    text += b' ' * (-len(text) % 4)
    return struct.pack('<5I', gltf.MAGIC, 2, 28 + len(text) + len(binary),
                       len(text), gltf.JSON_CHUNK) + text + struct.pack(
                           '<2I', len(binary), gltf.BIN_CHUNK) + binary
