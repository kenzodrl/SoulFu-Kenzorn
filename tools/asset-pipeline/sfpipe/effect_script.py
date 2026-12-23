"""Writes the SRC of a visual effect, and proves that it only shows things.

One script plays all roles. The anchor is a particle without a picture
(misc6 == 255) that follows somebody and lets out the layers; the others look
after themselves. What the properties of a particle are used for here:

            anchor                          layer
  misc6     255                             number of the layer
  misc7     phase: 0 runs, 1 ends, 2 impact place in its ring
  misc5     follows 1 a character, 2 a shot -
  spin      ticks of this phase             angle of the picture
  evtimer   -                               ticks left to live
  number    particles made so far           its own number, for variety
  colsize   size of the body / 5 feet       the same
  lastx/y   where the front is              place of the anchor before
  target    index of the shot               index of the anchor
  image2    script of the shot              -

Nothing here rolls dice: the game has one row of random numbers for
everything, and an effect that takes some would change the fight. Every
particle gets its variety from its own number instead.
"""
import json
import re

from . import effects
from .errors import AssetError
from .npc_script import LINE, Writer
from .scripts import text
from .sdf import sha256

MARK = '// Made by "studio.py effect" from a definition: change that one, ' \
    'not this file.'
GOLDEN = 137.508                # degrees; never lines up
T = effects.TICKS


def definition_hash(d):
    """The same for two definitions that make the same effect."""
    return sha256(json.dumps({k: v for k, v in d.items() if k not in (
        'note', 'forecast', 'textures', 'name', 'preview')},
        sort_keys=True).encode())


def n(value):
    """A number as the compiler reads it: no exponent, no sign."""
    out = f'{abs(value):.6f}'.rstrip('0')
    return out + '0' if out.endswith('.') else out


def plus(value, text=''):
    """' + 1.5' or ' - 1.5*text', nothing for zero."""
    if abs(value) < 5e-7:
        return ''
    return f' {"-" if value < 0 else "+"} {n(value)}{text}'


def signed(value):
    return n(value) if value >= 0 else f'0.0 - {n(value)}'


def write(d):
    w = Writer()
    if d['anchor'] == 'character':
        _find(w, d)
        _effect(w, d)
        _stop(w)
    elif d['anchor'] == 'place':
        _at(w)
    else:
        _trail(w)
    if any(x['on'] == 'impact' for x in d['layers']):
        _impact(w)
    for i, x in enumerate(d['layers']):
        _emit(w, d, i, x)
        if _changes(x):
            _look(w, i, x)
    _run(w, d)
    _refresh(w, d)
    w.function('int Event()', 'self')
    w.add(1, 'if(self.evtimer == 0)', '  GoPoof(POOF_SELF)')
    return _finish(d['id'], d['name'], definition_hash(d), w)


def write_room_script(d):
    """A script that a room can place; it starts the effect and leaves."""
    w = Writer()
    w.function('int Spawn()', 'self')
    w.add(1, f'{d["id"]}.At(self.x, self.y, self.z)', 'GoPoof(POOF_SELF)')
    return _finish(d['room_script'], f'{d["name"]}, placed in a room',
                   definition_hash(d), w)


def _finish(name, title, digest, w):
    body = '\n'.join(w.lines) + '\n'
    head = [f'// {name} - {title}', MARK, f'// Definition: {digest}',
            '// Changes in the game: nothing, it is only seen and heard',
            f'// Text: {sha256(body.encode())}', '']
    raw = ('\n'.join(head) + body).encode('ascii')
    only_shows(name, raw)
    return raw


# ---- starting

def _new(w, depth, place):
    w.add(depth, f'child = Spawn(PARTICLE, {place}, 0)', 'if(child)')
    w.add(depth + 1, 'child.misc6 = 255', 'child.vspin = 1',
          'child.spin = 65535', 'child.trail = 255', 'child.alpha = 0',
          'child.timer = 1')


def _find(w, d):
    w.function('int Find(int actor)', 'i', 'index', 'ctl')
    w.add(1, 'index = FindIndex(actor)', 'i = MAX_PARTICLE - 1',
          'while(i >= 0)', '  ctl = FindParticle(i)', '  if(ctl)',
          '    if(ctl.misc6 == 255 && ctl.owner == index && ctl.misc7 == 0)',
          f'      if(SystemGet(SYS_PARTICLESCRIPTFILE, 0, i) == '
          f'"FILE:{d["id"]}.RUN")', '        return ctl', '  i--',
          'return NULL')


