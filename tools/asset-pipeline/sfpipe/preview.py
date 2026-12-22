"""Which pictures to take, and sheets that put them side by side."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

from . import ddd, native

# What a person looks for, and the native actions that show it, best first.
MOTIONS = {
    'idle': ['stand'], 'walk': ['walk', 'swim_forward'],
    'attack': ['slash_left', 'bash_left', 'thrust_left', 'slash_right',
               'bash_right', 'thrust_right', 'double', 'fire', 'magic',
               'special_0'],
    'jump': ['jump_begin', 'jump', 'jump_end'],
    'hurt': ['stun', 'stun_begin'], 'fall': ['ko_begin', 'ko']}
BATCH = 60                      # assets drawn before the raw files are reduced
STEPS = 6                       # pictures of each motion


def clip_frames(model, action):
    """Frames of the longest run of an action."""
    runs = [r for r in model.runs() if ddd.action_name(r[0]) == action]
    if not runs:
        return []
    _, start, count = max(runs, key=lambda r: r[2])
    return list(range(start, start + count))


def motion_frames(model, motion, steps=STEPS):
    """(action name, evenly spaced frames) or None."""
    names = MOTIONS.get(motion, [motion])
    if motion == 'jump':        # take off, flight and landing as one
        frames = [f for n in names for f in clip_frames(model, n)]
        label = 'jump'
    else:
        label = next((n for n in names if clip_frames(model, n)), None)
        frames = clip_frames(model, label) if label else []
    if not frames:
        return None
    if len(frames) > steps:
        last = len(frames) - 1
        frames = [frames[round(i * last / (steps - 1))] for i in range(steps)]
    return label, frames


def rest_frame(model, held=False):
    """A frame that shows the model as it is seen in the game."""
    if held and len(model.frames) == 3:
        return 1
    stand = clip_frames(model, 'stand')
    if stand:
        return stand[0]
    # "boning" is the pose for fitting the skin, never seen in the game.
    return next((i for i, f in enumerate(model.frames) if f.action), 0)


def held_frames(model, frame):
    """Frames of the items in both hands: character_draw_all's rule."""
    event = model.frames[frame].events
    return [2 if event & hand else event >> 7 for hand in (16, 32)]


def shoot(scene, stem, views, frames=(0,), view='3-4', strips=(), model=None,
          boxes=None):
    """Orders for one asset. Returns (orders, {name: path stem}).

    views: names of native.VIEWS taken at the first frame. strips: (name,
    frames) taken from `view` with one camera for the whole strip. The first
    frame has its items drawn; strips follow the animation of `model`. boxes:
    {name: corner points}, to use the same camera for several versions.
    """
    boxes = boxes or {}

    def box(name):
        return ['point {} {} {}'.format(*p) for p in boxes.get(name, ())]

    stem = str(stem)
    orders, made = list(scene), {}

    def pose(frame, items=None):
        if items is None:
            items = held_frames(model, frame) if model else (1, 1)
        return native.frame_order((frame, *items, 0, 0))
    orders += [pose(frames[0], (1, 1)), 'measure', *box('views')]
    for name in views:
        yaw, pitch = native.VIEWS[name]
        made[name] = f'{stem}-{name}'
        orders += [f'aim {yaw} {pitch} 1', f'shot {made[name]}']
    for name, steps in strips:
        yaw, pitch = native.VIEWS[view]
        orders.append('forget')
        for f in steps:
            orders += [pose(f), 'measure']
        orders += [*box(name), f'aim {yaw} {pitch} 1']
        for i, f in enumerate(steps):
            made[f'{name}.{i}'] = f'{stem}-{name}{i}'
            orders += [pose(f), f'shot {made[f"{name}.{i}"]}']
    return orders, made


def measure(preview, archive, orders, folder):
    """Boxes around what orders made by shoot() would look at."""
    out, names, boxes = [], [], {}
    for line in orders:
        if line.startswith('aim'):
            if out[-1].startswith('bounds'):
                continue
            names.append(str(Path(folder) / f'box{len(names)}.txt'))
            out.append(f'bounds {names[-1]}')
        elif not line.startswith('shot'):
            out.append(line)
    native.run(preview, archive, out)
    for i, name in enumerate(names):
        rows = [[float(v) for v in line.split()]
                for line in Path(name).read_text().split('\n') if line]
        Path(name).unlink()
        boxes[i] = rows
    return [boxes[i] for i in range(len(names))]


def corners(boxes):
    """The eight corners of the box around several boxes."""
    low = [min(b[0][k] for b in boxes) for k in range(3)]
    high = [max(b[1][k] for b in boxes) for k in range(3)]
    return [(x, y, z) for x in (low[0], high[0]) for y in (low[1], high[1])
            for z in (low[2], high[2])]


def take(preview, archive, groups, size, jobs=2):
    """Run groups of orders, spread over a few copies of the game.

    groups: [(orders, {name: stem})]. Leaves STEM.png for every stem.
    """
    jobs = max(1, min(jobs, len(groups)))
    count = max(jobs, -(-len(groups) // BATCH))
    work = [(preview, archive, groups[i::count], size) for i in range(count)]
    if jobs == 1:
        list(map(_batch, work))
        return
    with ProcessPoolExecutor(jobs) as pool:
        list(pool.map(_batch, work))


def _batch(work):
    preview, archive, groups, size = work
    native.run(preview, archive, [o for g in groups for o in g[0]], size)
    for _, made in groups:
        for stem in made.values():
            native.picture(stem).save(f'{stem}.png', compress_level=6)


def sheet(rows, path, labels=(), back=(70, 78, 92)):
    """One PNG with rows of pictures; labels name the rows."""
    pictures = [[Image.open(p).convert('RGBA') for p in row] for row in rows]
    w = max(p.width for r in pictures for p in r)
    h = max(p.height for r in pictures for p in r)
    side = 92 if labels else 0
    out = Image.new('RGBA', (side + w * max(map(len, pictures)),
                             h * len(pictures)), back + (255,))
    draw = ImageDraw.Draw(out)
    for y, row in enumerate(pictures):
        if labels:
            draw.text((6, y * h + h // 2 - 6), labels[y], (255, 255, 255))
        for x, p in enumerate(row):
            out.alpha_composite(p, (side + x * w + (w - p.width) // 2,
                                    y * h + (h - p.height) // 2))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    out.convert('RGB').save(path)
    return path
