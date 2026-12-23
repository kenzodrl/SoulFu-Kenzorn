"""Patches: one JSON file that changes assets, can be checked, and undone.

A patch keeps, for every asset, the hash before and after and only the bytes
that differ, old and new. So it fits exactly one version of a file, gives
exactly one result, and works backwards without a backup. The same edit makes
the same patch, byte by byte: there is no date and no path in it. Needs
neither Blender nor the GLB. Scripts travel as SRC: the RUN is made again
from it by "npc compile" or by the build of the game.
"""
import base64
import binascii
import json
import os
from pathlib import Path

from . import room_import, roomworld, sdf, srf, staging
from .errors import AssetError
from .sdf import sha256

SCHEMA, VERSION = 'sfpipe-patch', 1
JOIN = 12               # shorter equal runs are kept inside one edit
# Every file comes after the ones that it names.
ORDER = {'PCX': 0, 'JPG': 0, 'DDD': 1, 'SRC': 2, 'SRF': 3}


class Overlay:
    """A source with some files changed, nothing is written."""
    kind = 'overlay'

    def __init__(self, source, files):
        self.source, self.path = source, source.path
        self.files = files              # name to bytes, None is removed

    def names(self):
        return sorted({n for n in self.source.names()
                       if self.files.get(n, b'') is not None}
                      | {n for n, raw in self.files.items()
                         if raw is not None})

    def read(self, name):
        if name in self.files and self.files[name] is not None:
            return self.files[name]
        if name in self.files:
            raise AssetError('E_MISSING', f'{name}: was removed')
        return self.source.read(name)

    def __contains__(self, name):
        return self.files[name] is not None if name in self.files else \
            name in self.source


class Lines(Overlay):
    """The same scripts from a folder and from an archive, which keeps a zero
    in place of the end of a line."""

    def __init__(self, source):
        super().__init__(source, {})

    def read(self, name):
        raw = super().read(name)
        return raw.replace(b'\0', b'\n') if name.endswith(
            ('.SRC', '.TXT')) else raw


def _text(raw):
    return base64.b64encode(raw).decode('ascii')


def _sections(name, raw):
    """Cut points where an insert in one list does not shift the next."""
    if not name.endswith('.SRF'):
        return [0, len(raw)]
    word = [int.from_bytes(raw[i:i + 4], 'big') for i in range(40, 84, 4)]
    return [0, *sorted(w for w in word if w), len(raw)]


def _edits(name, old, new):
    a, b, out = _sections(name, old), _sections(name, new), []
    if len(a) != len(b):
        a, b = [0, len(old)], [0, len(new)]
    for i in range(len(a) - 1):
        x, y, at = old[a[i]:a[i + 1]], new[b[i]:b[i + 1]], a[i]
        if x == y:
            continue
        if len(x) != len(y):
            head = 0
            while head < min(len(x), len(y)) and x[head] == y[head]:
                head += 1
            tail = 0
            while tail < min(len(x), len(y)) - head and \
                    x[-1 - tail] == y[-1 - tail]:
                tail += 1
            out.append((at + head, x[head:len(x) - tail],
                        y[head:len(y) - tail]))
            continue
        runs = []
        for k in (k for k in range(len(x)) if x[k] != y[k]):
            if runs and k - runs[-1][1] <= JOIN:
                runs[-1][1] = k + 1
            else:
                runs.append([k, k + 1])
        out += [(at + s, x[s:e], y[s:e]) for s, e in runs]
    return [{'at': at, 'old': _text(x), 'new': _text(y)} for at, x, y in out]


def _digest(data):
    body = {k: v for k, v in data.items() if k != 'sha256'}
    return sha256(json.dumps(body, sort_keys=True).encode())