def _effect(w, d):
    w.function('int Effect(int actor)', 'child')
    w.add(1, 'if(!actor)', '  return NULL')
    if d['again'] != 'stack':
        w.add(1, 'child = Find(actor)', 'if(child)')
        if d['again'] == 'restart':
            w.add(2, 'child.spin = 65535')
        w.add(2, 'return child')
    _new(w, 1, 'actor.x, actor.y, actor.z')
    w.add(2, 'child.owner = FindIndex(actor)', 'child.misc5 = 1',
          'child.colsize = ' + (f'actor.height/{n(effects.BODY)}'
                                if d['fit_body'] else '1.0'),
          'child.lastx = actor.frontx', 'child.lasty = actor.fronty')
    w.add(1, 'return child')


def _stop(w):
    w.function('int Stop(int actor)', 'child')
    w.add(1, 'if(!actor)', '  return FALSE', 'child = Find(actor)',
          'if(!child)', '  return FALSE', 'child.misc7 = 1',
          'child.spin = 65535', 'return TRUE')


def _at(w):
    w.function('int At(float x, float y, float z)', 'child')
    _new(w, 1, 'x, y, z')
    w.add(2, 'child.colsize = 1.0', 'child.lastx = 0.0',
          'child.lasty = 1.0')
    w.add(1, 'return child')


def _trail(w):
    w.function('int Trail(int shot)', 'child')
    w.add(1, 'if(!shot)', '  return NULL')
    _new(w, 1, 'shot.x, shot.y, shot.z')
    w.add(2, 'child.target = FindIndex(shot)', 'child.misc5 = 2',
          'child.image2 = SystemGet(SYS_PARTICLESCRIPTFILE, 0, child.target)',
          'child.colsize = 1.0', 'child.lastx = 0.0', 'child.lasty = 1.0')
    w.add(1, 'return child')


def _impact(w):
    w.function('int Impact(float x, float y, float z)', 'child')
    _new(w, 1, 'x, y, z')
    w.add(2, 'child.misc7 = 2', 'child.colsize = 1.0', 'child.lastx = 0.0',
          'child.lasty = 1.0')
    w.add(1, 'return child')


# ---- one particle of a layer

def _degrees(x, who):
    """Where in the ring a particle belongs."""
    f = x['from']
    if f['spread'] == 'random':
        return f'{who}.number*{n(GOLDEN)}'
    step = 360 / x['count'] if f['spread'] == 'ring' else 0
    return f'{who}.misc7*{n(step)}{plus(f["angle"] % 360)}'


def _between(pair, factor, add):
    """A value that differs from particle to particle, always the same."""
    low, high = pair
    if low == high:
        return signed(low)
    return f'({signed(low)}{plus((high - low) / 255)}*((r*{factor}+{add})' \
        '&255))'


def _flags(x):
    out = {'sprite': ['PART_SPIN_ON'], 'flat': ['PART_SPIN_ON',
                                                'PART_FLAT_ON'],
           'line': []}[x['look']]
    out = out + (['PART_LIGHT_ON'] if x['glow'] else []) + \
        (['PART_AFTER_WATER'] if x['over_water'] else [])
    return ' | '.join(out) or '0'


def _size(x, value):
    return f'{signed(value)}*child.colsize'


