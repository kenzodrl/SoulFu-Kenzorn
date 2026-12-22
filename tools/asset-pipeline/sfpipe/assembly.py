"""Complete characters and held items, as the game puts them together."""
from .errors import AssetError
from .scripts import File, Pointer, Thing, World, script_of

# Order of the 24 byte slots in a character (MODEL_*_FILE in DEFINE.TXT).
PARTS = ('base legs chest arms pads feet head hair eyes mouth rider left '
         'right left2 right2').split()
FIRST_SLOT = 256
SLOT = 24
GRIP_OF = {'left': 1, 'right': 2, 'left2': 3, 'right2': 4}
SADDLE = 5
CLASSES = 9                     # player classes, CLASS_* in DEFINE.TXT
WHITE = 0xFFFFFF


def _file(value):
    """Native file name of a value: RDY is DDD, RGB is still unknown."""
    if not isinstance(value, File):
        return None
    name = value[5:]
    return name[:-3] + 'DDD' if name.endswith('.RDY') else name


def read_slots(slots, source):
    """Pieces from ModelAssign values: file, four textures and colour."""
    pieces = []
    for i, part in enumerate(PARTS):
        base = FIRST_SLOT + i * SLOT
        model = _file(slots.get(base))
        if not model:
            continue
        textures = [resolve_texture(source, _file(slots.get(base + 4 + 4 * t)))
                    for t in range(4)]
        colour = slots.get(base + 20, 0)
        pieces.append({'part': part, 'model': model, 'textures': textures,
                       'colour': colour if isinstance(colour, int) else WHITE})
    return pieces


def resolve_texture(source, name):
    """=EYE0.RGB is made in memory from =EYE0.PCX or =EYE0.JPG."""
    if not name or not name.endswith('.RGB'):
        return name
    for kind in ('PCX', 'JPG'):
        if name[:-3] + kind in source:
            return name[:-3] + kind
    return name


def character(world, script, **values):
    """Run ModelSetup of a character script.

    values: names from DEFINE.TXT, such as eqcol01=16, team=2, eqright=152,
    or class_=8. byte_218=1 sets a raw byte (the druid's form lives there).
    """
    thing = Thing()
    me = Pointer(thing)
    for name, value in {'team': 1, **values}.items():
        if name.startswith('byte_'):
            thing.memory[int(name[5:])] = value
            continue
        key = name.rstrip('_').upper()
        if key not in world.offsets:
            raise AssetError('E_MISSING', f'{name}: not a property of a '
                             'character')
        world.put(me, key, value)
    world.start()
    if not world.has(script, 'ModelSetup'):
        raise AssetError('E_UNSUPPORTED', f'{script}: has no ModelSetup')
    world.call(script, 'ModelSetup', [], me)
    return {'script': script.upper(), 'values': values,
            'name': friendly_name(world, script, me),
            'pieces': read_slots(thing.slots, world.source),
            'not_interpreted': dict(world.unknown)}


def held_item(world, item, hand='right', class_=0):
    """Model and textures that an item puts in a hand of a player class."""
    thing = Thing()
    me = Pointer(thing)
    part = world.value(f'MODEL_{hand.upper()}_FILE')
    world.start()
    world.put(me, 'TEAM', 2)
    world.put(me, 'CLASS', class_)
    world.put(me, 'EQLEFT' if hand == 'left' else 'EQRIGHT', item)
    world.grip = part
    try:
        world._weapon(me)
    except AssetError as e:
        return {'pieces': [], 'problem': str(e)}
    return {'pieces': read_slots(thing.slots, world.source)}


def friendly_name(world, script, me=None):
    """What GetName() of a script writes, without numbers in brackets."""
    me = me or Pointer(Thing())
    if not world.has(script, 'GetName'):
        return ''
    kept, world.strings = world.strings, {}
    try:
        world.call(script, 'GetName', [], me)
        name = world.strings.get(('string', 14), '')
    except AssetError:
        name = ''
    world.strings = kept
    return name.split(' (')[0].split('\n')[0].strip()


def items(world):
    """The item registry: number, names, icon, script and held model."""
    labels = {}
    for name, value in world.defines.items():
        if name.startswith('ITEM_') and not name.startswith(
                ('ITEM_FLAG', 'ITEM_GOODIES', 'ITEM_LAST')):
            first = value.split()[0]
            if first.isdigit():
                labels.setdefault(int(first), []).append(name)
    out = []
    for number, entry in sorted(world.registry.items()):
        script = script_of(entry.get('script'))
        world.item = number
        name = friendly_name(world, script) if script else ''
        held = []
        for class_, hand in ((c, h) for h in ('right', 'left')
                             for c in range(CLASSES)):
            for piece in held_item(world, number, hand, class_)['pieces']:
                same = [h for h in held if h['piece'] == piece]
                if same:
                    same[0]['classes'].append(class_)
                else:
                    held.append({'classes': [class_], 'piece': piece})
        out.append({'item': number, 'labels': labels.get(number, []),
                    'name': name, 'script': script,
                    'icon': resolve_texture(world.source,
                                            _file(entry.get('icon'))),
                    'overlay': resolve_texture(world.source,
                                               _file(entry.get('overlay'))),
                    'flags': entry.get('flags', 0), 'held': held})
    return out


def open_world(source):
    return World(source)
