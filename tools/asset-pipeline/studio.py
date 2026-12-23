#!/usr/bin/env python3
"""Kenzorn Studio: one bench for everything that is made for the game.

  studio.py                         the modules and their commands
  studio.py doctor [GAME.sdf]       what works on this computer
  studio.py [MODULE] COMMAND ...    the same commands as sfassets.py
  studio.py COMMAND --help          what a command takes

The Studio works outside of the game and is never part of it. Every edit goes
into a test tree, can be packed as a patch, and undone. docs/KENZORN-STUDIO.md
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import sfassets
from sfpipe import cli, modules
from sfpipe.errors import AssetError

SHARED = ('stage', 'patch', 'codes')
ROOT = Path(__file__).resolve().parents[2]
BUILD = '.github/workflows/windows-build.yml'
# What the examples are called: KXWARD.RUN, =KXCROS.PCX, MPKXSTON.PCX...
TEST_NAME = re.compile(r'[=\-+]?(MP|P)?KX')


def overview():
    print(__doc__)
    for name, m in modules.load().items():
        print(f'{name:10} {m.TITLE}\n{"":10} commands: '
              + ', '.join(m.COMMANDS) + f'\n{"":10} {m.DOC}')
    print(f'{"shared":10} Test trees, patches and error codes\n{"":10} '
          'commands: ' + ', '.join(SHARED))
    return 0


def apart(source=None):
    """The bench must never travel with the game: neither the build that
    players get may use it, nor a game hold what the examples make."""
    build = ROOT / BUILD
    if not build.is_file():
        raise AssetError('E_MISSING', f'{BUILD}: not found, cannot tell')
    text = build.read_text('utf-8')
    done = subprocess.run(
        ['git', 'grep', '-l', '-E', 'sfpipe|sfassets|asset-pipeline', '--',
         ':/', ':!/tools/asset-pipeline', ':!/docs', ':!/.github'], cwd=ROOT,
        capture_output=True, text=True)
    if done.returncode > 1:
        raise AssetError('E_TOOL', f'git: {done.stderr.strip()}')
    # Lots may be authored with the tool; the build must not run them.
    users = [f for f in done.stdout.split() if f in text]
    users += [w for w in ('asset-pipeline', 'sfpipe', 'sfassets') if w in text]
    if users:
        raise AssetError('E_PERMIT', f'{BUILD} uses ' + ', '.join(users))
    if source is None:
        return f'{BUILD} does not use it'
    strange = [n for n in source.names()
               if TEST_NAME.match(n) or n.endswith(('.PY', '.JSON'))]
    if strange:
        raise AssetError('E_PERMIT', 'in the game: ' + ', '.join(strange))
    return f'{BUILD} does not use it, and the game holds none of its files'


def doctor(game=None):
    """Says for every tool whether it is there, and what is lost without."""
    from sfpipe import npc_game
    out, ok = {}, True

    def test(name, needed_for, action):
        try:
            out[name] = {'ok': True, 'found': str(action())}
        except Exception as e:      # any failure is an answer here
            out[name] = {'ok': False, 'needed_for': needed_for,
                         'problem': str(e)}
        return out[name]['ok']

    def library(name):
        return lambda: getattr(__import__(name), '__version__', 'installed')

    def program(variable, *names):
        def find():
            for n in (os.environ.get(variable), *names):
                if n and shutil.which(n):
                    return shutil.which(n)
            raise AssetError('E_TOOL', f'not found; set {variable}')
        return find
    ok &= test('numpy', 'everything', library('numpy'))
    ok &= test('Pillow', 'everything', library('PIL'))
    preview = os.environ.get('SFPIPE_PREVIEW')
    test('sfpreview', 'pictures from the engine',
         program('SFPIPE_PREVIEW'))
    test('ssc', 'compiling scripts', npc_game.compiler)
    test('sfplay', 'playing with residents', program(
        'SFPIPE_PLAY', *([str(Path(preview).with_name('sfplay'))]
                         if preview else [])))
    test('blender', '.blend files and pictures from Blender', program(
        'SFPIPE_BLENDER', 'blender'))
    if not os.environ.get('DISPLAY'):
        test('xvfb-run', 'pictures without a screen', program(
            '', 'xvfb-run'))
    if game:
        def read():
            source = cli.source_of(game)
            runs = sum(n.endswith('.RUN') for n in source.names())
            return f'{len(source.names())} files, {runs} compiled scripts'
        ok &= test('game', 'everything', read)
        if out['sfpreview']['ok'] and out['game']['ok']:
            def draw():
                from sfpipe import lab, native
                source = cli.archive_of(game)
                with lab.archive(source) as a:
                    native.run(preview, a.path, [lab.load('grass')],
                               (64, 48))
                return 'the engine loads a room'
            test('engine', 'pictures from the engine', draw)
    ok &= test('apart_from_the_game', 'keeping the bench out of the game',
               lambda: apart(cli.source_of(game) if game else None))
    cli.show(out)
    return 0 if ok else 1


def main(words=None):
    words = list(sys.argv[1:] if words is None else words)
    if not words or words == ['modules']:
        return overview()
    if words[0] == 'doctor' and '--help' not in words:
        return doctor(*words[1:2])
    if words[0] in ('doctor', '--help', '-h'):
        return overview()
    if words[0] in modules.load() and len(words) > 1:
        module, words = modules.load()[words[0]], words[1:]
        if words[0] not in (*module.COMMANDS, *SHARED, '--help'):
            print(f'[E_UNSUPPORTED] {words[0]}: this module has '
                  + ', '.join(module.COMMANDS), file=sys.stderr)
            return 2
    return sfassets.main(words)


if __name__ == '__main__':
    sys.exit(main())
