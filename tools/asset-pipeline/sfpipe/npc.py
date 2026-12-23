"""Definitions of residents and objects: read, complete and check one.

A definition is a JSON file that a person writes. load() returns it with every
default filled in, or refuses it. Nothing here looks at a room (npc_game.py)
or writes a script (npc_script.py). docs/NPC-PIPELINE.md explains every field.
"""
import copy
import json
import re
import textwrap
from pathlib import Path

from . import assembly, ddd, inventory, srf
from .errors import AssetError
from .scripts import text

SCHEMA, VERSION = 'sfpipe-npc', 1
TYPES = {
    'resident': 'talks or walks around, nothing else',
    'guard': 'stands or patrols; only fights with "fights": true',
    'worker': 'repeats a work animation at the post',
    'merchant': 'speaks next to a shop; the shop stays the one of the room',
    'animal': 'uses the model of a native creature',
    'quest': 'keeps the steps of a quest in "flags"',
    'object': 'a sign, bench, chest or service point that can be used'}
# What a definition may only do when the person says so with --allow.
ALLOW = {
    'combat': 'fights with weapons, on the side of the players',
    'enemy': 'fights on the side of the monsters',
    'follow': 'walks behind a player who comes near',
    'damage': 'can be hit; a neutral one never falls below half of its '
    'hits, a fighter can be killed',
    'block': 'stops players who walk into it',
    'xp': 'gives experience when it is beaten',
    'items': 'takes items from a player or gives some',
    'repeat-reward': 'gives items more than once'}
RESERVED = {'KZNPC', 'KZTALK', 'KZFLAG', 'CVILLAGE', 'KZAPRON', 'KZSTRAWH',
            'KZSTRAW'}
RUNTIME = ('KZNPC', 'KZTALK', 'KZFLAG')

CLASSES = ('soldier wizard healer gnome elf mystic dwarf hubbin').split()
SHORT = ('gnome', 'dwarf', 'hubbin')
# GENERIC.RGBColor, by what a person sees.
COLOURS = ('cream navy sky turquoise lime pink orange violet red yellow sand '
           'purple blue green brick teal').split()
# GENERIC.HairColor
HAIR = ('black dark-brown brown chestnut light-brown copper bronze gold straw '
        'blond amber carrot ginger red grey white').split()
# Name: native action. An action that the model lacks is refused.
ACTS = {'hammer': 'bash_right', 'chop': 'slash_right', 'stab': 'thrust_right',
        'punch': 'bash_left', 'blow-kiss': 'special_0', 'pray': 'special_1',
        'throw': 'special_2', 'work-bench': 'special_11', 'cast': 'magic',
        'look-around': 'special_3'}
POSES = {'sit': 'ride', 'lie': 'ko', 'guard': 'block', 'swim': 'swim'}
MARKS = {'!': '=EXCLAIM', 'help': '=HELP'}
TICKS = 62.5                    # steps of the game in one second
WIDTH, LINES = 30, 5            # text of one page
CHOICES, FLAGS, LOOKS, STEPS, PAGES = 4, 8, 8, 24, 60
FAR = 40                        # feet that a routine may leave its post

BODY = {'team': 'neutral', 'blocks': False, 'takes_damage': False,
        'fights': False, 'follows': False, 'hits': 30, 'xp': 0,
        'strength': 15, 'dexterity': 15, 'intelligence': 10,
        'height': None, 'radius': None}
LOOK = {
    'class': {'class', 'face', 'hair', 'body_colour', 'limb_colour',
              'helmet', 'armour', 'legs', 'right', 'left', 'parts', 'name'},
    'animal': {'animal', 'subtype', 'colours', 'right', 'left', 'parts',
               'name'},
    'model': {'model', 'textures', 'colour', 'name'}}


class Checker:
    """Collects everything that is wrong, so that one run tells it all."""

    def __init__(self):
        self.found = []

    def bad(self, where, message, code='E_NPC'):
        self.found.append((code, f'{where}: {message}'))

    def raise_all(self, name):
        if self.found:
            codes = [c for c, _ in self.found]
            raise AssetError(codes[0], f'{name}: ' + '\n  '.join(
                m if c == codes[0] else f'[{c}] {m}' for c, m in self.found),
                )

    def keys(self, where, data, known, needed=()):
        if not isinstance(data, dict):
            self.bad(where, 'has to be { }')
            return False
        for k in sorted(set(data) - set(known)):
            self.bad(where, f'unknown field "{k}"; there are '
                     + ', '.join(sorted(known)))
        for k in needed:
            if k not in data:
                self.bad(where, f'"{k}" is missing')
        return all(k in data for k in needed)

    def number(self, where, value, low, high, whole=False):
        kind = int if whole else (int, float)
        if isinstance(value, bool) or not isinstance(value, kind) or \
                not low <= value <= high:
            self.bad(where, f'{value!r} is not a {"whole " if whole else ""}'
                     f'number from {low} to {high}')
            return False
        return True

    def words(self, where, value, limit):
        """Text that the font and the compiler take."""
        if not isinstance(value, str) or not value.strip():
            self.bad(where, 'needs a text')
        elif re.search(r'[^ -~]|["\\]|//', value):
            bad = re.search(r'[^ -~]|["\\]|//', value)[0]
            self.bad(where, f'the game cannot show {bad!r}; use plain English '
                     'letters, and \' in place of "')
        elif len(value) > limit:
            self.bad(where, f'{len(value)} letters, at most {limit}')
        else:
            return True
        return False


