"""Pictures of a resident: alone, in Blender, in its room, and played.

The film and the trial use the scripts and the engine of the game, so what
they show is what a player gets.
"""
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from . import (blender, flow, native, npc, npc_game, npc_script, patch,
               preview, room_preview, sdf, srf)
from .errors import AssetError

NATIVE = Path(__file__).resolve().parents[1] / 'native'
QA = NATIVE.parents[2] / 'qa/nav'
FRAMES = 12                     # pictures of a routine, at even times
QUICK = 8                       # and of its first second, when it is work
LONGEST = 60                    # seconds of it
TRIAL = {'room': 'TOWN000.SRF', 'at': [6.0, -14.0], 'facing': 0.0, 'look': 0}


def motions(d):
    """Idle, and the actions that the routine uses, as the previews name
    them."""
    out = ['idle']
    for s in d['routine']:
        name = 'walk' if 'walk' in s else s.get('do') or s.get('pose')
        if name and name not in out:
            out.append(name)
    return out


def alone(d, archive, program, folder, size=256, in_blender=False):
    """Every look from four sides, with the motions of its routine."""
    out = {}
    for i, look in enumerate(d['looks']):
        words = [f'byte_223={i}']
        place = Path(folder) / f'look{i}'
        report = flow.engine_preview(program, {'look': archive}, place,
                                     d['id'], words, size,
                                     motions(d) if look['kind'] != 'model'
                                     else ())
        out[f'look{i}'] = report['engine_pictures']
        for path in place.glob(f'{d["id"]}-look-*.png'):
            path.unlink()               # the sheets have them all
        if in_blender:
            made = flow.character(archive, place / 'edit', d['id'], words)
            glb = place / 'edit' / made['glb']
            blend = glb.with_suffix('.blend')
            blender.bridge('open', glb.resolve(), blend.resolve())
            blender.bridge('render', blend.resolve(),
                           (place / 'blender').resolve(), 0, '', 'stand')
            out[f'look{i}'] |= {'blend': str(blend), 'blender': sorted(
                str(p) for p in (place / 'blender').glob('*.png'))}
    return out


def length(d):
    """About how many seconds one round of the routine takes."""
    seconds, at = 0, (0, 0)
    for s in d['routine']:
        if 'walk' in s:
            seconds += np.hypot(s['walk'][0] - at[0],
                                s['walk'][1] - at[1]) / 2 + 1
            at = s['walk']
        seconds += s.get('wait', 0) + s.get('seconds', 0) + \
            s.get('times', 0) + ('turn' in s)
    return float(min(max(seconds, 4), LONGEST))


