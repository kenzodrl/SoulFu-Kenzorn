"""Edited GLB back to a native room (.SRF), with a guard for the gameplay.

The manifest and the native copy made by room_export are always needed. What
the GLB does not touch comes from that copy, down to the vertex numbers, so a
file without an edit gives the same bytes. An edit that changes how the room
plays is refused unless it is allowed by name.
"""
import json
import math
import re
from pathlib import Path

import numpy as np

from . import gltf, inventory, rig, roomworld, srf
from .errors import AssetError
from .glb_import import _Scene
from .room_export import SCHEMA, VERSION, texture_file
from .sdf import check_name, sha256

ALLOW = ('collision', 'objects', 'walls', 'waypoints', 'header')
OBJECT = re.compile(r'obj(\d+)\.(\d+)\b')
WALL = re.compile(r'wall(\d+)\b')
WAY = re.compile(r'way(\d+)\b')
SLOT = re.compile(r's(\d\d)\b')
COPY = re.compile(r'\.\d{3}$')              # Blender numbers copies like this
NEAR = 0.75                     # native steps; below it a corner did not move
KEPT_SLOTS = {0, 1, 2, 3, 7, 12, 28, 30, 31}    # the engine picks these itself


def load_manifest(folder, stem):
    """The manifest and the native room that belong to an exported GLB."""
    folder = Path(folder)
    side, copy = folder / f'{stem}.room.json', folder / f'{stem}.native.SRF'
    for path in (side, copy):
        if not path.is_file():
            raise AssetError('E_SIDECAR', f'{path}: missing; export the room '
                             'again and keep the files together')
    try:
        data = json.loads(side.read_text(encoding='utf-8'))
        made = data['schema'], data['version']
        digest, name = data['native_sha256'], check_name(data['name'])
        for key in ('game_textures', 'game_objects'):
            data[key] = set(data[key])
        if not isinstance(data['aliases'], dict):
            raise TypeError('aliases')
    except (ValueError, KeyError, TypeError) as e:
        raise AssetError('E_SIDECAR', f'{side}: damaged ({e!r})') from e
    if made != (SCHEMA, VERSION):
        raise AssetError('E_SIDECAR', f'{side}: made by another version '
                         f'{made}')
    raw = copy.read_bytes()
    if sha256(raw) != digest:
        raise AssetError('E_SIDECAR', f'{copy}: is not the room described in '
                         f'{side.name}')
    return data, raw, name


# ---- reading the scene

class _Marks:
    """Nodes of the GLB, sorted by what they stand for."""

    def __init__(self, glb):
        scene = _Scene(glb)
        self.nodes, self.world = scene.nodes, {
            n: m[0] for n, m in scene.world({}, 1).items()}
        self.objects, self.walls, self.ways, self.meshes = [], [], [], []
        self.root, self.lost, hidden = None, [], set()
        there = self._shown(glb.doc)
        for n in scene.order:
            if n not in there:
                continue
            node = self.nodes[n]
            name, extra = node.get('name', ''), node.get('extras') or {}
            if scene.parent[n] in hidden or name.startswith('ref.') or \
                    'sf_reference' in extra:
                hidden.add(n)
                if 'mesh' in node and scene.parent[n] in hidden and \
                        'sf_reference' not in extra and \
                        not name.startswith('ref.'):
                    self.lost.append(name)
            elif 'sf_room' in extra:
                self.root = extra
            elif 'sf_object' in extra or OBJECT.match(name):
                self.objects.append(n)
                hidden.add(n)
            elif 'sf_wall' in extra or WALL.match(name):
                self.walls.append(n)
                hidden.add(n)
            elif 'sf_waypoint' in extra or WAY.match(name):
                self.ways.append(n)
                hidden.add(n)
            elif 'mesh' in node:
                self.meshes.append(n)

    @staticmethod
    def _shown(doc):
        """Nodes of the scene; files may keep others that nobody sees."""
        if not doc.get('scenes'):
            return set(range(len(doc['nodes'])))
        out, todo = set(), list(doc['scenes'][doc.get('scene', 0)].get(
            'nodes', ()))
        while todo:
            n = todo.pop()
            if n not in out:
                out.add(n)
                todo += doc['nodes'][n].get('children', ())
        return out

    def label(self, n):
        return self.nodes[n].get('name', f'node {n}')

    def extra(self, n):
        return self.nodes[n].get('extras') or {}

    def place(self, n):
        """Native steps, not yet rounded."""
        return rig.to_native(self.world[n][:3, 3]) * srf.UNIT