def read(path):
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding='utf-8'),
                          object_pairs_hook=_no_twins)
    except OSError:
        raise AssetError('E_MISSING', f'{path}: cannot be read') from None
    except ValueError as e:
        raise AssetError('E_NPC', f'{path}: is not valid JSON: {e}') from None
    return data


def _no_twins(pairs):
    keys = [k for k, _ in pairs]
    twice = {k for k in keys if keys.count(k) > 1}
    if twice:
        raise ValueError(f'"{twice.pop()}" is written twice')
    return dict(pairs)


class Game:
    """What a definition can name, read from one source."""

    def __init__(self, source):
        self.source, self.world = source, assembly.open_world(source)
        self.labels = {}
        for name, value in self.world.defines.items():
            first = value.split()[0]
            if name.startswith('ITEM_') and first.isdigit() and not \
                    name.startswith(('ITEM_FLAG', 'ITEM_GOODIES',
                                     'ITEM_LAST', 'ITEM_NONE')):
                self.labels[name] = int(first)
        self.models, self._props = {}, None

    def item(self, name):
        """hammer, ITEM_HAMMER or 184 to (label, number), None if unknown."""
        if isinstance(name, int) and not isinstance(name, bool):
            found = [k for k, v in self.labels.items() if v == name]
            return (found[0] if found else str(name), name) \
                if name in self.world.registry and name else None
        if not isinstance(name, str):
            return None
        label = 'ITEM_' + re.sub('^ITEM_', '', name.upper().replace(' ', '_')
                                 .replace('-', '_'))
        number = self.labels.get(label)
        return (label, number) if number in self.world.registry else None

    def model(self, name):
        if name not in self.models:
            self.models[name] = ddd.decode(self.source.read(name), name)
        return self.models[name]

    def actions(self, name):
        model = self.model(name)
        if model.link_name:         # takes its frames from another model
            return self.actions(model.link_name.split('.')[0] + '.DDD')
        return {ddd.action_name(r[0]) for r in model.runs()}

    def props(self, model):
        """Textures that scripts or rooms give to a model without bones."""
        if self._props is None:
            self._props = {k: v[0]['textures'] for k, v in
                           inventory.static_bindings(self.source).items()
                           if any(v[0]['textures'])}
            for name in self.source.names():
                if not name.endswith('.SRF'):
                    continue
                room = srf.decode(self.source.read(name), name)
                for thing in (t for g in room.groups for t in g):
                    if thing.kind == 'model' and thing.name not in self._props:
                        self._props[thing.name] = [
                            assembly.resolve_texture(
                                self.source, f'{t}.RGB') if t else None
                            for t in map(room.texture, thing.slots)]
        return self._props.get(model)


def load(path, game, allow=()):
    return complete(read(path), game, allow, Path(path).name)


def complete(data, game, allow=(), label='definition'):
    """Check a definition against a game, and fill in what it leaves out."""
    for word in allow:
        if word not in ALLOW:
            raise AssetError('E_UNSUPPORTED', f'--allow {word}: there are '
                             + ', '.join(ALLOW))
    c = Checker()
    if not c.keys('definition', data, {
            'schema', 'version', 'id', 'name', 'type', 'note', 'look', 'looks',
            'body', 'routine', 'talk', 'flags', 'other_flags', 'place'},
            ('schema', 'version', 'id', 'name', 'type', 'look')):
        c.raise_all(label)
    if data['schema'] != SCHEMA or data['version'] != VERSION:
        c.bad('schema', f'write "schema": "{SCHEMA}", "version": {VERSION}')
    d = copy.deepcopy(data)
    _identity(c, d, game)
    d['body'] = _body(c, d)
    _looks(c, d, game)
    d['place'] = _places(c, d)
    d['routine'] = _routine(c, d, game)
    _flags(c, d)
    d['talk'] = _talk(c, d, game)
    d['needs'] = needs(d)
    for word in d['needs']:
        if word not in allow:
            c.bad(word, f'it {ALLOW[word]}. That changes the game; if it is '
                  f'on purpose, say --allow {word}', 'E_PERMIT')
    if d['type'] == 'quest' and not d['flags']:
        c.bad('flags', 'a quest needs at least one, to remember its steps')
    c.raise_all(label)
    return d


