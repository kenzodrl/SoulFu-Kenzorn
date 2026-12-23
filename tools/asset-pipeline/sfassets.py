#!/usr/bin/env python3
"""SoulFu asset pipeline: take assets out of the game, edit, put them back.

SOURCE is a datafile.sdf or a datadir folder and is never written. Results are
JSON on the standard output. Exit code: 0 done, 1 a check found a problem,
2 refused, with "[E_CODE] reason" on the error output. See
docs/ASSET-PIPELINE.md, docs/MAP-PIPELINE.md for rooms, and docs/NPC-PIPELINE.md
for residents, conversations and objects.
"""
import argparse
import atexit
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

from sfpipe import (errors, flow, inventory, npc, patch, room_import, sdf, srf,
                    staging)
from sfpipe.errors import AssetError
from sfpipe.glb_import import Options


def show(report):
    print(json.dumps(report, indent=1, ensure_ascii=False, default=str))


def source_of(path):
    """A source, also when the path is a test tree."""
    path = Path(path)
    if (path / 'manifest.json').is_file():
        return staging.Stage(path).source()
    return sdf.open_source(path)


def preview_program(args):
    found = args.program or os.environ.get('SFPIPE_PREVIEW')
    if not found:
        raise AssetError('E_TOOL', 'give --program with the sfpreview made by '
                         'native/build.py, or set SFPIPE_PREVIEW')
    return found


def archive_of(path):
    """The archive to draw. A test tree is packed into itself first, and a
    folder into a temporary file."""
    if (Path(path) / 'manifest.json').is_file():
        return sdf.open_source(staging.Stage(path).package())
    source = sdf.open_source(path)
    if source.kind == 'archive':
        return source
    # Not TemporaryDirectory: a forked worker would drop it, and so delete it.
    temp = tempfile.mkdtemp(prefix='sfpipe-')
    atexit.register(shutil.rmtree, temp, True)
    target = Path(temp) / 'datafile.sdf'
    sdf.write_archive(source, target)
    return sdf.open_source(target)


def do_inventory(args):
    show(flow.make_inventory(source_of(args.source), args.out,
                             args.baseline and source_of(args.baseline)))


def do_search(args):
    data = inventory.build(source_of(args.source))
    found = inventory.search(data, args.words)
    for a in found:
        print(f'{a["name"]:13} {a["category"]:20} '
              + (', '.join(a['friendly']) or '-')
              + (f' | used by {len(a["used_by"])}: '
                 + '; '.join(a['used_by'][:3]) if a['used_by']
                 else ' | no known use'))
    return 0 if found else 1


def do_extract(args):
    show(flow.extract(source_of(args.source), args.out, args.names,
                      [k.upper() for k in args.type], args.png))


def do_export(args):
    source = source_of(args.source)
    names = args.names + flow.names_of(source, args.category)
    if not names:
        raise AssetError('E_MISSING', 'give names or --category')
    show(flow.export(source, args.out, names, args.set, args.blend, args.obj,
                     args.sky))


def do_character(args):
    show(flow.character(source_of(args.source), args.out, args.script,
                        args.values, args.name))


def allowed(args):
    return [w for text in args.allow for w in text.split(',') if w]


def do_import(args):
    stage = staging.Stage(args.stage) if args.stage else None
    source = source_of(args.source) if args.source else \
        stage.source() if stage else None
    options = Options(**{k: getattr(args, k) for k in (
        'keep_missing', 'new_length', 'rebind', 'rescale', 'add_clips',
        'reduce_weights')})
    name, raw, report, original = flow.import_file(
        args.file, options, args.name, source, args.allow_resize,
        args.keep_original_bytes, args.sidecar, allowed(args))
    if args.dry_run:
        report['dry_run'] = 'nothing was written'
        show(report)
        return
    folder = flow.out_folder(args.out or Path(args.file).parent / 'result',
                             source if not stage else None)
    if source is not None and name in source:
        users = flow.shared_use(source, name)
        report['used_by'] = users
        if len(users) > 1:
            report['warnings'].append(f'{name} is shared by {len(users)} '
                                      'places, all of them will change')
        if name.endswith('.DDD') and original and any(
                u.endswith('.SRF') for u in users):
            touched = room_import.model_effect(source, patch.Overlay(
                source, {name: raw}), name)
            if touched:
                report['collision_changed_in'] = touched
                report['warnings'].append(
                    f'{name} stands in rooms, and what stops characters '
                    'there changes: ' + ', '.join(touched))
    if name.endswith(flow.TEXTURES):
        report['before_after'] = flow.texture_sheet(
            original, raw, name, folder / f'{name}.before-after.png')
    (folder / name).write_bytes(raw)
    report['file'] = str(folder / name)
    if stage:
        report['applied'] = stage.apply(
            name, raw, f'import {Path(args.file).name}',
            False if args.name else None)
    flow.write_json(folder / f'{name}.report.json', report)
    show(report)