def make(before, after, names=(), title=''):
    """The patch that turns the assets of one source into the other's."""
    before, after = Lines(before), Lines(after)
    names = [n.upper() for n in names] or [
        n for n in sorted(set(before.names()) | set(after.names()))
        if n not in before or n not in after
        or before.read(n) != after.read(n)]
    names = [n for n in names if not n.endswith('.RUN')
             or n[:-4] + '.SRC' not in names]
    files = []
    for name in sorted(names, key=lambda n: (ORDER.get(n[-3:], 9), n)):
        if name.rsplit('.', 1)[-1] not in ORDER:
            raise AssetError('E_UNSUPPORTED', f'{name}: a patch holds rooms, '
                             'models, textures and scripts of "npc"; name '
                             'the assets to take')
        old = before.read(name) if name in before else None
        if name not in after:
            raise AssetError('E_UNSUPPORTED', f'{name}: a patch does not '
                             'remove assets')
        new = after.read(name)
        if old == new:
            continue
        staging.check_asset(name, new, old, after)
        entry = {'name': name, 'before': old and _facts(old),
                 'after': _facts(new)}
        if old is None:
            entry['new_file'] = _text(new)
        else:
            entry['edits'] = _edits(name, old, new)
        if name.endswith('.SRF') and old is not None:
            entry['room'] = _room_facts(name, old, new, before, after)
        if name.endswith('.DDD') and old is not None:
            effect = room_import.model_effect(before, after, name)
            if effect:
                entry['rooms'] = effect
        if name.endswith('.SRC'):
            entry['allowed'] = staging.permissions(name, new)
        files.append(entry)
    if not files:
        raise AssetError('E_PATCH', 'the two sources are the same')
    data = {'schema': SCHEMA, 'version': VERSION, 'title': title,
            'needs': sorted({k for f in files for k in f.get(
                'room', {}).get('gameplay', {})} | {
                    'collision' for f in files if 'rooms' in f} | {
                        w for f in files for w in f.get('allowed', ())}),
            'files': files}
    return {**data, 'sha256': _digest(data)}


def _facts(raw):
    return {'sha256': sha256(raw), 'bytes': len(raw)}


def _map_hash(source, name, raw):
    room = srf.decode(raw, name)
    return sha256(roomworld.heightmap(room, roomworld.assemble(
        source, room, name)[0]).astype('<i2').tobytes())


def _room_facts(name, old, new, before, after):
    found = room_import.guard(
        srf.decode(old, name), srf.decode(new, name), room_import.ALLOW,
        after, name)
    return {'visual': found['visual'], 'gameplay': found['gameplay'],
            'collision_map': [_map_hash(before, name, old),
                              _map_hash(after, name, new)]}


def to_text(data):
    return json.dumps(data, indent=1, ensure_ascii=False) + '\n'


def load(path):
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        ok = data['schema'] == SCHEMA and data['version'] == VERSION
        if ok and data['sha256'] != _digest(data):
            raise AssetError('E_PATCH', f'{path}: was changed by hand or '
                             'damaged on the way')
        for f in data['files'] if ok else ():
            sdf.check_name(f['name'])
            if ('new_file' in f) != (f['before'] is None):
                raise ValueError('before')
    except OSError:
        raise AssetError('E_MISSING', f'{path}: cannot be read') from None
    except (ValueError, KeyError, TypeError) as e:
        raise AssetError('E_PATCH', f'{path}: not a patch ({e!r})') from None
    if not ok:
        raise AssetError('E_PATCH', f'{path}: made by another version')
    return data


def _turn(f, raw, back):
    """One asset after the patch, or before it when `back`."""
    name = f['name']
    start, end = (f['after'], f['before']) if back else \
        (f['before'], f['after'])
    try:
        if start is None:
            new = base64.b64decode(f['new_file'], validate=True)
        elif end is None:
            new = None
        else:
            out, at, shift = [], 0, 0
            for e in f['edits']:
                old, put = (base64.b64decode(e[k], validate=True)
                            for k in (('new', 'old') if back else
                                      ('old', 'new')))
                place = e['at'] + (shift if back else 0)
                if raw[place:place + len(old)] != old or place < at:
                    raise AssetError('E_PATCH', f'{name}: byte {place} is not '
                                     'what the patch expects')
                out += [raw[at:place], put]
                at = place + len(old)
                shift += len(old) - len(put) if back else 0
            new = b''.join([*out, raw[at:]])
    except (binascii.Error, KeyError, TypeError) as e:
        raise AssetError('E_PATCH', f'{name}: damaged ({e!r})') from None
    if new is not None and _facts(new) != end:
        raise AssetError('E_PATCH', f'{name}: the result is not the one the '
                         'patch promises')
    return new