def needs(d):
    """The permissions that a completed definition asks for."""
    b, out = d['body'], set()
    if b['fights']:
        out.add('enemy' if b['team'] == 'monster' else 'combat')
    for field, word in (('follows', 'follow'), ('takes_damage', 'damage'),
                        ('blocks', 'block'), ('xp', 'xp')):
        if b[field]:
            out.add(word)
    for act in actions(d):
        if act['take'] or act['give']:
            out.add('items')
        # A reward is safe when the same step turns on a state that is never
        # turned off: the script asks for "off" before it gives anything.
        if act['give'] and not any(
                f in d['flags'] and not any(f in a['clear']
                                            for a in actions(d))
                for f in act['set']):
            out.add('repeat-reward')
    return sorted(out)


def actions(d):
    return [x for p in (d['talk'] or {'pages': []})['pages']
            for x in p['choices']]


def _identity(c, d, game):
    name = d['id'] if isinstance(d['id'], str) else ''
    if not re.fullmatch('C[A-Z0-9]{2,7}', name):
        c.bad('id', f'{d["id"]!r}: write C and 2 to 7 capital letters or '
              'numbers, such as CNGUARD', 'E_NAME')
    if name in RESERVED:
        c.bad('id', f'{name} is reserved', 'E_COLLISION')
    c.words('name', d['name'], 24)
    if d['type'] not in TYPES:
        c.bad('type', f'{d["type"]!r}: there are ' + ', '.join(TYPES))


def _body(c, d):
    given = d.get('body', {})
    if not c.keys('body', given, BODY):
        return dict(BODY)
    b = {**BODY, **given}
    for k in ('blocks', 'takes_damage', 'fights', 'follows'):
        if not isinstance(b[k], bool):
            c.bad(f'body.{k}', 'write true or false')
    if b['team'] not in ('neutral', 'good', 'monster'):
        c.bad('body.team', f'{b["team"]!r}: there are neutral, good, monster')
    for k, low, high in (('hits', 1, 250), ('xp', 0, 250),
                         ('strength', 1, 50), ('dexterity', 1, 50),
                         ('intelligence', 1, 50)):
        c.number(f'body.{k}', b[k], low, high, True)
    if b['height'] is not None:
        c.number('body.height', b['height'], 1, 12, True)
    if b['radius'] is not None:
        c.number('body.radius', b['radius'], 0.2, 4)
    if b['fights']:
        if b['team'] == 'neutral':
            c.bad('body.team', 'who fights has a side: good or monster')
        if not b['takes_damage']:
            c.bad('body.takes_damage', 'who fights can be hurt: write true')
        if b['follows']:
            c.bad('body.follows', 'a fighter that follows would be a '
                  'companion; those are made by the native recruiting')
    elif b['team'] != 'neutral':
        c.bad('body.team', f'{b["team"]} without "fights": true would be '
              'taken for an ally or an enemy; write neutral')
    if b['takes_damage'] and not b['blocks']:
        c.bad('body.blocks', 'the game only hits what also stands in the way: '
              'write true')
    if b['xp'] and b['team'] != 'monster':
        c.bad('body.xp', 'only an enemy ("fights": true, "team": "monster") '
              'can be beaten')
    if d['type'] == 'object' and (b['fights'] or b['follows']):
        c.bad('body', 'an object neither fights nor follows')
    return b


# ---- appearance

def _colour(c, where, value, names):
    if value in names:
        return names.index(value)
    if isinstance(value, int) and not isinstance(value, bool) and \
            0 <= value < 16:
        return value
    c.bad(where, f'{value!r}: write a number from 0 to 15 or one of '
          + ', '.join(names))
    return 0


def _texture(c, where, value, game):
    """GOLD, gold.pcx or GOLD.RGB to GOLD.PCX."""
    if not isinstance(value, str):
        c.bad(where, 'needs the name of a texture')
        return None
    stem = re.sub(r'\.(PCX|JPG|RGB)$', '', value.upper())
    name = assembly.resolve_texture(game.source, stem + '.RGB')
    if name.endswith('.RGB'):
        c.bad(where, f'{value}: no such texture in the game', 'E_MISSING')
    return name


def _model(c, where, value, game):
    name = re.sub(r'\.(DDD|RDY)$', '', str(value).upper()) + '.DDD'
    if name not in game.source:
        c.bad(where, f'{value}: no such model in the game', 'E_MISSING')
        return None
    return name


def _tint(c, where, value):
    if isinstance(value, str) and re.fullmatch('#[0-9a-fA-F]{6}', value):
        return int(value[1:], 16)
    c.bad(where, f'{value!r}: write a colour such as "#ff8800"')
    return assembly.WHITE


