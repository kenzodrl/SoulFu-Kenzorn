"""The steps behind each command. Every function returns a plain report."""
import json
import shutil
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from . import (assembly, blender, character_glb, convert, ddd, glb_export,
               glb_import, inventory, native, obj_export, preview,
               room_export, room_import, sdf, srf, staging, textures)
from .errors import AssetError
from .sdf import sha256

TEXTURES = ('PCX', 'JPG')


def write_json(path, data):
    path = Path(path)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n',
                    encoding='utf-8')
    return str(path)


def full_name(source, name, kinds=('DDD', *TEXTURES, 'SRF')):
    """LBOW, lbow.ddd or LBOW.DDD to the name in the source."""
    name = name.upper()
    if name in source:
        return name
    found = [f'{name}.{k}' for k in kinds if f'{name}.{k}' in source]
    if len(found) == 1:
        return found[0]
    raise AssetError('E_MISSING', f'{name}: ' + (
        f'is it {" or ".join(found)}?' if found else 'no such asset; try '
        '"search"'))


def out_folder(path, *sources):
    path = staging.refuse_original(path, *sources)
    path.mkdir(parents=True, exist_ok=True)
    return path


# ---- reading

def make_inventory(source, folder, baseline=None):
    folder = out_folder(folder, source, baseline)
    data = inventory.build(source, baseline)
    write_json(folder / 'inventory.json', data)
    (folder / 'inventory.csv').write_text(inventory.to_csv(data),
                                          encoding='utf-8')
    (folder / 'inventory.txt').write_text(inventory.to_text(data),
                                          encoding='utf-8')
    problems = {a['name']: a['problem'] for a in data['assets']
                if 'problem' in a}
    missing = {a['name']: a['missing'] for a in data['assets'] if a['missing']}
    return {'folder': str(folder), 'files': data['files'],
            **data['summary'], 'problems': problems,
            'missing_references': missing}


def extract(source, folder, names, kinds=(), png=False):
    folder = out_folder(folder, source)
    every = [n for n in source.names()
             if not kinds or n.rsplit('.', 1)[1] in kinds]
    picked = [full_name(source, n, sdf.CODES) for n in names] if names \
        else every
    lines = []
    for name in sorted(picked):
        raw = source.read(name)
        (folder / name).write_bytes(raw)
        lines.append({'name': name, 'bytes': len(raw), 'sha256': sha256(raw)})
        if png and name.rsplit('.', 1)[1] in TEXTURES:
            glb_export.extract_texture(source, name, folder / 'png')
    write_json(folder / 'extracted.json', {
        'schema': 'sfpipe-extract', 'version': 1, 'files': lines})
    return {'folder': str(folder), 'files': len(lines)}


def names_of(source, categories):
    """Models and textures of some categories of the inventory."""
    if not categories:
        return []
    assets = inventory.build(source)['assets']
    known = {a['category'] for a in assets}
    for c in categories:
        if c not in known:
            raise AssetError('E_MISSING', f'{c}: no such category; there are '
                             + ', '.join(sorted(known)))
    return [a['name'] for a in assets if a['category'] in categories
            and a['name'].endswith(('.DDD', '.SRF', *TEXTURES))]


def export(source, folder, names, choice=0, blend=False, obj=False,
           sky=False):
    folder = out_folder(folder, source)
    names = [full_name(source, n) for n in names]
    bindings, reports = None, []
    for name in names:
        stem, kind = name.rsplit('.', 1)
        if kind in TEXTURES:
            glb_export.extract_texture(source, name, folder / 'textures')
            shutil.copyfile(_raw_file(source, name, folder),
                            folder / 'textures' / f'{stem}.native.{kind}')
            (folder / f'{name}.tmp').unlink()
            reports.append({'name': name, 'edit': str(
                folder / 'textures' / f'{stem}.png')})
            continue
        if kind == 'SRF':
            report = room_export.export(source, name, folder / stem, sky)
            report['edit'] = report.pop('glb')
            if blend:
                report['blend'] = _blend(report['edit'])
            reports.append(report)
            continue
        if bindings is None:
            world = assembly.open_world(source)
            bindings = inventory.model_bindings(world)
            fixed = inventory.static_bindings(source)
        sets = bindings.get(name) or fixed.get(name) or []
        report = glb_export.export(source, name, folder / stem, sets, choice)
        report['edit'] = report.pop('glb')
        if obj:
            picked = sets[choice]['textures'] if sets else [None] * 4
            report['obj'] = str(obj_export.export(
                ddd.decode(source.read(name), name),
                folder / stem / f'{stem}.obj', stem, picked))
        if blend:
            report['blend'] = _blend(report['edit'])
        reports.append(report)
    return {'exported': reports}


