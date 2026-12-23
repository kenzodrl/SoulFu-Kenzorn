"""An effect in the real engine: a film to pause and step through, other
floors and distances, and proof that it only shows things.

Everything happens in the halls of lab.py, with the same seed and the same
steps, so the only thing that differs between two runs is the effect.
"""
import base64
import html
import io
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import effects, lab, native
from .errors import AssetError

STEP = 4                        # steps of the game between two pictures
QUIET = 20                      # steps before the effect begins
LONGEST = 160                   # pictures of one film
ENDLESS = 8                     # seconds filmed of an effect without an end
SHOT = {'from': (12, -1, 4), 'speed': (-36, 0, 6), 'ticks': 52}
AGREE = ('step', 'particles', 'seen', 'all', 'dice', 'characters', 'own')


def length(d):
    """Steps of the game until everything is gone, or enough of it."""
    if d['anchor'] == 'projectile':
        end = max([effects.closing(d, k) for k in (1, 2)] + [
            x['life'] for x in d['layers']])
        return SHOT['ticks'] + end + 6
    return d['forecast']['gone_after_ticks'] + 6 \
        if d['forecast']['gone_after_ticks'] else effects.ticks(ENDLESS)


def scene(d, floor):
    p = d['preview']
    out = [lab.load(floor),
           f'actor {p["actor"]} 0 0 {p["turn"]} 1 {p["class"]}']
    if any(p['walk']):
        # It passes the middle in the middle of the film.
        half = min(length(d), 400) / effects.TICKS / 2
        out[1] = f'actor {p["actor"]} {-p["walk"][0] * half:.3f} ' \
            f'{-p["walk"][1] * half:.3f} {p["turn"]} 1 {p["class"]}'
        out.append('walk 0 {} {}'.format(*p['walk']))
    return out + [f'tick {QUIET}']


def begin(d):
    """The orders that start it."""
    if d['anchor'] == 'character':
        return [f'call {d["id"]} EFFECT actor 0']
    if d['anchor'] == 'projectile':
        return ['missile {} {} {} {} {} {} {} {}'.format(
            d['preview']['shot'], *SHOT['from'], *SHOT['speed'],
            SHOT['ticks']), f'call {d["id"]} TRAIL shot 0']
    height = 0 if d['room_script'] else 2.6     # a hit is at the chest
    return [f'call {d["id"]} AT place 0 {0 if d["room_script"] else -0.8} '
            f'{height}']


def run(d, ticks, trace, effect=True):
    """The orders for `ticks` steps: [(first step, orders)]. The body changes
    at its time, whether the effect is there or not."""
    change = d['preview']['change']
    at = effects.ticks(change['at']) if change else -1
    out = []

    def go(count):
        return [f'trace {trace} {d["id"] if effect else "-"} {count}'] \
            if count else []

    def part(first, last):
        if first <= at < last:
            out.extend(go(at - first))
            out.extend(f'actorbyte 0 {k} {v}'
                       for k, v in change['bytes'].items())
            out.append('actorsetup 0')
            first = at
        out.extend(go(last - first))
        done, now = out[:], last
        out.clear()
        return done, now
    return part


def read_trace(path):
    lines = [x.split() for x in Path(path).read_text().split('\n') if x]
    Path(path).unlink()
    return [dict(zip(AGREE, [int(v) for v in x[:5]] + x[5:])) for x in lines]


def _shoot(d, source, program, folder, floor, distance, size, every, count,
           plain=False):
    """Pictures every `every` steps. Returns (pictures, trace, plain ones)."""
    stem = (Path(folder) / f'{d["id"]}-{floor}-{distance}').resolve()
    trace = Path(f'{stem}.trace')
    trace.unlink(missing_ok=True)
    look = (0, 0, 2)
    orders = scene(d, floor) + [lab.eye(lab.DISTANCES[distance], look)] \
        + begin(d)
    part = run(d, 0, trace)
    now = 0
    for i in range(count):
        more, now = part(now, 1 + i * every)
        orders += more + [f'view {stem}-{i}']
        if plain:
            orders += ['hide 1', f'view {stem}-{i}p', 'hide 0']
    native.run(program, source.path, orders, size)
    shots = [native.picture(f'{stem}-{i}').convert('RGB')
             for i in range(count)]
    without = [native.picture(f'{stem}-{i}p').convert('RGB')
               for i in range(count)] if plain else []
    return shots, read_trace(trace), without


