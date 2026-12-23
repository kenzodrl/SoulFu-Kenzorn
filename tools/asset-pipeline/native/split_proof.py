#!/usr/bin/env python3
"""Effects with two, three and four local players, on one shared screen and
on a split one, step by step.

    python3 native/split_proof.py SOURCE_TREE QA OUT [2|3|4 ...]
        [DEFINITION ...]

SOURCE_TREE is that of a build, made by build.py, of a version of the game
that has the split screen (v0.39 and later), and QA the folder qa/nav of that
version. The same players press the same buttons with the same luck

  * with a shared and with a split screen: every byte of every character and
    particle, every sound and the random numbers have to be equal in every
    step, or the number of views changes the game;
  * with and without effects: the characters and the random numbers have to be
    equal, or an effect does more than it shows.

Exit code 1 when one of them is not. OUT gets report.json and pictures.
"""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import play                                                      # noqa: E402
from sfpipe import effect_game, patch, sdf                       # noqa: E402

START = {2: '_two.txt', 3: '_three.txt', 4: '_four.txt'}
SPOTS = '''spot 0 -14 -6
spot 1 14 -6
spot 2 6 14
spot 3 -8 -14
'''.splitlines()
LINE = re.compile(r'(\d+) room (\S+) random (\d+) characters (\d+ \S+) '
                  r'particles (\d+) (\S+) sounds (\d+ \S+)')


def script(qa, heroes, split, calls, long):
    """Everybody walks, jumps and fights; the effects start in between."""
    fight = ['tap 0 A 3', 'tap 1 X 2', 'wait 40', 'tap 0 LB', 'wait 20',
             'tap 0 B 2', 'wait 60', 'tap 1 A 4']
    out = [f'# {heroes} players, lockstep', (qa / START[heroes]).read_text(),
           'window 640 360', f'config 103 {split:d}', *SPOTS[:heroes],
           'foe CPORC 0 0', 'foe CZOMBI 10 8', 'wait 5',
           f'expect split = {heroes if split else 0}', 'trace on', 'wait 30',
           *calls, 'wait 25', 'shot effects', *fight, *calls, 'wait 45',
           'shot again', f'wait {long}', 'trace off']
    return '\n'.join([*out, 'pass traced', 'quit', ''])


def calls(found, heroes):
    """Every effect on somebody, spread over the players."""
    way = {'character': 'EFFECT', 'place': 'AT'}
    return [f'effect {d["id"]} {way[d["anchor"]]} {i % heroes}'
            for i, d in enumerate(d for d in found if d['anchor'] in way)]


def read(folder):
    out = [LINE.fullmatch(x) for x in (folder / 'trace.log').read_text(
        ).splitlines()]
    if not out or None in out:
        raise SystemExit(f'{folder}/trace.log: not a trace')
    return [dict(zip(('step', 'room', 'random', 'characters', 'count',
                      'particles', 'sounds'), m.groups())) for m in out]


def main(tree, qa, out, files, players=tuple(START)):
    tree, qa, out = Path(tree).resolve(), Path(qa), Path(out).resolve()
    out.mkdir(parents=True)
    source = sdf.open_source(tree / 'datafile.sdf')
    files = files or sorted((HERE.parent / 'examples/effects').glob('*.json'))
    # An endless effect at a place would still be there at the end.
    found = [d for d in effect_game.load(files, source) if d['ticks']]
    made = effect_game.together(source, found, tree / 'ssc/ssc')
    game = out / 'effects.sdf'
    sdf.write_archive(patch.Overlay(source, made), game)

    # Until the last particle has to be gone.
    long = max(d['forecast']['gone_after_ticks'] for d in found) + 20

    def run(work):
        heroes, split, shown = work
        name = f'{heroes}-{"split" if split else "shared"}' + (
            '' if shown else '-without')
        text = out / f'{name}.txt'
        text.write_text(script(qa, heroes, split,
                               calls(found, heroes) if shown else [], long))
        folder = out / name
        if not play.finish(play.play(tree / 'sfplay', game, folder, text,
                                     seed=1), folder):
            raise SystemExit(f'{folder}: the play stopped, see probe.log')
        for shot in ('effects', 'again'):
            with Image.open(folder / f'{shot}.bmp') as picture:
                picture.convert('RGB').save(out / f'{name}-{shot}.png')
        return work, read(folder)
    jobs = [(h, s, e) for h in players for s in (False, True)
            for e in (True, False)]
    with ThreadPoolExecutor(3) as pool:
        traces = dict(pool.map(run, jobs))
    game.unlink()
    report = {'effects': [d['id'] for d in found if d['anchor'] in (
        'character', 'place')], 'players': {}}
    for h in players:
        a, b = traces[h, False, True], traces[h, True, True]
        plain = traces[h, True, False]
        report['players'][h] = {
            'steps': len(a),
            'shared_and_split_are_the_same_game': a == b,
            'characters_as_without_effects': [x['characters'] for x in b]
            == [x['characters'] for x in plain],
            'luck_as_without_effects': [x['random'] for x in b]
            == [x['random'] for x in plain],
            'most_particles': max(int(x['count']) for x in b),
            'most_without_effects': max(int(x['count']) for x in plain),
            'left_at_the_end': int(b[-1]['count']) - int(plain[-1]['count'])}
    report['ok'] = all(v is not False and p['left_at_the_end'] == 0
                       for p in report['players'].values()
                       for v in p.values())
    (out / 'report.json').write_text(json.dumps(report, indent=1) + '\n')
    print(json.dumps(report, indent=1))
    return 0 if report['ok'] else 1


if __name__ == '__main__':
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    some = tuple(int(a) for a in sys.argv[4:] if a.isdigit())
    sys.exit(main(*sys.argv[1:4], [a for a in sys.argv[4:]
                                   if not a.isdigit()], some or tuple(START)))