def _blend(glb):
    target = Path(glb).with_suffix('.blend')
    blender.bridge('open', Path(glb).resolve(), target.resolve())
    return str(target)


def _raw_file(source, name, folder):
    path = folder / f'{name}.tmp'
    path.write_bytes(source.read(name))
    return path


def parse_values(world, words):
    """class=8 eqleft=LONG_BOW byte_218=1 to numbers."""
    out = {}
    for word in words:
        key, _, value = word.partition('=')
        key = key.lower()
        if not value:
            raise AssetError('E_UNSUPPORTED', f'{word}: write name=value')
        if not value.lstrip('-').isdigit():
            for prefix in ('', 'CLASS_', 'ITEM_', 'TEAM_'):
                if prefix + value.upper() in world.defines:
                    value = world.value(prefix + value.upper())
                    break
            else:
                raise AssetError('E_MISSING', f'{value}: not a number or a '
                                 'name of DEFINE.TXT')
        out[key] = int(value)
    return out


def character(source, folder, script, words=(), name=None):
    folder = out_folder(folder, source)
    world = assembly.open_world(source)
    found = assembly.character(world, script.upper(),
                               **parse_values(world, words))
    return character_glb.export(source, found, folder, name or script.upper())


# ---- edits

def import_file(path, options=None, name=None, source=None, resize=False,
                keep_bytes=False, sidecar=None, allow=()):
    """An edited .glb, .blend or .png to (native name, bytes, report, native
    original or None)."""
    path = Path(path)
    if not path.is_file():
        raise AssetError('E_MISSING', f'{path}: no such file')
    kind = path.suffix.lower()
    if kind == '.png':
        return _import_png(path, name, source, resize, keep_bytes)
    folder = Path(sidecar) if sidecar else path.parent
    if kind in ('.glb', '.blend') and _is_room(path, folder):
        return _import_room(path, folder, source, allow, name)
    side = [p.name[:-11] for p in folder.glob('*.model.json')]
    stem = path.stem if path.stem in side else side[0] if len(side) == 1 \
        else path.stem
    if kind == '.blend':
        with tempfile.TemporaryDirectory(prefix='sfpipe-') as temp:
            glb = Path(temp) / f'{stem}.glb'
            blender.bridge('save', path.resolve(), glb)
            got = glb_import.import_glb(glb, options, folder, stem)
    elif kind == '.glb':
        got = glb_import.import_glb(path, options, folder, stem)
    else:
        raise AssetError('E_UNSUPPORTED', f'{path}: edit a .glb, .blend or '
                         '.png made by "export"; for other meshes use '
                         '"convert"')
    old, raw, report = got
    original = (folder / f'{stem}.native.DDD').read_bytes()
    if name:
        report['new_name'] = sdf.check_name(name.upper())
        if not name.upper().endswith('.DDD'):
            raise AssetError('E_NAME', f'{name}: a model ends in .DDD')
    return (name or old).upper(), raw, report, original if not name else None


def _room_stem(path, folder):
    side = [p.name[:-10] for p in folder.glob('*.room.json')]
    return path.stem if path.stem in side else side[0] if len(side) == 1 \
        else None


def _is_room(path, folder):
    if (folder / f'{path.stem}.model.json').is_file():
        return False
    return _room_stem(path, folder) is not None and (
        (folder / f'{path.stem}.room.json').is_file()
        or not list(folder.glob('*.model.json')))