def do_convert(args):
    stage = staging.Stage(args.stage) if args.stage else None
    source = source_of(args.source)
    folder = flow.out_folder(args.out, source if not stage else None)
    files, report = flow.convert_file(
        source, args.file, args.template, args.name, args.reduce,
        turn=args.turn, size=args.size, fit=not args.keep_place,
        move=args.move, bind=args.bind, texture_size=args.texture_size,
        max_triangles=args.max_triangles)
    report['files'] = []
    for name, raw in files:
        (folder / name).write_bytes(raw)
        report['files'].append(str(folder / name))
    if stage:
        there = stage.source()
        for name, _ in files:       # all or nothing
            if name in there and not args.replace:
                raise AssetError('E_COLLISION', f'{name}: exists already; use '
                                 '--replace or another name')
            staging.check_twins(there, name)
        report['applied'] = [stage.apply(
            name, raw, f'convert {Path(args.file).name}')
            for name, raw in files]
    flow.write_json(folder / f'{args.name.upper()}.report.json', report)
    show(report)


def do_verify(args):
    path = Path(args.target)
    if (path / 'manifest.json').is_file():
        problems = staging.Stage(path).verify()
        show({'test_tree': str(path), 'problems': problems})
        return 1 if problems else 0
    if path.is_file() and path.suffix.upper()[1:] in staging.EDITABLE:
        name = sdf.check_name(path.name.upper())
        staging.check_asset(name, path.read_bytes())
        show({'file': str(path), 'problems': []})
        return 0
    source = sdf.open_source(path)
    if args.round_trip:
        report = flow.verify_round_trip(source, args.names, args.jobs)
        show(report)
        return 1 if report['different'] else 0
    report = flow.verify_source(source, args.names)
    show(report)
    return 1 if report['problems'] else 0


def do_stage(args):
    if args.action == 'new':
        if len(args.words) != 1:
            raise AssetError('E_UNSUPPORTED', 'stage new STAGE SOURCE')
        stage = staging.new(args.stage, sdf.open_source(args.words[0]))
        show({'test_tree': str(stage.path), 'files': len(stage.data['files'])})
        return 0
    stage = staging.Stage(args.stage)
    if args.action == 'apply':
        done = []
        for path in map(Path, args.words):
            if not path.is_file():
                raise AssetError('E_MISSING', f'{path}: no such file')
            name, raw = path.name.upper(), path.read_bytes()
            there = stage.source()
            if name.endswith('.SRF') and name in there:
                room_import.guard(srf.decode(there.read(name), name),
                                  srf.decode(raw, name), allowed(args), there,
                                  name)
            if name.endswith('.SRC'):
                staging.check_asset(name, raw, there.read(name)
                                    if name in there else None, there)
                missing = set(staging.permissions(name, raw)) - \
                    set(allowed(args))
                if missing:
                    raise AssetError('E_PERMIT', f'{name}: ' + ', '.join(
                        f'--allow {w} (it {npc.ALLOW[w]})'
                        for w in sorted(missing)))
            done.append(stage.apply(name, raw, 'apply'))
        show({'applied': done})
    elif args.action == 'status':
        problems = stage.verify()
        show({'changes': stage.changes, 'problems': problems})
        return 1 if problems else 0
    elif args.action == 'revert':
        names = [n.upper() for n in args.words] or [None]
        show({'reverted': [n for name in names for n in stage.revert(name)]})
    else:
        target = stage.package(*args.words[:1])
        show({'archive': str(target), 'sha256': sdf.sha256(
            target.read_bytes())})
    return 0


