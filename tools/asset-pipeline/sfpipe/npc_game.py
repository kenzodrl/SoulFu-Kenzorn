"""From a definition to a test tree: compile, references, rooms, manifest.

Scripts are compiled by the game's own compiler (ssc). The RUN files only live
in the test tree: a patch carries the SRC, and the build of the game makes the
RUN again, as for every other script. The compiler leaves addresses of its own
memory in a RUN, so its hash changes every time; the one of the SRC does not.
"""
import os
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from . import (made, npc, npc_script, patch, room_import, roomworld, sdf, srf,
               staging)
from .errors import AssetError
from .scripts import text
from .sdf import sha256

STEP = 1.6                      # feet; KZNPC.Walk() stops at a higher ledge
PER_FOOT = 409.6                # steps of the collision map
BODY = 1.0                      # radius of a player, in feet
CLOSE = 1.5                     # nobody stands nearer to another character
DOOR = 4.0                      # feet that stay free in front of a door
FLAG = 'KZFLAG.RUN'


# ---- compiler

def compiler(path=None):
    """The ssc of a build of the game: given, set, or next to sfpreview."""
    tried = [path or os.environ.get('SFPIPE_SSC')]
    if not tried[0] and os.environ.get('SFPIPE_PREVIEW'):
        near = Path(os.environ['SFPIPE_PREVIEW']).resolve().parent
        tried = [near / 'ssc' / 'ssc', near / 'ssc.exe']
    for found in tried:
        if found and Path(found).is_file():
            return Path(found).resolve()
    raise AssetError('E_TOOL', 'the script compiler of the game is needed: '
                     'give --compiler BUILD/source-tree/ssc/ssc, or set '
                     'SFPIPE_SSC')


def compile_scripts(source, names, program):
    """{X.RUN: bytes} for some X.SRC, compiled together with all others."""
    with tempfile.TemporaryDirectory(prefix='sfpipe-') as folder:
        for sub in ('in', 'out'):
            (Path(folder) / sub).mkdir()
        for name in source.names():
            if name.endswith('.SRC') or name == 'DEFINE.TXT':
                (Path(folder) / 'in' / name).write_bytes(source.read(name))
        done = subprocess.run([str(program), '-c', '-i', 'in', '-o', 'out'],
                              cwd=folder, capture_output=True, text=True,
                              errors='replace', timeout=120)
        lines, wrong = [], {}
        for line in (done.stdout + done.stderr).split('\n'):
            failed = re.search(r'failed for .*?([^/\\]+\.SRC)', line, re.I)
            if failed:
                wrong[failed[1].upper()] = lines or [line]
                lines = []
            elif re.match('error', line, re.I):
                lines.append(line.strip())
            elif re.search(r'zing done|izing\.\.\.$', line):
                lines = []
        for name in names:
            if name in wrong:
                raise AssetError('E_SCRIPT', f'{name}: ' + '; '.join(
                    wrong[name]) + _line_of(source, name, wrong[name][0]))
        out = {}
        for name in names:
            made = Path(folder) / 'out' / f'{name[:-4]}.RUN'
            if done.returncode or lines or not made.is_file() or \
                    not made.stat().st_size:
                raise AssetError('E_SCRIPT', f'{name}: did not compile: '
                                 + '; '.join(lines or [
                                     f'code {done.returncode}']))
            if made.stat().st_size >= 1 << 16:
                raise AssetError('E_LIMIT', f'{name}: {made.stat().st_size} '
                                 'bytes compiled, at most 65535')
            out[made.name] = made.read_bytes()
    return out


def _line_of(source, name, message):
    at = re.search(r'line (\d+)', message, re.I)
    lines = text(source.read(name)).split('\n')
    return f' ({lines[int(at[1]) - 1].strip()})' if at and \
        0 < int(at[1]) <= len(lines) else ''


NATIVE = {'RDY': ('DDD',), 'RGB': ('PCX', 'JPG'), 'RUN': ('SRC', 'RUN'),
          'RAW': ('OGG',)}


def references(raw):
    """{native names that would do} for every file a script names. The engine
    throws a whole script away when one of them is missing."""
    out = set()
    for line in text(raw).split('\n'):
        for stem, kind in re.findall(r'"FILE:([^".]+)\.(\w+)"',
                                     line.split('//')[0], re.I):
            kinds = NATIVE.get(kind.upper(), (kind.upper(),))
            out.add(tuple(f'{stem.upper()}.{k}' for k in kinds))
    return out