def _whole(extra, key, label, low, high, default=None):
    value = extra.get(key, default)
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, str) and value.strip().lstrip('-').isdigit():
        value = int(value)
    if not isinstance(value, int) or isinstance(value, bool) or \
            not low <= value <= high:
        raise AssetError('E_HEADER', f'{label}: {key} is {value!r}, it has to '
                         f'be a number from {low} to {high}')
    return value


def _numbers_of(extra, key, label):
    try:
        return [int(w) for w in str(extra.get(key, '')).replace(
            ',', ' ').split()]
    except ValueError:
        raise AssetError('E_HEADER', f'{label}: {key} is {extra[key]!r}, it '
                         'has to be numbers with spaces') from None


def _snap(place, old, label):
    """Rounded native place; the old one when nothing really moved."""
    place = np.asarray(place, float)
    if old is not None and np.abs(place - old).max() < NEAR:
        return tuple(int(c) for c in old)
    whole = np.rint(place)
    if not np.isfinite(place).all() or np.abs(whole).max() > 32767:
        raise AssetError('E_RANGE', f'{label}: is '
                         f'{[round(float(c) / srf.UNIT, 1) for c in place]} '
                         'feet from the middle; the format ends at 127.99')
    return tuple(int(c) for c in whole)


def _gather(glb, marks, slot_of):
    """All corners and triangles: positions and UVs in native steps."""
    parts, faces, slots, at = [], [], [], 0
    for n in marks.meshes:
        label = marks.label(n)
        m = marks.world[n]
        still = np.allclose(m, np.eye(4), atol=1e-7)
        for p in glb.doc['meshes'][marks.nodes[n]['mesh']]['primitives']:
            if p.get('mode', 4) != 4:
                continue            # loose edges and points have no use here
            a = p['attributes']
            points = glb.accessor(a['POSITION']).astype(float)
            if not len(points):
                continue
            if not np.isfinite(points).all():
                raise AssetError('E_RANGE', f'{label}: a position is not a '
                                 'number')
            index = glb.accessor(p['indices']).astype(np.int64) \
                if 'indices' in p else np.arange(len(points))
            if len(index) % 3 or (len(index) and index.max() >= len(points)):
                raise AssetError('E_INDEX', f'{label}: a triangle points to a '
                                 'corner that does not exist')
            index = index.reshape(-1, 3)
            if not len(index):
                continue
            slot = slot_of(p.get('material'), label)
            if not still:
                points = points @ m[:3, :3].T + m[:3, 3]
            # The space is mirrored; a mirrored object turns it once more.
            if still or np.linalg.det(m[:3, :3]) > 0:
                index = index[:, [0, 2, 1]]
            count = len(points)
            if 'TEXCOORD_0' in a:
                uv = glb.accessor(a['TEXCOORD_0']).astype(float)
            elif slot >= srf.WATER:
                uv = np.zeros((count, 2))
            else:
                raise AssetError('E_GLB', f'{label}: has no UV map')
            normal = glb.accessor(a['NORMAL']).astype(float) \
                if 'NORMAL' in a else np.zeros((count, 3))
            claims = [glb.accessor(a[k]).astype(float).reshape(count)
                      if k in a else np.full(count, -1.0)
                      for k in ('_NATIVE_V', '_NATIVE_UV')]
            parts.append((rig.to_native(points) * srf.UNIT, uv * srf.UNIT,
                          normal, *claims))
            faces.append(index + at)
            slots.append(np.full(len(index), slot))
            at += count
    if not faces:
        raise AssetError('E_GLB', 'no geometry of the room in the file')
    return [np.concatenate(x) for x in zip(*parts)] + [
        np.concatenate(faces), np.concatenate(slots)]


def _claimed(values, count):
    whole = np.rint(values)
    good = (np.abs(values - whole) < 0.01) & (whole >= 0) & (whole < count)
    return np.where(good, whole, -1).astype(np.int64)