def _piece(c, where, value, game, bones=None):
    """A model with its textures and its tint."""
    if not c.keys(where, value, {'model', 'textures', 'colour'}, ('model',)):
        return None
    model = _model(c, f'{where}.model', value['model'], game)
    if model is None:
        return None
    names = value.get('textures')
    if names is None:
        names = game.props(model)
        if names is None:
            c.bad(f'{where}.textures', f'nothing in the game tells which '
                  f'textures {model} has; name them')
            names = []
    if not isinstance(names, list) or not 1 <= len(names) <= 4:
        c.bad(f'{where}.textures', 'write a list of 1 to 4 textures')
        names = []
    found = [_texture(c, f'{where}.textures', n, game) for n in names if n]
    layers = max((i + 1 for s in game.model(model).shapes
                  for i, x in enumerate(s.layers)
                  if x.mode and len(x.tris)), default=0)
    if found and len(found) < layers:
        c.bad(f'{where}.textures', f'{model} has {layers} layers, name '
              f'{layers} textures')
    return {'model': model, 'textures': found,
            'colour': _tint(c, f'{where}.colour', value['colour'])
            if 'colour' in value else assembly.WHITE}


def _looks(c, d, game):
    first, more = d['look'], d.get('looks', [])
    if not isinstance(first, dict) or not isinstance(more, list) or \
            not all(isinstance(x, dict) for x in more):
        c.bad('look', 'has to be { }, and looks a list of { }')
        c.raise_all(d['id'])
    if len(more) + 1 > LOOKS:
        c.bad('looks', f'{len(more) + 1} looks, at most {LOOKS} with the '
              'first one')
    d['looks'] = [_look(c, 'look' if not i else f'looks[{i - 1}]',
                        {**first, **x}, d, game)
                  for i, x in enumerate([{}, *more[:LOOKS - 1]])]
    del d['look']
    c.raise_all(d['id'])            # what follows needs a model
    b, look = d['body'], d['looks'][0]
    if b['height'] is None:
        b['height'] = look['height']
    if b['radius'] is None:
        b['radius'] = 0.8 if d['type'] != 'object' else 1.2


def _look(c, where, look, d, game):
    kinds = [k for k in LOOK if k in look]
    if len(kinds) != 1:
        c.bad(where, 'needs one of "class" (a person), "animal" (a native '
              'creature) or "model" (a thing)')
        return {}
    kind = kinds[0]
    c.keys(where, look, LOOK[kind])
    if d['type'] == 'object' and kind != 'model':
        c.bad(where, 'an object needs "model"')
    if d['type'] == 'animal' and kind != 'animal':
        c.bad(where, 'an animal needs "animal", such as "CWUFF"')
    out = {'kind': kind, 'name': look.get('name', d['name']), 'parts': {}}
    if 'name' in look:
        c.words(f'{where}.name', look['name'], 24)
    if kind == 'model':
        piece = _piece(c, where, {k: v for k, v in look.items()
                                  if k != 'name'}, game)
        if piece is None:
            return out
        out.update(piece=piece, base=piece['model'], height=5)
        size = [s.verts[:, 2].max() for s in game.model(piece['model']).shapes]
        if size:
            out['height'] = min(12, max(1, round(float(
                max(size) * game.model(piece['model']).unit))))
        return out
    script, values = 'CPLAYER', {}
    if kind == 'class':
        if look['class'] not in CLASSES:
            c.bad(f'{where}.class', f'{look["class"]!r}: there are '
                  + ', '.join(CLASSES) + '. A druid keeps the shape in the '
                  'bytes that residents use for their post')
            return out
        face = look.get('face', 0)
        c.number(f'{where}.face', face, 0, 15, True)
        face = face if isinstance(face, int) else 0
        out['class'] = look['class']
        values = {
            'eqcol01': (face & 15) << 4 | _colour(
                c, f'{where}.hair', look.get('hair', 2), HAIR),
            'eqcol23': _colour(c, f'{where}.body_colour',
                               look.get('body_colour', 'cream'), COLOURS) << 4
            | _colour(c, f'{where}.limb_colour',
                      look.get('limb_colour', 'sand'), COLOURS)}
        out['height'] = 4 if look['class'] in SHORT else 5
    else:
        script = str(look['animal']).upper()
        if not re.fullmatch('[A-Z0-9]{1,8}', script) or not \
                game.world.has(script, 'ModelSetup') or script == 'CPLAYER':
            c.bad(f'{where}.animal', f'{look["animal"]!r}: is not a creature '
                  'of the game; look for one with "search"', 'E_MISSING')
            return out
        sub = look.get('subtype', 0)
        if c.number(f'{where}.subtype', sub, 0, 255, True):
            values['eqcol01'] = sub
        if 'colours' in look and c.number(f'{where}.colours', look['colours'],
                                          0, 255, True):
            values['eqcol23'] = look['colours']
        body = text(game.source.read(f'{script}.SRC'))
        tall = re.search(r'self\.height\s*=\s*(\d+)', body)
        out['height'] = min(12, max(1, int(tall[1]))) if tall else 3
    out['script'] = script
    out['items'] = {}
    for field, prop, first, count in (
            ('helmet', 'eqhelm', 'ITEM_HELM_1', 20),
            ('armour', 'eqbody', 'ITEM_BODY_1', 20),
            ('legs', 'eqlegs', 'ITEM_LEGS_1', 20),
            ('right', 'eqright', None, 0), ('left', 'eqleft', None, 0)):
        if look.get(field) is None:
            continue
        item = game.item(look[field])
        if item is None:
            c.bad(f'{where}.{field}', f'{look[field]!r}: no such item',
                  'E_MISSING')
            continue
        low = game.labels.get(first)
        if low and not low <= item[1] < low + count:
            c.bad(f'{where}.{field}', f'{item[0]} is not worn there; it '
                  f'needs one like {first}')
            continue
        if not low and not assembly.held_item(
                game.world, item[1], field, CLASSES.index(
                    look.get('class', 'soldier')))['pieces']:
            c.bad(f'{where}.{field}', f'{item[0]} shows nothing in a hand')
            continue
        out['items'][prop] = list(item)
    out['values'] = values
    parts = look.get('parts', {})
    if c.keys(f'{where}.parts', parts, assembly.PARTS[1:]):
        for part, piece in parts.items():
            out['parts'][part] = None if piece is None else _piece(
                c, f'{where}.parts.{part}', piece, game)
    if c.found:
        return out
    shown = assembly.character(game.world, script, **{
        **values, **{k: v[1] for k, v in out['items'].items()},
        **({'class_': CLASSES.index(look['class'])}
           if kind == 'class' else {})})
    if not shown['pieces'] or shown['pieces'][0]['part'] != 'base':
        c.bad(where, f'{script} shows no body with these values')
        return out
    out['base'] = shown['pieces'][0]['model']
    out['pieces'] = [p['model'] for p in shown['pieces']]
    return out