def check_script(name, raw, source=None):
    """A script as it may enter a test tree or a patch."""
    found = made.check(name, raw)
    if source is None:
        return found
    for names in sorted(references(raw)):
        if not any(n in source for n in names):
            raise AssetError('E_MISSING', f'{name}: names {names[0]}, which '
                             'is not in the game')
    for word in re.findall(r'^// Scripts: (.*)$', text(raw), re.M):
        for stem in word.split():
            if f'{stem}.SRC' not in source and f'{stem}.RUN' not in source:
                raise AssetError('E_MISSING', f'{name}: needs {stem}.SRC')
    return found


# ---- test tree

def taken(source, name, stage=None):
    """Refuse an id that already belongs to something else."""
    there = [n for n in source.names() if n.rsplit('.', 1)[0] == name]
    ours = f'{name}.SRC' in there and made.header(
        source.read(f'{name}.SRC')) is not None
    if there and not ours:
        raise AssetError('E_COLLISION', f'{name}: the game already has '
                         + ', '.join(there) + '; choose another id')
    return ours


def build(found, stage, program=None, replace=False):
    """Put completed definitions into a test tree. Returns their manifests."""
    wanted = {f'{d["id"]}.SRC': npc_script.write(d) for d in found}
    files, runs = install(stage, wanted, 'npc ' + ' '.join(
        d['id'] for d in found), program, replace, npc_script.runtime())
    return [manifest(d, wanted[f'{d["id"]}.SRC'], stage.source(),
                     sorted(files), sorted(runs)) for d in found]


def install(stage, made_now, title, program=None, replace=False, shared=(),
            others=()):
    """Put made scripts into a test tree in one step, compiled when the tree
    is that of the game. shared: runtime scripts, others: {name: bytes} of
    pictures that come along. Returns ({name: bytes}, {name: bytes})."""
    source, wanted = stage.source(), {**dict(shared), **made_now}
    for name, raw in made_now.items():
        if taken(source, name[:-4]) and \
                npc_script.plain(source.read(name)) != raw and \
                not replace:
            raise AssetError('E_COLLISION', f'{name[:-4]}: is in the test '
                             'tree already; use --replace for a new version')
    files = {n: r for n, r in wanted.items()
             if n not in source or npc_script.plain(source.read(n)) != r}
    for n in files:
        if n[:-4] in npc.RUNTIME and n in source:
            raise AssetError('E_COLLISION', f'{n}: the game has another '
                             'version of this shared script; use the tool '
                             'that belongs to it')
    after, runs = patch.Overlay(source, {**dict(others), **files}), {}
    for n, r in files.items():
        check_script(n, r, after)
    if files and any(n.endswith('.RUN') for n in source.names()):
        runs = compile_scripts(after, sorted(files), compiler(program))
    stage.apply_all({**dict(others), **files}, title)
    for n, r in runs.items():
        stage.apply_built(n, r)
    return files, runs


def compile_stage(stage, program=None):
    """Make the RUN of every script that a patch brought. Returns names."""
    source = stage.source()
    names = sorted({c['name'] for c in stage.changes
                    if c['name'].endswith('.SRC')
                    and c['name'] in source and not stage.built(c['name'])})
    if not names or not any(n.endswith('.RUN') for n in source.names()):
        return []
    runs = compile_scripts(source, names, compiler(program))
    for name, raw in runs.items():
        stage.apply_built(name, raw)
    return sorted(runs)