def _table(points, claims, native, used, fixed, extra, what):
    """Give every corner a native number.

    Corners that did not move keep theirs. When all corners of a number moved
    to one place, the number moves along, unless it is `fixed` (outer walls
    stand on it). Everything else gets a number of its own, first from those
    that lost their last triangle. Returns (numbers, table, moved, added).
    """
    out = np.full(len(points), -1, np.int64)
    ours = claims >= 0
    near = np.zeros(len(points), bool)
    near[ours] = np.abs(points[ours] - native[claims[ours]]
                        ).max(axis=1) < NEAR
    out[near] = claims[near]
    whole = np.rint(points)
    far = ~near & (np.abs(whole).max(axis=1) > 32767)
    if far.any():
        i = int(np.argmax(far))
        raise AssetError('E_RANGE', f'a {what} is at '
                         f'{[round(float(c) / srf.UNIT, 1) for c in points[i]]}'
                         '; the format ends at 127.99. ' + (
                             'Scenery farther away has to be a placed model '
                             '(.DDD)' if what == 'vertex' else
                             'Move the UVs back by whole tiles'))
    whole = whole.astype(np.int64)
    table, moved = native.copy(), 0
    stayed = set(claims[near].tolist())
    left = np.flatnonzero(~near)
    targets = {}
    for i in left:
        c = int(claims[i])
        if c >= 0 and c not in stayed:
            targets.setdefault(c, set()).add(tuple(whole[i].tolist()))
    for c, places in targets.items():
        if len(places) == 1 and c not in fixed:
            table[c] = next(iter(places))
            stayed.add(c)
            moved += 1
        else:
            targets[c] = None
    free = [n for n in sorted(used) if n not in stayed and n not in fixed]
    rows, made = [], {}
    for i in left:
        c, place = int(claims[i]), tuple(whole[i].tolist())
        if c >= 0 and targets.get(c) == {place}:
            out[i] = c
            continue
        key = place + tuple(extra[i]) if extra is not None else place
        if key not in made:
            if free:
                made[key] = free.pop(0)
                table[made[key]] = place
            else:
                made[key] = len(native) + len(rows)
                rows.append(place)
        out[i] = made[key]
    if rows:
        table = np.concatenate([table, np.array(rows, np.int64)])
    else:           # numbers at the end that nobody needs any more
        end = len(table)
        while end and end - 1 in free:
            end -= 1
        table = table[:end]
    return out, table, moved, len(made)


def _turned(tri):
    k = tri.index(min(tri))
    return tuple(tri[k:] + tri[:k])


def _in_order(new, old):
    """Triangles in native order and with the native first corner, so that
    an editor that only reorders them does not count as an edit."""
    if new.shape == old.shape and (new == old).all():
        return old
    where = {}
    for i, tri in enumerate(old.tolist()):
        where.setdefault(_turned([tuple(c) for c in tri]), []).append(i)
    kept, added = [], []
    for tri in new.tolist():
        found = where.get(_turned([tuple(c) for c in tri]))
        if found:
            kept.append(found.pop(0))
        else:
            added.append(tri)
    return np.concatenate([old[sorted(kept)], np.array(
        added, np.int64).reshape(-1, 3, 2)]).astype(np.int64)


# ---- the parts

