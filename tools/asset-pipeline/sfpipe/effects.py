"""Definitions of visual effects: read, complete, check, and foretell.

A definition is a JSON file that a person writes. load() returns it with every
default filled in, one entry for the effect and one for each variant, or
refuses it. An effect has one invisible particle, the anchor, that follows a
character or a projectile and lets out the visible ones at fixed times.
docs/EFFECTS-PIPELINE.md explains every field.
"""
import copy
import math
import re

from . import textures
from .errors import AssetError
from .npc import Checker, read

SCHEMA, VERSION = 'sfpipe-effect', 1
TICKS = 62.5                    # steps of the game in one second
POOL = 4096                     # MAX_PARTICLE, shared with the whole game
MANY, MOST = 64, 256            # particles at once: warned about, refused
LAYERS, LONGEST, WIDEST = 16, 20, 40    # number, seconds, feet
ENDLESS = 20000                 # ticks until an endless effect repeats itself
BODY = 5.0                      # height of a player, in feet
ANCHORS = {
    'character': 'Effect(actor), Stop(actor): follows a character',
    'place': 'At(x, y, z): stays where it is',
    'projectile': 'Trail(shot): follows a particle; "impact" when it is gone'}
WHEN = ('start', 'active', 'end', 'impact')
LOOKS = {'sprite': 'turned to the camera', 'flat': 'lies on the ground',
         'line': 'drawn from where it was to where it is'}
MOVES = {'world': 'flies on its own', 'anchor': 'moves along with the anchor',
         'orbit': 'circles around the anchor', 'bone': 'sits on a bone'}
BONES = {'body': 0, 'left_weapon': 1, 'right_weapon': 2}
AGAIN = {'restart': 'begins again', 'ignore': 'the running one goes on',
         'stack': 'a second one appears'}
# Read by "while", never written.
STATES = {'pstimer': 'poisoned', 'pttimer': 'turned to stone', 'dmtimer':
          'was just hit', 'intimer': 'cannot be hit', 'eflags': 'enchanted',
          'vrtimer': 'virtue', 'setimer': 'second timer', 'hits': 'health'}
PREVIEW = {'actor': 'CPLAYER', 'class': 0, 'turn': 270, 'walk': [0, 0],
           'change': None, 'shot': 'PARROW'}
COLOUR = re.compile('#[0-9a-fA-F]{6}')
ID = re.compile('[A-Z][A-Z0-9]{2,7}')
LAYER = {
    'name': None, 'note': '', 'on': 'start', 'at': 0, 'every': 0,
    'until': None, 'count': 1, 'images': None, 'frame_seconds': 0.1,
    'look': 'sprite', 'glow': False, 'seconds': 0.5, 'size': 1.0,
    'aspect': 1.0, 'alpha': 255, 'colour': '#ffffff', 'angle': 0, 'spin': 0,
    'from': {}, 'move': {}, 'over_water': False}
FROM = {'spread': 'point', 'radius': [0, 0], 'height': [0, 0],
        'offset': [0, 0, 0], 'angle': 0}
MOVE = {'with': 'world', 'out': 0, 'up': 0, 'vary': 0, 'gravity': 0,
        'drag': 0, 'turn': 0, 'reach': 1, 'bone': 'body', 'along': [0, 0],
        'side': 0, 'front': 0}


def ticks(seconds):
    return int(round(seconds * TICKS))


def load(path, source=None):
    """[completed definition of the effect, one per variant]."""
    return complete(read(path), source, str(path))


def complete(data, source=None, label='definition'):
    c = Checker()
    if not c.keys('definition', data, {
            'schema', 'version', 'id', 'name', 'note', 'anchor', 'seconds',
            'fit_body', 'again', 'while', 'layers', 'sounds', 'textures',
            'variants', 'room_script', 'preview'},
                  ('schema', 'version', 'id', 'name', 'anchor', 'layers')):
        raise _error(c, label)
    if data['schema'] != SCHEMA or data['version'] != VERSION:
        c.bad('schema', f'write "schema": "{SCHEMA}", "version": {VERSION}')
    out = [_one(c, data, source)]
    variants = data.get('variants', {})
    if not isinstance(variants, dict):
        c.bad('variants', 'has to be { }')
        variants = {}
    for name, change in variants.items():
        if c.keys(f'variants.{name}', change, {'name', 'recolour', 'layers',
                                               'seconds'}):
            out.append(_one(c, _variant(c, data, name, change), source))
    ids = [d['id'] for d in out] + [d['room_script'] for d in out
                                    if d['room_script']]
    for name in {i for i in ids if ids.count(i) > 1}:
        c.bad('id', f'{name} is used twice')
    if c.found:
        raise _error(c, label)
    return out