def manifest(d, raw, source, files=(), runs=()):
    """Everything a person or a script wants to know about the result."""
    names = sorted({n for some in references(raw) for n in some
                    if n in source})
    scripts = re.findall(r'^// Scripts: (.*)$', text(raw), re.M)[0].split()
    items = {}
    for look in d['looks']:
        items.update({i[0]: i[1] for i in look.get('items', {}).values()})
    for x in npc.actions(d):
        items.update({i[0]: i[1] for i, _ in x['take'] + x['give']})
    bases = sorted({m for x in d['looks']
                    for m in x.get('pieces', [x['base']])
                    if m in source})
    b = d['body']
    return {
        'schema': 'sfpipe-npc-manifest', 'version': 1, 'id': d['id'],
        'name': d['name'], 'type': d['type'],
        'definition_sha256': npc_script.definition_hash(d),
        'script': {'name': f'{d["id"]}.SRC', 'sha256': sha256(raw),
                   'bytes': len(raw)},
        'rules': {
            'team': b['team'], 'recruitable': False, 'owner': 'nobody',
            **{k: b[k] for k in ('fights', 'follows', 'takes_damage',
                                 'blocks')},
            'experience': b['xp'],
            'drops': 'what it wears, or hearts' if b['team'] == 'monster'
            else 'nothing',
            'takes_or_gives_items': 'items' in d['needs']},
        'allowed': d['needs'], 'states': d['flags'],
        'states_of_others': d['other_flags'],
        'pages': [p['name'] for p in d['talk']['pages']] if d['talk'] else [],
        'looks': [x['name'] for x in d['looks']],
        'depends_on': {
            'scripts': {f'{n}.SRC': sha256(source.read(f'{n}.SRC'))
                        for n in scripts if f'{n}.SRC' in source},
            'files': {n: sha256(source.read(n)) for n in
                      sorted({*names, *bases}) if not n.endswith(
                          ('.SRC', '.RUN'))},
            'items': dict(sorted(items.items()))},
        'written': list(files), 'compiled': list(runs)}


# ---- rooms