class _Slots:
    """Texture slots: the native table with the edits of the materials."""

    def __init__(self, glb, room, side):
        self.glb, self.side = glb, side
        self.names, self.flags = list(room.names), list(room.flags)
        self.room, self.seen, self.numbers = room, {}, {}
        self.notes = []
        lent = {s for g in room.groups for t in g if t.kind == 'model'
                for s in t.slots}
        self.taken = KEPT_SLOTS | lent | {
            n for n in range(srf.SLOTS) if len(room.tris[n])}
        for i, m in enumerate(glb.group('materials')):
            extra = m.get('extras') or {}
            if 'sf_marker' not in extra and (
                    'sf_slot' in extra or SLOT.match(m.get('name', ''))):
                self._read(i, m, extra)

    def _read(self, i, m, extra):
        label = f'material "{m.get("name", i)}"'
        if 'sf_slot' not in extra:
            extra = {**extra, 'sf_slot': int(SLOT.match(m['name'])[1])}
        n = _whole(extra, 'sf_slot', label, 0, srf.SLOTS - 1)
        short = str(extra.get('sf_texture', self.room.texture(n))).upper()
        flags = self.room.flags[n]
        if 'sf_flags' in extra:
            words = str(extra['sf_flags']).replace(',', ' ').split()
            flags = srf.flag_value(words)
        if n in self.seen and self.seen[n] != (short, flags):
            raise AssetError('E_COLLISION', f'{label}: another material uses '
                             f'slot {n} with other settings; remove sf_slot '
                             'from the new one to get a free slot')
        self.seen[n], self.numbers[i] = (short, flags), n
        if short != self.room.texture(n):
            self.names[n] = self._short(short, label)
        if n >= srf.WATER and flags != self.room.flags[n]:
            raise AssetError('E_UNSUPPORTED', f'{label}: slots 30 and 31 are '
                             'water, their flags have no effect')
        self.flags[n] = flags
        self._picture(m, n, short, label)

    def _picture(self, m, n, short, label):
        """The look in the editor says nothing about the game: warn."""
        info = m.get('pbrMetallicRoughness', {}).get('baseColorTexture')
        file = self.side['slots'][n]['file']
        if info is None or not file or short != self.room.texture(n):
            return
        source = self.glb.doc['textures'][info['index']].get('source')
        shown = '' if source is None else COPY.sub('', str(
            self.glb.doc['images'][source].get('name', ''))).split('.')[0]
        if shown and shown != file.rsplit('.', 1)[0]:
            self.notes.append(f'{label} shows the picture {shown}, but the '
                              f'game still uses {short}; change the property '
                              'sf_texture too')

    def _short(self, short, label):
        if not re.fullmatch(r'[=+\-A-Z0-9_]{1,8}', short):
            raise AssetError('E_NAME', f'{label}: sf_texture is {short!r}; '
                             'use the name of a texture without extension, '
                             'at most 8 letters')
        stem = self.side['aliases'].get(short, short)
        if stem not in self.side['game_textures']:
            raise AssetError('E_MISSING', f'{label}: there is no texture '
                             f'{stem}.PCX or .JPG in the game; import the '
                             'texture first')
        return short.encode('ascii').ljust(8, b'\0')

    def of(self, i, label):
        """Slot of a material; a new one gets a free slot."""
        if i is None:
            raise AssetError('E_GLB', f'{label}: a part has no material, so '
                             'the game would not know its texture')
        if i in self.numbers:
            return self.numbers[i]
        m = self.glb.doc['materials'][i]
        extra, name = m.get('extras') or {}, m.get('name', '')
        if 'sf_marker' in extra:
            raise AssetError('E_GLB', f'{label}: uses the material of a '
                             'marker; give it one of the room')
        label = f'material "{name}"'
        short = str(extra.get('sf_texture') or COPY.sub('', name)).upper()
        native = self._short(short, label)
        flags = srf.flag_value(str(extra.get('sf_flags', 'NOHEIGHT')).replace(
            ',', ' ').split())
        for n in range(srf.SLOTS):      # the same look twice is one slot
            if n in self.numbers.values() and n not in self.seen and \
                    (self.names[n], self.flags[n]) == (native, flags):
                self.numbers[i] = n
                return n
        free = [n for n in range(srf.SLOTS) if n not in self.taken]
        free.sort(key=lambda n: bool(self.room.texture(n)))
        if not free:
            raise AssetError('E_LIMIT', f'{label}: all {srf.SLOTS} texture '
                             'slots of the room are in use; use the texture '
                             'of a slot that exists')
        n = free[0]
        self.taken.add(n)
        self.names[n], self.flags[n] = native, flags
        self.numbers[i] = n
        self.notes.append(f'{label} became slot {n} with '
                          f'{" ".join(srf.flag_names(flags)) or "no flags"}'
                          + ('' if flags & srf.FLAGS['NOHEIGHT'] else
                             '; it stops characters'))
        return n


def _facing(matrix, old, label):
    """Turn about the vertical axis in 256 steps; nothing else is possible."""
    m = matrix[:3, :3]
    size = np.linalg.norm(m, axis=0)
    if np.abs(size - 1).max() > 0.01 or np.linalg.det(m) < 0:
        raise AssetError('E_UNSUPPORTED', f'{label}: has a scale of '
                         f'{[round(float(s), 2) for s in size]}; the game '
                         'places objects in their own size')
    if m[1, 1] < 0.9998:
        raise AssetError('E_UNSUPPORTED', f'{label}: is tilted; the game only '
                         'turns objects about the vertical axis')
    steps = -math.atan2(m[0, 2], m[2, 2]) * 128 / math.pi
    if old is not None and abs((steps - old + 128) % 256 - 128) < 0.6:
        return old
    return round(steps) % 256