def _emit(w, d, i, x):
    f, m = x['from'], x['move']
    w.add(0, '', LINE, f'// {x["name"]}: {x["on"]}, {x["look"]}, '
          f'{m["with"]}')
    w.lines += [f'int Emit{i}(int self)']
    w.add(1, 'int child, i, r', 'float a, b, x, y, z', 'i = 0',
          f'while(i < {x["count"]})', '  self.number++',
          '  r = self.number')
    side, front, up = f['offset']
    turned = side or front
    w.add(2, 'x = self.x', 'y = self.y',
          'z = self.z + ' + _between([h * effects.BODY for h in f['height']],
                                     89, 47) + '*self.colsize'
          + plus(up, '*self.colsize'))
    if turned:      # x grows to the left of somebody who looks along y
        w.add(2, f'x = x + (self.lastx*{_par(front)} - self.lasty*'
              f'{_par(side)})*self.colsize',
              f'y = y + (self.lasty*{_par(front)} + self.lastx*'
              f'{_par(side)})*self.colsize')
    ring = f['spread'] != 'point' or m['out']
    if ring:
        angle = {'point': f'i*{n(360 / x["count"])}',
                 'ring': f'i*{n(360 / x["count"])}',
                 'random': f'r*{n(GOLDEN)}'}[f['spread']]
        if f['spread'] != 'random':
            angle += plus(f['angle'] % 360)
        w.add(2, f'a = {angle}', 'b = ' + _between(f['radius'], 97, 13)
              + '*self.colsize')
        if any(f['radius']):
            w.add(2, 'x = x + sin(a)*b', 'y = y + sin(a+90.0)*b')
    w.add(2, 'child = Spawn(PARTICLE, x, y, z, 0)', 'if(child)')
    say = lambda *lines: w.add(3, *lines)
    say(f'child.flags = {_flags(x)}', f'child.image = {_file(x["images"][0])}',
        f'child.misc6 = {i}', 'child.misc7 = i', 'child.number = r',
        'child.owner = self.owner', 'child.colsize = self.colsize',
        f'child.evtimer = {x["life"]}')
    if _changes(x):
        say('child.timer = 1')
    size = x['size'][0][1]
    say(f'child.length = {_size(x, size)}',
        f'child.width = {_size(x, size * x["aspect"])}',
        f'child.alpha = {round(x["alpha"][0][1])}')
    if x['look'] == 'line':     # its length is a part of its way
        say('child.trail = 215', 'child.length = 1.0')
    for name, keys in zip(('red', 'green', 'blue'), x['colour']):
        if keys[0][1] != 255:
            say(f'child.{name} = {round(keys[0][1])}')
    if x['look'] != 'line':
        if x['angle'] == 'random':
            say('child.spin = ((r*151+7)&255)*256')
        elif x['angle'] % 360:
            say(f'child.spin = {round(x["angle"] % 360 * 65536 / 360)}')
        if x['spin']:
            say(f'child.vspin = {round(x["spin"] * 65536 / 360 / T) % 65536}')
    if m['with'] in ('world', 'anchor'):
        far = f'(1.0 - {n(m["vary"] / 255)}*((r*57+101)&255))' \
            if m['vary'] else '1.0'
        if m['out']:
            say(f'b = {signed(m["out"] / T)}', f'b = b*{far}*self.colsize',
                'child.vx = sin(a)*b', 'child.vy = sin(a+90.0)*b')
        if m['up']:
            say(f'b = {signed(m["up"] / T)}',
                f'child.vz = b*{far}*self.colsize')
    if effects.tied(x):
        say('child.target = FindIndex(self)', 'child.trail = 255',
            'child.lastx = self.x', 'child.lasty = self.y',
            'child.lastz = self.z')
    if m['with'] == 'orbit' and x['look'] == 'line':
        say('child.trail = 215')
    if m['with'] == 'bone':
        say('child.target = self.owner')
    w.add(2, 'i++')
    w.add(1, 'return TRUE')


def _par(value):
    return n(value) if value >= 0 else f'(0.0 - {n(value)})'


def _file(stem):
    return f'"FILE:{stem}.RGB"'


# ---- how a particle changes

def _moves(keys):
    return len(keys) > 1


def _changes(x):
    """Does this layer need its own steps at all?"""
    m = x['move']
    return m['with'] != 'world' or m['gravity'] or m['drag'] or \
        _moves(x['size']) or _moves(x['alpha']) or len(x['images']) > 1 or \
        any(_moves(k) for k in x['colour'])


def step(x):
    """Ticks between two changes: half as many for the slow ones."""
    return 1 if x['move']['with'] != 'world' or x['life'] <= 60 else 2


