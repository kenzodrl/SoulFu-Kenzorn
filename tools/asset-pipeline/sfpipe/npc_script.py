"""Writes the SRC of a definition, and reads its own header again.

The script is plain SoulFu source for people to read. Everything that several
residents share is in npc_runtime/KZNPC.SRC and KZTALK.SRC. The header keeps a
hash of the text below it, so an edited script is never taken for one that
passed the checks.
"""
import json
import re
from pathlib import Path

from .errors import AssetError
from .npc import ALLOW, CLASSES, RUNTIME, TICKS
from .sdf import sha256
from .scripts import text

FOLDER = Path(__file__).with_name('npc_runtime')
MARK = '// Made by "sfassets.py npc" from a definition: change that one, not '\
    'this file.'
LINE = '//' + '-' * 71
FIELDS = '''// What the window of the conversation (KZTALK) and this script share
#define page      self.stat01l
#define order     self.stat03h
#define picked    self.stat04l
#define after     self.stat06l
#define ORDER_PICK   2
#define PAGE_START   0
#define PAGE_CLOSE   255
'''
ACTION = {'ko': 'KNOCK_OUT', 'fire_begin': 'BOW_LEFT', 'fire': 'GONNE_RIGHT'}


def runtime():
    """{name: bytes} of the shared scripts."""
    return {f'{n}.SRC': (FOLDER / f'{n}.SRC').read_bytes().replace(
        b'\r\n', b'\n') for n in RUNTIME}


def action(name):
    return 'ACTION_' + ACTION.get(name, name.upper())


def file(name):
    """PLAYER.DDD as scripts write it."""
    stem, kind = name.rsplit('.', 1)
    return f'"FILE:{stem}.' + {'DDD': 'RDY', 'PCX': 'RGB', 'JPG': 'RGB',
                               'SRC': 'RUN'}.get(kind, kind) + '"'


def definition_hash(d):
    """The same for two definitions that make the same resident."""
    return sha256(json.dumps({k: v for k, v in d.items()
                              if k not in ('note', 'place')},
                             sort_keys=True).encode())


class Writer:
    def __init__(self):
        self.lines = []

    def add(self, depth, *lines):
        self.lines += ['  ' * depth + x for x in lines]

    def function(self, head, *ints, floats=()):
        self.add(0, '', LINE, head)
        if ints:
            self.add(1, 'int ' + ', '.join(ints))
        if floats:
            self.add(1, 'float ' + ', '.join(floats))
        if 'self' in ints:
            self.add(1, 'self = FindSelf()')


def write(d):
    """The SRC of a completed definition, as bytes."""
    w = Writer()
    _models(w, d)
    _spawn(w, d)
    _routine(w, d)
    _events(w, d)
    if d['talk']:
        _talk(w, d)
    body = '\n'.join(w.lines) + '\n'
    if d['talk']:
        body = FIELDS + body
    used = sorted({'KZNPC', *(['KZTALK'] if d['talk'] else []),
                   *(['KZFLAG'] if d['flags'] or d['other_flags'] else []),
                   *(x['script'] for x in d['looks'] if 'script' in x),
                   *(['STANDARD'] if d['body']['takes_damage'] else [])})
    flags = ', '.join(f'{n}={i}' for n, i in d['flags'].items())
    others = ', '.join(f'{n}={i}' for n, i in d['other_flags'].items())
    head = [f'// {d["id"]} - {d["name"]} ({d["type"]})', MARK,
            f'// Definition: {definition_hash(d)}',
            '// Allowed: ' + (' '.join(d['needs']) or '-'),
            '// Scripts: ' + ' '.join(used),
            '// States: ' + (flags or '-') + (f' | of others: {others}'
                                              if others else ''),
            f'// Text: {sha256(body.encode())}', '']
    return ('\n'.join(head) + body).encode('ascii')


def plain(raw):
    """An archive keeps a zero in place of the end of a line."""
    return raw.replace(b'\0', b'\n').replace(b'\r\n', b'\n')


def header(raw):
    """What the header of a made script says, None for any other script."""
    lines = text(raw).replace('\r\n', '\n').split('\n')
    if len(lines) < 8 or lines[1] != MARK:
        return None
    out = {}
    for line, key in zip(lines[2:7], ('Definition', 'Allowed', 'Scripts',
                                      'States', 'Text')):
        if not line.startswith(f'// {key}: '):
            return None
        out[key.lower()] = line.split(': ', 1)[1].strip()
    out['intact'] = sha256('\n'.join(lines[7:]).encode()) == out['text']
    out['allowed'] = [w for w in out['allowed'].split() if w != '-']
    out['flags'] = {n: int(i) for n, i in re.findall(
        r'(\w+)=(\d)', out['states'].split('|')[0])}
    return out


