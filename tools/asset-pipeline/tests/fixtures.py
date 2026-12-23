"""Small invented assets, so that most tests need no game file."""
import json
import struct
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from sfpipe import assembly, ddd, gltf, srf, textures  # noqa: E402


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


MAPGEN = b'''  if(StringCompare(String(0), "GRASS"))
    StringClear(String(0))
    StringAppend(String(0), "FLAT", 8)
  AddRoom(0, 0, 0, AREA_SUMMON, 0, 16384, "FILE:HALL.SRF", 0, 0, RollDice(1, 256), 0, MAP_ROOM_FLAG_FOUND)
'''


def hall():
    """An eight-sided room: a floor, a stone to walk around, a hedge that is
    only for show, a pond, two doors, a guard, a crate and three waypoints."""
    ring = [(40 * np.cos(a), 40 * np.sin(a)) for a in
            np.pi / 4 * np.arange(8)]
    points = [(x, y, 0) for x, y in ring] + [(0, 0, 0)]
    verts, uvs, tris = [], [], [[] for _ in range(srf.SLOTS)]

    def face(slot, *corners):
        for c in corners:
            verts.append([round(v * 256) for v in c])
            uvs.append([round(c[0] * 25.6), round(c[1] * 25.6)])
        n = len(verts) - len(corners)
        for i in range(1, len(corners) - 1):
            tris[slot].append([(n, n), (n + i, n + i), (n + i + 1, n + i + 1)])

    def box(slot, x, y, half, height):
        a, b, c, d = ((x - half, y - half), (x + half, y - half),
                      (x + half, y + half), (x - half, y + half))
        face(slot, *[(*p, height) for p in (a, b, c, d)])
        for p, q in ((a, b), (b, c), (c, d), (d, a)):
            face(slot, (*p, 0), (*q, 0), (*q, height), (*p, height))

    verts += [[round(v * 256) for v in p] for p in points]
    uvs += [[round(p[0] * 25.6), round(p[1] * 25.6)] for p in points]
    for i in range(8):
        tris[8].append([(8, 8), (i, i), ((i + 1) % 8, (i + 1) % 8)])
    box(4, 10, 10, 3, 6)                        # stone
    box(9, -20, 0, 4, 5)                        # hedge
    face(31, (-10, -25, -1), (0, -25, -1), (0, -15, -1), (-10, -15, -1))
    names, flags = [b''] * srf.SLOTS, [0] * srf.SLOTS
    for n, name, words in ((4, b'SKIN', ''), (8, b'GRASS', 'NOLINE FLOORTEX'),
                           (9, b'=ICON', 'NOHEIGHT ALPHATRANS'),
                           (16, b'SKIN', ''), (17, b'SKIN', 'NOHEIGHT')):
        names[n], flags[n] = name, srf.flag_value(words.split())
    guard = srf.Thing(b'GUARD.RUN\0abc', 0xF1, 2, 64, (2560, -2560, 0))
    crate = srf.Thing(b'WORM.DDD\0\0\0\0\0', 0x01, 0x01, 32, (-5120, 5120, 0))
    ways = np.array([[-2560, 0], [2560, 0], [0, 5120]])
    links = [(0, 2), (2, 1)]
    room = srf.Room(
        b'The Hall'.ljust(32, b'\0'), bytes([1, 0, 124, 0, 0, 2, 3, 4]),
        np.array(verts), np.array(uvs),
        [np.array(t, np.int64).reshape(-1, 3, 2) for t in tris],
        [(i, 3 if i in (2, 6) else 0) for i in range(8)], flags,
        [n.ljust(8, b'\0') for n in names], ways,
        srf.build_routes(ways, links), links, groups=[[guard, crate]])
    room.minimap = srf.build_minimap(room)
    return room


def room_folder(path):
    path = folder(path)
    (path / 'HALL.SRF').write_bytes(srf.encode(hall()))
    (path / 'WALLSET0.DDD').write_bytes(ddd.encode(worm()))
    (path / 'GUARD.SRC').write_bytes(b'ModelSetup()\n{\n}\n')
    (path / 'MAPGEN.SRC').write_bytes(MAPGEN)
    return path