# ---- place and routine

COMPASS = {'north': 0, 'east': 90, 'south': 180, 'west': 270}


def _places(c, d):
    given = d.get('place', [])
    given = given if isinstance(given, list) else [given]
    out = []
    for i, p in enumerate(given):
        where = f'place[{i}]' if len(given) > 1 else 'place'
        if not c.keys(where, p, {'room', 'at', 'facing', 'look'},
                      ('room', 'at')):
            continue
        room = re.sub(r'\.SRF$', '', str(p['room']).upper()) + '.SRF'
        at = p['at']
        if not isinstance(at, list) or len(at) != 2 or not all([
                c.number(f'{where}.at', x, -srf.REACH, srf.REACH)
                for x in at]):
            c.bad(where, 'write "at": [x, y] in feet')
            continue
        facing = p.get('facing', 'south')
        facing = COMPASS.get(facing, facing) if isinstance(facing, (
            str, int, float)) else facing
        if not c.number(f'{where}.facing', facing, 0, 360):
            c.bad(where, 'facing is north, east, south, west, or degrees '
                  'clockwise from north')
            continue
        look = p.get('look', 0)
        if not c.number(f'{where}.look', look, 0, len(d.get('looks', [])) or
                        LOOKS - 1, True) or look >= len(d['looks']):
            c.bad(f'{where}.look', f'there are {len(d["looks"])} looks, the '
                  'first one is 0')
            continue
        out.append({'room': room, 'at': [float(x) for x in at],
                    'facing': float(facing) % 360, 'look': look})
    return out


def _offset(c, where, point, d):
    """[front, right] of the post, also from {"room": [x, y]}."""
    if isinstance(point, dict) and set(point) == {'room'}:
        if len(d['place']) != 1:
            c.bad(where, 'a point of the room needs exactly one "place"')
            return None
        p, xy = d['place'][0], point['room']
        if not isinstance(xy, list) or len(xy) != 2 or not all([
                c.number(where, x, -srf.REACH, srf.REACH) for x in xy]):
            return None
        import math
        a = math.radians(p['facing'])
        x, y = xy[0] - p['at'][0], xy[1] - p['at'][1]
        point = [x * math.sin(a) + y * math.cos(a),
                 x * math.cos(a) - y * math.sin(a)]
    if not isinstance(point, list) or len(point) != 2:
        c.bad(where, 'write [front, right] in feet from the post, or '
              '{"room": [x, y]}')
        return None
    if not all([c.number(where, x, -FAR, FAR) for x in point]):
        return None
    return [round(float(x), 2) for x in point]