def _curve(w, x, name, keys):
    life = x['life']
    at = [round(t * life) for t, _ in keys]
    if at[-1] < life:
        at, keys = at + [life], keys + [[1, keys[-1][1]]]
    for k in range(len(keys) - 1):
        a, b = keys[k][1], keys[k + 1][1]
        slope = (b - a) / max(1, at[k + 1] - at[k])
        value = signed(a) + plus(slope, '*age' if not at[k] else
                                 f'*(age - {at[k]})')
        if k:
            w.add(1, f'if(age >= {at[k]})', f'  {name} = {value}')
        else:
            w.add(1, f'{name} = {value}')


def _look(w, i, x):
    m = x['move']
    kind = m['with']
    w.lines += ['', f'int Look{i}(int self)']
    w.add(1, 'int age, ctl, r', 'float v, a, b',
          f'age = {x["life"]} - self.evtimer', 'r = self.number')
    if _moves(x['size']):
        _curve(w, x, 'v', x['size'])
        if x['look'] == 'line':
            w.add(1, f'self.width = v*{n(x["aspect"])}*self.colsize')
        else:
            w.add(1, 'self.length = v*self.colsize',
                  f'self.width = self.length*{n(x["aspect"])}')
    if _moves(x['alpha']):
        _curve(w, x, 'v', x['alpha'])
        w.add(1, 'self.alpha = v')
    for name, keys in zip(('red', 'green', 'blue'), x['colour']):
        if _moves(keys) and len({v for _, v in keys}) > 1:
            _curve(w, x, 'v', keys)
            w.add(1, f'self.{name} = v')
    if len(x['images']) > 1:
        w.add(1, f'ctl = (age/{x["frame_ticks"]})%{len(x["images"])}')
        for k, stem in enumerate(x['images']):
            w.add(1, f'if(ctl == {k})', f'  self.image = {_file(stem)}')
    s = step(x)
    if kind in ('world', 'anchor'):
        if m['gravity']:
            w.add(1, 'self.vz = self.vz' + plus(-m['gravity'] * s / T / T,
                                                '*self.colsize'))
        if m['drag']:
            keep = n((1 - m['drag']) ** (s / T))
            w.add(1, *(f'self.v{k} = self.v{k}*{keep}' for k in 'xyz'))
    if effects.tied(x):
        w.add(1, 'ctl = FindParticle(self.target)', 'if(ctl)')
    if kind == 'anchor':
        for k in 'xyz':
            w.add(2, f'self.{k} = self.{k} + ctl.{k} - self.last{k}',
                  f'self.last{k} = ctl.{k}')
    if kind == 'orbit':
        f = x['from']
        if _moves(m['reach']):      # still inside "if(ctl)"
            inner = Writer()
            _curve(inner, x, 'v', m['reach'])
            w.lines += ['  ' + line for line in inner.lines]
        else:
            w.add(2, f'v = {n(m["reach"][0][1])}')
        turn = m['turn'] / T
        w.add(2, f'a = {_degrees(x, "self")}',
              f'a = a + 36000.0{plus(turn, "*age")}',
              'b = ' + _between(f['radius'], 97, 13) + '*v*self.colsize',
              'self.x = ctl.x + sin(a)*b', 'self.y = ctl.y + sin(a+90.0)*b')
        rise = m['up'] / T
        w.add(2, 'self.z = ctl.z + (' + _between(
            [h * effects.BODY for h in f['height']], 89, 47)
            + plus(f['offset'][2]) + plus(rise, '*age') + ')*self.colsize')
    if kind == 'bone':
        on = m['bone']
        w.add(1, 'if(!(self.flags & PART_STUCK_ON))')
        w.add(2, f'if(!AttachToTarget({effects.BONES.get(on, 0)}))',
              '  return FALSE')
        if isinstance(on, int):
            w.add(2, f'self.bone = {on}')
        if isinstance(on, int) or on != 'body':
            a, b = m['along']
            for k, value in enumerate((a, m['front'], m['side'],
                                       b, m['front'], m['side'])):
                w.add(2, f'self.misc{k} = {64 + round(16 * value)}')
    w.add(1, 'return TRUE')


# ---- the anchor