def _trace(d, source, program, folder, name, ticks, effect=True, passes=0):
    path = (Path(folder) / f'{d["id"]}-{name}.trace').resolve()
    path.unlink(missing_ok=True)
    orders = scene(d, 'grass') + [lab.eye(lab.DISTANCES['game'])]
    if effect:
        orders += begin(d)
    elif d['anchor'] == 'projectile':
        orders += begin(d)[:1]
    orders += [f'passes {passes}'] + run(d, ticks, path, effect)(0, ticks)[0]
    native.run(program, source.path, orders, (160, 120))
    return read_trace(path)


def prove(d, source, program, folder):
    """The effect against the same scene without it, and drawn five times
    (the picture and four views) against drawn never."""
    ticks = length(d)
    with ThreadPoolExecutor(3) as pool:
        jobs = [pool.submit(_trace, d, source, program, folder, *a) for a in
                (('with', ticks), ('without', ticks, False),
                 ('views', ticks, True, 4))]
        mine, other, views = [j.result() for j in jobs]
    out = {'steps': ticks,
           'characters_untouched': all(
               a['characters'] == b['characters']
               for a, b in zip(mine, other)),
           'takes_no_random_numbers': all(
               a['dice'] == b['dice'] for a, b in zip(mine, other)),
           'touches_no_other_particles': all(
               a['all'] - a['particles'] == b['all']
               for a, b in zip(mine, other)),
           'four_views_change_nothing': mine == views,
           'most_at_once': max(a['particles'] for a in mine),
           'foretold_at_most': d['forecast']['most_at_once'],
           'left_at_the_end': mine[-1]['particles']}
    if d['anchor'] != 'projectile':
        told = d['forecast']['line']
        n = min(len(mine), len(told)) if d['ticks'] else min(
            len(mine), max(max(x['times']) for x in d['layers'])
            + 2 * d['repeat'])
        out['exactly_as_foretold'] = [a['particles'] for a in mine[:n]] == \
            told[:n]
    if out['most_at_once'] > out['foretold_at_most']:
        out['exactly_as_foretold'] = False
    ends = d['ticks'] or d['anchor'] == 'projectile'
    if not ends:
        out.pop('left_at_the_end')
    out['ok'] = all(v for v in out.values() if isinstance(v, bool)) and \
        not out.get('left_at_the_end')
    return out


def legible(shots, plain):
    """How much of a picture 720 lines high changes, and how strongly. The
    numbers come from the engine, with and without the particles."""
    best = {'part_of_body': 0.0, 'contrast': 0.0}
    seen = 0
    for a, b in zip(shots, plain):
        x, y = np.asarray(a, int), np.asarray(b, int)
        gap = np.abs(x - y).max(axis=2)
        hit = gap > 24
        if hit.sum() < 6:
            continue
        seen += 1
        scale = 720 / a.height
        size = float(hit.sum()) * scale ** 2
        if size > best.get('pixels_at_720', 0):
            best = {'pixels_at_720': round(size),
                    'contrast': round(float(gap[hit].mean()) / 255, 2)}
    return {'pixels_at_720': best.get('pixels_at_720', 0),
            'contrast': best['contrast'],
            'part_of_time_seen': round(seen / max(1, len(shots)), 2)}


def judge(numbers):
    out = []
    if numbers['pixels_at_720'] < 400:
        out.append('covers fewer than 400 pixels of a 720 line picture')
    if numbers['contrast'] < 0.2:
        out.append('hardly differs from the floor in brightness and colour')
    return out