def do_patch(args):
    words, back = args.words, args.action == 'revert' or args.reverse
    if args.action == 'make':
        if len(words) < 2:
            raise AssetError('E_UNSUPPORTED', 'patch make PATCH BEFORE AFTER '
                             '[NAMES]')
        data = patch.make(source_of(words[0]), source_of(words[1]), words[2:],
                          args.title)
        path = Path(args.patch)
        flow.staging.refuse_original(path, *map(source_of, words[:2]))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(patch.to_text(data).encode())
        show({'patch': str(path), 'sha256': data['sha256'],
              'changes_gameplay': data['needs'],
              'files': [f['name'] for f in data['files']]})
        return
    data = patch.load(args.patch)
    if args.action == 'show':
        show({k: v for k, v in data.items() if k != 'files'} | {
            'files': [{k: v if k != 'edits' else len(v) for k, v in f.items()
                       if k != 'new_file'} for f in data['files']]})
        return
    if len(words) != 1:
        raise AssetError('E_UNSUPPORTED', f'patch {args.action} PATCH TARGET')
    target = Path(words[0])
    if args.action == 'check':
        report, _ = patch.check(data, source_of(target), back)
        show({**report, 'dry_run': 'nothing was written'})
    elif args.in_place:
        show({**patch.in_place(data, target, back, allowed(args)),
              'written_to': str(target)})
    elif (target / 'manifest.json').is_file():
        stage = staging.Stage(target)
        report = patch.to_stage(data, stage, back, allowed(args))
        if any(f['name'].endswith('.SRC') for f in data['files']) and \
                not back:
            report['next'] = f'sfassets.py npc compile --stage {target}'
        show({**report, 'test_tree': str(target)})
    else:
        raise AssetError('E_PROTECTED', f'{target}: is not a test tree; make '
                         'one with "stage new", or say --in-place to write '
                         'into this datadir')


def do_npc(args):
    from sfpipe import npc_game, npc_view
    action, words = args.action, args.words
    if action == 'types':
        show({'types': npc.TYPES, 'allow': npc.ALLOW,
              'classes': npc.CLASSES, 'colours': npc.COLOURS,
              'hair': npc.HAIR, 'do': npc.ACTS, 'pose': npc.POSES,
              'mark': npc.MARKS, 'conditions': list(npc.CONDITIONS)})
        return 0
    if action == 'new':
        if len(words) != 2:
            raise AssetError('E_UNSUPPORTED', 'npc new TYPE FILE.json')
        show({'definition': npc.start(*words), 'next': 'change it, then '
              '"npc check"'})
        return 0
    stage = staging.Stage(args.stage) if args.stage else None
    if stage is None and not args.source:
        raise AssetError('E_UNSUPPORTED', f'npc {action}: give --stage with '
                         'a test tree (or --source for "check" and "faces")')
    source = stage.source() if stage else source_of(args.source)
    if stage is None and action not in ('check', 'faces'):
        raise AssetError('E_UNSUPPORTED', f'npc {action}: needs --stage, the '
                         'game itself is never changed')
    if action == 'compile':
        show({'compiled': npc_game.compile_stage(stage, args.compiler)})
        return 0
    if action == 'faces':
        archive = archive_of(args.stage or args.source)
        show({'pictures': [npc_view.looks(
            source, archive, preview_program(args), args.out or '.', w)
            for w in words or npc.CLASSES]})
        return 0
    if action == 'edit':
        from sfpipe import npc_page
        folder = Path(words[0] if words else '.')
        npc_page.serve(folder, stage, args)
        return 0
    if not words:
        raise AssetError('E_UNSUPPORTED', f'npc {action}: name the '
                         'definitions (.json)')
    game, found = npc.Game(source), []
    for path in words:
        found.append(npc.load(path, game, allowed(args)))
    npc.together(found)
    if action == 'check':
        from sfpipe import npc_script
        report = []
        for d in found:
            npc_game.taken(source, d['id'])
            made = {'id': d['id'], 'needs': d['needs'],
                    'script_bytes': len(npc_script.write(d))}
            report.append(made)
        show({'checked': report, 'problems': []})
    elif action == 'build':
        report = npc_game.build(found, stage, args.compiler, args.replace)
        if args.out:
            folder = flow.out_folder(args.out)
            for m in report:
                there = stage.source().read(m['script']['name'])
                (folder / m['script']['name']).write_bytes(there)
                flow.write_json(folder / f'{m["id"]}.npc.json', m)
        show({'built': report})
    elif action == 'place':
        rooms = [r.upper().removesuffix('.SRF') + '.SRF' for r in args.room]
        show({'placed': {d['id']: npc_game.place(d, stage, rooms or None)
                         for d in found}})
    elif action == 'preview':
        folder, report = flow.out_folder(args.out or 'npc-preview'), {}
        archive = archive_of(args.stage)
        for d in found:
            if f'{d["id"]}.RUN' not in source:
                raise AssetError('E_MISSING', f'{d["id"]}: build it first')
            place = folder / d['id']
            report[d['id']] = npc_view.alone(
                d, archive, preview_program(args), place, args.size,
                args.blender)
            for p in d['place'][:1]:
                there = srf.decode(source.read(p['room']), p['room'])
                if any(t.name == f'{d["id"]}.RUN' for g in there.groups
                       for t in g):
                    report[d['id']]['in_room'] = npc_view.film(
                        d, p, archive, preview_program(args), place)
        show(report)
    else:
        program = args.program or os.environ.get('SFPIPE_PLAY') or \
            Path(preview_program(args)).with_name('sfplay')
        show({d['id']: npc_view.trial(
            d, stage, program, flow.out_folder(args.out or 'npc-play')
            / d['id'], args.players, args.script, args.at) for d in found})
    return 0