def check(name, raw):
    """Refuse a script that this tool did not write. Returns the header."""
    stem = name[:-4]
    if stem in RUNTIME:
        if text(raw).replace('\r\n', '\n') != text(runtime()[name]):
            raise AssetError('E_SCRIPT', f'{name}: is not the shared script '
                             'of this version of the tool')
        return {'allowed': [], 'intact': True, 'flags': {}}
    found = header(raw)
    if found is None:
        raise AssetError('E_SCRIPT', f'{name}: only scripts made by '
                         '"npc" and "effect" go through this tool; scripts '
                         'of the game are changed with git')
    if not found['intact']:
        raise AssetError('E_SCRIPT', f'{name}: was changed by hand after it '
                         'was made; change its definition and build again')
    for word in found['allowed']:
        if word not in ALLOW:
            raise AssetError('E_SCRIPT', f'{name}: unknown permission {word}')
    return found


# ---- appearance

def _models(w, d):
    def one(look):
        w.add(1, *_look(look))
        w.add(1, 'return TRUE')
    many = len(d['looks']) > 1
    if many:
        for i, look in enumerate(d['looks']):
            w.function(f'int Look{i}()', 'self')
            one(look)
        w.function('int ModelSetup()', 'self', 'look')
        w.add(1, '// Which look: from the subtype of the object in the room...',
              'look = FileReadByte(self, 223)',
              f'if(look >= {len(d["looks"])})', '  look = 0')
        for i in range(len(d['looks'])):
            w.add(1, f'if(look == {i})', f'  Look{i}()')
        w.add(1, 'return TRUE')
    else:
        w.function('int ModelSetup()', 'self')
        one(d['looks'][0])


def _look(look):
    if look['kind'] == 'model':
        return _assign('BASE', look['piece'], whole=True)
    out = [f'self.class = CLASS_{look["class"].upper()}'] \
        if 'class' in look else []
    out += [f'self.{k} = {v}' for k, v in look['values'].items()]
    for prop in ('eqleft', 'eqright', 'eqhelm', 'eqbody', 'eqlegs'):
        item = look['items'].get(prop)
        if item or look['kind'] == 'class':
            out.append(f'self.{prop} = ' + (_item(item) if item else
                                            'ITEM_NONE'))
    out.append(f'{look["script"]}.ModelSetup()')
    for part, piece in look['parts'].items():
        out += _assign(part.upper(), piece) if piece else \
            [f'ModelAssign(self+MODEL_{part.upper()}_FILE, NULL)']
    return out


def _item(item):
    """ITEM_HAMMER, or the number of one of its variants."""
    label, number = item
    return label if label.startswith('ITEM_') else str(number)


def _assign(part, piece, whole=False):
    names = piece['textures']
    if whole:
        names = names + ['WHITE.PCX'] * (4 - len(names))
    out = [f'ModelAssign(self+MODEL_{part}_FILE, {file(piece["model"])})']
    out += [f'ModelAssign(self+MODEL_{part}_TEX{i}, {file(t)})'
            for i, t in enumerate(names)]
    return out + [f'ModelAssign(self+MODEL_{part}_COLOR, {piece["colour"]})']


# ---- body

def _spawn(w, d):
    b = d['body']
    w.function('int Spawn()', 'self')
    w.add(1, '// Neutral, no collision, no experience, items or owner...',
          'KZNPC.Setup(self)', f'self.boxsize = {float(b["radius"])}',
          f'self.height = {b["height"]}')
    if b['blocks']:
        w.add(1, 'self.flags = CHAR_GRAVITY_ON | CHAR_NO_BACKSTAB')
    if b['takes_damage']:
        w.add(1, 'self.oflags = 0', 'self.sflags = 0', f'self.hitsmax = {b["hits"]}',
              f'self.hits = {b["hits"]}')
    if b['xp']:
        w.add(1, f'self.expgive = {b["xp"]}')
    if b['fights']:
        w.add(1, f'self.team = TEAM_{b["team"].upper()}',
              f'self.str = {b["strength"]}', f'self.dex = {b["dexterity"]}',
              f'self.int = {b["intelligence"]}', 'self.vspin = 1024',
              'self.aistate = ' + ('STANDARD_AISTATE_STAND' if b['team'] ==
                                   'good' else 'STANDARD_AISTATE_ATTACK'))
    w.add(1, 'ModelSetup()')
    if b['takes_damage']:
        w.add(1, 'DefenseRating()')
    w.add(1, 'return TRUE')
    if b['takes_damage']:
        w.function('int DefenseRating()', 'self')
        w.add(1, *[f'self.def{x} = 0' for x in (
            'edge', 'bash', 'acid', 'fire', 'ice', 'volt')], 'return TRUE')


