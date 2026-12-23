"""Rooms of the real game, in Blender and in the engine. Needs the same
settings as test_game.py; what is missing is skipped."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from .fixtures import HERE, RoomGlb
from .test_game import GAME, HAS_BLENDER, JOBS, PREVIEW
from sfpipe import (blender, native, patch, room_export, room_import,
                    room_preview, roomworld, sdf, srf, staging)

EXAMPLES = HERE.parent / 'examples'
# The town, a town in the caves, a sewer, and a hall of the castle.
SAMPLE = 'TOWN000 CAVESTN0 SEWER016 TOWN002'.split()
# Cells of the collision map, out of a million, where rounding inside the
# compiler may fall to the other side of an edge.
ROUNDING = 20


def compare_maps(work):
    """Largest difference of our collision maps and those of the engine."""
    path, names = work
    source, out = sdf.open_source(path), {}
    with tempfile.TemporaryDirectory(prefix='sfpipe-') as folder:
        orders = []
        for name in names:
            use = roomworld.context(source, name)
            orders += [f'room {name[:-4]} {use["wall_set"][:-4]} 0 0 7 128 0 '
                       '0 all', f'heights {folder}/{name}']
        native.run(PREVIEW, path, orders, (64, 48))
        for name in names:
            room = srf.decode(source.read(name), name)
            ours = roomworld.heightmap(room, roomworld.assemble(
                source, room, name)[0])
            real = np.fromfile(f'{folder}/{name}', '<i2').reshape(ours.shape)
            none = roomworld.EMPTY
            out[name] = [int((ours != real).sum()),
                         int(((ours == none) != (real == none)).sum())]
    return out


@unittest.skipUnless(GAME, 'SFPIPE_GAME is not set')
class RealRooms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = sdf.open_source(GAME)
        cls.names = [n for n in cls.source.names() if n.endswith('.SRF')]

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

    def exported(self, stem='TOWN000'):
        room_export.export(self.source, f'{stem}.SRF', self.dir / stem)
        return self.dir / stem / f'{stem}.glb'

    def edited(self, stem, change, allow=()):
        path = self.exported(stem)
        g = RoomGlb(path)
        change(g)
        g.save()
        return room_import.import_glb(path, allow=allow, source=self.source)

    def staged(self, files, label='one'):
        """An archive of the game with other files in it."""
        stage = staging.new(self.dir / f'stage-{label}', self.source)
        for name, raw in files.items():
            stage.apply(name, raw)
        return stage, sdf.open_source(stage.package())

    def look(self, archive, name, size=160):
        return room_preview.take(
            PREVIEW, {'before': self.source, 'after': archive},
            self.dir / f'look-{name}', name, size=size)

    def same_play(self, report):
        self.assertEqual(report['different_lines'], [])
        self.assertTrue(report['plays_the_same'])
        self.assertEqual(report['collision_cells_changed'], 0)

    # ---- the format
    def test_limits_hold_for_every_room(self):
        self.assertEqual(len(self.names), 146)
        for name in self.names:
            raw = self.source.read(name)
            room = srf.decode(raw, name)
            self.assertEqual(srf.encode(room), raw, name)
            srf.check(room, name, room)
            room_import.check_references(self.source, room, name, room)
            if len(room.waypoints):
                routes = srf.build_routes(room.waypoints, room.links)
                self.assertTrue((routes == room.routes).all(), name)

    @unittest.skipUnless(PREVIEW, 'SFPIPE_PREVIEW is not set')
    def test_collision_maps_are_those_of_the_engine(self):
        parts = [(self.source.path, self.names[i::JOBS]) for i in range(JOBS)]
        found = {}
        with ProcessPoolExecutor(JOBS) as pool:
            for part in pool.map(compare_maps, parts):
                found |= part
        self.assertEqual(len(found), len(self.names))
        self.assertGreater(sum(not n for n, _ in found.values()), 135)
        for name, (cells, reach) in found.items():
            self.assertLessEqual(cells, ROUNDING, name)
            self.assertEqual(reach, 0, name)

    def test_texture_of_the_palisade(self):
        """Outer walls come from another file, but their slot is ours."""
        def stone(g):
            g.material(1)['extras']['sf_texture'] = 'WALL'
        _, raw, report, _ = self.edited('TOWN000', stone)
        self.assertEqual(srf.decode(raw).texture(1), 'WALL')
        self.assertEqual(list(report['difference']['visual']), ['slot 1'])
        self.assertTrue(report['difference']['gameplay_same'])

    # ---- the pilot
    def pilot(self):
        path = self.exported()
        subprocess.run([sys.executable, EXAMPLES / 'room_pilot.py', path],
                       check=True)
        return room_import.import_glb(path, source=self.source)

    @unittest.skipUnless(HAS_BLENDER, 'Blender is not installed')
    def test_blender(self):
        path = self.exported()
        blend, back = self.dir / 'TOWN000.blend', self.dir / 'back.glb'
        blender.bridge('open', path, blend)
        blender.bridge('save', blend, back)
        _, raw, report, native_raw = room_import.import_glb(
            back, path.parent, 'TOWN000', source=self.source)
        self.assertTrue(report['same_bytes'], report)
        self.assertEqual(raw, native_raw)
        # The same edit in Blender and without it gives the same room.
        blender.bridge('run', blend, EXAMPLES / 'room_pilot_blender.py')
        blender.bridge('save', blend, back)
        _, raw, report, _ = room_import.import_glb(
            back, path.parent, 'TOWN000', source=self.source)
        self.assertEqual(raw, self.pilot()[1])
        self.assertEqual(report['difference']['gameplay'], {})

    @unittest.skipUnless(HAS_BLENDER, 'Blender is not installed')
    def test_usual_work_in_blender(self):
        """A new object with a modifier and a new material, and a copy of a
        marker, the way a person makes them."""
        path = self.exported()
        blend, back = self.dir / 'TOWN000.blend', self.dir / 'back.glb'
        (self.dir / 'work.py').write_text('''
import bpy
bpy.ops.mesh.primitive_cube_add(size=4, location=(-60, -20, 6))
cube = bpy.context.object
cube.data.materials.append(bpy.data.materials.new('MPWL03A'))
cube.modifiers.new('Row', 'ARRAY').count = 5
old = next(o for o in bpy.data.objects if o.name.startswith('obj0.12'))
new = old.copy()
old.users_collection[0].objects.link(new)
new.location.x += 4
''')
        blender.bridge('open', path, blend)
        blender.bridge('run', blend, self.dir / 'work.py')
        blender.bridge('save', blend, back)
        work = back, path.parent, 'TOWN000'
        with self.assertRaises(sdf.AssetError) as caught:
            room_import.import_glb(*work, source=self.source)
        self.assertEqual(caught.exception.code, 'E_GAMEPLAY')
        _, raw, report, native_raw = room_import.import_glb(
            *work, allow=['objects'], source=self.source)
        self.assertEqual(list(report['difference']['gameplay']), ['objects'])
        room, old = srf.decode(raw), srf.decode(native_raw)
        slot = next(s for s in range(32) if len(room.tris[s])
                    and not len(old.tris[s]))
        self.assertEqual((room.role(slot), len(room.tris[slot])),
                         ('decor', 60))
        self.assertEqual(room.groups[0][:32], old.groups[0])
        self.assertEqual(room.groups[0][32].place[0],
                         old.groups[0][12].place[0] + 1024)

    @unittest.skipUnless(PREVIEW, 'SFPIPE_PREVIEW is not set')
    def test_pilot(self):
        name, raw, report, original = self.pilot()
        self.assertEqual(set(report['difference']['visual']),
                         {'slot 8', 'slot 10'})
        stage, archive = self.staged({name: raw})
        look = self.look(archive, name, 320)
        self.same_play(look)
        self.assertGreater(min(look['changed_pixels'].values()), 0.1)
        # 32 campaigns: the same rooms, doors and ways in both versions.
        found = room_preview.campaigns(
            PREVIEW, {'a': self.source, 'b': archive}, self.dir)
        self.assertIn('full reachability', found['b'])
        self.assertTrue(found['the_same'])
        # As a patch: there, back, and the hash of the original again.
        data = patch.make(self.source, archive, title='pilot')
        self.assertEqual(data['needs'], [])
        fresh = staging.new(self.dir / 'fresh', self.source)
        patch.to_stage(data, fresh)
        self.assertEqual(fresh.source().read(name), raw)
        patch.to_stage(data, fresh, back=True)
        self.assertEqual(sdf.sha256(fresh.source().read(name)),
                         sdf.sha256(original))
        self.assertEqual(fresh.verify(), [])

    def test_committed_example(self):
        """The patch and manifest in examples/town fit this game."""
        folder = EXAMPLES / 'town'
        side = json.loads((folder / 'TOWN000.room.json').read_text())
        raw = self.source.read('TOWN000.SRF')
        self.assertEqual(side['native_sha256'], sdf.sha256(raw))
        name, same, report, _ = room_import.import_glb(
            folder / 'TOWN000.glb', source=self.source)
        self.assertEqual(same, raw)
        data = patch.load(folder / 'pilot.patch.json')
        out = patch.results(data, self.source)
        self.assertEqual(out[name], self.pilot()[1])

    # ---- other rooms
    @unittest.skipUnless(PREVIEW, 'SFPIPE_PREVIEW is not set')
    def test_visual_edits_of_other_rooms(self):
        for stem in SAMPLE[1:]:
            with self.subTest(stem):
                def paint(g):
                    slots = [m['extras'] for m in g.doc['materials']
                             if m.get('extras', {}).get('sf_role') == 'solid']
                    for extras in slots:
                        extras['sf_flags'] += ' SMOOTH'
                    slots[0]['sf_texture'] = 'MPFL05A'
                name, raw, _, _ = self.edited(stem, paint)
                _, archive = self.staged({name: raw}, stem)
                look = self.look(archive, name)
                self.same_play(look)
                self.assertGreater(max(look['changed_pixels'].values()), 0.02)

    @unittest.skipUnless(PREVIEW, 'SFPIPE_PREVIEW is not set')
    def test_objects_and_waypoints_reach_the_engine(self):
        """What is allowed is done, and nothing beside it."""
        def change(g):
            node = next(n for n in g.doc['nodes'] if 'sf_chance' in
                        n.get('extras', {}))
            node['translation'][0] += 3
            self.moved = node['extras']['sf_name'][:-4]
        self.moved = None
        name, raw, _, _ = self.edited('SEWER016', change, ['objects'])
        _, archive = self.staged({name: raw})
        look = self.look(archive, name)
        self.assertFalse(look['plays_the_same'])
        self.assertEqual(look['collision_cells_changed'], 0)
        for line in look['different_lines']:
            self.assertIn(self.moved, line)

    @unittest.skipUnless(PREVIEW, 'SFPIPE_PREVIEW is not set')
    def test_scenery_outside_the_town(self):
        """A hill of the room and a far tower: seen, never felt."""
        def change(g):
            g.doc['materials'].append({'name': 'LAWN'})
            points = np.array([[-120, 0, 60], [-120, 0, -60], [-90, 0, 0],
                               [-125, 45, 0]], np.float32)
            at = len(g.data)
            g.data += points.tobytes() + np.zeros((4, 2), 'f4').tobytes() \
                + np.array([0, 2, 3, 2, 1, 3], np.uint32).tobytes()
            views, acc = g.doc['bufferViews'], g.doc['accessors']
            for offset, size, kind, count, form in (
                    (0, 48, 5126, 4, 'VEC3'), (48, 32, 5126, 4, 'VEC2'),
                    (80, 24, 5125, 6, 'SCALAR')):
                views.append({'buffer': 0, 'byteOffset': at + offset,
                              'byteLength': size})
                acc.append({'bufferView': len(views) - 1, 'count': count,
                            'componentType': kind, 'type': form})
            n = len(acc)
            g.doc['meshes'].append({'primitives': [{
                'attributes': {'POSITION': n - 3, 'TEXCOORD_0': n - 2},
                'indices': n - 1, 'material': len(g.doc['materials']) - 1}]})
            g.copy('s08.mesh', 'hill', mesh=len(g.doc['meshes']) - 1,
                   sf_role=None)
            g.copy('obj0.07', 'obj0.07 TOWER00.DDD.001',
                   translation=[-122, 20, 0], sf_slots='20 21 25 20')
        name, raw, report, _ = self.edited('TOWN000', change, ['objects'])
        self.assertEqual(list(report['difference']['gameplay']), ['objects'])
        room = srf.decode(raw, name)
        self.assertEqual(room.groups[0][-1].name, 'TOWER00.DDD')
        _, archive = self.staged({name: raw})
        look = room_preview.take(
            PREVIEW, {'before': self.source, 'after': archive},
            self.dir / 'far', name, ['west=60,0,30,-120,0,10'], 320)
        self.same_play(look)
        self.assertGreater(look['changed_pixels']['west'], 0.03)

    # ---- the whole game
    @unittest.skipUnless(PREVIEW and (Path(PREVIEW).parent / 'sfplay')
                         .is_file(), 'sfplay is not there')
    def test_walk_through_doors(self):
        name, raw, _, _ = self.pilot()
        _, archive = self.staged({name: raw})
        tool = HERE.parent / 'native'
        done = subprocess.run(
            [sys.executable, tool / 'play.py', Path(PREVIEW).parent / 'sfplay',
             archive.path, self.dir / 'walk', tool / 'walk.txt', '--compare',
             GAME], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        logs = [(self.dir / 'walk' / k / 'probe.log').read_text()
                for k in ('old', 'new')]
        self.assertEqual(*logs)
        self.assertEqual(len(re.findall('^DOOR', logs[0], re.M)), 3)
        keep = os.environ.get('SFPIPE_KEEP')
        if keep:
            Path(keep).mkdir(parents=True, exist_ok=True)
            shutil.copy(self.dir / 'walk/compare.png',
                        Path(keep) / 'walk.png')


if __name__ == '__main__':
    unittest.main()
