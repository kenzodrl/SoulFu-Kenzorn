"""Particles, magic and signs (Lote 62)."""
from pathlib import Path

from .. import effect_game, effects, flow, staging
from ..cli import preview_program, show, source_of
from ..errors import AssetError

TITLE = 'Particles, magic, hits and signs; only what is seen and heard'
DOC = 'docs/EFFECTS-PIPELINE.md'
COMMANDS = ('effect',)
ACTIONS = ('fields', 'audit', 'check', 'build', 'preview', 'prove', 'place')


def run(args):
    action, words = args.action, args.words
    if action == 'fields':
        show({'anchors': effects.ANCHORS, 'layer': effects.LAYER,
              'from': effects.FROM, 'move': effects.MOVE,
              'move with': effects.MOVES, 'look': effects.LOOKS,
              'on': effects.WHEN, 'again': effects.AGAIN,
              'bones': effects.BONES, 'while': effects.STATES,
              'ticks_per_second': effects.TICKS,
              'limits': {'warned_about': effects.MANY,
                         'refused_above': effects.MOST,
                         'pool_of_the_game': effects.POOL}})
        return 0
    stage = staging.Stage(args.stage) if args.stage else None
    if not (args.source or stage):
        raise AssetError('E_UNSUPPORTED', f'effect {action}: give --stage '
                         'or --source')
    source = stage.source() if stage else source_of(args.source)
    if action == 'audit':
        found = effect_game.audit(source)
        show({'scripts': len(found), 'effects': found})
        return 0
    if not words:
        raise AssetError('E_UNSUPPORTED', f'effect {action}: name the '
                         'definitions (.json)')
    # In a test tree the effect may be there already; its own files are fine.
    found = effect_game.load(words, source)
    if action == 'check':
        effect_game.files(found)
        show({'checked': [{
            'id': d['id'], 'warnings': effects.warnings(d), 'most_at_once':
            d['forecast']['most_at_once']} for d in found]})
    elif action in ('build', 'place') and not stage:
        raise AssetError('E_UNSUPPORTED', f'effect {action}: needs --stage')
    elif action == 'build':
        made = effect_game.build(found, stage, args.compiler, args.replace)
        if args.out:
            folder = flow.out_folder(args.out)
            there = stage.source()
            for d, m in zip(found, made):
                flow.write_json(folder / f'{d["id"]}.effect.json', m)
                (folder / m['script']['name']).write_bytes(
                    there.read(m['script']['name']))
        show({'built': made})
    elif action == 'place':
        if len(found) != 1 and args.id is None:
            found = [d for d in found if d['room_script']][:1] or found[:1]
        d = next((d for d in found if args.id in (None, d['id'])), None)
        if d is None or not args.room or not args.at:
            raise AssetError('E_PLACE', 'effect place FILE --stage S --room '
                             'ROOM --at X,Y')
        show(effect_game.place(d, stage, args.room.upper().removesuffix(
            '.SRF') + '.SRF', args.at, args.replace))
    else:
        if args.id:
            found = [d for d in found if d['id'] == args.id]
            if not found:
                raise AssetError('E_MISSING', f'{args.id}: not in this file')
        options = {'film': action == 'preview', 'size': args.size}
        if args.floor:
            options['floors'] = args.floor
        if args.distance:
            options['distances'] = args.distance
        made = effect_game.preview(
            found, source, preview_program(args), args.out or 'effects',
            args.compiler, **options)
        show({'effects': made})
        return 0 if all(m['proof']['ok'] for m in made) else 1
    return 0


def spot(word):
    x, y = word.split(',')
    return float(x), float(y)


def register(add):
    from .. import lab
    p = add('effect', run, 'Particles and magic: ' + ', '.join(ACTIONS))
    p.add_argument('action', choices=ACTIONS)
    p.add_argument('words', nargs='*', type=Path, metavar='DEFINITION')
    p.add_argument('--source', help='the game, for check and preview')
    p.add_argument('--stage', help='test tree, for build and place')
    p.add_argument('--out', help='folder for manifests and films')
    p.add_argument('--replace', action='store_true', help='a new version of '
                   'what is in the test tree')
    p.add_argument('--id', help='only this effect or variant')
    p.add_argument('--room', help='place: name of the room')
    p.add_argument('--at', type=spot, action='append', help='place: X,Y in '
                   'feet, more than once for more spots')
    p.add_argument('--floor', action='append', choices=lab.FLOORS)
    p.add_argument('--distance', action='append', choices=lab.DISTANCES)
    p.add_argument('--size', type=int, default=480)
    p.add_argument('--program', help='sfpreview of native/build.py')
    p.add_argument('--compiler', help='ssc, when not beside sfpreview')