class RoomGlb(Glb):
    """Changes to an exported room, as an editor would make them."""

    def node(self, start):
        return next(n for n in self.doc['nodes']
                    if n.get('name', '').startswith(start))

    def material(self, slot):
        return next(m for m in self.doc['materials']
                    if m.get('extras', {}).get('sf_slot') == slot)

    def part(self, slot, key='POSITION'):
        mesh = self.doc['meshes'][self.node(f's{slot:02}.mesh')['mesh']]
        p = mesh['primitives'][0]
        return self.array(p['indices'] if key == 'indices' else
                          p['attributes'][key])

    def drop(self, start):
        """Remove a node from its parent."""
        gone = self.doc['nodes'].index(self.node(start))
        for n in self.doc['nodes']:
            if gone in n.get('children', ()):
                n['children'].remove(gone)

    def copy(self, start, name, **changes):
        """Duplicate a node next to the first one."""
        old = self.node(start)
        at = self.doc['nodes'].index(old)
        new = json.loads(json.dumps(old))
        new['name'] = name
        extras = new.setdefault('extras', {})
        for k, v in changes.items():
            if k.startswith('sf_'):
                extras[k] = v
                if v is None:
                    del extras[k]
            else:
                new[k] = v
        self.doc['nodes'].append(new)
        for n in self.doc['nodes']:
            if at in n.get('children', ()):
                n['children'].append(len(self.doc['nodes']) - 1)
                break
        return new


DEFINES = '''#define SYS_ITEMREGISTRYSCRIPT 124
#define SYS_WEAPONGRIP 135
#define SYS_WEAPONMODELSETUP 136
#define NULL 0
#define ITEM_NONE 0
#define ITEM_HAMMER 184
#define ITEM_FISH 124
#define ITEM_HEAL 34
#define ITEM_HELM_1 64
#define ITEM_BODY_1 96
#define ITEM_LEGS_1 32
#proper team B 78
#proper class B 204
#proper eqcol01 B 240
#proper eqcol23 B 241
#proper eqleft B 242
#proper eqright B 243
#proper eqhelm B 246
#proper eqbody B 247
#proper eqlegs B 248
'''
ITEMREG = '''int Setup()
  SystemSet(SYS_ITEMREGISTRYSCRIPT, ITEM_HAMMER, 0, "FILE:IHAMMER.RUN")
  SystemSet(SYS_ITEMREGISTRYSCRIPT, ITEM_FISH, 0, "FILE:IFISH.RUN")
  SystemSet(SYS_ITEMREGISTRYSCRIPT, ITEM_HEAL, 0, "FILE:IFISH.RUN")
'''
PERSON = '''int ModelSetup()
  int self
  self = FindSelf()
  ModelAssign(self+MODEL_BASE_FILE, "FILE:PLAYER.RDY")
  ModelAssign(self+MODEL_BASE_TEX0, "FILE:SKIN.RGB")
  if(self.eqright)
    SystemSet(SYS_WEAPONGRIP, MODEL_RIGHT_FILE, 0, 0)
    SystemSet(SYS_WEAPONMODELSETUP, 0, 0, 0)
'''
HAMMER = '''int ModelSetup()
  int self
  self = FindSelf()
  ModelAssign(self+SystemGet(SYS_WEAPONGRIP, 0, 0), "FILE:WORM.RDY")
'''


def town_folder(path):
    """The hall, with a player, a creature and three items to write about."""
    path = room_folder(path)
    slots = ''.join(
        f'#define MODEL_{part}_{what} {256 + 24 * i + 4 * k}\n'
        for i, part in enumerate(assembly.PARTS) for k, what in enumerate(
            ('FILE', 'TEX0', 'TEX1', 'TEX2', 'TEX3', 'COLOR')))
    for name, words in {
            'DEFINE.TXT': DEFINES + slots.upper(), 'ITEMREG.SRC': ITEMREG,
            'CPLAYER.SRC': PERSON, 'CBEAST.SRC': PERSON + '\n// height\n',
            'IHAMMER.SRC': HAMMER, 'IFISH.SRC': 'int Refresh()\n  return 0\n',
            'WSTATUS.SRC': '', 'STANDARD.SRC': '', 'PITEM.SRC': '',
            'PEXCLAIM.SRC': '', 'CONFIG.DAT': ' ' * 99,
            'COLLECT.OGG': ' '}.items():
        (path / name).write_bytes(words.encode())
    (path / 'PLAYER.DDD').write_bytes(ddd.encode(worm()))
    (path / 'WHITE.PCX').write_bytes(indexed(False))
    return path
