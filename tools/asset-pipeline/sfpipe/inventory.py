"""List of every asset: what it is, where it came from and who uses it."""
import csv
import io
import json
import re
from collections import defaultdict

from . import assembly, ddd, textures
from .errors import AssetError
from .scripts import FUNCTION, World
from .sdf import sha256, text

SCHEMA = 'sfpipe-inventory'
VERSION = 1

# Names written in the C source of the engine (source/display.c, water.c,
# room.c, runsrc.c, damage.c), not in any data file.
ENGINE_TEXTURES = '''=ASCII =BOOKFNT =PAPER0 =PAPER1 WINALT =WINSIDE =WINCORN
=WINTRIM WINMINI WINMINY =WINSLID WININPUT DWHITE =ARMOR =ARMORST =AMSTAIR
=AMTOWN =AMBOSS =AMVIRTU MPSAMP00 MPSAMP01 MPFENCE MPPAVE =MPDECAL MPHSBT00
MPHSMD00 MPHSTP00 MPFLOR00 STEEL'''.split()
ENGINE_FILES = '''VERSION.DAT CONFIG.DAT KANJI.DAT NETLIST.DAT PAGEANIM.DAT
WSTART.SRC GENERIC.SRC LANGUAGE.SRC ITEMREG.SRC PNUMBER.SRC CDOOR.SRC
DEFINE.TXT SHADOW.TXT BADWORDS.TXT'''.split()
# How far this toolkit goes with each type.
SUPPORT = {
    'DDD': 'extract, export, import, verify', 'PCX': 'extract, export, '
    'import, verify', 'JPG': 'extract, export, import (lossy), verify',
    'SRC': 'extract, read for references', 'TXT': 'extract', 'RUN': 'extract '
    '(compiled from .SRC)', 'SRF': 'extract, read textures and models of the '
    'room', 'DAT': 'extract', 'LAN': 'extract', 'OGG': 'extract',
    'MUS': 'extract', 'RAW': 'extract'}
LITERAL = re.compile(r'"FILE:([^".]{1,8})\.(\w{3})"', re.I)
SKYBOX = re.compile(r'SKYBOX\d\d$')
COLOUR = re.compile(r'[DLGNT]?(WHITE|BLACK|RED|GREEN|BLUE|YELLOW|ORANGE|PURPLE|'
                    r'CYAN|MAGENTA|BROWN|BRONZE|GREY|GRAY|PINK|FLESH|GOLD|STEEL|'
                    r'DULL)$')


def native_name(source, stem, kind):
    """The file behind a script name: RGB, RDY, RUN and RAW are derived."""
    stem, kind = stem.upper(), kind.upper()
    if kind == 'RGB':
        return assembly.resolve_texture(source, f'{stem}.RGB')
    other = {'RDY': 'DDD', 'RUN': 'SRC', 'RAW': 'OGG'}.get(kind)
    if other and f'{stem}.{other}' in source:
        return f'{stem}.{other}'
    return f'{stem}.{kind}'


class References:
    """Who points to what, with the place where it was found."""

    def __init__(self):
        self.uses, self.used_by = defaultdict(set), defaultdict(dict)

    def add(self, user, target, how):
        if target:
            self.uses[user].add(target)
            self.used_by[target].setdefault(user, how)


def room_aliases(source):
    """Short texture names of rooms ("WALL"), from MAPGEN.TextureSet."""
    if 'MAPGEN.SRC' not in source:
        return {}
    pair = re.compile(r'StringCompare\(String\(0\), "(\w+)"\)\)\s+StringClear'
                      r'\(String\(0\)\)\s+StringAppend\(String\(0\), "([^"]+)"')
    return dict(pair.findall(text(source.read('MAPGEN.SRC'))))


def room_contents(raw, name='room'):
    """Texture names and placed objects of a room (.SRF)."""
    word = lambda at, size: int.from_bytes(raw[at:at + size], 'big')
    at = word(56, 4) + 32
    if len(raw) < 96 or at + 256 > len(raw):
        raise AssetError('E_TRUNCATED', f'{name}: room without textures')
    clean = lambda b: b.split(b'\0')[0].decode('latin-1').upper()
    names = [clean(raw[at + 8 * i:at + 8 * i + 8]) for i in range(32)]
    objects, at = [], word(76, 4)
    groups = word(at, 2) if 0 < at < len(raw) else 0
    at += 2
    for _ in range(groups):
        count = word(at, 2)
        at += 2
        for _ in range(count):
            if at + 22 > len(raw):
                raise AssetError('E_TRUNCATED', f'{name}: object list')
            objects.append((clean(raw[at:at + 13]), raw[at + 13:at + 15]))
            at += 22
    return names, objects