def _error(c, label):
    code = c.found[0][0].replace('E_NPC', 'E_EFFECT')
    return AssetError(code, f'{label}: ' + '\n  '.join(m for _, m in c.found))


def _variant(c, data, name, change):
    """The same effect with other colours, images or numbers."""
    new = copy.deepcopy(data)
    new.pop('variants')
    new.pop('room_script', None)
    new['id'] = name
    new['name'] = change.get('name', f'{data["name"]}, {name}')
    if 'seconds' in change:
        new['seconds'] = change['seconds']
    swap = change.get('recolour', {})
    if not isinstance(swap, dict):
        c.bad(f'variants.{name}', '"recolour" has to be { }')
        swap = {}
    swap = {str(k).lower(): v for k, v in swap.items()}
    used = set()

    def paint(value):
        if isinstance(value, str) and value.lower() in swap:
            used.add(value.lower())
            return swap[value.lower()]
        return [paint(v) for v in value] if isinstance(value, list) else value
    layers = {x.get('name'): x for x in new['layers'] if isinstance(x, dict)}
    for x in layers.values():
        if 'colour' in x:
            x['colour'] = paint(x['colour'])
    for colour in set(swap) - used:
        c.bad(f'variants.{name}', f'recolour: no layer uses {colour}')
    for key, fields in change.get('layers', {}).items():
        if key not in layers or not isinstance(fields, dict):
            c.bad(f'variants.{name}', f'there is no layer "{key}"')
        else:
            layers[key].update(copy.deepcopy(fields))
    return new


def _one(c, data, source):
    d = {'note': '', 'seconds': 0, 'fit_body': data['anchor'] == 'character',
         'again': 'restart', 'while': 'alive', 'sounds': [], 'textures': {},
         'room_script': None, 'preview': {}, **copy.deepcopy(data)}
    d.pop('variants', None)
    for key in ('id', 'room_script'):
        if d[key] is not None and not (isinstance(d[key], str)
                                       and ID.fullmatch(d[key])):
            c.bad(key, f'{d[key]!r}: 3 to 8 capital letters and digits')
    if not isinstance(d['name'], str) or not re.fullmatch('[ -~]{1,60}',
                                                          d['name']):
        c.bad('name', 'at most 60 plain letters without accents')
    _choice(c, 'anchor', d['anchor'], ANCHORS)
    _choice(c, 'again', d['again'], AGAIN)
    if d['room_script'] is not None:
        if d['anchor'] != 'place':
            c.bad('room_script', 'only for an effect with the anchor "place"')
        elif str(d['room_script'])[0] != 'P':
            c.bad('room_script', 'has to start with P: a room takes any other '
                  'script for a character')
    if not isinstance(d['fit_body'], bool):
        c.bad('fit_body', 'true or false')
    d['ticks'] = ticks(d['seconds']) if c.number(
        'seconds', d['seconds'], 0, 600) else 1
    if not d['ticks'] and d['again'] == 'stack':
        c.bad('again', '"stack" with "seconds": 0 would pile up for ever')
    _while(c, d)
    _preview(c, d)
    _textures(c, d)
    if not isinstance(d['layers'], list) or \
            not 1 <= len(d['layers']) <= LAYERS:
        c.bad('layers', f'a list with 1 to {LAYERS} layers')
        d['layers'] = []
    d['layers'] = [_layer(c, d, i, x, source)
                   for i, x in enumerate(d['layers'])]
    d['layers'] = [x for x in d['layers'] if x]
    names = [x['name'] for x in d['layers']]
    if len(set(names)) != len(names):
        c.bad('layers', 'two layers have the same name')
    _sounds(c, d, source)
    if not c.found:
        d['repeat'] = 0 if d['ticks'] else _repeat(c, d)
    if not c.found:
        d['forecast'] = forecast(d)
        most = d['forecast']['most_at_once']
        if most > MOST:
            c.bad('layers', f'{most} particles at once, at most {MOST}: the '
                  f'game has {POOL} for everything, and hits, arrows and '
                  'coins need them too', 'E_BUDGET')
    return d