def do_preview(args):
    if args.target.lower().endswith('.blend'):
        from sfpipe import blender
        folder = flow.out_folder(args.out)
        blender.bridge('render', Path(args.target).resolve(), folder,
                       args.frame)
        show({'edit_pictures': sorted(str(p) for p in folder.glob(
            'blender-*.png')), 'note': 'Blender, not the look of the game'})
        return
    if not args.source:
        raise AssetError('E_UNSUPPORTED', 'give --source for a picture from '
                         'the game')
    sources = {}
    if args.before:
        flow.out_folder(args.out, source_of(args.before))
        sources['before'] = archive_of(args.before)
    flow.out_folder(args.out, source_of(args.source))
    sources['after' if args.before else 'game'] = archive_of(args.source)
    last = list(sources.values())[-1]
    room = args.target.upper().removesuffix('.SRF') + '.SRF'
    if room in last and not any(args.target.upper().removesuffix(f'.{k}')
                                + f'.{k}' in last for k in ('SRC', 'DDD')):
        from sfpipe import room_preview
        report = room_preview.take(
            preview_program(args), sources, args.out, room, args.camera,
            args.size or 640, args.group, args.ticks)
        if args.campaigns:
            report['campaigns'] = room_preview.campaigns(
                preview_program(args), sources, args.out)
        show(report)
        return 0 if report.get('plays_the_same', True) else 1
    show(flow.engine_preview(preview_program(args), sources, args.out,
                             args.target, args.values, args.size or 256,
                             args.motion, args.texture, args.colour))


def do_gallery(args):
    from sfpipe import blender, ddd, gallery, preview
    folder = flow.out_folder(args.out, source_of(args.source))
    source = archive_of(args.source)
    edits = {}
    if args.blender:
        packages = folder / 'edit'
        report = flow.export(source, packages, args.blender, blend=True)
        for item in report['exported']:
            stem = Path(item['name']).stem
            shots = packages / stem / 'shots'
            model = ddd.decode(source.read(item['name']), item['name'])
            if not any(x.triangles for x in model.shapes):
                raise AssetError('E_UNSUPPORTED', f'{item["name"]}: has only '
                                 'bones, the script adds other models to it; '
                                 'choose one of those or use "character"')
            frame = preview.rest_frame(model, len(model.frames) == 3)
            blender.bridge('render', Path(item['blend']).resolve(),
                           shots.resolve(), 0, model.frames[frame].base)
            edits[item['name']] = {p.stem[8:]: p for p in shots.glob('*.png')}
    show(gallery.build(source, preview_program(args), folder, args.only,
                       args.baseline and source_of(args.baseline), args.jobs,
                       edits))


def three(text):
    parts = [float(x) for x in text.split(',')]
    if len(parts) != 3:
        raise argparse.ArgumentTypeError('three numbers, such as 0,0,90')
    return tuple(parts)