def find_references(source, world):
    refs = References()
    for name in source.names():
        stem, kind = name.rsplit('.', 1)
        if kind == 'SRC':
            function = ''
            for line in text(source.read(name)).split('\n'):
                line = line.split('//')[0].rstrip()
                if line and line[0] != ' ':
                    m = FUNCTION.match(line)
                    function = m[2] if m else function
                for found in LITERAL.finditer(line):
                    refs.add(name, native_name(source, *found.groups()),
                             f'script {stem}.{function}')
        elif kind == 'SRF':
            aliases = room_aliases(source)
            names, objects = room_contents(source.read(name), name)
            for short in names:
                if short and short != 'WATER':
                    refs.add(name, native_name(source, aliases.get(
                        short, short), 'RGB'), 'room surface')
            for item, _ in objects:
                if '.' in item:
                    refs.add(name, native_name(source, *item.split('.')[:2]),
                             'room object')
    for stem in ENGINE_TEXTURES:
        refs.add('engine', native_name(source, stem, 'RGB'), 'engine code')
    for name in ENGINE_FILES:
        refs.add('engine', name, 'engine code')
    for name in source.names():
        stem = name.rsplit('.', 1)[0]
        if SKYBOX.match(stem):
            refs.add('engine', name, 'engine code, sky')
    if 'SHADOW.TXT' in source:
        for line in text(source.read('SHADOW.TXT')).split('\n'):
            stem = line.strip().strip('"').upper().removeprefix('FILE:')
            stem = stem.split('.')[0]
            for kind in ('PCX', 'JPG'):
                if f'{stem}.{kind}' in source:
                    refs.add('SHADOW.TXT', f'{stem}.{kind}', 'model shadow')
    for entry in assembly.items(world):
        user = f'item {entry["item"]}'
        refs.add(user, entry['icon'], f'icon of {entry["name"]}')
        refs.add(user, entry['overlay'], f'icon overlay of {entry["name"]}')
        for held in entry['held']:
            refs.add(user, held['piece']['model'], f'held {entry["name"]}')
    return refs


def variants(world, script):
    """Every different look of a character script over its colour byte."""
    out = []
    fixed = [{}]
    if script == 'CPLAYER':
        fixed = [{'class_': c, 'team': 2} for c in range(assembly.CLASSES)]
        if 'CLASS_DRUID' in world.defines:
            fixed += [{'class_': world.value('CLASS_DRUID'), 'byte_218': form,
                       'team': 2} for form in range(1, 6)]
    for base in fixed:
        for colour in range(0, 256, 8):
            got = assembly.character(world, script, **base, eqcol01=colour)
            if got['pieces'] and got['pieces'] not in [
                    v['pieces'] for v in out]:
                out.append(got)
    return out


def model_bindings(world, item_list=None):
    """{model: [{'textures', 'colour', 'part', 'from'}]} as the game uses."""
    found = defaultdict(list)

    def add(piece, origin):
        entry = {k: piece[k] for k in ('textures', 'colour', 'part')}
        for old in found[piece['model']]:
            if old['textures'] == entry['textures'] and \
                    old['colour'] == entry['colour']:
                if origin not in old['from']:
                    old['from'].append(origin)
                return
        found[piece['model']].append({**entry, 'from': [origin]})
    for name in world.source.names():
        script = name[:-4]
        # Item scripts and helpers that only forward to them have no body.
        if not name.endswith('.SRC') or script[0] != 'C' or \
                not world.has(script, 'ModelSetup'):
            continue
        for look in variants(world, script):
            for piece in look['pieces']:
                add(piece, f'{script} {look["name"]}'.strip())
    for entry in item_list or assembly.items(world):
        for held in entry['held']:
            add(held['piece'], f'item {entry["item"]} {entry["name"]}')
    source, aliases = world.source, room_aliases(world.source)
    for name in source.names():
        if not name.endswith('.SRF'):
            continue
        surfaces, objects = room_contents(source.read(name), name)
        for item, picks in objects:
            if item.endswith('.DDD') and item in source:
                # Scenery borrows four of the room's own surfaces 16 to 31.
                numbers = [16 + n for b in picks for n in (b >> 4, b & 15)]
                stems = [surfaces[n] for n in numbers]
                add({'model': item, 'part': 'scenery', 'colour': 0xFFFFFF,
                     'textures': [native_name(source, aliases.get(t, t), 'RGB')
                                  if t and t != 'WATER' else None
                                  for t in stems]}, f'room {name[:-4]}')
    return dict(found)