def _choice(c, where, value, known):
    if not isinstance(value, str) or value not in known:
        c.bad(where, f'{value!r}; there are ' + ', '.join(known))
        return False
    return True


def _while(c, d):
    w = d['while']
    if isinstance(w, str):
        _choice(c, 'while', w, ('alive', 'present'))
    elif c.keys('while', w, {'state', 'above', 'mask'}, ('state',)):
        _choice(c, 'while.state', w['state'], STATES)
        if ('above' in w) == ('mask' in w):
            c.bad('while', 'give either "above" or "mask"')
        for key in ('above', 'mask'):
            if key in w:
                c.number(f'while.{key}', w[key], 0, 65535, True)


def _preview(c, d):
    """Who stands in the laboratory. Never part of the script."""
    p = d['preview']
    if not c.keys('preview', p, PREVIEW):
        d['preview'] = dict(PREVIEW)
        return
    d['preview'] = p = {**PREVIEW, **p}
    for key in ('actor', 'shot'):
        if not isinstance(p[key], str) or not re.fullmatch('[A-Z0-9]{1,8}',
                                                           p[key]):
            c.bad(f'preview.{key}', 'the name of a script, such as '
                  + PREVIEW[key])
    c.number('preview.class', p['class'], 0, 255, True)
    c.number('preview.turn', p['turn'], -360, 360)
    if not isinstance(p['walk'], list) or len(p['walk']) != 2 or not all(
            c.number('preview.walk', v, -40, 40) for v in p['walk']):
        c.bad('preview.walk', 'feet per second: [x, y]')
    if p['change'] and c.keys('preview.change', p['change'], {'at', 'bytes'},
                              ('at', 'bytes')):
        c.number('preview.change.at', p['change']['at'], 0, 60)
        for at, value in p['change']['bytes'].items():
            if not at.isdigit() or not c.number('preview.change', value, 0,
                                                255, True):
                c.bad('preview.change', '"bytes" is {"218": 1}: property '
                      'and value')


def _textures(c, d):
    from . import paint
    if not isinstance(d['textures'], dict):
        c.bad('textures', 'has to be { }')
        d['textures'] = {}
    for name, how in d['textures'].items():
        if not re.fullmatch(r'[=\-]?[A-Z0-9_]{1,8}\.(PCX|JPG)', name) or \
                len(name) > 12:
            c.bad('textures', f'{name}: write a native name such as '
                  '=KXPUFF.PCX')
        elif c.keys(f'textures.{name}', how, {'file', 'draw', *paint.FIELDS}):
            if ('file' in how) == ('draw' in how):
                c.bad(f'textures.{name}', 'give either "file" or "draw"')
            elif 'draw' in how:
                for text in paint.problems(how):
                    c.bad(f'textures.{name}', text)


def _curve(c, where, value, low, high):
    """A number, or [[part of the life, number], ...], as a list of keys."""
    keys = value if isinstance(value, list) else [[0, value]]
    ok = 1 <= len(keys) <= 12 and all(
        isinstance(k, list) and len(k) == 2 for k in keys)
    if not ok:
        c.bad(where, 'a number, or up to 12 pairs such as [[0, 1], [1, 3]]')
        return [[0, low]]
    for t, v in keys:
        if not c.number(where, t, 0, 1) or not c.number(where, v, low, high):
            return [[0, low]]
    if keys[0][0] != 0 or [t for t, _ in keys] != sorted(
            {t for t, _ in keys}):
        c.bad(where, 'the first pair starts at 0, and every next one later')
        return [[0, low]]
    return keys


def _pair(c, where, value, low, high):
    pair = value if isinstance(value, list) else [value, value]
    if len(pair) != 2 or not all(c.number(where, v, low, high) for v in pair):
        c.bad(where, 'one number, or [smallest, largest]')
        return [0, 0]
    return pair


def _colour(c, where, value):
    keys = value if isinstance(value, list) else [[0, value]]
    out = []
    for k in keys:
        if not isinstance(k, list) or len(k) != 2 or \
                not isinstance(k[1], str) or not COLOUR.fullmatch(k[1]):
            c.bad(where, 'a colour such as "#ffcc44", or pairs '
                  '[[0, "#ffffff"], [1, "#ff8800"]]')
            return [[[0, 255]]] * 3
        out.append((k[0], bytes.fromhex(k[1][1:])))
    return [_curve(c, where, [[t, rgb[i]] for t, rgb in out], 0, 255)
            for i in range(3)]