def arguments():
    top = argparse.ArgumentParser(
        prog='sfassets.py', description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = top.add_subparsers(dest='command', required=True)

    def add(name, action, text):
        p = sub.add_parser(name, help=text, description=text)
        p.set_defaults(action_of=action)
        return p
    p = add('inventory', do_inventory, 'List every asset as TXT, JSON and CSV')
    p.add_argument('source')
    p.add_argument('out')
    p.add_argument('--baseline', help='the original game, to tell new and '
                   'changed files')
    p = add('search', do_search, 'Find an asset by game name or file name')
    p.add_argument('source')
    p.add_argument('words', nargs='+')
    p = add('extract', do_extract, 'Copy the untouched original files')
    p.add_argument('source')
    p.add_argument('out')
    p.add_argument('names', nargs='*')
    p.add_argument('--type', action='append', default=[])
    p.add_argument('--png', action='store_true', help='textures also as PNG')
    p = add('export', do_export, 'Make files to edit: GLB, PNG and metadata')
    p.add_argument('source')
    p.add_argument('out')
    p.add_argument('names', nargs='*')
    p.add_argument('--category', action='append', default=[], help='every '
                   'asset of a category of the inventory, such as '
                   'weapon_or_held_item')
    p.add_argument('--set', type=int, default=0, help='number of the texture '
                   'set to show, see texture_sets in the .model.json')
    p.add_argument('--blend', action='store_true', help='also a .blend')
    p.add_argument('--obj', action='store_true', help='also a plain OBJ')
    p.add_argument('--sky', action='store_true', help='for a room under the '
                   'open sky: also show the sky box')
    p = add('character', do_character, 'One GLB with body, equipment and '
            'animations')
    p.add_argument('source')
    p.add_argument('out')
    p.add_argument('script', help='CPLAYER, CWUFF, ...')
    p.add_argument('values', nargs='*', help='class=ELF eqleft=60 eqcol01=0')
    p.add_argument('--name')
    p = add('import', do_import, 'Turn an edited GLB, .blend or PNG into a '
            'native file')
    p.add_argument('file')
    p.add_argument('--out')
    p.add_argument('--stage', help='also apply to this test tree')
    p.add_argument('--source', help='the game, to list who shares the asset')
    p.add_argument('--sidecar', help='folder of the .model.json')
    p.add_argument('--name', help='save as a new asset')
    p.add_argument('--allow', action='append', default=[], metavar='WHAT',
                   help='for rooms: accept a change of '
                   + ', '.join(room_import.ALLOW))
    p.add_argument('--dry-run', action='store_true', help='only check and '
                   'tell, write nothing')
    p.add_argument('--allow-resize', action='store_true')
    p.add_argument('--keep-original-bytes', action='store_true',
                   help='return the old texture file if no pixel changed')
    for flag, text in (
            ('keep-missing', 'take animations missing in the GLB from the '
             'original'), ('new-length', 'accept another number of frames'),
            ('add-clips', 'accept new animations'),
            ('rebind', 'accept a changed bind pose'),
            ('rescale', 'change the scale when the mesh became too large'),
            ('reduce-weights', 'keep the two strongest bones per vertex')):
        p.add_argument('--' + flag, action='store_true', help=text)
    p = add('convert', do_convert, 'Turn any mesh into a new native model')
    p.add_argument('source')
    p.add_argument('file', help='.glb, or with Blender .obj .fbx .stl .blend')
    p.add_argument('template', help='native model that gives bones and '
                   'animations')
    p.add_argument('name', help='name of the new model, such as KZAXE')
    p.add_argument('out')
    p.add_argument('--stage')
    p.add_argument('--replace', action='store_true')
    p.add_argument('--reduce', type=int, default=0, metavar='TRIANGLES',
                   help='simplify with Blender')
    p.add_argument('--max-triangles', type=int, default=4000)
    p.add_argument('--turn', type=three, default=(0, 0, 0), metavar='X,Y,Z',
                   help='degrees about side, front and up')
    p.add_argument('--move', type=three, default=(0, 0, 0), metavar='X,Y,Z')
    p.add_argument('--size', type=float, help='length of the longest side')
    p.add_argument('--keep-place', action='store_true', help='do not fit to '
                   'the template')
    p.add_argument('--bind', choices=('surface', 'bones'), default='surface')
    p.add_argument('--texture-size', type=int, default=256,
                   choices=(16, 32, 64, 128, 256, 512))
    p = add('verify', do_verify, 'Check a source, a test tree or one file')
    p.add_argument('target')
    p.add_argument('names', nargs='*')
    p.add_argument('--round-trip', action='store_true', help='export and '
                   'import everything without an edit')
    p.add_argument('--jobs', type=int, default=os.cpu_count() or 2)
    p = add('stage', do_stage, 'Test tree: new, apply, status, revert, '
            'package')
    p.add_argument('action', choices=('new', 'apply', 'status', 'revert',
                                      'package'))
    p.add_argument('stage')
    p.add_argument('words', nargs='*')
    p.add_argument('--allow', action='append', default=[], metavar='WHAT',
                   help='for rooms: accept a change of '
                   + ', '.join(room_import.ALLOW) + '; for scripts: '
                   + ', '.join(npc.ALLOW))
    p = add('patch', do_patch, 'One file with an edit: make, show, check, '
            'apply, revert')
    p.add_argument('action', choices=('make', 'show', 'check', 'apply',
                                      'revert'))
    p.add_argument('patch', help='the .json file')
    p.add_argument('words', nargs='*', help='make: BEFORE AFTER [NAMES]; '
                   'others: a test tree')
    p.add_argument('--title', default='')
    p.add_argument('--reverse', action='store_true', help='check the way back')
    p.add_argument('--in-place', action='store_true', help='write into a '
                   'plain datadir instead of a test tree')
    p.add_argument('--allow', action='append', default=[], metavar='WHAT',
                   help='for rooms: accept a change of '
                   + ', '.join(room_import.ALLOW) + '; for scripts: '
                   + ', '.join(npc.ALLOW))
    p = add('npc', do_npc, 'Residents, conversations and objects: new, types, '
            'faces, check, build, place, preview, play, compile, edit')
    p.add_argument('action', choices=('new', 'types', 'faces', 'check',
                                      'build', 'place', 'preview', 'play',
                                      'compile', 'edit'))
    p.add_argument('words', nargs='*', help='definitions (.json); new: TYPE '
                   'FILE; faces: classes; edit: a folder')
    p.add_argument('--stage', help='test tree to read and write')
    p.add_argument('--source', help='the game, only to check')
    p.add_argument('--out', help='folder for scripts, manifests or pictures')
    p.add_argument('--allow', action='append', default=[], metavar='WHAT',
                   help='accept that it changes the game: '
                   + ', '.join(npc.ALLOW))
    p.add_argument('--replace', action='store_true', help='build: put a new '
                   'version over the one in the test tree')
    p.add_argument('--room', action='append', default=[], help='place: only '
                   'in this room')
    p.add_argument('--compiler', help='ssc of a build of the game')
    p.add_argument('--program', help='sfpreview; for play: sfplay')
    p.add_argument('--size', type=int, default=256)
    p.add_argument('--blender', action='store_true', help='preview: also the '
                   'edit file and its pictures')
    p.add_argument('--players', type=int, default=1, choices=(1, 2))
    p.add_argument('--script', help='play: another list of steps, see '
                   'native/npc_play.h')
    p.add_argument('--at', type=lambda t: [float(x) for x in t.split(',')],
                   help='play: X,Y in the first town for a resident of '
                   'another room')
    p.add_argument('--port', type=int, default=8061, help='edit: port of the '
                   'page, only for this computer')
    p = add('preview', do_preview, 'Pictures from the game, or from a .blend')
    p.add_argument('target', help='model, character script or .blend file')
    p.add_argument('out')
    p.add_argument('values', nargs='*')
    p.add_argument('--source', help='archive or test tree')
    p.add_argument('--before', help='another one, to compare')
    p.add_argument('--motion', action='append', default=[],
                   help='idle, walk, attack, jump, hurt, fall or an action')
    p.add_argument('--size', type=int, help='width in pixels, 256; rooms 640')
    p.add_argument('--camera', action='append', default=[],
                   metavar='NAME=X,Y,Z,X,Y,Z', help='for a room: eye and '
                   'target in feet; may be given more than once')
    p.add_argument('--group', type=int, default=0, help='for a room: object '
                   'group')
    p.add_argument('--campaigns', action='store_true', help='for a room: '
                   'also make and check 32 campaigns')
    p.add_argument('--ticks', type=int, default=30, help='for a room: steps '
                   'of the game before the picture')
    p.add_argument('--texture', action='append', default=[], help='for a '
                   'model that no script uses yet, once per layer')
    p.add_argument('--colour', type=lambda t: int(t.lstrip('#'), 16),
                   help='tint, such as ff8800')
    p.add_argument('--frame', type=int, default=0, help='of the .blend')
    p.add_argument('--program', help='sfpreview')
    p = add('gallery', do_gallery, 'HTML page with pictures of everything')
    p.add_argument('source')
    p.add_argument('out')
    p.add_argument('--only', action='append', help='only cards with this word')
    p.add_argument('--baseline')
    p.add_argument('--blender', action='append', default=[], metavar='MODEL',
                   help='also show the edit file of this model')
    p.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 2)
                                                   - 1))
    p.add_argument('--program', help='sfpreview')
    p = add('codes', lambda args: show(errors.CODES), 'List the error codes')
    return top


def main(words=None):
    args = arguments().parse_args(words)
    try:
        return args.action_of(args) or 0
    except AssetError as e:
        print(e, file=sys.stderr)
        return 2
    except OSError as e:
        print(f'[E_FILE] {e}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