def _run(w, d):
    w.function('int Run(int self)', 't', 'other', 'on', floats=('a',))
    w.add(1, 't = self.spin')
    if d['anchor'] == 'character':
        cond = {'alive': 'other.hits > 0', 'present': None}.get(
            d['while']) if isinstance(d['while'], str) else \
            f'other.{d["while"]["state"]} > {d["while"]["above"]}' \
            if 'above' in d['while'] else \
            f'other.{d["while"]["state"]} & {d["while"]["mask"]}'
        w.add(1, 'if(self.misc5 == 1)', '  on = FALSE',
              '  other = FindByIndex(self.owner)', '  if(other)')
        w.add(3, 'self.x = other.x', 'self.y = other.y', 'self.z = other.z',
              'self.lastx = other.frontx', 'self.lasty = other.fronty')
        if cond:
            w.add(3, f'if({cond})', '  on = TRUE')
        else:
            w.add(3, 'on = TRUE')
        w.add(2, 'else', '  self.misc5 = 0',
              'if(!on && self.misc7 == 0)', '  self.misc7 = 1', '  t = 0',
              '  self.spin = 0')
    if d['anchor'] == 'projectile':
        # The place of a shot that is gone may already belong to another one.
        w.add(1, 'if(self.misc5 == 2)', '  on = FALSE',
              '  other = FindParticle(self.target)', '  if(other)',
              '    if(SystemGet(SYS_PARTICLESCRIPTFILE, 0, self.target) == '
              'self.image2)')
        w.add(4, 'a = (other.x-self.x)*(other.x-self.x) + '
              '(other.y-self.y)*(other.y-self.y) + '
              '(other.z-self.z)*(other.z-self.z)',
              'if(a < 36.0)', '  on = TRUE', '  self.x = other.x',
              '  self.y = other.y', '  self.z = other.z',
              '  a = sqrt(other.vx*other.vx + other.vy*other.vy)',
              '  if(a > 0.001)', '    self.lastx = other.vx/a',
              '    self.lasty = other.vy/a')
        hit = any(x['on'] == 'impact' for x in d['layers'])
        w.add(2, 'if(!on)', '  self.misc5 = 0',
              f'  self.misc7 = {2 if hit else 1}', '  t = 0',
              '  self.spin = 0')
    w.add(1, 'on = self.misc7')     # one phase in one step
    for number in range(3):
        mine = [(i, x) for i, x in enumerate(d['layers'])
                if effects.phase(x) == number]
        sounds = [s for s in d['sounds']
                  if effects.phase({'on': s['on']}) == number]
        if number == 2 and not mine:
            continue
        w.add(1, f'if(on == {number})')
        for s in sounds:
            w.add(2, f'if(t == {s["tick"]})',
                  f'  PlaySound("FILE:{s["file"]}.RAW", {s["pitch"]}, '
                  f'{s["volume"]})')
        for i, x in mine:
            _due(w, i, x)
        if number:
            w.add(2, f'if(t >= {effects.closing(d, number)})',
                  '  return TRUE')
        elif d['ticks']:
            w.add(2, f'if(t >= {d["ticks"]})', '  self.misc7 = 1',
                  '  self.spin = 65535')
        else:
            # Everything that comes once is over, and the clock goes back by
            # a whole number of rounds.
            first = max([t for _, x in mine for t in x['times']] + [
                s['tick'] for s in sounds], default=0) + d['repeat']
            w.add(2, f'if(t > {first + d["repeat"] * 2})',
                  f'  self.spin = t - {d["repeat"]}')
    w.add(1, 'self.timer = 1', 'return FALSE')


def _due(w, i, x):
    when = x['times']
    if x.get('endless'):
        at, every = when[0], x['every_ticks']
        since = f't - {at}' if at else 't'
        w.add(2, f'if(t >= {at} && (({since})%{every}) == 0)')
    elif len(when) > 1:
        at, every = when[0], x['every_ticks']
        since = f't - {at}' if at else 't'
        w.add(2, f'if(t >= {at} && t <= {when[-1]} && (({since})%{every}) '
              '== 0)')
    else:
        w.add(2, f'if(t == {when[0]})')
    w.add(3, f'Emit{i}(self)')


def _refresh(w, d):
    w.function('int Refresh()', 'self')
    w.add(1, 'if(self.misc6 == 255)', '  if(Run(self))',
          '    GoPoof(POOF_SELF)', '  return TRUE')
    for i, x in enumerate(d['layers']):
        if not _changes(x):
            continue
        w.add(1, f'if(self.misc6 == {i})', f'  self.timer = {step(x)}')
        if x['move']['with'] == 'bone':
            w.add(2, f'if(!Look{i}(self))', '  GoPoof(POOF_SELF)')
        else:
            w.add(2, f'Look{i}(self)')
    w.add(1, 'return TRUE')