def _layer(c, d, i, data, source):
    where = f'layers[{i}]'
    if not c.keys(where, data, LAYER, ('name', 'images')):
        return None
    if isinstance(data['name'], str) and data['name']:
        where = f'layer "{data["name"]}"'
    if not isinstance(data['name'], str) or \
            not re.fullmatch('[A-Za-z0-9 _-]{1,24}', data['name']):
        c.bad(where, 'the name has 1 to 24 plain letters')
    x = {**LAYER, **data}
    before = len(c.found)
    for key, known in (('on', WHEN), ('look', LOOKS)):
        _choice(c, f'{where}.{key}', x[key], known)
    for key in ('glow', 'over_water'):
        if not isinstance(x[key], bool):
            c.bad(f'{where}.{key}', 'true or false')
    for key, low, high in (('at', 0, 60), ('every', 0, 60),
                           ('seconds', 0.05, LONGEST), ('aspect', .05, 20),
                           ('spin', -3000, 3000),
                           ('frame_seconds', 0.016, 10)):
        c.number(f'{where}.{key}', x[key], low, high)
    if x['until'] is not None:
        c.number(f'{where}.until', x['until'], 0, 600)
    c.number(f'{where}.count', x['count'], 1, MANY, True)
    if x['angle'] != 'random':
        c.number(f'{where}.angle', x['angle'], -360, 360)
    x['size'] = _curve(c, f'{where}.size', x['size'], 0, WIDEST)
    x['alpha'] = _curve(c, f'{where}.alpha', x['alpha'], 0, 255)
    x['colour'] = _colour(c, f'{where}.colour', x['colour'])
    x['images'] = _images(c, d, where, x['images'], source)
    for key, known in (('from', FROM), ('move', MOVE)):
        if not c.keys(f'{where}.{key}', x[key], known):
            return None
        x[key] = {**known, **x[key]}
    f, m = x['from'], x['move']
    _choice(c, f'{where}.from.spread', f['spread'], ('point', 'ring',
                                                     'random'))
    f['radius'] = _pair(c, f'{where}.from.radius', f['radius'], 0, WIDEST)
    f['height'] = _pair(c, f'{where}.from.height', f['height'], -1, 3)
    if not isinstance(f['offset'], list) or len(f['offset']) != 3 or \
            not all(c.number(f'{where}.from.offset', v, -WIDEST, WIDEST)
                    for v in f['offset']):
        c.bad(f'{where}.from.offset', 'three feet: [right, front, up]')
    c.number(f'{where}.from.angle', f['angle'], -360, 360)
    _choice(c, f'{where}.move.with', m['with'], MOVES)
    for key, low, high in (('out', -200, 200), ('up', -200, 200),
                           ('vary', 0, 1), ('gravity', -200, 200),
                           ('drag', 0, 0.99), ('turn', -3000, 3000),
                           ('side', -4, 4), ('front', -4, 4)):
        c.number(f'{where}.move.{key}', m[key], low, high)
    m['reach'] = _curve(c, f'{where}.move.reach', m['reach'], 0, 20)
    m['along'] = _pair(c, f'{where}.move.along', m['along'], -4, 4)
    if not (isinstance(m['bone'], int) and not isinstance(m['bone'], bool)
            and 0 <= m['bone'] < 255) and m['bone'] not in BONES:
        c.bad(f'{where}.move.bone', f'{m["bone"]!r}; there are '
              + ', '.join(BONES) + ', or the number of a bone')
    if len(c.found) > before:
        return None
    _together(c, d, where, x, data.get('move', {}))
    x['life'] = max(2, ticks(x['seconds']))
    x['frame_ticks'] = max(1, ticks(x['frame_seconds']))
    x['times'] = times(d, x)
    if x['every'] and not x['every_ticks']:
        c.bad(f'{where}.every', 'is shorter than one step of the game')
    if x['on'] == 'active' and d['ticks'] and x['at'] >= d['seconds']:
        c.bad(f'{where}.at', 'is after the end of the effect')
    return x


