"""Materials, light, sky and scenery (Lote 62)."""
import tempfile
from pathlib import Path

from .. import backdrop, budget, flow, light, materials, sky, staging
from ..cli import allowed, archive_of, preview_program, show, source_of
from ..errors import AssetError

TITLE = 'Materials, palettes, light, sky and decorative scenery'
DOC = 'docs/MATERIALS-PIPELINE.md'
COMMANDS = ('material', 'light', 'sky', 'budget')


def _numbers(text):
    return tuple(float(x) for x in text.split(','))


def _room(name):
    return name.upper().removesuffix('.SRF') + '.SRF'


def _both(args):
    """(test tree or None, source)"""
    stage = staging.Stage(args.stage) if args.stage else None
    if not (stage or args.source):
        raise AssetError('E_UNSUPPORTED', 'give --stage or --source')
    return stage, stage.source() if stage else source_of(args.source)


def _needs(stage, action):
    if stage is None:
        raise AssetError('E_UNSUPPORTED', f'{action}: needs --stage')


def run_material(args):
    stage, source = _both(args)
    action, words = args.action, args.words
    if not words:
        raise AssetError('E_UNSUPPORTED', f'material {action}: name the '
                         + ('texture' if action == 'uses' else 'model'
                            if action == 'layers' else 'definitions (.json)'))
    if action == 'uses':
        show({'textures': [materials.uses(source, w) for w in words]})
        return 0
    if action == 'layers':
        show({'models': [materials.layers(source, w) for w in words]})
        return 0
    found = [materials.load(w, source) for w in words]
    if action == 'check':
        show({'checked': [materials.make(d, source)[1] for d in found]})
    elif action == 'build':
        _needs(stage, 'material build')
        made = materials.build(found, stage, args.replace)
        if args.out:
            folder = flow.out_folder(args.out)
            for m in made:
                flow.write_json(folder / f'{m["id"][:-4]}.material.json', m)
        show({'built': made})
    elif len(found) != 1:
        raise AssetError('E_UNSUPPORTED', f'material {action}: one '
                         'definition at a time')
    elif action == 'apply':
        _needs(stage, 'material apply')
        if not args.room or args.slot is None:
            raise AssetError('E_MATERIAL', 'material apply FILE --stage S '
                             '--room ROOM --slot NUMBER; "light explain" '
                             'lists the slots')
        show(materials.apply(found[0], stage, _room(args.room), args.slot,
                             args.flag, args.area, args.to))
    elif action == 'replace':
        _needs(stage, 'material replace')
        if not args.instead:
            raise AssetError('E_MATERIAL', 'material replace FILE --stage S '
                             '--instead TEXTURE')
        show(materials.shared_everywhere(found[0], stage, args.instead,
                                         allowed(args)))
    else:
        archive = archive_of(args.stage or args.source)
        report = materials.preview(
            found[0], archive, preview_program(args),
            args.out or 'material', args.room and _room(args.room),
            args.slot, args.area, args.model, args.value, args.instead,
            args.camera, args.size, args.blender)
        show(report)
        there = report.get('in_room', {})
        return 0 if there.get('plays_the_same', True) else 1
    return 0


def run_light(args):
    room = _room(args.room)
    if args.action == 'explain':
        source = source_of(args.source)
        if room not in source:
            raise AssetError('E_MISSING', f'{room}: no such room')
        show(light.explain(source, room))
        return 0
    archive = archive_of(args.source)
    if room not in archive:
        raise AssetError('E_MISSING', f'{room}: no such room')
    folder = flow.out_folder(args.out or 'light', archive)
    report = light.prototype(archive, preview_program(args), folder, room,
                             args.sun, args.lamp, args.camera, args.size)
    show(report)
    return 0 if report['plays_the_same'] else 1


def run_sky(args):
    stage, source = _both(args)
    action = args.action
    if action == 'export':
        show(sky.export(source, args.out or 'sky'))
        return 0
    if not args.file:
        raise AssetError('E_UNSUPPORTED', f'sky {action}: name the '
                         'definition (.json)')
    from ..npc import read
    if read(args.file).get('schema') == backdrop.SCHEMA:
        return _scenery(args, stage, source)
    d = sky.load(args.file)
    if action == 'build':
        _needs(stage, 'sky build')
        show(sky.build(d, stage))
        return 0
    raws, faces, report = sky.check(d, source)
    if args.out or action == 'preview':
        folder = flow.out_folder(args.out or 'sky', source)
        report['pictures'] = sky.save(faces, folder, d['id'])
    if action == 'preview':
        archive = archive_of(args.stage or args.source)
        with tempfile.TemporaryDirectory(prefix='sfpipe-') as temp:
            report['engine'] = sky.preview(
                preview_program(args), {'before': archive, 'after':
                                        sky.open_with(archive, raws, temp)},
                folder, _room(args.room or 'TOWN000'),
                tuple(args.eye or (17, 12, 14)), args.size)
    report['shown_in'] = sky.seen_from(d, source)
    show(report)
    return 0 if report['fits'] else 1