def _import_room(path, folder, source, allow, name):
    if name:
        raise AssetError('E_UNSUPPORTED', 'a room keeps its name: the '
                         'campaign script and saved games point to it')
    stem = _room_stem(path, folder)
    if path.suffix.lower() == '.glb':
        return room_import.import_glb(path, folder, stem, allow, source)
    with tempfile.TemporaryDirectory(prefix='sfpipe-') as temp:
        glb = Path(temp) / f'{stem}.glb'
        blender.bridge('save', path.resolve(), glb)
        return room_import.import_glb(glb, folder, stem, allow, source)


def _import_png(path, name, source, resize, keep_bytes):
    stem = path.name[:-4]
    side = path.with_name(f'{stem}.texture.json')
    original = None
    if side.is_file():
        try:
            data = json.loads(side.read_text(encoding='utf-8'))
            if data['schema'] != 'sfpipe-texture' or data['version'] != 1:
                raise ValueError('schema')
            old, digest = sdf.check_name(data['name']), data['sha256']
        except (ValueError, KeyError, TypeError) as e:
            raise AssetError('E_SIDECAR', f'{side}: damaged ({e})') from None
        kept = path.with_name('{}.native.{}'.format(*old.rsplit('.', 1)))
        raw = kept.read_bytes() if kept.is_file() else source.read(old) \
            if source is not None and old in source else None
        if raw is None and name is None:
            raise AssetError('E_SIDECAR', f'{old}: the original is needed; '
                             'give --source or export the texture again')
        if raw is not None and sha256(raw) != digest:
            raise AssetError('E_SIDECAR', f'{old}: the original is not the '
                             'one that was exported')
        original = textures.decode(raw, old) if raw else None
        target = (name or old).upper()
    elif name:
        target = name.upper()
    else:
        raise AssetError('E_SIDECAR', f'{side}: missing; for a new texture '
                         'give --name, such as KZNEW.PCX')
    if target.rsplit('.', 1)[-1] not in TEXTURES:
        raise AssetError('E_NAME', f'{target}: a texture ends in .PCX or .JPG')
    same = original is not None and original.name == target
    raw, report = textures.import_rgba(
        textures.open_png(path), target, original if same else None, resize,
        keep_bytes)
    report['sha256'], report['bytes'] = sha256(raw), len(raw)
    if same:
        report['native_sha256'] = sha256(original.raw)
        report['same_bytes'] = raw == original.raw
        report['difference'] = textures.compare(
            original, textures.decode(raw, target))
    return target, raw, report, original.raw if same else None


def convert_file(source, path, template, name, reduce=0, **options):
    """A foreign mesh to [(name, bytes)], report."""
    path = Path(path)
    if not path.is_file():
        raise AssetError('E_MISSING', f'{path}: no such file')
    name = name.upper()
    name = sdf.check_name(name if '.' in name else name + '.DDD')
    template = full_name(source, template, ('DDD',))
    model = ddd.decode(source.read(template), template)
    if path.suffix.lower() != '.glb' or reduce:
        with tempfile.TemporaryDirectory(prefix='sfpipe-') as temp:
            plain = Path(temp) / 'mesh.glb'
            log = blender.bridge('mesh', path.resolve(), plain, reduce)
            made, files, report = convert.convert(plain, model, name,
                                                  **options)
        counts = [x for x in log.split('\n') if x.startswith('SFPIPE')]
        report['triangles_before_and_after'] = [
            int(n) for n in counts[-1].split()[2:4]]
    else:
        made, files, report = convert.convert(path, model, name, **options)
    report['template'] = template
    raw = ddd.encode(made)
    report['sha256'] = sha256(raw)
    return [*files.items(), (name, raw)], report


def shared_use(source, name):
    """Who shows this texture or model besides the one being edited."""
    world = assembly.open_world(source)
    refs = inventory.find_references(source, world)
    for model, found in inventory.model_bindings(world).items():
        for b in found:
            for t in b['textures']:
                refs.add(model, t, 'model layer')
    return sorted(refs.used_by.get(name, {}))