class Floor:
    """The collision map of a room, in feet and room directions."""

    def __init__(self, source, room, name):
        self.grid = roomworld.heightmap(room, roomworld.assemble(
            source, room, name)[0]).astype(float)
        self.grid[self.grid == roomworld.EMPTY] = np.nan
        self.grid /= PER_FOOT
        self.size = len(self.grid)

    def cell(self, x, y):
        n = roomworld.PER_FOOT
        return int(self.size // 2 + n * y), int(self.size // 2 + n * x)

    def height(self, x, y):
        return float(self.grid[self.cell(x, y)])

    def steps(self, a, b):
        """Places half a foot apart, from a to b."""
        n = max(1, int(np.ceil(np.hypot(b[0] - a[0], b[1] - a[1]) * 2)))
        return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
                for i in range(n + 1)]

    def blocked(self, a, b):
        """The first place that a walk from a to b cannot enter, or None."""
        old = self.height(*a)
        for p in self.steps(a, b):
            z = self.height(*p)
            if not abs(z - old) <= STEP:
                return p
            old = z
        return None

    def around(self, x, y, radius):
        """Heights below a round body."""
        r, c = self.cell(x, y)
        n = int(np.ceil(radius * roomworld.PER_FOOT))
        y0, x0 = np.mgrid[-n:n + 1, -n:n + 1]
        near = np.hypot(x0, y0) <= radius * roomworld.PER_FOOT
        return self.grid[r + y0[near], c + x0[near]]

    def areas(self, starts, walls=()):
        """Which starts a player can walk between. walls: (x, y, radius)."""
        n = 2                           # one place per half foot
        low = self.grid[::n, ::n]
        shut = np.isnan(low)
        ys, xs = np.mgrid[:low.shape[0], :low.shape[1]]
        fx = (xs * n - self.size // 2) / roomworld.PER_FOOT
        fy = (ys * n - self.size // 2) / roomworld.PER_FOOT
        for x, y, r in walls:
            shut |= np.hypot(fx - x, fy - y) < r + BODY
        mark = np.zeros(low.shape, int)
        out = []
        for i, (x, y) in enumerate(starts, 1):
            r, c = (int(v) // n for v in self.cell(x, y))
            if shut[r, c]:
                out.append(None)
                continue
            if not mark[r, c]:
                _fill(mark, low, shut, r, c, i)
            out.append(int(mark[r, c]))
        return out


def _fill(mark, low, shut, r, c, number):
    """Everything that can be walked to from one place."""
    wide = low.shape[1]
    z, open_ = low.ravel().tolist(), (~shut).ravel().tolist()
    todo, done = [r * wide + c], {r * wide + c}
    while todo:
        i = todo.pop()
        for k in (i - 1, i + 1, i - wide, i + wide):
            if 0 <= k < len(z) and open_[k] and k not in done and \
                    abs(z[k] - z[i]) <= STEP:
                done.add(k)
                todo.append(k)
    mark.ravel()[list(done)] = number


def doors(room):
    """(number, middle, direction into the room) of every possible door."""
    points = [room.verts[v] / srf.UNIT for v, _ in room.walls]
    middle = np.mean(points, axis=0)[:2]
    out = []
    for i, (_, flags) in enumerate(room.walls):
        if flags & 15 < srf.FIRST_DOOR:
            continue
        a, b = points[i][:2], points[(i + 1) % len(points)][:2]
        way = np.array([a[1] - b[1], b[0] - a[0]])
        way = way / max(np.hypot(*way), 1e-6)
        at = (a + b) / 2
        out.append((i, at, way if way @ (middle - at) > 0 else -way))
    return out


def world_point(p, offset):
    """[front, right] of a post to a place in the room."""
    a = np.radians(p['facing'])
    front, right = offset
    return (p['at'][0] + front * np.sin(a) + right * np.cos(a),
            p['at'][1] + front * np.cos(a) - right * np.sin(a))


def facing(degrees):
    """Compass degrees to the byte of the object list."""
    return round(-degrees / 360 * 256) % 256


def check_place(d, p, room, floor, others, bodies):
    """Refuse a post that cannot work. Returns warnings."""
    name, (x, y) = p['room'], p['at']
    where = f'{d["id"]} at {x:g}, {y:g} in {name}'
    notes, b = [], d['body']
    z = floor.height(x, y)
    if np.isnan(z):
        raise AssetError('E_PLACE', f'{where}: there is no floor')
    below = floor.around(x, y, b['radius'])
    if np.isnan(below).any() or np.nanmax(below) - np.nanmin(below) > STEP:
        raise AssetError('E_PLACE', f'{where}: stands in a wall, a thing or '
                         'on a ledge; the floor there goes from '
                         f'{np.nanmin(below):.1f} to {np.nanmax(below):.1f} '
                         'feet')
    if room.water['type'] < len(srf.WATERS) and z < room.water['level']:
        raise AssetError('E_PLACE', f'{where}: is under '
                         f'{srf.WATERS[room.water["type"]]}')
    for other, at in others:
        far = np.hypot(at[0] - x, at[1] - y)
        if far < CLOSE:
            raise AssetError('E_COLLISION', f'{where}: {other} already '
                             f'stands {far:.1f} feet away')
    for number, at, way in doors(room):
        side = np.array([x, y]) - at
        along, off = side @ way, abs(side @ [-way[1], way[0]])
        if -1 < along < DOOR and off < 3 + b['radius']:
            raise AssetError('E_PLACE', f'{where}: stands in the door of '
                             f'wall {number}; keep {DOOR:g} feet free')
    before, first = (x, y), None
    route = [s['walk'] for s in d['routine'] if 'walk' in s]
    for to in route + route[:1]:
        to = world_point(p, to)
        stop = floor.blocked(before, to)
        if stop:
            raise AssetError('E_PLACE', f'{where}: cannot walk from '
                             f'{before[0]:.1f}, {before[1]:.1f} to '
                             f'{to[0]:.1f}, {to[1]:.1f}: a wall, a thing or '
                             f'a ledge at {stop[0]:.1f}, {stop[1]:.1f}')
        for body, at in bodies:
            path = np.array(floor.steps(before, to))
            if np.hypot(*(path - at).T).min() < CLOSE and first is None:
                first = body
                notes.append(f'{where}: walks through {body}')
        before = to
    gates = [tuple(at + way * 3) for _, at, way in doors(room)]
    if gates:
        *open_, here = floor.areas([*gates, (x, y)])
        if here not in open_:
            notes.append(f'{where}: no door leads there on foot')
    if b['blocks']:
        ways = [tuple(w) for w in room.waypoints / srf.UNIT
                if np.hypot(*(w - [x, y])) > b['radius'] + BODY + .5]
        open_, shut = (floor.areas(gates + ways, w) for w in (
            (), [(x, y, b['radius'])]))
        if len(set(shut) - {None}) > len(set(open_) - {None}) or any(
                o is not None and s is None for o, s in zip(
                    open_[:len(gates)], shut)):
            raise AssetError('E_PLACE', f'{where}: blocks the way through '
                             'the room for good; move it or write "blocks": '
                             'false')
    if d['talk']:
        for thing in (t for g in room.groups for t in g):
            if thing.name == 'PSHOP.RUN' and np.hypot(
                    thing.place[0] / 256 - x, thing.place[1] / 256 - y) < \
                    d['talk']['range'] / 2 + 4:
                notes.append(f'{where}: the conversation reaches the counter '
                             'of a shop; the shop goes first there')
    return notes


def place(d, stage, rooms=None):
    """Append a resident and its states to the rooms it names."""
    source, report = stage.source(), []
    todo = [p for p in d['place'] if rooms is None or p['room'] in rooms]
    if not todo:
        raise AssetError('E_PLACE', f'{d["id"]}: the definition names no '
                         '"place"' + (f' in {", ".join(rooms)}' if rooms
                                      else ''))
    if f'{d["id"]}.SRC' not in source:
        raise AssetError('E_MISSING', f'{d["id"]}: build it first')
    if d['needs'] != npc_script.header(source.read(f'{d["id"]}.SRC'))[
            'allowed'] or source.read(f'{d["id"]}.SRC') != \
            npc_script.write(d):
        raise AssetError('E_SCRIPT', f'{d["id"]}: the test tree has another '
                         'version; build it again with --replace')
    for name in dict.fromkeys(p['room'] for p in todo):
        raw, notes = room_with(d, source, name,
                               [p for p in todo if p['room'] == name], stage)
        entry = {'room': name, 'warnings': notes, 'changed': False}
        if raw != source.read(name):
            change = stage.apply(name, raw, f'npc {d["id"]}')
            entry.update(changed=True, before=change['before'],
                         after=change['after'])
        report.append(entry)
    return report


def room_with(d, source, name, posts, stage=None):
    """The bytes of a room with a resident in it, and warnings."""
    if name not in source:
        raise AssetError('E_MISSING', f'{name}: no such room')
    raw = source.read(name)
    old, room = srf.decode(raw, name), srf.decode(raw, name)
    if not room.groups:
        raise AssetError('E_PLACE', f'{name}: has no object list')
    me, floor, notes = f'{d["id"]}.RUN', Floor(source, old, name), []
    for number, things in enumerate(room.groups):
        # Its own older places are changed where they are: the save files of
        # the game know an object by its number in the list.
        mine = [i for i, t in enumerate(things) if t.name == me]
        others = [(t.name, np.array(t.place[:2]) / 256) for t in things
                  if t.kind != 'model' and t.name[:1] != 'P'
                  and t.name not in (me, FLAG)]
        bodies = [x for x in others if x[0] not in (
            'CCRATE.RUN', 'CBARREL.RUN')]
        for p in posts:
            if number == 0:
                notes += check_place(d, p, room, floor, others, bodies)
            others.append((me, np.array(p['at'])))
            thing = srf.Thing(me.encode().ljust(13, b'\0'),
                              0xF8 | p['look'], 0, facing(p['facing']),
                              (*(round(c * 256) for c in p['at']), round(
                                  floor.height(*p['at']) * 256)))
            if mine:
                things[mine.pop(0)] = thing
            else:
                things.append(thing)
        if mine:
            raise AssetError('E_PLACE', f'{name}: has {len(mine)} more {me} '
                             'than the definition; take the room back with '
                             '"stage revert" and place it again')
        states = {t.detail & 7: t for t in things if t.name == FLAG}
        for flag, value in d['flags'].items():
            owner = _owner(source, things, me, value)
            if owner:
                free = [i for i in range(npc.FLAGS) if i not in states]
                raise AssetError('E_COLLISION', f'{name}: state {value} '
                                 f'({flag}) already belongs to {owner}; '
                                 f'free there: {free}')
            if value not in states:
                x, y = posts[0]['at']
                things.append(srf.Thing(
                    FLAG.encode().ljust(13, b'\0'), 0xF8 | value, 0, 0,
                    (round(x * 256), round(y * 256),
                     round(floor.height(x, y) * 256))))
                states[value] = things[-1]
        for flag, value in d['other_flags'].items():
            if value not in states:
                raise AssetError('E_MISSING', f'{name}: state {value} '
                                 f'({flag}) of another resident is not in '
                                 'the room; place that one first')
        count = sum(t.kind != 'model' and t.name[:1] != 'P' for t in things)
        if count > srf.REMEMBERED:
            raise AssetError('E_LIMIT', f'{name}: {count} characters; the '
                             f'game remembers the first {srf.REMEMBERED} of a '
                             'room')
    new = srf.encode(room)
    srf.check(room, name, old)
    found = room_import.guard(old, room, ('objects',), source, name)
    if set(found['gameplay']) - {'objects'}:
        raise AssetError('E_GAMEPLAY', f'{name}: more than the list of '
                         'objects changed')
    return new, notes


def _owner(source, things, me, value):
    """Another resident of the room that owns a state."""
    for name in {t.name for t in things if t.name != me
                 and t.name.endswith('.RUN')}:
        script = name[:-4] + '.SRC'
        found = npc_script.header(source.read(script)) \
            if script in source else None
        if found and value in found['flags'].values():
            return name[:-4]
    return None