def _routine(c, d, game):
    given = d.get('routine', 'stand')
    if isinstance(given, str):
        given = {given: True}
    if isinstance(given, dict):     # the short forms
        kinds = [k for k in ('stand', 'patrol', 'work', 'rest') if k in given]
        if len(kinds) != 1:
            c.bad('routine', 'write a list of steps, or one of stand, '
                  'patrol, work, rest')
            return []
        kind, value = kinds[0], given[kinds[0]]
        c.keys('routine', given, {
            'stand': {'stand'}, 'patrol': {'patrol', 'pause'},
            'work': {'work', 'times', 'pause'},
            'rest': {'rest', 'seconds'}}[kind])
        if kind == 'stand':
            given = []
        elif kind == 'patrol':
            if not isinstance(value, list) or len(value) < 2:
                c.bad('routine.patrol', 'write two or more points')
                return []
            given = [s for p in value for s in (
                {'walk': p}, {'wait': given.get('pause', 2)})]
        elif kind == 'work':
            given = [{'do': value if value is not True else 'hammer',
                      'times': given.get('times', 4)},
                     {'wait': given.get('pause', 2)}]
        else:
            given = [{'pose': value if value is not True else 'sit',
                      'seconds': given.get('seconds', 60)}]
    if not isinstance(given, list) or len(given) > STEPS:
        c.bad('routine', f'write a list of at most {STEPS} steps')
        return []
    if given and (d['body']['fights'] or d['body']['follows']):
        c.bad('routine', 'who fights or follows has no routine; write "stand"')
    if given and d['type'] == 'object':
        c.bad('routine', 'an object stays where it is; write "stand"')
    if d['body']['follows']:
        given = [{'walk': [0, 0]}]      # only to check that it can walk
    bases = {x['base'] for x in d['looks']}
    can = set.intersection(*(game.actions(b) for b in bases))

    def action(where, name, table):
        native = table.get(name, name)
        if not isinstance(native, str) or native not in ddd.ACTIONS:
            c.bad(where, f'{name!r}: there are ' + ', '.join(table))
        elif native not in can:
            c.bad(where, f'{", ".join(sorted(bases))} cannot do {name!r}; '
                  'there are ' + ', '.join(
                      [k for k, v in table.items() if v in can]
                      or ['none of them']), 'E_ANIM')
        else:
            return native
        return None
    steps = []
    kinds = {'walk': {'walk'}, 'turn': {'turn'}, 'wait': {'wait'},
             'do': {'do', 'times'}, 'pose': {'pose', 'seconds'},
             'mark': {'mark'}}
    for i, s in enumerate(given):
        where = f'routine[{i}]'
        kind = next((k for k in kinds if isinstance(s, dict) and k in s), None)
        if kind is None:
            c.bad(where, 'needs one of ' + ', '.join(kinds))
            continue
        c.keys(where, s, kinds[kind])
        if kind == 'walk':
            to = _offset(c, where, s['walk'], d)
            if to is not None and action(where, 'walk', {}):
                steps.append({'walk': to})
        elif kind == 'turn':
            if c.number(where, s['turn'], -360, 360):
                steps.append({'turn': s['turn']})
        elif kind == 'wait':
            if c.number(where, s['wait'], 0.1, 600):
                steps.append({'wait': s['wait']})
        elif kind == 'do':
            name = action(where, s['do'], ACTS)
            if name and c.number(f'{where}.times', s.get('times', 1), 1, 100,
                                 True):
                steps.append({'do': name, 'times': s.get('times', 1)})
        elif kind == 'pose':
            name = action(where, s['pose'], POSES)
            if name and c.number(f'{where}.seconds', s.get('seconds', 30), 1,
                                 600):
                steps.append({'pose': name, 'seconds': s.get('seconds', 30)})
        else:
            name = MARKS.get(s['mark'], s['mark'])
            image = _texture(c, where, name, game)
            if image:
                steps.append({'mark': image})
    if steps and not any(k in s for s in steps
                         for k in ('wait', 'do', 'pose', 'walk')):
        steps.append({'wait': 2})       # a turn or a mark alone never rests
    return [] if d['body']['follows'] else steps


# ---- states and conversation

def _flags(c, d):
    for field in ('flags', 'other_flags'):
        given = d.setdefault(field, {})
        if isinstance(given, list):
            given = d[field] = {n: i for i, n in enumerate(given)
                                if isinstance(n, str)}
        if not isinstance(given, dict):
            c.bad(field, 'write names, or names with numbers')
            d[field] = {}
            continue
        for name, number in given.items():
            if not re.fullmatch('[a-z][a-z0-9_]{0,23}', name):
                c.bad(field, f'{name!r}: use small letters, numbers and _')
            c.number(f'{field}.{name}', number, 0, FLAGS - 1, True)
    both = {**d['flags'], **d['other_flags']}
    if len(both) != len(d['flags']) + len(d['other_flags']):
        c.bad('other_flags', 'has a name that is also in flags')
    if len(set(map(str, both.values()))) != len(both):
        c.bad('flags', 'two states have the same number')
    if len(d['flags']) > FLAGS:
        c.bad('flags', f'at most {FLAGS} in one room')


CONDITIONS = {'flag': {'flag'}, 'no_flag': {'no_flag'},
              'has': {'has', 'count'}, 'lacks': {'lacks', 'count'}}