def texture_sheet(before, after, name, path):
    """Original, edited and difference, as the engine shows them."""
    pictures = []
    for raw in (before, after):
        if raw is not None:
            pictures.append(textures.engine_view(textures.decode(raw, name)))
    if len(pictures) == 2 and pictures[0].shape == pictures[1].shape:
        gap = np.abs(pictures[0].astype(int) - pictures[1]).max(axis=2)
        red = np.zeros_like(pictures[0])
        red[..., 0], red[..., 3] = 255, np.clip(gap * 4, 0, 255)
        pictures.append(red)
    scale = max(1, 256 // max(p.shape[0] for p in pictures))
    w = sum(p.shape[1] for p in pictures) * scale + 8 * (len(pictures) - 1)
    out = Image.new('RGBA', (w, max(p.shape[0] for p in pictures) * scale),
                    (90, 98, 112, 255))
    x = 0
    for p in pictures:
        im = Image.fromarray(p).resize(
            (p.shape[1] * scale, p.shape[0] * scale), Image.Resampling.NEAREST)
        out.alpha_composite(im, (x, 0))
        x += im.width + 8
    out.convert('RGB').save(path)
    return str(path)


# ---- checks

def verify_source(source, names=()):
    """Decode and check every model and texture of a source."""
    bad, count = {}, 0
    for name in [full_name(source, n) for n in names] or source.names():
        if name.rsplit('.', 1)[1] not in staging.EDITABLE:
            continue
        count += 1
        try:
            raw = source.read(name)
            # Faults of the original game are accepted as they are.
            staging.check_asset(name, raw, raw, source)
        except AssetError as e:
            bad[name] = str(e)
    return {'checked': count, 'problems': bad}


def verify_round_trip(source, names=(), jobs=1):
    """Export and import without an edit; nothing may change."""
    names = [full_name(source, n) for n in names] or sorted(
        n for n in source.names() if n.rsplit('.', 1)[1] in staging.EDITABLE)
    if jobs > 1 and len(names) > 50:
        with ProcessPoolExecutor(jobs) as pool:
            parts = list(pool.map(_share, [(source.path, names[i::jobs])
                                           for i in range(jobs)]))
    else:
        parts = [_round_trip(source, names)]
    out = {}
    for key, value in parts[0].items():
        if isinstance(value, dict):
            out[key] = {k: v for p in parts for k, v in p[key].items()}
        else:
            out[key] = sum(p[key] for p in parts)
    errors = out.pop('jpeg_mean_error')
    if errors:
        out['jpeg_encoded_again'] = {'files': len(errors), 'largest_mean_error':
                                     max(errors.values())}
    return out


def _share(work):
    return _round_trip(sdf.open_source(work[0]), work[1])


def _round_trip(source, names):
    out = {'models': 0, 'models_same_bytes': 0, 'textures': 0,
           'textures_same_bytes': 0, 'rooms': 0, 'rooms_same_bytes': 0,
           'same_content': 0, 'different': {},
           'jpeg_mean_error': {}}
    with tempfile.TemporaryDirectory(prefix='sfpipe-') as temp:
        for name in names:
            kind = name.rsplit('.', 1)[1]
            raw = source.read(name)
            try:
                if kind == 'DDD':
                    out['models'] += 1
                    folder = Path(temp) / name[:-4]
                    glb_export.export(source, name, folder)
                    _, got, report = glb_import.import_glb(
                        folder / f'{name[:-4]}.glb')
                    same = report['difference']['same']
                    shutil.rmtree(folder)
                elif kind == 'SRF':
                    out['rooms'] += 1
                    folder = Path(temp) / name[:-4]
                    room_export.export(source, name, folder)
                    _, got, report, _ = room_import.import_glb(
                        folder / f'{name[:-4]}.glb', source=source)
                    same = report['difference']['same']
                    shutil.rmtree(folder)
                else:
                    out['textures'] += 1
                    old = textures.decode(raw, name)
                    got, report = textures.import_rgba(
                        textures.edit_view(old), name, old)
                    same = textures.compare(
                        old, textures.decode(got, name))['same']
                    if not same and kind == 'JPG':
                        out['jpeg_mean_error'][name] = report['mean_error']
                        continue
            except AssetError as e:
                out['different'][name] = str(e)
                continue
            if got == raw:
                out[{'DDD': 'models', 'SRF': 'rooms'}.get(kind, 'textures')
                    + '_same_bytes'] += 1
            elif same:
                out['same_content'] += 1
            else:
                out['different'][name] = report['difference'] \
                    if kind in ('DDD', 'SRF') else 'pixels changed'
    return out


# ---- pictures

def _subject(source, target, words, textures_, colour):
    """(short name, orders, base model) of a model or a character script."""
    if source.kind != 'archive':
        raise AssetError('E_UNSUPPORTED', 'the preview needs a .sdf file; '
                         'use "stage package" on a test tree')
    world = assembly.open_world(source)
    script = target.upper().removesuffix('.SRC')
    if f'{script}.SRC' in source and world.has(script, 'ModelSetup'):
        values = parse_values(world, words)
        found = assembly.character(world, script, **values)
        base = next(p['model'] for p in found['pieces']
                    if p['part'] == 'base')
        return script, native.scene_of_script(world, script, **values), base
    base = full_name(source, target, ('DDD',))
    sets = inventory.model_bindings(world).get(base) or \
        inventory.static_bindings(source).get(base) or []
    if textures_:
        picked = [full_name(source, t, TEXTURES) for t in textures_]
    elif sets:
        picked = sets[0]['textures']
    else:       # a new model that no script uses yet: names made by convert
        stem = base[:-4]
        picked = [next((f'{t}.{k}' for t in (
            (stem[:8], '=' + stem[:7]) if i == 0 else ()) + (
                stem[:7] + str(i), '=' + stem[:6] + str(i))
            for k in TEXTURES if f'{t}.{k}' in source), None)
            for i in range(4)]
    if colour is None:
        colour = sets[0]['colour'] if sets else 0xFFFFFF
    return base[:-4], native.scene_of_pieces([{
        'part': 'base', 'model': base, 'textures':
        (picked + [None] * 4)[:4], 'colour': colour}]), base


def engine_preview(preview_exe, sources, folder, target, words=(), size=256,
                   motions=(), textures_=(), colour=None):
    """Sheets drawn by the game. sources: {label: archive}."""
    folder = out_folder(folder, *sources.values())
    jobs, rows, boxes = {}, {}, None
    for label, source in sources.items():
        short, scene, base = _subject(source, target, words, textures_,
                                      colour)
        model = ddd.decode(source.read(base), base)
        strips = []
        for motion in motions:
            found = preview.motion_frames(model, motion)
            if not found:
                raise AssetError('E_ANIM', f'{base}: has no {motion}; it has '
                                 + ', '.join(sorted({ddd.action_name(r[0])
                                                     for r in model.runs()})))
            strips.append((motion, found[1]))
        jobs[label] = (scene, folder / f'{short}-{label}', list(native.VIEWS),
                       [preview.rest_frame(model, len(model.frames) == 3)],
                       '3-4', strips, model)
    if len(jobs) > 1:           # the same camera for every version
        found = [preview.measure(preview_exe, sources[label].path,
                                 preview.shoot(*job)[0], folder)
                 for label, job in jobs.items()]
        boxes = {name: preview.corners([f[i] for f in found])
                 for i, name in enumerate(['views', *motions])}
    for label, job in jobs.items():
        orders, made = preview.shoot(*job, boxes)
        preview.take(preview_exe, sources[label].path, [(orders, made)],
                     (size, size), 1)
        rows.setdefault('views', []).append(
            [f'{made[v]}.png' for v in native.VIEWS])
        for motion, frames in job[5]:
            rows.setdefault(motion, []).append(
                [f'{made[f"{motion}.{i}"]}.png' for i in range(len(frames))])
    return {'engine_pictures': {
        name: str(preview.sheet(lines, folder / f'{short}-{name}.png',
                                list(jobs)))
        for name, lines in rows.items()},
        'rows': list(jobs), 'columns_of_views': list(native.VIEWS)}
