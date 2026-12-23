"""A private test tree: apply an asset, look at it, take it back.

    STAGE/manifest.json     what was applied, with hashes before and after
    STAGE/tree/             a full copy of the source, the only place written
    STAGE/backup/           the file that each change replaced

Scripts come only from "sfassets.py npc". Their compiled RUN files are made by
the compiler of the game and never applied by hand.

The original datadir or archive is only read. Nothing here knows about saves.
"""
import json
import os
import re
import shutil
from pathlib import Path

from . import ddd, sdf, srf, textures
from .errors import AssetError
from .sdf import sha256

SCHEMA, VERSION = 'sfpipe-stage', 1
EDITABLE = ('DDD', 'PCX', 'JPG', 'SRF', 'SRC')
CHECKED = EDITABLE[:-1]     # what "roundtrip" can write again
COMPILED = 'compiled from '
HASH = re.compile('[0-9a-f]{64}')


def refuse_original(path, *sources):
    """Stop a write into an original tree or over an archive."""
    path = Path(path).resolve()
    for source in sources:
        if source is None:
            continue
        original = Path(source.path).resolve()
        if path == original or original in path.parents or (
                original.is_file() and path == original.parent):
            raise AssetError('E_PROTECTED', f'{path}: belongs to the source '
                             'that is being read; choose another folder')
    for folder in [path, *path.parents]:
        if folder.name.lower() == 'datadir':
            raise AssetError('E_PROTECTED', f'{path}: is inside a datadir')
    return path