def _routine(w, d):
    b, steps = d['body'], d['routine']
    w.function('int AIScript()', 'self', *(['step'] if len(steps) > 1
                                           else []))
    if b['fights']:
        w.add(1, 'STANDARD.AIScript()', 'return TRUE')
        return
    w.add(1, 'KZNPC.Home(self)')
    if b['takes_damage']:
        w.add(1, 'if(self.hits < 1 || self.daction == ACTION_KNOCK_OUT || '
              'self.daction == ACTION_STUN)', '  self.aitimer = 10',
              '  return FALSE')
    if b['follows']:
        w.add(1, 'KZNPC.Follow(self)', 'return TRUE')
        return
    if not steps:
        w.add(1, '// Stays at the post...' if
              d['type'] != 'object' else '// A thing has nothing to do...',
              'self.aitimer = 0' if d['type'] == 'object' else
              'KZNPC.Stand(self)', 'return TRUE')
        return
    if len(steps) > 1:
        w.add(1, 'step = self.aistate')
    for i, s in enumerate(steps):
        then = (i + 1) % len(steps)
        call, note = _step(s, then, steps[i - 1])
        w.add(1, f'// {note}')
        if len(steps) > 1:
            w.add(1, f'if(step == {i})', f'  {call}')
        else:
            w.add(1, call)
    w.add(1, 'return TRUE')


def ticks(seconds):
    return min(65000, max(1, round(seconds * TICKS)))


def _step(s, then, before):
    if 'walk' in s:
        x, y = s['walk']
        # Twenty ticks of eight steps are plenty for a foot.
        far = max(abs(x) + abs(y), 5) * 2
        return (f'KZNPC.Walk(self, {x}, {y}, {round(far * 20)}, {then})',
                f'Walk to {x:g} feet in front of the post, {abs(y):g} to the '
                + ('left' if y < 0 else 'right'))
    if 'turn' in s:
        n = round(-s['turn'] / 360 * 256) % 256
        return (f'KZNPC.Turn(self, {n}, {then})',
                f'Look {s["turn"]:g} degrees to the right of the post')
    if 'wait' in s:
        return (f'KZNPC.Wait(self, {ticks(s["wait"])}, {then})',
                f'Wait {s["wait"]:g} seconds')
    if 'do' in s:
        return (f'KZNPC.Act(self, {action(s["do"])}, 60, {s["times"]}, '
                f'{then})', f'{s["do"]}, {s["times"]} times, only to see')
    if 'pose' in s:
        return (f'KZNPC.Pose(self, {action(s["pose"])}, '
                f'{ticks(s["seconds"])}, {then})',
                f'{s["pose"]} for {s["seconds"]:g} seconds')
    return (f'KZNPC.Emote(self, {file(s["mark"])}, {then})',
            f'Show {s["mark"]} over the head')


def _events(w, d):
    b, talk = d['body'], d['talk']
    w.function('int Refresh()', 'self')
    w.add(1, 'self.timer = 1')
    if b['fights']:
        w.add(1, 'STANDARD.Refresh()')
    if not b['takes_damage']:
        w.add(1, 'KZNPC.Keep(self)')
    if talk:
        hurt = b['takes_damage']
        if hurt:
            w.add(1, 'if(self.hits > 0)')
        w.add(1 + hurt, f'KZNPC.Watch(self, {int(talk["open"] == "near")}, '
              f'{talk["range"]})')
    w.add(1, 'return TRUE')
    w.function('int Event()', 'self')
    if b['takes_damage']:
        w.add(1, 'STANDARD.Event()')
    else:
        w.add(1, '// Nobody can hurt it, move it or make it fall...',
              'if(self.event == EVENT_DAMAGED)', '  KZNPC.Shrug(self)')
    w.add(1, 'return TRUE')
    w.function('int FrameEvent()')
    if b['fights']:
        w.add(1, 'STANDARD.FrameEvent()')
    else:
        w.add(1, '// The tool in the hand is only to see: no attack comes '
              'from it...')
    w.add(1, 'return TRUE')
    w.function('int ButtonEvent()')
    w.add(1, 'STANDARD.ButtonEvent()' if b['fights'] else 'ButtonHandled()',
          'return TRUE')
    names = [x['name'] for x in d['looks']]
    many = len(set(names)) > 1
    w.function('int GetName()', *(['self'] if many else []))
    w.add(1, 'StringClear(NAME_STRING)')
    for i, name in enumerate(names if many else names[:1]):
        if many:
            w.add(1, f'if(FileReadByte(self, 223) == {i})')
        w.add(1 + many, f'StringAppend(NAME_STRING, "{name}", 64)')
    w.add(1, 'return TRUE')


# ---- conversation