def static_bindings(source):
    """Textures assigned next to a model in any script function.

    A fallback for models that ModelSetup never shows: windows, effects.
    """
    call = re.compile(r'ModelAssign\(\s*(.+?)\s*,\s*("FILE:[^"]+"|\w+)\s*\)',
                      re.I)
    found = defaultdict(list)
    for name in source.names():
        if not name.endswith('.SRC'):
            continue
        current, slot = None, 0
        for line in text(source.read(name)).split('\n'):
            m = call.search(line.split('//')[0])
            if not m:
                continue
            target = LITERAL.match(m[2])
            if target and target[2].upper() in ('RDY', 'DDD'):
                current = {'textures': [None] * 4, 'colour': 0xFFFFFF,
                           'part': None, 'from': [name[:-4]]}
                slot = 0
                found[native_name(source, *target.groups())].append(current)
            elif target and current is not None and slot < 4:
                current['textures'][slot] = native_name(source,
                                                        *target.groups())
                slot += 1
    return dict(found)


def classify_model(model, name, refs):
    """Rigid, animated or part of a character, from the data itself."""
    runs = model.runs()
    bones = max(len(s.bone_ids) for s in model.shapes)
    moving = len(model.frames) > 1 and any(
        not (f.joints.shape == g.joints.shape and (f.joints == g.joints).all())
        for f, g in zip(model.frames, model.frames[1:]))
    if len(runs) > 2 and moving:
        kind = 'animated'
    elif moving:
        kind = 'moving'
    else:
        kind = 'rigid' if len(model.frames) < 2 or len(model.shapes) == 1 \
            else 'multi_shape'
    if len(model.shapes) > 1 and kind == 'moving':
        kind = 'multi_shape'
    users = ' '.join(refs.used_by.get(name, {}).values())
    if kind == 'animated' and all(not s.triangles for s in model.shapes):
        kind = 'skeleton'
    if 'held' in users:
        return 'weapon_or_held_item', kind, bones
    if name.startswith(('PLR', 'PLAYER')) or name in ('NEWWAR.DDD',):
        return 'character_part', kind, bones
    if 'room object' in users and 'script' not in users:
        return 'scenery', kind, bones
    if name.startswith('WALLSET'):
        return 'room_walls', kind, bones
    if 'script' in users:
        return 'character_or_object', kind, bones
    return 'no_known_use', kind, bones


def classify_texture(name, users):
    stem = name.rsplit('.', 1)[0]
    how = ' '.join(users.values())
    if 'icon of' in how:
        return 'item_icon'
    if 'icon overlay' in how:
        return 'icon_overlay'
    if textures.alpha_rule(stem) in ('shadow', 'light'):
        return 'light_or_shadow'
    if textures.alpha_rule(stem) == 'not_drawn':
        return 'engine_data'
    if stem.startswith(('MP', '=MP')) or 'room surface' in how:
        return 'room'
    if stem.startswith('SKYBOX'):
        return 'sky'
    if COLOUR.fullmatch(stem):
        return 'plain_colour'
    if stem.startswith(('WIN', '=WIN', '=AM', '=PAPER', '=ASCII', '=BOOKFNT')):
        return 'interface'
    scripts = {u for u in users if u.endswith('.SRC')}
    if scripts and all(u[0] == 'W' for u in scripts):
        return 'interface'
    if scripts and all(u[0] == 'P' for u in scripts):
        return 'effect'
    return 'model_texture' if users else 'no_known_use'


def build(source, baseline=None):
    """The whole inventory as plain data, always in the same order."""
    world = World(source)
    refs = find_references(source, world)
    item_list = assembly.items(world)
    bindings = model_bindings(world, item_list)
    fixed = static_bindings(source)
    for model, found in bindings.items():
        for b in found:
            for t in b['textures']:
                refs.add(model, t, f'layer of {model}')
    friendly = defaultdict(set)
    for entry in item_list:
        for target in [entry['icon']] + [h['piece']['model']
                                         for h in entry['held']]:
            if target and entry['name']:
                friendly[target].add(entry['name'])
    for model, found in bindings.items():
        for origin in {o for b in found for o in b['from']}:
            label = origin.split(' ', 1)
            if not origin.startswith(('item', 'room')) and len(label) > 1:
                friendly[model].add(label[1])
    assets = []
    for name in sorted(source.names()):
        raw = source.read(name)
        kind = name.rsplit('.', 1)[1]
        digest, origin = sha256(raw), 'unknown'
        if baseline is not None:
            origin = 'new' if name not in baseline else 'original' if \
                _same(baseline.read(name), raw, kind) else 'modified'
        entry = {'name': name, 'type': kind, 'bytes': len(raw),
                 'sha256': digest, 'origin': origin,
                 'category': 'other', 'support': SUPPORT.get(kind, 'extract'),
                 'friendly': sorted(friendly.get(name, ()))}
        try:
            entry.update(_facts(name, kind, raw, refs, bindings, fixed))
        except AssetError as e:
            entry['problem'] = str(e)
        users = refs.used_by.get(name, {})
        entry['used_by'] = [f'{u}: {how}' for u, how in sorted(users.items())]
        entry['uses'] = sorted(t for t in refs.uses.get(name, ()))
        entry['missing'] = [t for t in entry['uses'] if t not in source]
        assets.append(entry)
    for entry in assets:
        if entry['name'].endswith('.RUN') and \
                entry['name'][:-3] + 'SRC' in source:
            entry['used_by'] = [f'compiled from {entry["name"][:-3]}SRC']
    return {'schema': SCHEMA, 'version': VERSION, 'files': len(assets),
            'bytes': sum(a['bytes'] for a in assets), 'assets': assets,
            'items': item_list, 'summary': summary(assets)}


