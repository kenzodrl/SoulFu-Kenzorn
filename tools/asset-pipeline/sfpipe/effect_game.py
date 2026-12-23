"""From the definition of an effect to files of the game: pictures, scripts,
compiled scripts, a place in a room, and the manifest."""
import re
from pathlib import Path

from . import (effect_script, effects, flow, npc_game, paint, patch, srf,
               textures)
from .errors import AssetError
from .scripts import text
from .sdf import sha256


def load(paths, source=None):
    """Completed definitions of several files that fit together."""
    out = []
    for path in paths:
        found = effects.load(path, source)
        for d in found:
            for name, how in d['textures'].items():
                if 'file' in how:       # beside the definition
                    how['file'] = str(Path(path).parent / how['file'])
        out += found
    ids = [i for d in out for i in (d['id'], d['room_script']) if i]
    for name in {i for i in ids if ids.count(i) > 1}:
        raise AssetError('E_COLLISION', f'{name}: two definitions use this '
                         'id')
    return out


def picture(name, how):
    """(native bytes, warnings) of one entry of "textures"."""
    if 'draw' in how:
        raw, report = paint.draw(how, name)
    else:
        raw, report = textures.import_rgba(
            textures.open_png(how['file']), name)
    return raw, report.get('warnings', [])


def files(found):
    """({texture: bytes}, {script: bytes}, warnings) of definitions."""
    pictures, scripts, notes = {}, {}, []
    for d in found:
        for name, how in d['textures'].items():
            raw, more = picture(name, how)
            if pictures.setdefault(name, raw) != raw:
                raise AssetError('E_COLLISION', f'{name}: two effects draw it '
                                 'in different ways; give one another name')
            notes += [f'{name}: {t}' for t in more]
        scripts[f'{d["id"]}.SRC'] = effect_script.write(d)
        if d['room_script']:
            scripts[f'{d["room_script"]}.SRC'] = \
                effect_script.write_room_script(d)
    return pictures, scripts, sorted(set(notes))


def together(source, found, program=None):
    """Everything as it would be in the game: {name: bytes}, compiled. For a
    look without a test tree."""
    pictures, scripts, _ = files(found)
    _own(source, pictures, None)
    for name in scripts:
        npc_game.taken(source, name[:-4])
    out = {**pictures, **scripts}
    after = patch.Overlay(source, out)
    for name, raw in scripts.items():
        npc_game.check_script(name, raw, after)
    out.update(npc_game.compile_scripts(after, sorted(scripts),
                                        npc_game.compiler(program)))
    return out


def _own(source, pictures, stage, replace=False):
    """Never write over a picture that is not ours."""
    mine = {c['name'] for c in stage.changes if c['before'] is None} \
        if stage else set()
    for name, raw in pictures.items():
        twin = name[:-3] + ('JPG' if name.endswith('PCX') else 'PCX')
        if twin in source:
            raise AssetError('E_COLLISION', f'{name}: the game has {twin}, '
                             'and both would be the same texture')
        if name not in source or source.read(name) == raw:
            continue
        if name not in mine:
            raise AssetError('E_COLLISION', f'{name}: the game has another '
                             'picture with this name; choose a new one')
        if not replace:
            raise AssetError('E_COLLISION', f'{name}: the test tree has '
                             'another version; use --replace')


def build(found, stage, program=None, replace=False):
    """Put definitions into a test tree. Returns their manifests."""
    source = stage.source()
    pictures, scripts, notes = files(found)
    _own(source, pictures, stage, replace)
    pictures = {n: r for n, r in pictures.items()
                if n not in source or source.read(n) != r}
    written, runs = npc_game.install(
        stage, scripts, 'effect ' + ' '.join(d['id'] for d in found),
        program, replace, others=pictures)
    source = stage.source()
    return [{**manifest(d, source, notes), 'written': sorted(
        n for n in {**pictures, **written} if n in _names(d)),
        'compiled': sorted(n for n in runs
                           if n[:-4] in (d['id'], d['room_script']))}
            for d in found]


def _names(d):
    out = {f'{d["id"]}.SRC', *d['textures']}
    return out | {f'{d["room_script"]}.SRC'} if d['room_script'] else out


def used_textures(d, source):
    stems = {s for x in d['layers'] for s in x['images']}
    return sorted(n for s in stems for n in (f'{s}.PCX', f'{s}.JPG')
                  if n in source or n in d['textures'])