class Stage:
    def __init__(self, path):
        self.path = Path(path)
        file = self.path / 'manifest.json'
        if not file.is_file():
            raise AssetError('E_MANIFEST', f'{path}: not a test tree, make '
                             'one with "stage new"')
        try:
            data = json.loads(file.read_text(encoding='utf-8'))
            ok = data['schema'] == SCHEMA and data['version'] == VERSION
            for change in data['changes'] if ok else []:
                sdf.check_name(change['name'])
                for key in ('before', 'after'):
                    if change[key] is not None and \
                            not HASH.fullmatch(change[key]):
                        raise ValueError(key)
                if not isinstance(change['number'], int):
                    raise ValueError('number')
        except (ValueError, KeyError, TypeError) as e:
            raise AssetError('E_MANIFEST', f'{file}: damaged ({e})') from None
        except AssetError as e:
            raise AssetError('E_MANIFEST', f'{file}: {e.message}') from None
        if not ok:
            raise AssetError('E_MANIFEST', f'{file}: unknown schema')
        self.data = data
        self.tree = self.path / 'tree'

    # ---- reading
    def source(self):
        return sdf.open_source(self.tree)

    @property
    def changes(self):
        return self.data['changes']

    def verify(self):
        """Problems found: files changed by hand, lost backups, bad assets."""
        out, expected, before = [], {}, {}
        for change in self.changes:
            expected[change['name']] = change['after']
            if change['before'] is not None:
                kept = self._backup(change)
                if not kept.is_file():
                    out.append(f'{kept.name}: the backup is gone')
                elif sha256(kept.read_bytes()) != change['before']:
                    out.append(f'{kept.name}: the backup was changed')
                else:
                    before.setdefault(change['name'], kept.read_bytes())
        source = self.source()
        for name, digest in expected.items():
            if name.endswith('.RUN') and name in source and \
                    not self.built(name[:-4] + '.SRC'):
                out.append(f'{name}: is not made from the script that is '
                           'there now; run "npc compile"')
            there = name in source
            if not there or sha256(source.read(name)) != digest:
                out.append(f'{name}: was changed outside this tool')
                continue
            try:
                check_asset(name, source.read(name), before.get(name), source)
            except AssetError as e:
                out.append(str(e))
        started = self.data['files']
        for name in sorted(set(started) | set(source.names())):
            if name in expected:
                continue
            if name not in source:
                out.append(f'{name}: is missing from the tree')
            elif name not in started:
                out.append(f'{name}: was added outside this tool')
            elif sha256(source.read(name)) != started[name]:
                out.append(f'{name}: was changed outside this tool')
        return out

    def built(self, script):
        """Was the RUN made from the X.SRC that is in the tree now?"""
        source, run = self.source(), script[:-4] + '.RUN'
        last = [c for c in self.changes if c['name'] == run]
        return bool(last) and run in source and script in source and \
            last[-1]['note'] == COMPILED + sha256(source.read(script))

    # ---- writing
    def apply_built(self, name, raw):
        """The RUN that the compiler made from the X.SRC in the tree."""
        script = name[:-4] + '.SRC'
        source = self.source()
        if not name.endswith('.RUN') or script not in source:
            raise AssetError('E_SCRIPT', f'{name}: has no script')
        check_asset(script, source.read(script), None, source)
        return self._put(name, raw, COMPILED + sha256(source.read(script)),
                         None if name not in source else source.read(name))

    def apply(self, name, raw, note='', replace=None):
        """Put a native file into the tree. Returns the manifest entry."""
        sdf.check_name(name)
        if name.rsplit('.', 1)[1] not in EDITABLE:
            raise AssetError('E_UNSUPPORTED', f'{name}: only models, '
                             'textures, rooms, and scripts of "npc" can be '
                             'applied')
        source = self.source()
        new = name not in source
        check_asset(name, raw, None if new else source.read(name), source)
        check_twins(source, name)
        if replace is True and new:
            raise AssetError('E_MISSING', f'{name}: nothing to replace')
        if replace is False and not new:
            raise AssetError('E_COLLISION', f'{name}: exists already')
        return self._put(name, raw, note, None if new else source.read(name))

    def _put(self, name, raw, note, old):
        new = old is None
        number = max([c['number'] for c in self.changes], default=0) + 1
        change = {'number': number, 'name': name,
                  'before': None if new else sha256(old),
                  'after': sha256(raw), 'bytes': len(raw), 'note': note}
        if not new:
            (self.path / 'backup').mkdir(exist_ok=True)
            self._backup(change).write_bytes(old)
        self.changes.append(change)
        self._write(name, raw)
        self._save()
        return change

    def apply_all(self, files, note=''):
        """Files that name each other: all are checked before one is put."""
        from .patch import Overlay
        source = self.source()
        after = Overlay(source, files)
        for name, raw in files.items():
            sdf.check_name(name)
            if name.rsplit('.', 1)[1] not in EDITABLE:
                raise AssetError('E_UNSUPPORTED', f'{name}: cannot be applied')
            check_asset(name, raw, source.read(name) if name in source
                        else None, after)
            check_twins(source, name)
        return [self._put(name, raw, note, source.read(name)
                          if name in source else None)
                for name, raw in files.items()]

    def revert(self, name=None):
        """Undo the changes of one asset, or all. Returns the names."""
        names = {name, name[:-4] + '.RUN'} if name and \
            name.endswith('.SRC') else {name}
        todo = [c for c in self.changes if name is None or c['name'] in names]
        if name is not None and not todo:
            raise AssetError('E_MISSING', f'{name}: no change to undo')
        done = []
        for change in reversed(todo):
            self.undo(change)
            done.append(change['name'])
        return done

    def undo(self, change):
        """Take back one change; it has to be the last one of its asset."""
        target = self.tree / change['name']
        if not target.is_file() or \
                sha256(target.read_bytes()) != change['after']:
            raise AssetError('E_MANIFEST', f'{change["name"]}: was '
                             'changed outside this tool, not undone')
        if change['before'] is None:
            target.unlink()
        else:
            kept = self._backup(change)
            old = kept.read_bytes() if kept.is_file() else b''
            if sha256(old) != change['before']:
                raise AssetError('E_MANIFEST', f'{kept}: the backup is '
                                 'gone or changed')
            self._write(change['name'], old)
        self.changes.remove(change)
        self._save()
        if change['before'] is not None:
            self._backup(change).unlink()

    def package(self, path=None):
        """Pack the tree as a data file for a test copy of the game."""
        path = Path(path) if path else self.path / 'datafile.sdf'
        if path.exists() and path.resolve().parent != self.path.resolve():
            raise AssetError('E_PROTECTED', f'{path}: exists already')
        problems = self.verify()
        if problems:
            raise AssetError('E_MANIFEST', '; '.join(problems))
        sdf.write_archive(self.source(), path)
        packed, source = sdf.open_source(path), self.source()
        for name in source.names():
            if name.endswith(('.SRC', '.TXT')):
                same = sdf.text(packed.read(name)) == \
                    sdf.text(source.read(name))
            else:
                same = packed.read(name) == source.read(name)
            if not same:
                raise AssetError('E_SDF', f'{name}: did not survive packing')
        return path

    def _backup(self, change):
        return self.path / 'backup' / f'{change["number"]:04}-{change["name"]}'

    def _write(self, name, raw):
        part = self.path / 'writing.tmp'
        part.write_bytes(raw)
        os.replace(part, self.tree / name)

    def _save(self):
        part = self.path / 'manifest.tmp'
        part.write_text(json.dumps(self.data, indent=1) + '\n',
                        encoding='utf-8')
        os.replace(part, self.path / 'manifest.json')


