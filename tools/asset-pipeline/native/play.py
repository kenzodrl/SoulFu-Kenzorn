#!/usr/bin/env python3
"""Play a few seconds of the real game with a data file, and take pictures.

    python3 native/play.py SFPLAY DATAFILE OUT [SCRIPT] [--compare OTHER]
                           [--home FOLDER]

SFPLAY is made by build.py. The game runs in OUT with an empty home folder, so
no settings or saves of a person are read. Exit code 1 when a step of the
script fails; OUT/probe.log says which one. With --compare the same script
runs with another data file and OUT/compare.png shows both. --home continues
with a copy of the home folder of an earlier run, to load its save.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent


def play(program, archive, out, script, home=None, seed=None):
    """seed: always the same luck, and one step of the game for a picture."""
    out.mkdir(parents=True)
    if home:
        shutil.copytree(home, out / 'home')
    else:
        (out / 'home').mkdir()
    shutil.copy(program, out / 'sfplay')
    shutil.copy(archive, out / 'datafile.sdf')
    shutil.copy(script, out / 'script.txt')
    env = {'PATH': os.environ['PATH'], 'HOME': str(out / 'home'),
           'KZ_TEST_PROFILE': str(out / 'home'),
           'KZ_NAV_SCRIPT': 'script.txt', 'SDL_AUDIODRIVER': 'dummy',
           'LIBGL_ALWAYS_SOFTWARE': '1'}
    if seed is not None:
        env['KZ_NAV_SEED'] = str(seed)
    # As large as the window of a new game: on a larger screen the game asks
    # for all of it, and without a window manager only a part is drawn.
    return subprocess.Popen(
        ['xvfb-run', '-a', '-s', '-screen 0 1024x768x24', './sfplay'],
        cwd=out, env=env, stdout=(out / 'out.log').open('w'),
        stderr=subprocess.STDOUT)


def finish(run, out):
    try:
        status = run.wait(180)
    except subprocess.TimeoutExpired:
        run.kill()
        status = 'timeout'
    log = out / 'probe.log'
    lines = log.read_text().split() if log.is_file() else []
    (out / 'datafile.sdf').unlink()
    (out / 'sfplay').unlink()
    return status == 0 and lines[-1:] == ['COMPLETE']


def pictures(out):
    """The pictures of the script, in its order."""
    names = [w.split()[1] for w in (out / 'script.txt').read_text().split('\n')
             if w.startswith('shot ')]
    shots = []
    for name in names:
        with Image.open(out / f'{name}.bmp') as im:
            shots.append(im.convert('RGB').crop((312, 224, 712, 624)))
    return shots


def main():
    ask = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ask.add_argument('program', type=Path)
    ask.add_argument('archive', type=Path)
    ask.add_argument('out', type=Path)
    ask.add_argument('script', type=Path, nargs='?', default=HERE / 'play.txt')
    ask.add_argument('--compare', type=Path)
    ask.add_argument('--home', type=Path)
    args = ask.parse_args()
    if args.out.exists() and any(args.out.iterdir()):
        sys.exit(f'{args.out}: choose a new or empty folder')
    out = args.out.resolve()
    todo = {'new': args.archive}
    if args.compare:
        todo = {'old': args.compare, **todo}
    runs = {k: play(args.program, v, out / k, args.script, args.home)
            for k, v in todo.items()}
    good = {k: finish(run, out / k) for k, run in runs.items()}
    for k, ok in good.items():
        print(k, 'ok' if ok else f'FAILED, see {out / k}')
    if not all(good.values()):
        sys.exit(1)
    rows = [pictures(out / k) for k in runs]
    if not rows[0]:
        return
    sheet = Image.new('RGB', (400 * len(rows[0]), 400 * len(rows)))
    for y, row in enumerate(rows):
        for x, im in enumerate(row):
            sheet.paste(im, (x * 400, y * 400))
    sheet.save(out / 'compare.png')
    print(out / 'compare.png')


if __name__ == '__main__':
    main()