def film(d, p, archive, program, folder, size=360):
    """The routine in its room: pictures at even times, and where it was."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    name = p['room']
    room = srf.decode(archive.read(name), name)
    floor = npc_game.Floor(archive, room, name)
    points = [p['at']] + [npc_game.world_point(p, s['walk'])
                          for s in d['routine'] if 'walk' in s]
    low, high = np.min(points, axis=0), np.max(points, axis=0)
    x, y = (low + high) / 2
    far = 9 + max(high - low)
    z = floor.height(*p['at'])
    # From where the camera of the game looks, unless a wall is there.
    a = np.radians(p['facing'])
    ways = [(0, -1), (np.sin(a), np.cos(a)), (1, 0), (0, 1), (-1, 0)]
    way = next((w for w in ways if abs(np.nan_to_num(floor.height(
        x + w[0] * far, y + w[1] * far), nan=99) - z) < 3), ways[0])
    eye = (x + way[0] * far, y + way[1] * far, z + far * .8)
    order = room_preview.orders(archive, name, str((folder / 'room').resolve(
        )), {}, ticks=1)
    step = round(length(d) * npc.TICKS / (FRAMES - 1))
    order.append('eye ' + ' '.join(f'{c:.3f}' for c in (
        *eye, x, y, z + 2)))
    waits = [8] * QUICK if d['routine'] and 'do' in d['routine'][0] else []
    waits += [step] * FRAMES
    for i, wait in enumerate(waits):
        stem = (folder / f'film{i:02}').resolve()
        order += [f'view {stem}', f'state {stem}.state', f'tick {wait}']
    native.run(program, archive.path, order, (size, size * 3 // 4))
    (folder / 'room.map').unlink(missing_ok=True)
    (folder / 'room.state').unlink(missing_ok=True)
    pictures, track = [], []
    for i in range(len(waits)):
        stem = folder / f'film{i:02}'
        path = stem.with_suffix('.png')
        native.picture(stem).convert('RGB').save(path)
        pictures.append(path)
        state = stem.with_suffix('.state')
        found = re.findall(rf'^character {d["id"]} at (\S+) (\S+) (\S+) '
                           r'facing (\d+)', state.read_text(), re.M)
        state.unlink()
        track.append({'seconds': round(
            sum(waits[:i]) / npc.TICKS, 1), 'at': [
            [round(float(v), 2) for v in f[:3]] for f in found]})
    if not any(t['at'] for t in track):
        raise AssetError('E_NATIVE', f'{d["id"]}: the game did not put it '
                         f'into {name}')
    rows = [pictures[i:i + 4] for i in range(0, len(pictures), 4)]
    with Image.open(pictures[0]) as im:
        w, h = im.size
    sheet = Image.new('RGB', (w * 4, h * len(rows)))
    for r, row in enumerate(rows):
        for k, path in enumerate(row):
            with Image.open(path) as im:
                sheet.paste(im, (k * w, r * h))
            path.unlink()
    target = folder / f'{d["id"]}-routine.png'
    sheet.save(target)
    return {'picture': str(target), 'every_seconds': round(
        step / npc.TICKS, 2), 'places': track}


def trial_archive(d, stage, target, near=None):
    """The test tree as an archive with the resident in the first town, where
    a new game starts. The tree itself stays as it is."""
    source = stage.source()
    posts = [p for p in d['place'] if p['room'] == TRIAL['room']]
    files = {}
    if f'{d["id"]}.RUN' not in source:
        raise AssetError('E_MISSING', f'{d["id"]}.RUN: build it into this '
                         'test tree first')
    if not posts or near:
        posts = [{**TRIAL, **({'at': list(near)} if near else {})}]
    there = srf.decode(source.read(TRIAL['room']))
    if not any(t.name == f'{d["id"]}.RUN' for t in there.groups[0]):
        files[TRIAL['room']] = npc_game.room_with(
            {**d, 'place': posts}, source, TRIAL['room'], posts)[0]
    sdf.write_archive(patch.Overlay(source, files), target)
    return target


def tour(d, players=1):
    """A script for sfplay that meets the resident and reads every answer."""
    talk, name = d['talk'], d['id']
    start = (QA / ('_play.txt' if players == 1 else '_two.txt')).read_text()
    out = [start, f'expect npcs:{name} > 0', f'expect npcw:{name}+76 = 65535',
           'wait 60', 'shot room', 'mark',
           f'meet 0 {name} 30 0', 'wait 12', 'shot near']
    if players > 1:
        out[-2:-2] = [f'meet 1 {name} 30 25']
    if not talk:
        return '\n'.join([*out, 'wait 120', 'shot later', 'quit', ''])
    out += ['until talk:0 = 1']     # one that walks comes back
    if talk['open'] == 'ask':
        out += ['tap 0 RB', 'wait 14']
    out += ['expect talk:0+14 = 1', 'shot talk1']
    for i in range(2, 5):
        out += ['tap 0 A', 'wait 14', f'shot talk{i}']
    return '\n'.join([*out, 'tap 0 B', 'wait 10', 'expect state:0 = 0',
                      f'pass {name} was met', 'quit', ''])


def trial(d, stage, program, folder, players=1, script=None, near=None):
    """Play it. Returns the log and the pictures."""
    folder = Path(folder).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    archive = trial_archive(d, stage, folder / 'trial.sdf', near)
    text = Path(script).read_text() if script else tour(d, players)
    (folder / 'trial.txt').write_text(text)
    done = subprocess.run(
        [sys.executable, str(NATIVE / 'play.py'), str(program), str(archive),
         str(folder / 'play'), str(folder / 'trial.txt')],
        capture_output=True, text=True, timeout=300)
    archive.unlink()
    log = folder / 'play/new/probe.log'
    lines = log.read_text().strip().split('\n') if log.is_file() else []
    if done.returncode:
        raise AssetError('E_NATIVE', f'{d["id"]}: ' + ' / '.join(
            lines[-3:] or [done.stderr[-300:]]))
    pictures = []
    for path in sorted((folder / 'play/new').glob('*.bmp')):
        with Image.open(path) as im:
            if path.stem in re.findall(r'^shot (\S+)', text, re.M):
                pictures.append(str(folder / f'{path.stem}.png'))
                im.convert('RGB').save(pictures[-1])
        path.unlink()
    return {'log': lines, 'pictures': pictures}


def looks(source, archive, program, folder, words, size=128):
    """A sheet with the 16 faces of a class, to choose one by its number."""
    if words not in npc.CLASSES:
        raise AssetError('E_NPC', f'{words}: there are '
                         + ', '.join(npc.CLASSES))
    folder = Path(folder).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    from . import assembly, ddd
    order, files = [], []
    base = ddd.decode(source.read(
        'PLAYERSM.DDD' if words in npc.SHORT else 'PLAYER.DDD'))
    frame = preview.rest_frame(base)
    for face in range(16):
        stem = folder / f'face{face:02}'
        order += native.scene_of_script(
            assembly.open_world(source) if not face else world_of(source),
            'CPLAYER', class_=npc.CLASSES.index(words),
            eqcol01=face << 4 | 2, eqcol23=0x0A)
        order += [native.frame_order((frame, 0, 0, 0, 0)), 'measure',
                  'aim 20 6 1.15', f'shot {stem}']
        files.append(stem)
    native.run(program, archive.path, order, (size, size * 3 // 2))
    rows = []
    for stem in files:
        path = f'{stem}.png'
        native.picture(stem).save(path)
        rows.append(path)
    target = preview.sheet([rows[:8], rows[8:]], folder / f'{words}-faces.png',
                           ['0-7', '8-15'])
    for path in rows:
        Path(path).unlink()
    return str(target)


_worlds = {}


def world_of(source):
    from . import assembly
    if source.path not in _worlds:
        _worlds[source.path] = assembly.open_world(source)
    return _worlds[source.path]