def _images(c, d, where, value, source):
    names = value if isinstance(value, list) else [value]
    out = []
    if not 1 <= len(names) <= 16:
        c.bad(f'{where}.images', '1 to 16 textures')
    for name in names:
        stem = str(name).upper()
        stem = stem.rsplit('.', 1)[0] if '.' in stem else stem
        own = [n for n in d['textures'] if n.rsplit('.', 1)[0] == stem]
        there = own or [n for n in (f'{stem}.PCX', f'{stem}.JPG')
                        if source is not None and n in source]
        if not there and source is not None:
            c.bad(f'{where}.images', f'{name}: no such texture in the game or '
                  'in "textures"', 'E_MISSING')
        elif textures.alpha_rule(stem) == 'not_drawn':
            c.bad(f'{where}.images', f'{name}: the game never draws this one')
        out.append(stem)
    return out


def _together(c, d, where, x, given):
    """Combinations that the engine cannot do."""
    m = x['move']
    kind = m['with']
    if kind == 'bone' and d['anchor'] != 'character':
        c.bad(f'{where}.move', 'only a character has bones')
    if kind == 'bone' and x['on'] in ('end', 'impact'):
        c.bad(f'{where}.move', 'a bone may be gone by then; use "anchor"')
    if kind == 'anchor' and x['look'] == 'line':
        c.bad(f'{where}.look', 'a line that moves with the anchor has no '
              'length of its own; use "world", "orbit" or "bone"')
    if x['look'] == 'line' and (x['spin'] or x['angle']):
        c.bad(f'{where}.look', 'a line points where it flies, it does not '
              'spin')
    if x['look'] == 'line' and kind == 'world' and not (
            m['out'] or m['up'] or m['gravity']):
        c.bad(f'{where}.look', 'a line that does not move has no length')
    # A field that has no effect is a misunderstanding: say so.
    use = {'world': {'out', 'up', 'vary', 'gravity', 'drag'},
           'anchor': {'out', 'up', 'vary', 'gravity', 'drag'},
           'orbit': {'up', 'vary', 'turn', 'reach'},
           'bone': {'bone', 'along', 'side', 'front'}}[kind] | {'with'}
    for key in sorted(set(given) - use):
        c.bad(f'{where}.move', f'"{key}" does nothing with "{kind}"; there '
              'are ' + ', '.join(sorted(use - {'with'})))
    if x['until'] is not None and not x['every']:
        c.bad(f'{where}.until', 'only goes with "every"')
    if x['every'] and x['until'] is None and phase(x):
        c.bad(f'{where}.every', f'"until" is missing: how long after the '
              f'{x["on"]}?')


def times(d, x):
    """Ticks after the start of its phase at which a layer lets out."""
    at, every = ticks(x['at']), ticks(x['every'])
    x['every_ticks'] = every
    if not every:
        return [at]
    end = ticks(x['until']) if x['until'] is not None else d['ticks']
    if not end:                     # endless
        x['endless'] = True
        return [at]
    return list(range(at, max(end, at + 1), every))


def _sounds(c, d, source):
    if not isinstance(d['sounds'], list) or len(d['sounds']) > 4:
        c.bad('sounds', 'a list with at most 4 sounds')
        d['sounds'] = []
    for i, s in enumerate(d['sounds']):
        where = f'sounds[{i}]'
        if not c.keys(where, s, {'on', 'at', 'file', 'volume', 'pitch'},
                      ('file',)):
            continue
        s.update({'on': 'start', 'at': 0, 'volume': 160, 'pitch': 256, **s})
        _choice(c, f'{where}.on', s['on'], ('start', 'end', 'impact'))
        c.number(f'{where}.volume', s['volume'], 1, 255, True)
        c.number(f'{where}.pitch', s['pitch'], 64, 1024, True)
        if c.number(f'{where}.at', s['at'], 0, 60):
            s['tick'] = ticks(s['at'])
        s['file'] = str(s['file']).upper().rsplit('.', 1)[0]
        if source is not None and f'{s["file"]}.OGG' not in source and \
                f'{s["file"]}.RAW' not in source:
            c.bad(f'{where}.file', f'{s["file"]}: no such sound', 'E_MISSING')


def _repeat(c, d):
    """After how many ticks an endless effect is where it was."""
    steps = [x['every_ticks'] for x in d['layers'] if x.get('endless')]
    out = math.lcm(*steps) if steps else 1
    if out > ENDLESS:
        c.bad('layers', f'the endless layers only meet again after {out} '
              'ticks; give them simpler values of "every", such as 0.2, 0.4')
    return out