def _copies(marks, nodes, key, pattern, parse):
    """(id, node) with every id once; later copies come without an id."""
    out, seen = [], set()
    order = sorted(nodes, key=lambda n: bool(COPY.search(marks.label(n))))
    for n in order:
        extra = marks.extra(n)
        found = pattern.match(marks.label(n))
        number = parse(extra[key]) if key in extra else \
            parse('.'.join(found.groups()))
        if number in seen:
            number = None
        else:
            seen.add(number)
        out.append((number, n))
    return out


def _object_key(text):
    m = re.fullmatch(r'\s*(\d+)\.(\d+)\s*', str(text))
    if not m:
        raise AssetError('E_HEADER', f'sf_object is {text!r}; it looks like '
                         '0.07: group and number')
    return int(m[1]), int(m[2])


def _thing(marks, n, old, side):
    label, extra = marks.label(n), marks.extra(n)
    name = str(extra.get('sf_name', old.name if old else '')).upper()
    if old and name == old.name:
        raw = old.raw
    else:
        raw = name.encode('latin-1', 'replace').ljust(13, b'\0')
        if len(raw) != 13 or not re.fullmatch(
                r'[=+\-A-Z0-9_]{1,8}\.(DDD|RUN|SRC)', name):
            raise AssetError('E_NAME', f'{label}: sf_name is {name!r}; it '
                             'needs a model (NAME.DDD) or a script (NAME.RUN)')
        file = name[:-4] + '.SRC' if name.endswith('.RUN') else name
        if file not in side['game_objects']:
            raise AssetError('E_MISSING', f'{label}: {file} is not in the '
                             'game')
    thing = srf.Thing(raw, 0, 0, 0, (0, 0, 0))
    if thing.kind == 'model':
        slots = _numbers_of(extra, 'sf_slots', label) or (
            old.slots if old else [])
        if len(slots) != 4 or not all(16 <= s < 32 for s in slots):
            raise AssetError('E_HEADER', f'{label}: sf_slots needs four '
                             'texture slots from 16 to 31')
        if name.endswith('.DDD') and any(s >= srf.WATER for s in slots) and \
                not (old and slots == old.slots):
            raise AssetError('E_HEADER', f'{label}: slots 30 and 31 are water')
        thing.detail = (slots[0] - 16) << 4 | slots[1] - 16
        thing.team = (slots[2] - 16) << 4 | slots[3] - 16
    elif thing.kind == 'unknown':
        thing.detail, thing.team = old.detail, old.team
    else:
        thing.detail = _whole(extra, 'sf_chance', label, 0, 15, 15) << 4 | \
            _whole(extra, 'sf_subtype', label, 0, 15, 0)
        thing.team = _whole(extra, 'sf_team', label, 0, 255, 0)
    thing.facing = _facing(marks.world[n], old.facing if old else None, label)
    thing.place = _snap(marks.place(n), old.place if old else None, label)
    return thing


def _objects(marks, room, side, notes):
    groups = [dict() for _ in room.groups]
    added = []
    for key, n in _copies(marks, marks.objects, 'sf_object', OBJECT,
                          _object_key):
        if key is None:
            key = _object_key(marks.extra(n).get('sf_object', '0.0'))[0], None
        g, i = key
        if g >= len(groups):
            raise AssetError('E_UNSUPPORTED', f'{marks.label(n)}: there is no '
                             f'object group {g}')
        old = room.groups[g][i] if i is not None and \
            i < len(room.groups[g]) else None
        thing = _thing(marks, n, old, side)
        if old is None:
            added.append((g, thing))
        else:
            groups[g][i] = thing
    out = []
    for g, (group, native) in enumerate(zip(groups, room.groups)):
        if len(group) < len(native):
            gone = [i for i in range(len(native)) if i not in group]
            notes.append(f'group {g}: objects {gone} were removed, so the '
                         'numbers after them change')
        out.append([group[i] for i in sorted(group)]
                   + [t for h, t in added if h == g])
        if len(out[g]) > srf.REMEMBERED and len(out[g]) > len(native):
            notes.append(f'group {g}: {len(out[g])} objects; the game only '
                         f'remembers the defeat of the first {srf.REMEMBERED}')
    return out