def _conditions(c, where, given, d, game):
    given = [given] if isinstance(given, dict) else given
    if not isinstance(given, list) or len(given) > 6:
        c.bad(where, 'write a list of at most 6 conditions')
        return []
    out = []
    for x in given:
        kind = next((k for k in CONDITIONS if isinstance(x, dict) and k in x),
                    None)
        if kind is None:
            c.bad(where, 'a condition is one of ' + ', '.join(CONDITIONS))
            continue
        c.keys(where, x, CONDITIONS[kind])
        if kind in ('flag', 'no_flag'):
            if x[kind] not in {**d['flags'], **d['other_flags']}:
                c.bad(where, f'{x[kind]!r} is not in flags or other_flags',
                      'E_MISSING')
                continue
            out.append((kind, x[kind], 1))
        else:
            item = _bag_item(c, where, x[kind], game)
            if item and c.number(f'{where}.count', x.get('count', 1), 1, 16,
                                 True):
                out.append((kind, item, x.get('count', 1)))
    return out


def _bag_item(c, where, name, game):
    """Items that are one thing in one place of the bag."""
    item = game.item(name)
    if item is None:
        c.bad(where, f'{name!r}: no such item', 'E_MISSING')
        return None
    script = str(game.world.registry[item[1]].get('script', ''))
    if re.search('QUIVER|AMMO', item[0]) or item[1] < 8 or \
            'KZTAME' in script or 'IHIDE' in script:
        c.bad(where, f'{item[0]} is an ability or a stack, not a thing that '
              'can be handed over')
        return None
    return list(item)


def _items(c, where, given, game):
    """[item, count] pairs from "FISH" or {"item": "FISH", "count": 2}."""
    out = []
    for x in given if isinstance(given, list) else [given]:
        x = x if isinstance(x, dict) else {'item': x}
        if not c.keys(where, x, {'item', 'count'}, ('item',)):
            continue
        item = _bag_item(c, where, x['item'], game)
        if item and c.number(f'{where}.count', x.get('count', 1), 1, 8, True):
            if any(item[1] == o[0][1] for o in out):
                c.bad(where, f'{item[0]} twice; use "count"')
            out.append((item, x.get('count', 1)))
    return out


def wrap(words):
    return textwrap.wrap(words, WIDTH) or ['']


def _talk(c, d, game):
    given = d.get('talk')
    if given is None:
        if d['type'] in ('merchant', 'quest', 'object'):
            c.bad('talk', f'a {d["type"]} needs something to say')
        return None
    if d['body']['team'] == 'monster':
        c.bad('talk', 'an enemy does not talk')
    if isinstance(given, str):
        given = {'pages': {'hello': {'text': given}}}
    if not c.keys('talk', given, {'open', 'range', 'start', 'pages'},
                  ('pages',)):
        return None
    opens = given.get('open', 'ask')
    if opens not in ('ask', 'near'):
        c.bad('talk.open', '"ask" waits for a button, "near" starts alone')
    reach = given.get('range', 5)
    if c.number('talk.range', reach, 2, 15):
        reach = round(reach * 2)
    pages = given['pages']
    if not isinstance(pages, dict) or not 1 <= len(pages) <= PAGES:
        c.bad('talk.pages', f'write 1 to {PAGES} pages with names')
        return None
    names = list(pages)
    if 'close' in names:
        c.bad('talk.pages', '"close" already means the end')
    out = []

    def target(where, name):
        if name != 'close' and name not in names:
            c.bad(where, f'{name!r} is not a page; there are close, '
                  + ', '.join(names), 'E_MISSING')
        return name
    start = []
    rules = given.get('start', [{'go': names[0]}])
    for i, rule in enumerate(rules if isinstance(rules, list) else [rules]):
        where = f'talk.start[{i}]'
        if c.keys(where, rule, {'if', 'go'}, ('go',)):
            start.append({'if': _conditions(c, where, rule.get('if', []), d,
                                            game),
                          'go': target(where, rule['go'])})
    if not start or start[-1]['if']:
        c.bad('talk.start', 'the last rule needs no "if", so that there is '
              'always something to say')
    for name, page in pages.items():
        where = f'talk.pages.{name}'
        if not c.keys(where, page, {'text', 'choices', 'next'}, ('text',)):
            continue
        words = page['text'] if isinstance(page['text'], list) \
            else [page['text']]
        lines = [x for w in words if c.words(f'{where}.text', w, 600)
                 for x in wrap(w)]
        choices = page.get('choices', [])
        if not isinstance(choices, list) or len(choices) > CHOICES:
            c.bad(where, f'at most {CHOICES} choices')
            choices = []
        if choices and 'next' in page:
            c.bad(where, 'has choices, so "next" would never happen')
        parts = [lines[i:i + LINES] for i in range(0, len(lines), LINES)] \
            or [['']]
        for k, part in enumerate(parts):
            last = k == len(parts) - 1
            out.append({
                'name': name if not k else f'{name}+{k}', 'lines': part,
                'choices': [_choice(c, f'{where}.choices[{i}]', x, d, game,
                                    target)
                            for i, x in enumerate(choices)] if last else [],
                'next': target(f'{where}.next', page.get('next', 'close'))
                if last else f'{name}+{k + 1}'})
    if len(out) > PAGES:
        c.bad('talk.pages', f'{len(out)} pages after long texts were split, '
              f'at most {PAGES}')
    seen, todo = set(), [r['go'] for r in start]
    by = {p['name']: p for p in out}
    while todo:
        name = todo.pop()
        if name in seen or name not in by:
            continue
        seen.add(name)
        todo += [by[name]['next']] if not by[name]['choices'] else []
        todo += [x for ch in by[name]['choices']
                 for x in (ch['go'], ch['else']) if x]
    for name in names:
        if name in by and name not in seen:
            c.bad(f'talk.pages.{name}', 'no page leads there')
    return {'open': opens, 'range': reach, 'start': start, 'pages': out}