# ---- reading it again

CALLS = {'FINDSELF', 'FINDBYINDEX', 'FINDINDEX', 'FINDPARTICLE', 'SPAWN',
         'GOPOOF', 'SIN', 'SQRT', 'ATTACHTOTARGET', 'PLAYSOUND', 'SYSTEMGET',
         'IF', 'WHILE', 'RETURN'}
MINE = {'self': None, 'child': r'(Spawn\(|Find\()'}
SETS = set('''x y z lastx lasty lastz vx vy vz length width image image2 red
green blue number timer evtimer spin vspin flags target bone trail misc0 misc1
misc2 misc3 misc4 misc5 misc6 misc7 owner alpha colsize'''.split())
SHOWS = {'PART_SPIN_ON', 'PART_FLAT_ON', 'PART_LIGHT_ON', 'PART_AFTER_WATER'}


def only_shows(name, raw):
    """Refuse a script that could do more than show and sound. It may write
    to particles of its own and to nothing else, reads no dice, touches no
    collision, team or damage, and calls no other script but its effect."""
    own, code = set(), []
    for line in text(raw).split('\n'):
        line = line.split('//')[0].rstrip()
        if line:
            code.append(line)
            head = re.match(r'(?:int|float) (\w+)\(', line)
            if head:
                own.add(head[1].upper())

    def refuse(line, why):
        raise AssetError('E_SCRIPT', f'{name}: "{line.strip()}" {why}; an '
                         'effect may only show and sound')
    for line in code:
        if line[0] != ' ':
            if not re.match(r'(int|float) \w+\(', line):
                refuse(line, 'stands outside a function')
            continue
        plain = re.sub('"[^"]*"', '""', line)
        for file, call in re.findall(r'(?:(\w+)\.)?(\w+)\(', plain):
            if file and (call != 'At' or 'Spawn' not in code[0]):
                refuse(line, f'calls the script {file}')
            if not file and call.upper() not in CALLS | own:
                refuse(line, f'calls {call}')
        if 'SystemGet(' in plain and \
                'SystemGet(SYS_PARTICLESCRIPTFILE,' not in plain:
            refuse(line, 'reads the state of the game')
        if 'GoPoof(' in plain and 'GoPoof(POOF_SELF)' not in plain:
            refuse(line, 'removes something else')
        if 'Spawn(' in plain and not re.search(
                r'^\s*child = Spawn\(PARTICLE, .*, 0\)$', plain):
            refuse(line, 'makes something that is not its own')
        put = re.match(r'\s*(\w+)(?:\.(\w+))?\s*(=(?!=)|\+\+|--)(.*)', plain)
        if not put:
            continue
        who, key, _, value = put.groups()
        if key and (who not in MINE or key not in SETS):
            refuse(line, 'changes something that is not its own')
        if key == 'flags' and not set(re.findall(r'[A-Z_]\w+', value)
                                      ) <= SHOWS:
            refuse(line, 'gives a particle collision or gravity')
        if not key and who in MINE and not re.match(
                r'\s*(FindSelf\(\)$|Spawn\(PARTICLE|Find\()', value):
            refuse(line, 'takes hold of something that is not its own')


def header(raw):
    """What the header of a made script says, None for any other script."""
    lines = text(raw).replace('\r\n', '\n').split('\n')
    if len(lines) < 6 or lines[1] != MARK:
        return None
    out = {}
    for line, key in ((lines[2], 'Definition'), (lines[4], 'Text')):
        if not line.startswith(f'// {key}: '):
            return None
        out[key.lower()] = line.split(': ', 1)[1].strip()
    out['intact'] = sha256('\n'.join(lines[5:]).encode()) == out['text']
    return {**out, 'allowed': [], 'flags': {}}


def check(name, raw):
    found = header(raw)
    if found is None or not found['intact']:
        raise AssetError('E_SCRIPT', f'{name}: was changed by hand after it '
                         'was made; change its definition and build again')
    only_shows(name, raw)
    return found