def _scenery(args, stage, source):
    d = backdrop.load(args.file, source)
    if args.action == 'build':
        _needs(stage, 'sky build')
        show(backdrop.build(d, stage))
        return 0
    files, report = backdrop.make(d, source)
    if args.action == 'preview':
        archive = archive_of(args.stage or args.source)
        with tempfile.TemporaryDirectory(prefix='sfpipe-') as temp:
            folder = flow.out_folder(args.out or 'scenery', source)
            both = {'before': archive, 'after': sky.open_with(
                archive, files, temp)}
            from .. import room_preview
            report['engine'] = sky.preview(
                preview_program(args), both, folder, d['room'],
                tuple(args.eye or (17, 12, 14)), args.size)
            report['in_room'] = room_preview.take(
                preview_program(args), both, folder, d['room'], (),
                args.size)
    show(report)
    return 0 if report.get('in_room', {}).get('plays_the_same', True) else 1


def run_budget(args):
    source = source_of(args.source)
    compare = source_of(args.before) if args.before else source
    if args.twins:
        show({'same_pixels': budget.twins(source)})
        return 0
    if args.bench:
        both = {'before': archive_of(args.before)} if args.before else {}
        both['after' if both else 'game'] = archive_of(args.source)
        show(budget.bench(preview_program(args), both,
                          flow.out_folder(args.out or 'budget', source),
                          _room(args.bench)))
        return 0
    names = [flow.full_name(source, n) for n in args.names] or [
        n for n in source.names() if n.rsplit('.', 1)[1] in budget.KINDS
        and args.before and (n not in compare
                             or compare.read(n) != source.read(n))]
    show(budget.judge(source, names, compare))
    return 0


def _shared(p, program=True):
    p.add_argument('--source', help='the game')
    p.add_argument('--stage', help='test tree')
    p.add_argument('--out', help='folder for pictures and manifests')
    p.add_argument('--size', type=int, default=512)
    p.add_argument('--program', help='sfpreview of native/build.py')


def register(add):
    actions = ('uses', 'layers', 'check', 'build', 'apply', 'replace',
               'preview')
    p = add('material', run_material, 'Materials: ' + ', '.join(actions))
    p.add_argument('action', choices=actions)
    p.add_argument('words', nargs='*', metavar='DEFINITION, TEXTURE or MODEL')
    _shared(p)
    p.add_argument('--replace', action='store_true')
    p.add_argument('--room')
    p.add_argument('--slot', type=int)
    p.add_argument('--area', type=_numbers, metavar='X,Y,FEET', help='only '
                   'the triangles of the slot inside this circle')
    p.add_argument('--to', type=int, help='free slot for them')
    p.add_argument('--flag', action='append', help='flags of the slot: '
                   + ', '.join(materials.LOOK))
    p.add_argument('--model', help='preview: a model, or a character script')
    p.add_argument('--value', action='append', default=[], help='class=ELF '
                   'and others, for a character')
    p.add_argument('--instead', metavar='TEXTURE', help='the texture whose '
                   'place it takes')
    p.add_argument('--allow', action='append', default=[],
                   help='replace: shared')
    p.add_argument('--camera', action='append', default=[],
                   metavar='NAME=X,Y,Z,X,Y,Z')
    p.add_argument('--blender', action='store_true')

    p = add('light', run_light, 'Light of a room: explain, preview')
    p.add_argument('action', choices=('explain', 'preview'))
    p.add_argument('source')
    p.add_argument('room')
    p.add_argument('--sun', type=_numbers, action='append', default=[],
                   metavar='X,Y,Z,AMBIENT')
    p.add_argument('--lamp', type=_numbers, action='append', default=[],
                   metavar='X,Y,Z,FEET,LIGHT')
    p.add_argument('--camera', action='append', default=[])
    p.add_argument('--out')
    p.add_argument('--size', type=int, default=512)
    p.add_argument('--program')

    p = add('sky', run_sky, 'The six faces of the sky, and scenery around a '
            'room: export, check, build, preview')
    p.add_argument('action', choices=('export', 'check', 'build', 'preview'))
    p.add_argument('file', nargs='?')
    _shared(p)
    p.add_argument('--room')
    p.add_argument('--eye', type=_numbers, metavar='X,Y,Z')

    p = add('budget', run_budget, 'What assets cost, against the game itself')
    p.add_argument('source')
    p.add_argument('names', nargs='*')
    p.add_argument('--before', help='the game without the changes')
    p.add_argument('--twins', action='store_true', help='textures that are '
                   'there twice')
    p.add_argument('--bench', metavar='ROOM', help='time one picture of a '
                   'room')
    p.add_argument('--out')
    p.add_argument('--program')