def _choice(c, where, given, d, game, target):
    out = {'text': '', 'if': [], 'go': 'close', 'else': None, 'take': [],
           'give': [], 'set': [], 'clear': []}
    if not c.keys(where, given, {'text', 'if', 'go', 'else', 'take', 'give',
                                 'set', 'clear'}, ('text',)):
        return out
    c.words(f'{where}.text', given['text'], WIDTH - 2)
    out['text'] = given['text']
    out['if'] = _conditions(c, f'{where}.if', given.get('if', []), d, game)
    out['go'] = target(where, given.get('go', 'close'))
    if 'else' in given:
        out['else'] = target(where, given['else'])
    for k in ('take', 'give'):
        out[k] = _items(c, f'{where}.{k}', given.get(k, []), game)
    if sum(n for _, n in out['give']) > 8:
        c.bad(f'{where}.give', 'at most 8 items at once')
    for k in ('set', 'clear'):
        names = given.get(k, [])
        out[k] = names if isinstance(names, list) else [names]
        for n in out[k]:
            if k == 'clear' and n in d['other_flags']:
                c.bad(f'{where}.clear', f'{n!r} belongs to another resident, '
                      'only that one can take it back')
            elif n not in {**d['flags'], **d['other_flags']}:
                c.bad(f'{where}.{k}', f'{n!r} is not in flags', 'E_MISSING')
    if set(out['set']) & set(out['clear']):
        c.bad(where, 'sets and clears the same state')
    return out


def together(found):
    """Several definitions at once: one id each, and no state taken back by
    another resident."""
    seen = {}
    for d in found:
        if d['id'] in seen:
            raise AssetError('E_COLLISION', f'{d["id"]}: two definitions have '
                             'this id')
        seen[d['id']] = d


EXAMPLE = {
    'resident': {'look': {'class': 'elf', 'face': 1, 'hair': 'blond'},
                 'routine': 'stand', 'talk': 'Good day, traveler!'},
    'guard': {'look': {'class': 'soldier', 'hair': 'brown', 'helmet':
                       'HELM_1', 'armour': 'BODY_2', 'left': 'SHIELD',
                       'right': 'SPEAR'},
              'routine': {'patrol': [[6, 0], [0, 0]], 'pause': 3}},
    'worker': {'look': {'class': 'dwarf', 'hair': 'red', 'right': 'HAMMER'},
               'routine': {'work': 'hammer', 'times': 4, 'pause': 3}},
    'merchant': {'look': {'class': 'healer', 'hair': 'grey'},
                 'routine': 'stand', 'talk': 'The shop is right behind me.'},
    'animal': {'look': {'animal': 'CWUFF'}, 'routine': [
        {'walk': [4, 0]}, {'wait': 4}, {'walk': [0, 0]}, {'wait': 6}]},
    'quest': {'look': {'class': 'mystic', 'hair': 'white'},
              'routine': 'stand', 'flags': ['accepted'], 'talk': {
                  'start': [{'if': {'flag': 'accepted'}, 'go': 'later'},
                            {'go': 'ask'}],
                  'pages': {
                      'ask': {'text': 'Would you look for my lost ring?',
                              'choices': [
                                  {'text': 'I will', 'set': 'accepted',
                                   'go': 'later'}, {'text': 'Not now'}]},
                      'later': {'text': 'It fell down in the cellar.'}}}},
    'object': {'look': {'model': 'MAILBX00'},
               'talk': 'Letters are taken to the castle at noon.'}}


def start(kind, path):
    """Write a small definition of a type, to begin with."""
    if kind not in EXAMPLE:
        raise AssetError('E_NPC', f'{kind}: there are ' + ', '.join(EXAMPLE))
    path = Path(path)
    if path.exists():
        raise AssetError('E_COLLISION', f'{path}: exists already')
    name = 'CN' + re.sub('[^A-Z0-9]', '', path.stem.upper())[:6]
    data = {'schema': SCHEMA, 'version': VERSION, 'id': name,
            'name': path.stem.replace('-', ' ').title()[:24], 'type': kind,
            **EXAMPLE[kind],
            'place': {'room': 'TOWN000', 'at': [6, -14], 'facing': 'south'}}
    words = re.sub(r'\[\s*(-?[\d.]+),\s*(-?[\d.]+)\s*\]', r'[\1, \2]',
                   json.dumps(data, indent=1))
    path.write_text(words + '\n', encoding='utf-8')
    return str(path)