def view(d, source, program, folder, floors=('grass', 'stone', 'dark',
                                             'light'),
         distances=('near', 'game', 'far'), size=480):
    """Films, a sheet and a page to look at them. source: an archive with
    the effect and the halls (lab.archive)."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    total = length(d)
    step = max(STEP, -(-total // LONGEST))
    count = total // step + 1
    size = (size // 4 * 4, size // 4 * 3)
    small = (size[0] * 2 // 3 // 4 * 4, size[0] * 2 // 3 // 4 * 3)
    main = (floors[0], 'near' if 'near' in distances else distances[0])
    shots = [(f, 'game' if 'game' in distances else distances[0])
             for f in floors] + [(floors[0], x) for x in distances]
    todo = [main] + [s for s in dict.fromkeys(shots) if s != main]
    with ThreadPoolExecutor(4) as pool:
        jobs = {s: pool.submit(
            _shoot, d, source, program, folder, *s,
            size if s == main else small, step, count, True) for s in todo}
        films = {s: j.result() for s, j in jobs.items()}
    report = {'id': d['id'], 'steps_between_pictures': step,
              'pictures': count, 'legible': {}, 'warnings': []}
    for (floor, far), (a, _, b) in films.items():
        numbers = legible(a, b)
        report['legible'][f'{floor}, {far}'] = numbers
        report['warnings'] += [f'{floor}, {far}: {t}' for t in judge(numbers)]
    pictures = films[main][0]
    gif = folder / f'{d["id"]}.gif'
    _gif(pictures, gif, step)
    report['gif'] = str(gif)
    report['sheet'] = str(_sheet(d, films, main, folder, step))
    report['page'] = str(_page(d, films, folder, step))
    return report


def _gif(pictures, path, step):
    small = [p.resize((p.width * 3 // 4, p.height * 3 // 4),
                      Image.Resampling.LANCZOS) for p in pictures]
    # One set of colours for all, so that the floor does not flicker. Every
    # colour counts once: by area, the floor would take them all.
    some = small[::max(1, len(small) // 16)]
    seen = np.unique(np.concatenate(
        [np.asarray(p.convert('RGB')).reshape(-1, 3) & 0xFC for p in some]),
        axis=0)
    colours = Image.fromarray(seen[None].astype(np.uint8)).quantize(
        255, dither=Image.Dither.NONE)
    frames = [p.quantize(palette=colours, dither=Image.Dither.NONE)
              for p in small]
    frames[0].save(path, save_all=True, append_images=frames[1:], loop=0,
                   duration=round(step * 1000 / effects.TICKS / 10) * 10,
                   optimize=False)


def busy(d, films, main):
    """Eight pictures at even times, while there is something to see."""
    trace = films[main][1]
    step = max(1, (len(trace) - 1) // max(1, len(films[main][0]) - 1))
    last = max((i for i in range(len(films[main][0]))
                if trace[min(i * step, len(trace) - 1)]['seen']), default=0)
    return sorted({round(i * last / 7) for i in range(8)})


def _sheet(d, films, main, folder, step):
    pick = busy(d, films, main)
    w, h = films[next(s for s in films if s != main)][0][0].size \
        if len(films) > 1 else films[main][0][0].size
    side, top = 84, 18
    out = Image.new('RGB', (side + w * len(pick), top + h * len(films)),
                    (38, 42, 50))
    draw = ImageDraw.Draw(out)
    for x, i in enumerate(pick):
        draw.text((side + x * w + 6, 4), f'{i * step / effects.TICKS:.2f} s',
                  (255, 255, 255))
    for y, ((floor, far), (shots, _, _)) in enumerate(films.items()):
        draw.text((6, top + y * h + h // 2 - 12), f'{floor}\n{far}, '
                  f'{lab.DISTANCES[far]} ft', (255, 255, 255))
        for x, i in enumerate(pick):
            out.paste(shots[i].resize((w, h), Image.Resampling.LANCZOS),
                      (side + x * w, top + y * h))
    path = folder / f'{d["id"]}-sheet.png'
    out.save(path)
    return path


def _strip(shots):
    """All pictures of a film in one JPEG, eight in a row."""
    w, h = shots[0].size
    out = Image.new('RGB', (w * 8, h * -(-len(shots) // 8)))
    for i, p in enumerate(shots):
        out.paste(p, (i % 8 * w, i // 8 * h))
    raw = io.BytesIO()
    out.save(raw, 'JPEG', quality=88)
    return 'data:image/jpeg;base64,' + base64.b64encode(raw.getvalue()
                                                        ).decode()


def _page(d, films, folder, step):
    """One file that needs no network: play, pause, step, loop, speed."""
    data = {'step': step / effects.TICKS, 'films': [
        {'name': f'{floor}, {far} ({lab.DISTANCES[far]} ft)', 'w':
         shots[0].width, 'h': shots[0].height, 'n': len(shots),
         'src': _strip(shots), 'count': [x['particles'] for x in trace]}
        for (floor, far), (shots, trace, _) in films.items()]}
    text = (Path(__file__).with_name('effect_player.html')).read_text(
        encoding='utf-8')
    path = folder / f'{d["id"]}.html'
    path.write_text(text.replace('{{title}}', html.escape(
        f'{d["id"]} - {d["name"]}')).replace('{{data}}', json.dumps(data)),
        encoding='utf-8')
    return path


def ready(d, source):
    """Refuse early when the scene cannot be set."""
    for stem in (d['id'], d['preview']['actor']):
        if f'{stem}.RUN' not in source:
            raise AssetError('E_MISSING', f'{stem}.RUN: is not in the source')