def _test(d, kind, what, count):
    """One condition as script."""
    if kind in ('flag', 'no_flag'):
        n = {**d['flags'], **d['other_flags']}[what]
        return ('' if kind == 'flag' else '!') + f'KZNPC.IsOn({n})'
    return f'KZNPC.Held(hero, {_item(what)}) ' + \
        ('>=' if kind == 'has' else '<') + f' {count}'


def _when(w, depth, tests):
    """if(...) for some conditions, two in a line. Returns the depth."""
    tests = list(dict.fromkeys(tests))
    for i in range(0, len(tests), 2):
        w.add(depth, 'if(' + ' && '.join(tests[i:i + 2]) + ')')
        depth += 1
    return depth


def _must(d, choice):
    """What has to be true for the actions of a choice, besides its "if"."""
    return [_test(d, 'has', *x) for x in choice['take']] + \
        [_test(d, 'no_flag', f, 1) for f in choice['set']] + \
        [_test(d, 'flag', f, 1) for f in choice['clear']]


def _talk(w, d):
    talk = d['talk']
    pages = talk['pages']
    number = {p['name']: i + 1 for i, p in enumerate(pages)}
    number['close'] = 'PAGE_CLOSE'
    full = len(pages) + 1
    choices = [(p, x) for p in pages for x in p['choices']]
    gives = any(x['give'] for _, x in choices)

    w.function('int Start(int self, int hero)')
    w.add(1, '// The page that fits what has happened...')
    for rule in talk['start']:
        depth = _when(w, 1, [_test(d, *x) for x in rule['if']])
        w.add(depth, f'return {number[rule["go"]]}')

    if choices:
        w.function('int Pick(int self, int hero)')
        w.add(1, '// Another player may have been faster: everything is asked '
              'again, and',
              '// taken, remembered and given in one go or not at all...')
        for i, (p, x) in enumerate(choices):
            tests = [_test(d, *t) for t in x['if']] + _must(d, x)
            plain = not (x['take'] or x['give'] or x['set'] or x['clear'])
            go, other = number[x['go']], number[x['else'] or p['name']]
            w.add(1, f'if(picked == {i})')
            if plain:
                w.add(2, f'page = {go}', 'return TRUE')
                continue
            w.add(2, f'page = {other}')
            depth = _when(w, 2, tests)
            if x['give']:
                need = sum(n for _, n in x['give'])
                room = sum(n for _, n in x['take'])
                w.add(depth, f'page = {full}',
                      f'if(KZNPC.Free(hero)+{room} >= {need})')
                depth += 1
            w.add(depth, *[f'KZNPC.Take(hero, {_item(t)}, {n})'
                           for t, n in x['take']],
                  *[f'KZNPC.TurnOn({ {**d["flags"], **d["other_flags"]}[f]})'
                    for f in x['set']],
                  *[f'KZNPC.TurnOff({d["flags"][f]})' for f in x['clear']],
                  *[f'KZNPC.Give(hero, {_item(t)}, {n})'
                    for t, n in x['give']],
                  f'page = {go}')
            w.add(2, 'return TRUE')
        w.add(1, 'return TRUE')

    names = [x['name'] for x in d['looks']]
    many = len(set(names)) > 1
    w.function('int Setup()', 'self', 'hero', *(['look'] if many else []))
    w.add(1, 'hero = FindByIndex(self.binding)')
    if choices:
        w.add(1, 'if(order == ORDER_PICK)', '  Pick(self, hero)',
              '  return TRUE')
    w.add(1, 'if(page == PAGE_START)', '  page = Start(self, hero)')
    if many:
        w.add(1, '// Who of them is it...',
              'look = FileReadByte(FindByIndex(self.stat00w), 223)')
    for i, name in enumerate(names if many else names[:1]):
        if many:
            w.add(1, f'if(look == {i})')
        w.add(1 + many, f'KZNPC.Page(self, "{name}")')
    n = 0
    for p in pages:
        w.add(1, f'// {p["name"]}', f'if(page == {number[p["name"]]})')
        w.add(2, *[f'KZNPC.Say(self, "{x}")' for x in p['lines']])
        if not p['choices']:
            w.add(2, f'after = {number[p["next"]]}')
        for x in p['choices']:
            tests = [_test(d, *t) for t in x['if']]
            if not x['else']:       # without another page it is not offered
                tests += _must(d, x)
            depth = _when(w, 2, tests)
            w.add(depth, f'KZNPC.Choice(self, "{x["text"]}", {n})')
            n += 1
    if gives:
        w.add(1, '// No place in the bag: nothing was taken',
              f'if(page == {full})',
              '  KZNPC.Say(self, "Your bag is full. Make some")',
              '  KZNPC.Say(self, "room and come back.")')
    w.add(1, 'return TRUE')