def _same(a, b, kind):
    return text(a) == text(b) if kind in ('SRC', 'TXT') else a == b


def _facts(name, kind, raw, refs, bindings, fixed):
    if kind == 'DDD':
        model = ddd.decode(raw, name)
        category, motion, bones = classify_model(model, name, refs)
        actions = []
        for action, _, count in model.runs():
            actions.append(f'{ddd.action_name(action)}:{count}')
        first = model.shapes[0]
        used = bindings.get(name) or fixed.get(name) or []
        return {'category': category, 'model': {
            'motion': motion, 'shapes': len(model.shapes),
            'vertices': [len(s.verts) for s in model.shapes],
            'triangles': [s.triangles for s in model.shapes],
            'bones': bones, 'joints': max(len(s.joint_sizes)
                                          for s in model.shapes),
            'frames': len(model.frames), 'actions': actions,
            'layers': [ddd.flag_names(y.flags) if y.mode else None
                       for y in first.layers],
            'size': _dimensions(model), 'texture_sets': used}}
    if kind in ('PCX', 'JPG'):
        tex = textures.decode(raw, name)
        return {'category': classify_texture(name, refs.used_by.get(name, {})),
                'texture': {'width': tex.size[0], 'height': tex.size[1],
                            'alpha_rule': textures.alpha_rule(tex.stem)}}
    return {'category': {'SRC': 'script', 'RUN': 'script', 'SRF': 'room',
                         'OGG': 'sound', 'MUS': 'music', 'LAN': 'language',
                         'RAW': 'sound'}.get(kind, 'data')}


def _dimensions(model):
    points = [s.verts for s in model.shapes if len(s.verts)]
    if not points:
        return [0, 0, 0]
    low = min(p.min(axis=0).tolist() for p in points[:1])
    high = max(p.max(axis=0).tolist() for p in points[:1])
    return [round((b - a) * model.unit, 2) for a, b in zip(low, high)]


def summary(assets):
    out = {}
    for key in ('type', 'origin', 'category'):
        count = defaultdict(int)
        for a in assets:
            count[a[key]] += 1
        out[key] = dict(sorted(count.items()))
    out['without_known_use'] = sum(
        1 for a in assets if a['type'] in ('DDD', 'PCX', 'JPG')
        and not a['used_by'])
    return out


def to_csv(inventory):
    out = io.StringIO()
    fields = ('name type bytes sha256 origin category support friendly '
              'details used_by uses missing problem').split()
    w = csv.DictWriter(out, fields, lineterminator='\n')
    w.writeheader()
    for a in inventory['assets']:
        row = {k: a.get(k, '') for k in fields}
        for k in ('friendly', 'used_by', 'uses', 'missing'):
            row[k] = '; '.join(a[k])
        row['details'] = json.dumps(a.get('model') or a.get('texture') or '',
                                    separators=(',', ':'))
        # A leading "=" would make a spreadsheet read the name as a formula.
        row['name'] = "'" + a['name'] if a['name'][0] in '=+-' else a['name']
        w.writerow(row)
    return out.getvalue()


def to_text(inventory):
    s = inventory['summary']
    lines = [f'{inventory["files"]} files, {inventory["bytes"]} bytes']
    for key in ('type', 'origin', 'category'):
        lines.append(f'{key}: ' + ', '.join(f'{k} {v}' for k, v in
                                            s[key].items()))
    lines.append(f'models and textures without a known use: '
                 f'{s["without_known_use"]}')
    lines.append('')
    for a in inventory['assets']:
        label = f' ({", ".join(a["friendly"])})' if a['friendly'] else ''
        size = ''
        if 'texture' in a:
            size = f' {a["texture"]["width"]}x{a["texture"]["height"]}'
        if 'model' in a:
            size = f' {sum(a["model"]["triangles"])} triangles, ' \
                   f'{a["model"]["frames"]} frames'
        lines.append(f'{a["name"]:12} {a["origin"]:8} {a["category"]:20}'
                     f'{a["bytes"]:8}{size}{label}')
    return '\n'.join(lines) + '\n'


def search(inventory, words):
    """Assets whose native or friendly name holds every word."""
    words = [w.lower() for w in words]
    out = []
    for a in inventory['assets']:
        where = ' '.join([a['name'], *a['friendly'], a['category']]).lower()
        if all(w in where for w in words):
            out.append(a)
    return out