def _walls(marks, room, verts):
    """Outer walls by the order of sf_wall; 3.5 goes between 3 and 4."""
    found = {}
    for n in marks.walls:
        extra, label = marks.extra(n), marks.label(n)
        number = extra.get('sf_wall', None)
        if number is None:
            number = int(WALL.match(label)[1])
        try:
            number = float(number)
        except (TypeError, ValueError):
            raise AssetError('E_HEADER', f'{label}: sf_wall is '
                             f'{number!r}, not a number') from None
        if number in found:
            raise AssetError('E_COLLISION', f'{label}: another wall has the '
                             f'number {number:g} too; use for example '
                             f'{number + 0.5:g} for one after it')
        found[number] = n
    out, verts = [], verts.copy()
    for number in sorted(found):
        n = found[number]
        old = room.walls[int(number)] if number.is_integer() and \
            0 <= number < len(room.walls) else None
        flags = _whole(marks.extra(n), 'sf_type', marks.label(n), 0, 255,
                       old[1] if old else 0)
        place = _snap(marks.place(n), room.verts[old[0]] if old else None,
                      marks.label(n))
        if old and tuple(room.verts[old[0]].tolist()) == place:
            out.append((old[0], flags))
            continue
        # A place of its own: the floor may share the old vertex.
        verts = np.concatenate([verts, np.array([place], np.int64)])
        out.append((len(verts) - 1, flags))
    return out, verts


def _waypoints(marks, room):
    found = {}
    for number, n in _copies(marks, marks.ways, 'sf_waypoint', WAY, int):
        if number is None:
            number = max([*found, len(room.waypoints) - 1]) + 1
            marks.nodes[n]['extras'] = {}       # a copy starts without links
        found[number] = n
    order = sorted(found)
    rename = {number: i for i, number in enumerate(order)}
    points, links = [], set()
    for number in order:
        n = found[number]
        old = room.waypoints[number] if number < len(room.waypoints) else None
        place = marks.place(n)[:2]
        points.append(_snap(place, old, marks.label(n)))
        for other in _numbers_of(marks.extra(n), 'sf_links', marks.label(n)):
            if other not in rename or other == number:
                raise AssetError('E_INDEX', f'{marks.label(n)}: is linked to '
                                 f'waypoint {other}, which does not exist')
            links.add(tuple(sorted((rename[number], rename[other]))))
    return np.array(points, np.int64).reshape(-1, 2), links


def _head(root, room):
    if root is None:
        return room.title, room.head
    title, head = bytearray(room.title), bytearray(room.head)
    if str(root.get('sf_title', room.label)) != room.label:
        text = str(root['sf_title']).encode('latin-1', 'replace')[:30]
        title[:31] = text.ljust(31, b'\0')
    for at, key in ((1, 'sf_water_type'), (2, 'sf_water_level')):
        head[at] = _whole(root, key, 'the room', 0, 255, room.head[at])
    item = _whole(root, 'sf_box_item', 'the room', 0, 65535, room.box_item)
    head[3], title[31] = item & 255, item >> 8 if item != room.box_item \
        else room.title[31]
    monsters = _numbers_of(root, 'sf_monsters', 'the room') or \
        list(room.head[4:8])
    if len(monsters) != 4 or not all(0 <= m < 256 for m in monsters):
        raise AssetError('E_HEADER', 'the room: sf_monsters needs four '
                         'numbers from 0 to 255')
    head[4:8] = bytes(monsters)
    return bytes(title), bytes(head)