def manifest(d, source, notes=()):
    """What the effect is made of, how to call it, and what it costs."""
    raw = effect_script.write(d)
    f, own, shared = d['forecast'], {}, {}
    memory = 0
    for name in used_textures(d, source):
        data = source.read(name) if name in source else \
            picture(name, d['textures'][name])[0]
        t = textures.decode(data, name)
        h, w = t.rgb.shape[:2]
        size = textures_memory(name, w, h)
        memory += size
        (own if name in d['textures'] else shared)[name] = {
            'sha256': sha256(data), 'size': [w, h], 'video_bytes': size}
    out = {
        'schema': 'sfpipe-effect-manifest', 'version': 1, 'id': d['id'],
        'name': d['name'], 'note': d['note'],
        'definition_sha256': effect_script.definition_hash(d),
        'anchor': d['anchor'],
        'call': [f'{d["id"]}.{t.strip()}' if '(' in t else t for t in
                 effects.ANCHORS[d['anchor']].split(':')[0].split('), ')],
        'again': d['again'], 'ends_after_seconds': d['seconds'] or None,
        'script': {'name': f'{d["id"]}.SRC', 'sha256': sha256(raw),
                   'bytes': len(raw)},
        'room_script': d['room_script'] and f'{d["room_script"]}.SRC',
        'allowed': [], 'changes_in_the_game': 'nothing',
        'layers': [{'name': x['name'], 'on': x['on'], 'look': x['look'],
                    'with': x['move']['with'], 'count': x['count'],
                    'every_ticks': x['every_ticks'], 'life_ticks': x['life'],
                    'images': x['images']} for x in d['layers']],
        'particles': {
            'most_at_once': f['most_at_once'],
            'most_made_in_one_step': f['most_in_one_tick'],
            'made': f['made'], 'gone_after_ticks': f['gone_after_ticks'],
            'part_of_the_pool': round(f['most_at_once'] / effects.POOL, 4)},
        'textures': {'own': own, 'of_the_game': shared,
                     'video_bytes': memory},
        'sounds': [s['file'] for s in d['sounds']],
        'warnings': effects.warnings(d) + [
            t for t in notes if t.split(':')[0] in d['textures']]}
    out['call'] = [c if c.endswith(')') else c + ')' for c in out['call']]
    return out


def textures_memory(name, w, h):
    """Bytes in the memory of the graphics card, four per pixel; mipmaps add
    a third."""
    flat = w * h * 4
    return flat * 4 // 3 if re.match('[=-]?MP', name) else flat


# ---- rooms

def place(d, stage, name, spots, replace=False):
    """Put a "room_script" at some spots of a room: [(x, y)] in feet."""
    source = stage.source()
    if not d['room_script']:
        raise AssetError('E_PLACE', f'{d["id"]}: has no "room_script", so a '
                         'room cannot place it')
    if f'{d["id"]}.SRC' not in source:
        raise AssetError('E_MISSING', f'{d["id"]}: build it first')
    if name not in source:
        raise AssetError('E_MISSING', f'{name}: no such room')
    raw = source.read(name)
    room = srf.decode(raw, name)
    if not room.groups:
        raise AssetError('E_PLACE', f'{name}: has no object list')
    floor = npc_game.Floor(source, room, name)
    me = f'{d["room_script"]}.RUN'
    for x, y in spots:
        if not floor.height(x, y) > -90:
            raise AssetError('E_PLACE', f'{name}: {x:g}, {y:g} is outside '
                             'the room')
    for things in room.groups:
        if any(t.name == me for t in things) and not replace:
            raise AssetError('E_COLLISION', f'{name}: has {me} already; use '
                             '--replace')
        things[:] = [t for t in things if t.name != me] + [srf.Thing(
            me.encode().ljust(13, b'\0'), 0xF8, 0, 0, (
                round(x * 256), round(y * 256),
                round(floor.height(x, y) * 256))) for x, y in spots]
    new = srf.encode(room)
    if new != raw:
        stage.apply(name, new, f'effect {d["id"]}')
    return {'room': name, 'script': me, 'spots': spots,
            'most_at_once': d['forecast']['most_at_once'] * len(spots)}


# ---- what the game has

FLAG = re.compile(r'PART_(\w+?)(?:_ON)?\b')


def audit(source):
    """Every script that makes particles: read, not run."""
    out = []
    for name in source.names():
        if not name.endswith('.SRC') or name[0] not in 'PK':
            continue
        code = '\n'.join(line.split('//')[0] for line in text(
            source.read(name)).split('\n'))
        spawns = len(re.findall(r'\bSpawn\(PARTICLE', code))
        if name[0] == 'K' and not spawns:
            continue
        own = sorted(set(re.findall(r'image2? = "FILE:([^".]+)\.RGB"', code)))
        out.append({
            'script': name, 'made_by_the_studio': effect_script.header(
                source.read(name)) is not None,
            'functions': re.findall(r'^\w+ (\w+)\(', code, re.M),
            'images': own, 'flags': sorted(set(FLAG.findall(code))),
            'spawns_in_the_text': spawns,
            'rolls_dice': 'RollDice(' in code,
            'does_damage': bool(re.search(r'DamageTarget|\.hits\s*=', code)),
            'on_a_bone': 'AttachToTarget(' in code,
            'depends_on_the_camera': 'SYS_CAMERA' in code,
            'sounds': sorted(set(re.findall(r'FILE:([^".]+)\.RAW', code)))})
    return out


def preview(found, source, program, folder, compiler=None, **options):
    """Films and proofs of effects, without a test tree."""
    from . import effect_view, lab
    folder = flow.out_folder(folder, source)
    extra, out = together(source, found, compiler), []
    with lab.archive(source, extra) as archive:
        for d in found:
            effect_view.ready(d, archive)
            m = manifest(d, archive)
            m['proof'] = effect_view.prove(d, archive, program, folder)
            if options.get('film', True):
                m['film'] = effect_view.view(d, archive, program, folder, **{
                    k: v for k, v in options.items() if k != 'film' and v})
                m['warnings'] += m['film'].pop('warnings')
            flow.write_json(folder / f'{d["id"]}.effect.json', m)
            out.append(m)
    return out
