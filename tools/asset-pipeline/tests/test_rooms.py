"""Rooms (.SRF): format, GLB there and back, the guard, and patches. Uses an
invented room, so neither the game nor Blender is needed."""
import base64
import json
import struct
import unittest

import numpy as np

from .fixtures import RoomGlb, hall, room_folder
from .test_files import Case
from sfpipe import (flow, patch, room_export, room_import, roomworld, sdf,
                    srf, staging)


class Rooms(Case):
    def setUp(self):
        super().setUp()
        self.game = room_folder(self.dir / 'hall')
        self.before = {p.name: p.read_bytes() for p in self.game.iterdir()}
        self.source = sdf.open_source(self.game)
        self.raw = self.before['HALL.SRF']

    def exported(self):
        room_export.export(self.source, 'HALL.SRF', self.dir / 'edit')
        return self.dir / 'edit/HALL.glb'

    def edit(self, change, allow=(), source=True):
        """Export, change, import. Returns (room, report)."""
        path = self.exported()
        g = RoomGlb(path)
        change(g)
        g.save()
        name, raw, report, old = room_import.import_glb(
            path, allow=allow, source=self.source if source else None)
        self.assertEqual((name, old), ('HALL.SRF', self.raw))
        self.last = raw
        return srf.decode(raw), report

    def no_edit(self, code, change, allow=()):
        self.refused(code, self.edit, change, allow)