def results(data, source, back=False):
    """{name: bytes or None} after the patch. Checks everything first."""
    source = Lines(source)
    out = {}
    for f in data['files']:
        name = f['name']
        start, end = (f['after'], f['before']) if back else \
            (f['before'], f['after'])
        there = source.read(name) if name in source else None
        now = there and _facts(there)
        if now != start:
            done = 'not applied here' if back else 'applied already'
            raise AssetError('E_PATCH', f'{name}: the patch is {done}'
                             if now == end else f'{name}: is another version; '
                             'the patch needs ' + (
                                 'no such file' if start is None else
                                 f'sha256 {start["sha256"][:16]}..., found '
                                 + (sha256(there)[:16] + '...' if there
                                    else 'none')))
        if there is None:
            staging.check_twins(source, name)
        out[name] = _turn(f, there, back)
        if there is not None and out[name] is not None and \
                _turn(f, out[name], not back) != there:
            raise AssetError('E_PATCH', f'{name}: would not work backwards')
    after = Overlay(source, out)
    for name, raw in out.items():
        if raw is not None:
            staging.check_asset(name, raw, source.read(name)
                                if name in source else None, after)
            # The header of a script tells what it may do, not the patch.
            if name.endswith('.SRC') and not back and not set(
                    staging.permissions(name, raw)) <= set(data['needs']):
                raise AssetError('E_PATCH', f'{name}: may do more than the '
                                 'patch says')
    return out


def check(data, source, back=False, allow=None):
    """What the patch would do. `allow` None only tells, a list refuses."""
    out = results(data, source, back)
    if allow is not None and not back:
        missing = sorted(set(data['needs']) - set(allow))
        if missing:
            raise AssetError('E_GAMEPLAY', 'the patch changes how the game '
                             'plays: ' + ', '.join(missing) + '; allow it '
                             'with ' + ' '.join(f'--allow {m}'
                                                for m in missing))
    return {'title': data['title'], 'patch_sha256': data['sha256'],
            'changes_gameplay': data['needs'], 'files': [{
                'name': n, 'after': raw and sha256(raw),
                'bytes': raw and len(raw)} for n, raw in out.items()]}, out


def to_stage(data, stage, back=False, allow=()):
    """Apply to a test tree, all files or none."""
    source = stage.source()
    report, out = check(data, source, back, allow)
    if back:
        last = {c['name']: c for c in stage.changes}
        for f in data['files']:
            c = last.get(f['name'])
            if not c or c['after'] != f['after']['sha256'] or \
                    c['before'] != (f['before'] and f['before']['sha256']):
                raise AssetError('E_PATCH', f'{f["name"]}: the last change in '
                                 'this test tree is another one')
        for f in reversed(data['files']):
            run = f['name'][:-4] + '.RUN'
            if f['name'].endswith('.SRC') and run in last:
                stage.undo(last[run])
            stage.undo(last[f['name']])
        return report
    stage.apply_all(out, f'patch {data["title"]}'.strip())
    return report


def in_place(data, folder, back=False, allow=()):
    """Write into a plain datadir. Only for a caller who said so."""
    source = sdf.open_source(folder)
    if source.kind != 'folder':
        raise AssetError('E_UNSUPPORTED', f'{folder}: only a datadir folder '
                         'can be changed in place; unpack the archive first')
    report, out = check(data, source, back, allow)
    for name, raw in out.items():
        path = source.files.get(name, Path(folder) / name)
        if raw is None:
            path.unlink()
            continue
        part = path.with_name(path.name + '.part')
        part.write_bytes(raw)
        os.replace(part, path)
    return report