def build(glb_path, side, native, name):
    """The edited room, before the gameplay guard. Returns (room, notes,
    counts)."""
    with gltf.reading(glb_path):
        glb = gltf.Reader(glb_path)
        marks = _Marks(glb)
        slots = _Slots(glb, native, side)
        points, uvs, normals, cv, ct, faces, where = _gather(
            glb, marks, slots.of)
    notes = slots.notes
    for label in marks.lost:
        notes.append(f'"{label}" hangs below a marker or a "ref." part and '
                     'was left out; clear its parent to use it')
    if marks.root is not None and marks.root['sf_room'] != name:
        raise AssetError('E_SIDECAR', f'{glb_path}: is the room '
                         f'{marks.root["sf_room"]}, the manifest is of {name}')
    for kind, there, had in (
            ('object', marks.objects, sum(map(len, native.groups))),
            ('wall', marks.walls, len(native.walls)),
            ('waypoint', marks.ways, len(native.waypoints))):
        if had and not there:
            raise AssetError('E_GLB', f'{glb_path}: all {kind} markers are '
                             'gone; export the whole scene, not only the '
                             'selection')
    used = np.unique(faces)
    keep = np.full(len(points), -1)
    keep[used] = np.arange(len(used))
    points, uvs, normals, cv, ct = (x[used] for x in (
        points, uvs, normals, cv, ct))
    faces = keep[faces]
    every = np.concatenate(native.tris)
    fixed = {v for v, _ in native.walls} | set(
        native.minimap.reshape(-1).tolist())
    v, verts, moved, added = _table(
        points, _claimed(cv, len(native.verts)), native.verts,
        set(every[..., 0].reshape(-1).tolist()), fixed, None, 'vertex')
    length = np.linalg.norm(normals, axis=1, keepdims=True)
    rough = np.rint(normals / np.maximum(length, 1e-9) * 8).astype(int)
    t, table, moved_uv, added_uv = _table(
        uvs, _claimed(ct, len(native.uvs)), native.uvs,
        set(every[..., 1].reshape(-1).tolist()), set(), rough.tolist(), 'UV')
    both = np.stack([v, t], 1)[faces]
    flat = both[..., 0]
    empty = (flat[:, 0] == flat[:, 1]) | (flat[:, 1] == flat[:, 2]) | \
        (flat[:, 0] == flat[:, 2])
    if empty.any():
        notes.append(f'{int(empty.sum())} triangles without an area were left '
                     'out')
        both, where = both[~empty], where[~empty]
    tris = [_in_order(both[where == n], native.tris[n])
            for n in range(srf.SLOTS)]

    walls, verts = _walls(marks, native, verts)
    ways, links = _waypoints(marks, native)
    old_links = {tuple(sorted(x)) for x in native.links}
    title, head = _head(marks.root, native)
    room = srf.Room(title, head, verts, table, tris, walls, slots.flags,
                    slots.names, native.waypoints, native.routes,
                    native.links, native.bridges, native.minimap,
                    _objects(marks, native, side, notes), native.pad,
                    native.spare)
    if links != old_links or ways.shape != native.waypoints.shape or \
            (ways != native.waypoints).any():
        if len(ways) > srf.MAX_WAYPOINTS:
            raise AssetError('E_LIMIT', f'{name}: {len(ways)} waypoints, at '
                             f'most {srf.MAX_WAYPOINTS}')
        # Links that stay keep their order, it settles equal distances.
        room.links = [x for x in native.links if tuple(sorted(x)) in links] \
            + sorted(links - old_links)
        room.waypoints = ways
        room.routes = srf.build_routes(ways, room.links)
        for a in range(len(ways)):
            lost = [b for b in range(len(ways))
                    if b != a and room.routes[a, b] == a]
            if lost:
                notes.append(f'waypoint {a} has no way to {lost}')
    if walls != native.walls:
        room.minimap = srf.build_minimap(room)
        if len(room.minimap) != len(walls) - 2:
            raise AssetError('E_LIMIT', f'{name}: the outer walls cross each '
                             'other or run the wrong way round')
    counts = {'vertices_moved': moved, 'vertices_added': added,
              'uvs_moved': moved_uv, 'uvs_added': added_uv}
    return room, notes, {k: n for k, n in counts.items() if n}


# ---- the guard

def collision_change(old, new, source, name, after=None):
    """Square feet of the collision map that differ. Without the game files
    only the SRF's own faces are drawn. `after`: another source for `new`."""
    total = {}
    for g in range(max(1, len(old.groups), len(new.groups))):
        maps = []
        for room, files in ((old, source), (new, after or source)):
            pieces = roomworld.assemble(files, room, name, g)[0] \
                if files is not None else []
            maps.append(roomworld.heightmap(room, pieces).astype(int))
        a, b = maps
        none = roomworld.EMPTY
        diff = a != b
        now = {'changed_square_feet': diff.sum(),
               'new_floor_square_feet': (diff & (a == none)).sum(),
               'lost_floor_square_feet': (diff & (b == none)).sum(),
               'raised_square_feet': (diff & (a != none) & (b > a)).sum(),
               'lowered_square_feet': (diff & (b != none) & (b < a)).sum()}
        for k, n in now.items():
            total[k] = max(total.get(k, 0), int(n) / 16)
        if diff.any():
            y, x = np.argwhere(diff)[0]
            total['first_place'] = [(int(x) - 512) / 4, (int(y) - 512) / 4]
    return total


def model_effect(before, after, model):
    """{room: collision change} of the rooms that show a model."""
    out = {}
    for name in before.names():
        if not name.endswith('.SRF') or name not in after:
            continue
        room = srf.decode(before.read(name), name)
        if model not in {t.name for g in room.groups for t in g} and \
                model != roomworld.context(before, name)['wall_set']:
            continue
        change = collision_change(room, srf.decode(after.read(name), name),
                                  before, name, after)
        if change['changed_square_feet']:
            out[name] = change
    return out