def new(path, source):
    """Copy a source into a new test tree."""
    path = refuse_original(path, source)
    if path.exists() and (not path.is_dir() or any(path.iterdir())):
        raise AssetError('E_PROTECTED', f'{path}: is not empty')
    tree = path / 'tree'
    tree.mkdir(parents=True)
    files = {}
    try:
        for name in source.names():
            raw = source.read(name)
            (tree / name).write_bytes(raw)
            files[name] = sha256(raw)
        (path / 'manifest.json').write_text(json.dumps({
            'schema': SCHEMA, 'version': VERSION, 'source_kind': source.kind,
            'source_name': Path(source.path).name, 'changes': [],
            'files': files}, indent=1) + '\n', encoding='utf-8')
    except OSError:
        shutil.rmtree(path, ignore_errors=True)
        raise
    return Stage(path)


def check_asset(name, raw, known=None, source=None):
    """Decode a native file as strictly as the engine needs it. With a source,
    also what a room takes from other files."""
    kind = name.rsplit('.', 1)[1]
    if kind == 'DDD':
        old = ddd.decode(known, name) if known else None
        ddd.check(ddd.decode(raw, name), name, old)
    elif kind in ('PCX', 'JPG'):
        textures.decode(raw, name)
    elif kind == 'SRF':
        from . import room_import, roomworld
        old = srf.decode(known, name) if known else None
        room = srf.decode(raw, name)
        srf.check(room, name, old)
        if source is not None:
            room_import.check_references(source, room, name, old)
            roomworld.check_loaded(source, room, name, old)
    elif kind == 'SRC':
        from . import npc, npc_game, npc_script
        if known and name[:-4] not in npc.RUNTIME and \
                npc_script.header(known) is None:
            raise AssetError('E_COLLISION', f'{name}: is a script of the game '
                             'and stays as it is; choose another id')
        npc_game.check_script(name, raw, source)


def permissions(name, raw):
    """What a script made by "npc" was allowed to do."""
    from . import npc_script
    return sorted(npc_script.check(name, raw)['allowed'])


def check_twins(source, name):
    """X.PCX and X.JPG both become X.RGB in the engine."""
    stem, kind = name.rsplit('.', 1)
    other = {'PCX': 'JPG', 'JPG': 'PCX'}.get(kind)
    if other and name not in source and f'{stem}.{other}' in source:
        raise AssetError('E_COLLISION', f'{name}: {stem}.{other} exists, and '
                         'both would be the same texture in the game')