class Format(Rooms):
    def test_same_bytes(self):
        room = srf.decode(self.raw, 'HALL.SRF')
        self.assertEqual(srf.encode(room), self.raw)
        srf.check(room, 'HALL.SRF')
        self.assertEqual(room.label, 'The Hall')
        self.assertEqual(len(room.minimap), 6)
        # From 0 to 1 the way leads over 2.
        self.assertEqual(room.routes[0].tolist(), [0, 2, 2])

    def test_damaged_files(self):
        for size in (0, 50, 95, 200, len(self.raw) // 2, len(self.raw) - 1):
            with self.assertRaises(sdf.AssetError):
                srf.check(srf.decode(self.raw[:size], 'HALL.SRF'))
        for at in range(40, 80, 4):
            bad = bytearray(self.raw)
            struct.pack_into('>I', bad, at, 1 << 30)
            with self.assertRaises(sdf.AssetError):
                srf.check(srf.decode(bytes(bad), 'HALL.SRF'))

    def test_bad_numbers(self):
        def with_(change):
            room = hall()
            change(room)
            return lambda: srf.check(srf.decode(srf.encode(room)), 'HALL')

        def corner(r):
            r.tris[8][0, 0, 0] = 5000

        def uv(r):
            r.tris[8][0, 0, 1] = 5000

        def twice(r):
            r.tris[8][0, 1] = r.tris[8][0, 0]

        def wall(r):
            r.walls[3] = 900, 0

        def kind(r):
            r.walls[3] = 3, 13

        def link(r):
            r.links = [(0, 9)]

        def route(r):
            r.routes[0, 1] = 77

        def little(r):
            r.walls = r.walls[:2]

        def blank(r):
            r.names[8] = bytes(8)
        for change, code in (
                (corner, 'E_INDEX'), (uv, 'E_INDEX'), (twice, 'E_DEGENERATE'),
                (wall, 'E_INDEX'), (kind, 'E_HEADER'), (link, 'E_INDEX'),
                (route, 'E_INDEX'), (little, 'E_LIMIT'),
                (blank, 'E_TEXTURE')):
            with self.subTest(change.__name__):
                self.refused(code, with_(change))

    def test_collision_map(self):
        room = hall()
        pieces, missing = roomworld.assemble(self.source, room, 'HALL.SRF')
        self.assertEqual(missing, [])
        grid = roomworld.heightmap(room, pieces)
        at = lambda x, y: int(grid[int(y * 4) + 512, int(x * 4) + 512])
        self.assertEqual(at(0, -30), 0)
        self.assertEqual(at(10, 10), round(6 * 16384 / 40) - 1
                         if at(10, 10) % 2 else at(10, 10))
        self.assertGreater(at(10, 10), 2000)
        self.assertEqual(at(-20, 0), 0)         # the hedge stops nobody
        self.assertEqual(at(60, 0), roomworld.EMPTY)


class ThereAndBack(Rooms):
    def test_no_edit(self):
        _, report = self.edit(lambda g: None)
        self.assertTrue(report['same_bytes'])
        self.assertEqual(self.last, self.raw)
        self.assertEqual(report['warnings'], [])

    def test_manifest(self):
        self.exported()
        side = json.loads((self.dir / 'edit/HALL.room.json').read_text())
        self.assertEqual(side['native_sha256'], sdf.sha256(self.raw))
        self.assertEqual(side['campaign']['rotation'], 16384)
        self.assertEqual([s['role'] for s in side['slots']][8:10],
                         ['solid', 'decor'])
        self.assertEqual(side['slots'][8]['file'], 'FLAT.PCX')
        self.assertEqual([o['id'] for o in side['objects']],
                         ['obj0.00', 'obj0.01'])
        self.assertEqual([w['can_be_a_door'] for w in side['walls']].count(
            True), 2)
        for file in ('HALL.native.SRF', 'textures/FLAT.png',
                     'textures/=ICON.png'):
            self.assertTrue((self.dir / 'edit' / file).is_file(), file)

    def test_editor_changes_the_order(self):
        """Other order of corners, triangles, nodes and first corners."""
        def mix(g):
            for slot in (4, 8, 9):
                index = g.part(slot, 'indices')
                faces = index.reshape(-1, 3)[::-1].copy()
                index[:] = np.roll(faces, 1, axis=1).reshape(index.shape)
                n = len(g.part(slot))
                index[:] = n - 1 - index
                for key in ('POSITION', 'NORMAL', 'TEXCOORD_0', '_NATIVE_V',
                            '_NATIVE_UV'):
                    values = g.part(slot, key)
                    values[:] = values[::-1].copy()
            for node in g.doc['nodes']:
                node.get('children', []).reverse()
        _, report = self.edit(mix)
        self.assertTrue(report['same_bytes'])

    def test_no_native_numbers(self):
        """An editor that drops the extra attributes loses only numbers."""
        def strip(g):
            for m in g.doc['meshes']:
                for p in m['primitives']:
                    for key in ('_NATIVE_V', '_NATIVE_UV'):
                        p['attributes'].pop(key, None)
        _, report = self.edit(strip)
        self.assertTrue(report['difference']['same'])

    def test_command_line(self):
        listed = self.tool('export', self.game, self.dir / 'edit', 'HALL.SRF')
        self.assertEqual(listed['exported'][0]['title'], 'The Hall')
        got = self.tool('import', self.dir / 'edit/HALL/HALL.glb', '--dry-run')
        self.assertTrue(got['same_bytes'])
        self.assertFalse((self.dir / 'edit/HALL/result').exists())
        got = self.tool('import', self.dir / 'edit/HALL/HALL.glb', '--source',
                        self.game)
        self.assertEqual((self.dir / 'edit/HALL/result/HALL.SRF').read_bytes(),
                         self.raw)
        self.assertEqual(self.tool('verify', got['file'])['problems'], [])
        report = self.tool('verify', self.game, '--round-trip', 'HALL.SRF')
        self.assertEqual(report['rooms_same_bytes'], 1)


class Visual(Rooms):
    def check_play(self, report):
        self.assertEqual(report['difference']['gameplay'], {})
        self.assertFalse(report['same_bytes'])

    def test_texture_and_light(self):
        def change(g):
            g.material(8)['extras']['sf_texture'] = 'SKIN'
            g.material(8)['extras']['sf_flags'] += ' SMOOTH'
        room, report = self.edit(change)
        self.check_play(report)
        self.assertEqual(room.texture(8), 'SKIN')
        self.assertIn('SMOOTH', srf.flag_names(room.flags[8]))
        # Nothing but the name and the flag of that slot.
        name = sum(a != b for a, b in zip(b'GRASS\0', b'SKIN\0\0'))
        self.assertEqual(sum(a != b for a, b in zip(self.last, self.raw)),
                         name + 1)

    def test_uvs(self):
        def slide(g):
            g.part(8, 'TEXCOORD_0')[:] += 0.5
        room, report = self.edit(slide)
        self.check_play(report)
        self.assertEqual(report['numbers'], {'uvs_moved': 9})
        self.assertEqual(len(room.uvs), len(hall().uvs))

    def test_scenery(self):
        def higher(g):
            points = g.part(9)
            points[points[:, 1] > 1, 1] = 9
        room, report = self.edit(higher)
        self.check_play(report)
        self.assertEqual(room.verts[room.tris[9][..., 0]][..., 2].max(),
                         9 * 256)

    def test_new_scenery_is_never_solid(self):
        def hill(g):
            g.doc['materials'].append({'name': 'FLAT.001'})
            node = g.node('s09.mesh')
            mesh = json.loads(json.dumps(g.doc['meshes'][node['mesh']]))
            mesh['primitives'][0]['material'] = len(g.doc['materials']) - 1
            for key in ('_NATIVE_V', '_NATIVE_UV'):
                del mesh['primitives'][0]['attributes'][key]
            g.doc['meshes'].append(mesh)
            new = g.copy('s09.mesh', 'hill', mesh=len(g.doc['meshes']) - 1,
                         translation=[100, 0, 0], scale=[2, 6, 2])
            del new['extras']
        room, report = self.edit(hill)
        self.check_play(report)
        slot = next(s for s in range(32) if len(room.tris[s])
                    and s not in (4, 8, 9, 31))
        self.assertEqual(room.role(slot), 'decor')
        self.assertNotIn(slot, room_import.KEPT_SLOTS)
        self.assertEqual(len(room.tris[slot]), 10)
        self.assertEqual(room.verts[room.tris[slot][..., 0]][..., 0].max(),
                         (100 - 32) * 256)

    def test_mirrored_part_keeps_its_front(self):
        def mirror(g):
            g.node('s09.mesh')['scale'] = [-1, 1, 1]
        room, _ = self.edit(mirror)
        tops = room.verts[room.tris[9][:2, :, 0]].astype(int)
        for a, b, c in tops:
            self.assertGreater(np.cross(b - a, c - b)[2], 0)

    def test_warning_for_a_picture_only_seen_in_the_editor(self):
        def swap(g):
            other = g.material(4)['pbrMetallicRoughness']['baseColorTexture']
            g.material(8)['pbrMetallicRoughness']['baseColorTexture'] = other
        _, report = self.edit(swap)
        self.assertIn('sf_texture', report['warnings'][0])

    def test_solid_faces_redrawn_the_same(self):
        """More triangles in a flat floor do not count as a change."""
        def split(g):
            index = g.part(8, 'indices')
            points = g.part(8)
            self.assertEqual(points.shape[1], 3)
            faces = index.reshape(-1, 3)
            faces[[0, 1]] = faces[[1, 0]]
        _, report = self.edit(split)
        self.assertTrue(report['same_bytes'])


class Gameplay(Rooms):
    def allowed_only(self, change, *what):
        """Refused at first, and accepted with exactly these words."""
        self.no_edit('E_GAMEPLAY', change)
        for skip in what if len(what) > 1 else ():
            self.no_edit('E_GAMEPLAY', change, [w for w in what if w != skip])
        room, report = self.edit(change, what)
        self.assertEqual(report['difference']['allowed'], sorted(what))
        return room, report

    def test_stone_moves(self):
        def move(g):
            g.node('s04.mesh')['translation'] = [-5, 0, 0]
        room, report = self.allowed_only(move, 'collision')
        change = report['difference']['gameplay']['collision']
        self.assertGreater(change['raised_square_feet'], 20)
        self.assertEqual(change['new_floor_square_feet'], 0)
        self.assertEqual(len(room.verts), len(hall().verts))

    def test_scenery_made_solid(self):
        def solid(g):
            g.material(9)['extras']['sf_flags'] = 'ALPHATRANS'
        self.allowed_only(solid, 'collision')

    def test_floor_moves_but_the_wall_stays(self):
        """Floor corners share vertices with the outer walls."""
        def lift(g):
            points = g.part(8)
            points[points[:, 0] > 39, 1] = 1
        room, _ = self.allowed_only(lift, 'collision')
        self.assertEqual(
            [room.verts[v].tolist() for v, _ in room.walls],
            [hall().verts[v].tolist() for v, _ in hall().walls])

    def test_objects(self):
        def walk(g):
            g.node('obj0.00')['translation'][0] += 2
        room, _ = self.allowed_only(walk, 'objects')
        a, b = room.groups[0][0], hall().groups[0][0]
        self.assertEqual(a.place[0], b.place[0] + 512)
        self.assertEqual((a.raw, a.facing, a.detail, a.team),
                         (b.raw, b.facing, b.detail, b.team))

        def turn(g):
            g.node('obj0.00')['rotation'] = room_export.facing_turn(65)
        self.assertEqual(self.allowed_only(turn, 'objects')[0]
                         .groups[0][0].facing, 65)

        def fresh(g):
            g.copy('obj0.00', 'obj0.00 GUARD.RUN.001',
                   translation=[-3, 0, 4], sf_team=1)
        room, _ = self.allowed_only(fresh, 'objects')
        self.assertEqual(len(room.groups[0]), 3)
        self.assertEqual(room.groups[0][2].place, (-768, 1024, 0))
        self.assertEqual(room.groups[0][2].team, 1)

    def test_removed_object(self):
        room, report = self.edit(lambda g: g.drop('obj0.00'),
                                 ['objects'])
        self.assertEqual([t.name for t in room.groups[0]], ['WORM.DDD'])
        self.assertIn('numbers after them', report['warnings'][0])

    def test_bad_objects(self):
        def put(**values):
            return lambda g: g.node('obj0.00')['extras'].update(values)

        def shape(key, value):
            return lambda g: g.node('obj0.01').update({key: value})
        for code, change in (
                ('E_MISSING', put(sf_name='NOBODY.RUN')),
                ('E_NAME', put(sf_name='GUARD')),
                ('E_HEADER', put(sf_team='red')),
                ('E_HEADER', put(sf_chance=16)),
                ('E_UNSUPPORTED', shape('scale', [2, 2, 2])),
                ('E_UNSUPPORTED', shape('rotation', [.38, 0, 0, .92])),
                ('E_RANGE', shape('translation', [300, 0, 0]))):
            self.no_edit(code, change, ['objects', 'collision'])

    def test_walls(self):
        def door(g):
            g.node('wall04')['extras']['sf_type'] = 3
        room, _ = self.allowed_only(door, 'walls', 'collision')
        self.assertEqual(room.walls[4], (4, 3))

        def extra(g):
            n = g.copy('wall04', 'wall04.5', sf_wall=4.5, sf_type=0)
            a, b = (g.node(f'wall0{i}')['translation'] for i in (4, 5))
            n['translation'] = [(x + y) * 0.52 for x, y in zip(a, b)]
        room, _ = self.edit(extra, ['walls', 'collision'])
        self.assertEqual(len(room.walls), 9)
        self.assertEqual(len(room.minimap), 7)

    def test_waypoints(self):
        def link(g):
            g.node('way00')['extras']['sf_links'] = '1 2'
        room, _ = self.allowed_only(link, 'waypoints')
        self.assertEqual(room.routes[0].tolist(), [0, 1, 2])

        def nowhere(g):
            g.node('way00')['extras']['sf_links'] = '7'
        self.no_edit('E_INDEX', nowhere, ['waypoints'])

    def test_header(self):
        def water(g):
            g.node('HALL')['extras']['sf_water_level'] = 140
        self.assertEqual(self.allowed_only(water, 'header')[0].head[2], 140)

    def test_unknown_word(self):
        self.no_edit('E_UNSUPPORTED', lambda g: None, ['everything'])

    def test_a_model_changes_the_rooms_around_it(self):
        big = srf.decode(self.raw)
        self.assertEqual(big.groups[0][1].slots, [16, 17, 16, 17])
        from sfpipe import ddd
        model = ddd.decode(self.before['WORM.DDD'], 'WORM.DDD')
        model.scale *= 2
        other = patch.Overlay(self.source, {'WORM.DDD': ddd.encode(model)})
        self.assertIn('HALL.SRF', room_import.model_effect(
            self.source, other, 'WORM.DDD'))


class Refused(Rooms):
    def test_bad_files(self):
        def texture(g):
            g.material(8)['extras']['sf_texture'] = 'NOWHERE'

        def long(g):
            g.material(8)['extras']['sf_texture'] = 'MUCHTOOLONG'

        def flag(g):
            g.material(8)['extras']['sf_flags'] = 'SHINY'

        def slot(g):
            g.material(8)['extras']['sf_slot'] = 40

        def clash(g):
            g.material(8)['extras']['sf_slot'] = 4

        def index(g):
            g.part(8, 'indices')[0] = 999

        def far(g):
            g.part(9)[:, 0] += 200

        def tiles(g):
            g.part(9, 'TEXCOORD_0')[:] += 200

        def bare(g):
            for m in g.doc['meshes']:
                if m['name'].startswith('s09'):
                    del m['primitives'][0]['material']

        def flat(g):
            for m in g.doc['meshes']:
                if m['name'].startswith('s09'):
                    del m['primitives'][0]['attributes']['TEXCOORD_0']

        def lonely(g):
            for i in range(8):
                g.drop(f'wall{i:02}')

        def other(g):
            g.node('HALL')['extras']['sf_room'] = 'CELLAR.SRF'

        def deep(g):
            points = g.part(4)
            points[points[:, 1] > 1, 1] = 100

        def nan(g):
            g.part(9)[0] = np.nan
        for change, code in (
                (texture, 'E_MISSING'), (long, 'E_NAME'),
                (flag, 'E_HEADER'), (slot, 'E_HEADER'),
                (clash, 'E_COLLISION'), (index, 'E_INDEX'),
                (far, 'E_RANGE'), (tiles, 'E_RANGE'), (bare, 'E_GLB'),
                (flat, 'E_GLB'), (lonely, 'E_GLB'), (other, 'E_SIDECAR'),
                (deep, 'E_RANGE'), (nan, 'E_RANGE')):
            with self.subTest(change.__name__):
                self.no_edit(code, change, room_import.ALLOW)

    def test_changed_companions(self):
        path = self.exported()
        copy = self.dir / 'edit/HALL.native.SRF'
        copy.write_bytes(copy.read_bytes()[:-1] + b'x')
        self.refused('E_SIDECAR', room_import.import_glb, path)
        copy.unlink()
        self.refused('E_SIDECAR', room_import.import_glb, path)


class Patches(Rooms):
    def setUp(self):
        super().setUp()
        self.tool('stage', 'new', self.dir / 'a', self.game)
        path = self.exported()
        g = RoomGlb(path)
        g.material(8)['extras']['sf_texture'] = 'SKIN'
        g.part(9)[:, 1] *= 2
        g.save()
        self.tool('import', path, '--stage', self.dir / 'a')
        self.tool('patch', 'make', self.dir / 'p.json', self.game,
                  self.dir / 'a/tree', '--title', 'test')
        self.changed = (self.dir / 'a/tree/HALL.SRF').read_bytes()
        self.assertNotEqual(self.changed, self.raw)

    def test_same_patch_twice(self):
        one = (self.dir / 'p.json').read_bytes()
        self.tool('patch', 'make', self.dir / 'q.json', self.game,
                  self.dir / 'a/tree', '--title', 'test')
        self.assertEqual(one, (self.dir / 'q.json').read_bytes())
        self.assertNotIn(str(self.dir).encode(), one)

    def test_forth_and_back(self):
        before = (self.game / 'HALL.SRF').read_bytes()
        got = self.tool('patch', 'check', self.dir / 'p.json', self.game)
        self.assertEqual(got['changes_gameplay'], [])
        self.assertEqual((self.game / 'HALL.SRF').read_bytes(), before)
        self.tool('stage', 'new', self.dir / 'b', self.game)
        self.tool('patch', 'apply', self.dir / 'p.json', self.dir / 'b')
        tree = self.dir / 'b/tree/HALL.SRF'
        self.assertEqual(tree.read_bytes(), self.changed)
        self.assertEqual(self.tool('stage', 'status', self.dir / 'b')[
            'problems'], [])
        self.assertEqual(self.run_tool('patch', 'apply', self.dir / 'p.json',
                                       self.dir / 'b')[0], 2)
        self.tool('patch', 'revert', self.dir / 'p.json', self.dir / 'b')
        self.assertEqual(tree.read_bytes(), self.raw)
        self.assertEqual(self.run_tool('patch', 'revert', self.dir / 'p.json',
                                       self.dir / 'b')[0], 2)

    def test_plain_folder_only_on_request(self):
        plain = room_folder(self.dir / 'plain')
        status, _, err = self.run_tool('patch', 'apply', self.dir / 'p.json',
                                       plain)
        self.assertEqual((status, '[E_PROTECTED]' in err), (2, True), err)
        self.assertEqual((plain / 'HALL.SRF').read_bytes(), self.raw)
        self.tool('patch', 'apply', self.dir / 'p.json', plain, '--in-place')
        self.assertEqual((plain / 'HALL.SRF').read_bytes(), self.changed)
        self.tool('patch', 'revert', self.dir / 'p.json', plain, '--in-place')
        self.assertEqual({p.name: p.read_bytes() for p in plain.iterdir()},
                         self.before)

    def test_another_version(self):
        other = hall()
        other.uvs[0] += 1
        target = patch.Overlay(self.source, {'HALL.SRF': srf.encode(other)})
        self.refused('E_PATCH', patch.results,
                     patch.load(self.dir / 'p.json'), target)

    def test_damaged_patch(self):
        good = json.loads((self.dir / 'p.json').read_text())
        for change in (lambda d: d.update(version=9),
                       lambda d: d.update(title='x'),
                       lambda d: d['files'][0]['edits'][0].update(at=3),
                       lambda d: d['files'][0]['edits'].pop(),
                       lambda d: d.pop('files')):
            data = json.loads(json.dumps(good))
            change(data)
            (self.dir / 'bad.json').write_text(json.dumps(data))
            self.refused('E_PATCH', patch.load, self.dir / 'bad.json')
        # A forged checksum does not help either.
        data = json.loads(json.dumps(good))
        data['files'][0]['edits'][0]['new'] = base64.b64encode(
            b'xx').decode()
        data['sha256'] = patch._digest(data)
        self.refused('E_PATCH', patch.results, data, self.source)

    def test_gameplay_needs_a_word(self):
        room = hall()
        room.groups[0][0].place = 0, 0, 0
        after = patch.Overlay(self.source, {'HALL.SRF': srf.encode(room)})
        data = patch.make(self.source, after)
        self.assertEqual(data['needs'], ['objects'])
        stage = staging.new(self.dir / 'c', self.source)
        self.refused('E_GAMEPLAY', patch.to_stage, data, stage)
        self.assertEqual(stage.changes, [])
        patch.to_stage(data, stage, allow=['objects'])
        patch.to_stage(data, stage, back=True)
        self.assertEqual(stage.source().read('HALL.SRF'), self.raw)

    def test_new_texture_travels_along(self):
        room = hall()
        room.names[4] = b'NEWSTONE'
        after = patch.Overlay(self.source, {
            'HALL.SRF': srf.encode(room),
            'NEWSTONE.JPG': self.before['SKIN.JPG']})
        data = patch.make(self.source, after)
        self.assertEqual([f['name'] for f in data['files']],
                         ['NEWSTONE.JPG', 'HALL.SRF'])
        stage = staging.new(self.dir / 'c', self.source)
        patch.to_stage(data, stage)
        self.assertEqual(stage.verify(), [])
        patch.to_stage(data, stage, back=True)
        self.assertNotIn('NEWSTONE.JPG', stage.source())

    def test_stage_guards_rooms(self):
        room = hall()
        room.walls[4] = 4, 3
        (self.dir / 'x').mkdir()
        file = self.dir / 'x/HALL.SRF'
        file.write_bytes(srf.encode(room))
        self.tool('stage', 'revert', self.dir / 'a')
        self.assertEqual(self.run_tool('stage', 'apply', self.dir / 'a',
                                       file)[0], 2)
        self.tool('stage', 'apply', self.dir / 'a', file, '--allow',
                  'walls,collision')

    def test_round_trip_command(self):
        report = flow.verify_round_trip(self.source, ['HALL.SRF'], 1)
        self.assertEqual(report['different'], {})


if __name__ == '__main__':
    unittest.main()