# ---- what will happen, tick by tick

def phase(x):
    """0 runs, 1 ends, 2 impact: which clock a layer listens to."""
    return {'start': 0, 'active': 0, 'end': 1, 'impact': 2}[x['on']]


def tied(x):
    return x['move']['with'] in ('anchor', 'orbit')


def closing(d, number):
    """How long the anchor stays in phase 1 or 2: until the last particle
    that looks at it is gone."""
    mine = [x for x in d['layers'] if phase(x) == number]
    out = [t for x in mine for t in x['times']] + \
        [t + x['life'] for x in mine if tied(x) for t in x['times']] + \
        [s['tick'] for s in d['sounds'] if
         phase({'on': s['on']}) == number]
    if number == 1:
        out += [x['life'] for x in d['layers'] if not phase(x) and tied(x)]
    return max(out, default=0) + 2


def forecast(d, stop=None):
    """Particles per tick, the anchor among them. The engine is compared with
    this. stop: tick at which an endless effect is told to end."""
    length = d['ticks'] or stop or \
        max(max(x['times']) + x['life'] for x in d['layers']
            ) + 2 * d['repeat'] + 1
    born = []                       # (tick, count, life)
    for x in d['layers']:
        start = {0: 0, 1: length + 1, 2: 0}[phase(x)]
        when = x['times']
        if x.get('endless'):
            when = range(when[0], length, x['every_ticks'])
        if x['on'] == 'impact':
            continue
        born += [(start + t, x['count'], x['life']) for t in when
                 if phase(x) or t < length]
    end = max([length + 1 + closing(d, 1)] + [t + n for t, _, n in born])
    # How many are drawn at once, and how many are made at once.
    line, fresh = [0] * (end + 2), [0] * (end + 2)
    for t, count, life in born:
        fresh[t] += count
        for k in range(t, min(t + life, len(line))):
            line[k] += count
    for k in range(min(length + 1 + closing(d, 1), len(line))):
        line[k] += 1
    hit = [x for x in d['layers'] if x['on'] == 'impact']
    impact = max((sum(x['count'] for x in hit for t in x['times']
                      if t <= k < t + x['life'])
                  for x in hit for k in x['times']), default=-1) + 1
    whole = d['ticks'] or stop
    # Told to end in its busiest moment, or when the shot hits.
    closes = [sum(x['count'] * sum(t <= k < t + x['life'] for t in x['times'])
                  for x in d['layers'] if phase(x) == 1)
              for k in range(closing(d, 1) + 1)]
    worst = max(max(line), impact)
    if d['anchor'] != 'place':
        worst = max(worst, max(line[:length + 1]) + max(closes))
    if d['anchor'] == 'projectile':
        worst = max(worst, max(line[:length + 1]) + impact - 1)
    return {'most_at_once': worst,
            'most_in_one_tick': max(fresh),
            'made': sum(c for _, c, _ in born) if whole else None,
            'gone_after_ticks': end if whole else None,
            'impact_at_once': impact, 'line': line}


def warnings(d):
    """What is allowed but seldom meant."""
    out, f = [], d['forecast']
    if f['most_at_once'] > MANY:
        out.append(f'{f["most_at_once"]} particles at once; the game rarely '
                   f'shows more than {MANY} for one effect')
    if not d['ticks'] and d['anchor'] == 'place':
        out.append('stays until the room is left: nothing ends an endless '
                   'effect at a place')
    for x in d['layers']:
        name = f'layer "{x["name"]}"'
        big = max(v for _, v in x['size'])
        if big < 0.25:
            out.append(f'{name}: at most {big:g} feet, about a dot on the '
                       'screen; players see it from 35 feet')
        if max(v for _, v in x['alpha']) < 40:
            out.append(f'{name}: nearly invisible, "alpha" stays below 40')
        if x['life'] < 5:
            out.append(f'{name}: gone after {x["life"]} pictures')
        if x['alpha'][-1][1] > 60 and x['size'][-1][1] > 0.3 and \
                x['alpha'][-1][0] <= 1 and len(x['images']) == 1:
            out.append(f'{name}: is still visible when it ends, and will '
                       'vanish at once')
    return out