def guard(old, new, allow, source, name):
    """Compare, and refuse what was not asked for. Returns the comparison."""
    for word in allow:
        if word not in ALLOW:
            raise AssetError('E_UNSUPPORTED', f'--allow {word}: there are '
                             + ', '.join(ALLOW))
    found = srf.compare(old, new)
    play = found['gameplay']
    known = source is not None
    if 'collision' in play or 'objects' in play or 'walls' in play:
        change = collision_change(old, new, source, name)
        if change['changed_square_feet']:
            play['collision'] = change
            if not known:
                change['note'] = 'without --source, walls and placed models ' \
                    'are not counted'
        elif 'collision' in play and (known or not {
                'objects', 'walls'} & set(play)):
            del play['collision']
            found['visual']['faces'] = 'faces of slots that stop characters ' \
                'were redrawn; the collision map stayed the same'
    if 'minimap' in play and 'walls' in play:
        play['walls'] = [*play['walls'], 'the minimap was made again']
        del play['minimap']
    needed = sorted(set(play) - set(allow))
    if needed:
        raise AssetError('E_GAMEPLAY', f'{name}: this edit changes how the '
                         'room plays: ' + '; '.join(
                             f'{k}: {_short_text(play[k])}' for k in needed)
                         + '. Undo it, move scenery to a material with '
                         'NOHEIGHT, or allow it with '
                         + ' '.join(f'--allow {k}' for k in needed))
    found['allowed'] = sorted(play)
    found['gameplay_same'] = not play
    return found


def _short_text(value):
    if isinstance(value, dict):
        at = value.get('first_place')
        return f'{value.get("changed_square_feet", 0):g} square feet of the ' \
            'floor or obstacles' + (f', first at {at[0]:g}, {at[1]:g}'
                                    if at else '')
    if isinstance(value, list):
        return ', '.join(value[:4]) + (f' and {len(value) - 4} more'
                                       if len(value) > 4 else '')
    return str(value)


def import_glb(path, folder=None, stem=None, allow=(), source=None):
    """An edited GLB to (name, bytes, report, native bytes)."""
    path = Path(path)
    side, raw, name = load_manifest(folder or path.parent, stem or path.stem)
    native = srf.decode(raw, name)
    if source is not None:      # new textures and models may be there by now
        side['game_textures'] |= {
            n.rsplit('.', 1)[0] for n in source.names()
            if n.endswith(('.PCX', '.JPG'))}
        side['game_objects'] |= {n for n in source.names()
                                 if n.endswith(('.DDD', '.SRC'))}
    room, notes, counts = build(path, side, native, name)
    new = srf.encode(room)
    room = srf.decode(new, name)
    srf.check(room, name, native)
    difference = guard(native, room, allow, source, name)
    if source is not None:
        check_references(source, room, name, native)
        roomworld.check_loaded(source, room, name, native)
    report = {'name': name, 'bytes': len(new), 'sha256': sha256(new),
              'native_sha256': sha256(raw), 'same_bytes': new == raw,
              'difference': difference, 'numbers': counts, 'warnings': notes}
    seen = [s for s in range(srf.WATER) if room.role(s) == 'invisible'
            and native.role(s) == 'solid' and len(room.tris[s])]
    if seen:
        notes.append(f'slots {seen} became invisible but still stop '
                     'characters')
    return name, new, report, raw


def check_references(source, room, name, known=None):
    """Textures, models and scripts that the room names must exist."""
    aliases = inventory.room_aliases(source)
    for n in range(srf.WATER):
        short = room.texture(n)
        if not short or known is not None and known.texture(n) == short:
            continue
        if texture_file(source, aliases, short) is None:
            raise AssetError('E_MISSING', f'{name}: slot {n} uses the texture '
                             f'{aliases.get(short, short)}, which is not in '
                             'the game')
    old = {t.name for g in known.groups for t in g} if known else ()
    for g in room.groups:
        for t in g:
            file = t.name[:-4] + '.SRC' if t.name.endswith('.RUN') else t.name
            if t.name not in old and (t.kind == 'unknown'
                                      or file not in source):
                raise AssetError('E_MISSING', f'{name}: places {t.name}, '
                                 'which is not in the game')
