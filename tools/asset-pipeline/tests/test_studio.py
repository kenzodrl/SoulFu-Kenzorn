"""Materials, sky, light, costs and effects, and the bench around them.
Everything here is invented; the engine is asked in test_studio_game.py."""
import contextlib
import copy
import io
import json
import math
import unittest
from unittest import mock

import numpy as np
from PIL import Image

import studio
from .fixtures import HERE, indexed, town_folder
from .test_files import Case
from sfpipe import (backdrop, budget, effect_game, effect_script, effects,
                    light, made, materials, modules, npc_script, paint, patch,
                    sdf, sky, srf, staging, textures)
from sfpipe.errors import CODES, AssetError

EXAMPLES = HERE.parent / 'examples'
STONE = {'schema': 'sfpipe-material', 'version': 1, 'id': 'KXSTONE.PCX',
         'name': 'Stone', 'draw': {'draw': 'cobbles', 'size': 32}}
RING = {
    'schema': 'sfpipe-effect', 'version': 1, 'id': 'KXTEST', 'name': 'Test',
    'anchor': 'character', 'seconds': 1,
    'textures': {'=KXDOT.PCX': {'draw': 'ring', 'size': 16}},
    'layers': [{'name': 'ring', 'images': '=KXDOT', 'every': 0.2,
                'seconds': 0.4, 'size': [[0, 1], [1, 0]],
                'move': {'with': 'anchor'}}]}
SKY = {'schema': 'sfpipe-sky', 'version': 1, 'id': 'test', 'name': 'Test',
       'size': 64, 'draw': {'ridges': [{'height': 8, 'colour': '#446633',
                                        'trees': 10}],
                            'sights': [{'what': 'castle', 'at': 90}]}}


def without(data, key):
    return {k: v for k, v in data.items() if k != key}


class Studio(Case):
    def setUp(self):
        super().setUp()
        town_folder(self.game)
        for i in range(1, 7):
            (self.game / f'SKYBOX1{i}.PCX').write_bytes(indexed(
                False, (64, 64)))
        (self.game / 'GRASS.JPG').write_bytes(
            (self.game / 'SKIN.JPG').read_bytes())
        self.before = {p.name: p.read_bytes() for p in self.game.iterdir()}
        self.source = sdf.open_source(self.game)
        self.stage = staging.new(self.dir / 'stage', self.source)

    def write(self, data, name='it.json'):
        path = self.dir / name
        path.write_text(json.dumps(data))
        return path

    def says(self, code, words, call, *args, **named):
        with self.assertRaises(sdf.AssetError) as caught:
            call(*args, **named)
        self.assertEqual(caught.exception.code, code, caught.exception)
        self.assertIn(words, str(caught.exception))

    def undone(self):
        """The changes of the test tree as a patch, applied and undone."""
        after = self.stage.source()
        data = patch.make(self.source, after, title='test')
        other = staging.new(self.dir / 'other', self.source)
        patch.to_stage(data, other, allow=data['needs'])
        there = other.source()
        self.assertEqual([n for n in after.names()
                          if there.read(n) != after.read(n)], [])
        patch.to_stage(data, other, back=True)
        back = other.source()
        self.assertEqual(list(back.names()), list(self.source.names()))
        for n in back.names():
            self.assertEqual(back.read(n), self.source.read(n), n)
        return data


class Materials(Studio):
    def material(self, **change):
        return materials.load(self.write({**STONE, **change}), self.source)

    def test_a_palette_keeps_the_pixels(self):
        d = materials.load(self.write({
            **without(STONE, 'draw'), 'id': '=KXICON.PCX', 'from':
            '=icon.pcx', 'change': {'hue': 90, 'brightness': 0.9}}),
            self.source)
        raw, report = materials.make(d, self.source)
        old = textures.decode(self.source.read('=ICON.PCX'), '=ICON.PCX')
        new = textures.decode(raw, d['id'])
        self.assertTrue(np.array_equal(old.indices, new.indices))
        self.assertFalse(np.array_equal(old.palette, new.palette))
        self.assertTrue(np.array_equal(textures.key_mask(old.rgb),
                                       textures.key_mask(new.rgb)))
        self.assertIn('another palette', report['made_from'])

    def test_no_change_no_other_bytes(self):
        for name in ('=ICON.PCX', 'FLAT.PCX', 'SKIN.JPG'):
            new = name.replace('ICON', 'KXA').replace('FLAT', 'KXB').replace(
                'SKIN', 'KXC')
            d = materials.load(self.write({**without(STONE, 'draw'),
                                           'id': new, 'from': name}),
                               self.source)
            self.assertEqual(materials.make(d, self.source)[0],
                             self.source.read(name))

    def test_transparency_survives_any_colour(self):
        # Everything turns into the transparent colour, and must not vanish.
        d = materials.load(self.write({
            **without(STONE, 'draw'), 'id': '=KXICON.PCX', 'from':
            '=ICON.PCX', 'change': {'swap': {'#c8281e': '#ff00ff'}}}),
            self.source)
        raw, _ = materials.make(d, self.source)
        old = textures.decode(self.source.read('=ICON.PCX'), '=ICON.PCX')
        self.assertTrue(np.array_equal(
            textures.key_mask(old.rgb),
            textures.key_mask(textures.decode(raw, d['id']).rgb)))

    def test_wrong_definitions(self):
        for code, change, words in (
                ('E_MATERIAL', {'version': 2}, 'schema'),
                ('E_MATERIAL', {'id': 'stone.png'}, 'native name'),
                ('E_MATERIAL', {'id': 'TOOLONGNAME.PCX'}, '8 letters'),
                ('E_MATERIAL', {'from': 'FLAT.PCX'}, 'one of'),
                ('E_MATERIAL', {'draw': {'draw': 'lava'}}, 'lava'),
                ('E_MATERIAL', {'shine': 1}, 'unknown field'),
                ('E_MATERIAL', {'change': {'glow': 1}}, 'unknown field'),
                ('E_MATERIAL', {'change': {'hue': 900}}, '-360 to 360'),
                ('E_MATERIAL', {'change': {'tint': 'red'}}, '#rrggbb'),
                ('E_MATERIAL', {'flags': ['NODRAW']}, 'where people'),
                ('E_MATERIAL', {'draw': {'draw': 'trees'}, 'id':
                                'KXWOOD.PCX'}, None)):
            if words is None:
                d = self.material(**change)
                self.says('E_TEXTURE', 'start with "="', materials.make, d,
                          self.source)
                continue
            self.says(code, words, self.material, **change)
        self.says('E_MISSING', 'NOPE', materials.load, self.write({
            **without(STONE, 'draw'), 'from': 'NOPE.PCX'}), self.source)
        self.says('E_MATERIAL', 'same ending', materials.make, materials.load(
            self.write({**without(STONE, 'draw'), 'from': 'SKIN.JPG'}),
            self.source), self.source)
        gone = materials.load(self.write({**without(STONE, 'draw'),
                                          'file': 'gone.png'}), self.source)
        with self.assertRaises(sdf.AssetError):
            materials.make(gone, self.source)

    def test_a_picture_of_the_game_is_never_written_over(self):
        self.says('E_COLLISION', 'belongs to the game', materials.build,
                  [self.material(id='FLAT.PCX')], self.stage)
        built, = materials.build([self.material()], self.stage)
        self.assertEqual(built['used_by'], [])
        again, = materials.build([self.material()], self.stage)
        self.assertEqual(again['sha256'], built['sha256'])
        other = self.material(draw={'draw': 'planks', 'size': 32})
        self.says('E_COLLISION', '--replace', materials.build, [other],
                  self.stage)
        materials.build([other], self.stage, True)

    def test_users_come_first(self):
        found = materials.uses(self.source, 'SKIN')
        self.assertIn('HALL.SRF', found['rooms_that_show_it'])
        self.assertIn(4, [r['slot'] for r in found['rooms']])
        d = self.material(**{'draw': {'draw': 'bricks', 'size': 64}})
        self.says('E_PERMIT', 'users', materials.shared_everywhere, d,
                  self.stage, 'SKIN.JPG')
        self.assertEqual(self.stage.source().read('SKIN.JPG'),
                         self.source.read('SKIN.JPG'))
        materials.shared_everywhere(d, self.stage, 'SKIN.JPG', ('shared',))
        self.undone()

    def test_one_slot_of_one_room(self):
        materials.build([self.material()], self.stage)
        d = self.material(flags=['NOLINE'])
        report = materials.apply(d, self.stage, 'HALL.SRF', 8)
        self.assertEqual((report['texture_before'], report['texture_after']),
                         ('GRASS', 'KXSTONE'))
        # What somebody walks on stays what it was.
        self.assertEqual(report['flags_after'], ['NOLINE', 'FLOORTEX'])
        old, new = (srf.decode(s.read('HALL.SRF'), 'HALL.SRF')
                    for s in (self.source, self.stage.source()))
        self.assertTrue(np.array_equal(old.verts, new.verts))
        self.assertEqual([t.pack() for g in old.groups for t in g],
                         [t.pack() for g in new.groups for t in g])
        self.assertEqual(self.source.read('GRASS.JPG'),
                         self.stage.source().read('GRASS.JPG'))
        self.undone()

    def test_a_part_of_a_floor_gets_a_slot_of_its_own(self):
        materials.build([self.material()], self.stage)
        report = materials.apply(self.material(), self.stage, 'HALL.SRF', 8,
                                 area=(26, 0, 14))
        self.assertGreater(report['triangles'], 0)
        self.assertLess(report['triangles'], 8)
        room = srf.decode(self.stage.source().read('HALL.SRF'), 'HALL.SRF')
        self.assertEqual(len(room.tris[8]) + len(room.tris[report['slot']]),
                         8)
        self.undone()

    def test_rooms_that_cannot(self):
        source, there = self.source, self.material()
        self.says('E_MISSING', 'build it first', materials.set_slot, source,
                  'HALL.SRF', 8, there['id'])
        for code, words, args in (
                ('E_MISSING', 'no such room', ('CELLAR.SRF', 8, 'FLAT.PCX')),
                ('E_MATERIAL', 'shows nothing', ('HALL.SRF', 5, 'FLAT.PCX')),
                ('E_MATERIAL', 'only', ('HALL.SRF', 8, 'FLAT.PCX',
                                        ['NOHEIGHT'])),
                ('E_MATERIAL', 'no triangle', ('HALL.SRF', 8, 'FLAT.PCX',
                                               None, (900, 0, 1)))):
            self.says(code, words, materials.set_slot, source, *args)

    def test_examples(self):
        for path in (EXAMPLES / 'materials').glob('*.json'):
            data = json.loads(path.read_text())
            if 'from' not in data:
                d = materials.load(path, self.source)
                self.assertEqual(materials.make(d, self.source),
                                 materials.make(d, self.source))
                self.assertEqual(materials.make(d, self.source)[1][
                    'warnings'], [], path.name)


class Sky(Studio):
    def test_the_box_is_closed(self):
        found = sky.edges()
        self.assertEqual(len(found), 12)
        self.assertEqual({len(v) for v in found.values()}, {2})
        self.assertEqual(sorted(map(sky.side_of, sky.FILES)),
                         ['+x', '+y', '-x', '-y', 'bottom', 'top'])

    def test_faces_and_panorama_are_the_same_picture(self):
        d = sky.load(self.write(SKY))
        faces = sky.faces_of(d)
        self.assertTrue(all(e['fits'] for e in sky.seams(faces)))
        wide = sky.panorama(faces, 1024)
        Image.fromarray(wide).save(self.dir / 'wide.png')
        again = sky.faces_of(sky.load(self.write(
            {**without(SKY, 'draw'), 'panorama': 'wide.png'})))
        for name in sky.FILES:
            gap = np.abs(faces[name].astype(int) - again[name])
            self.assertLess(gap.mean(), 4, name)
        self.assertTrue(all(e['fits'] for e in sky.seams(again)))

    def test_an_edge_that_does_not_fit_is_found(self):
        faces = sky.faces_of(sky.load(self.write(SKY)))
        faces['SKYBOX12'] = faces['SKYBOX12'][:, ::-1]
        wrong = [e for e in sky.seams(faces) if not e['fits']]
        self.assertTrue(wrong)
        self.assertTrue(all('SKYBOX12' in e['between'] for e in wrong))
        folder = self.dir / 'faces'
        folder.mkdir()
        for name, rgb in faces.items():
            Image.fromarray(rgb).save(folder / f'{name}.png')
        bad = {**without(SKY, 'draw'), 'faces': 'faces'}
        self.says('E_SKY', 'differ', sky.build, sky.load(self.write(bad)),
                  self.stage)
        (folder / 'SKYBOX14.png').unlink()
        self.says('E_SKY', 'six pictures', sky.faces_of,
                  sky.load(self.write(bad)))

    def test_there_and_back(self):
        report = sky.build(sky.load(self.write(SKY)), self.stage)
        self.assertEqual(report['written'],
                         [f'{n}.PCX' for n in sky.FILES])
        self.assertEqual(sky.build(sky.load(self.write(SKY)), self.stage)[
            'written'], [])
        self.assertEqual(len(self.undone()['files']), 6)

    def test_the_sky_of_the_game_comes_out_and_goes_in(self):
        status, _, err = self.run_tool('sky', 'export', '--source', self.game,
                                       '--out', self.dir / 'out')
        self.assertEqual(status, 0, err)
        d = sky.load(self.dir / 'out/sky.json')
        old = sky.current(self.source)
        for name, rgb in sky.faces_of(d).items():
            self.assertTrue(np.array_equal(rgb, old[name]), name)

    def test_wrong_definitions(self):
        draw = lambda **k: {**SKY, 'draw': {**SKY['draw'], **k}}
        for data, words in (
                ({**SKY, 'faces': '.'}, 'one of'), ({**SKY, 'size': 100},
                                                    '64'),
                (draw(sights=[{'what': 'ufo', 'at': 0}]), 'ufo'),
                (draw(zenith='blue'), 'colour'), (draw(clouds=9), '0 to 1'),
                (draw(ridges=[{'height': 3, 'colour': '#112233',
                               'trees': 7}]), 'multiple')):
            self.says('E_SKY', words, lambda: sky.load(self.write(data)))


class Backdrop(Studio):
    DATA = {'schema': 'sfpipe-backdrop', 'version': 1, 'id': 'wood',
            'name': 'Wood', 'room': 'HALL', 'radius': 70, 'cards': 12,
            'texture': {'id': '=KXWOOD.PCX', 'draw': {'draw': 'trees',
                                                      'size': 32}}}

    def load(self, **change):
        return backdrop.load(self.write({**self.DATA, **change}), self.source)

    def test_only_to_look_at(self):
        report = backdrop.build(self.load(), self.stage)
        self.assertTrue(report['plays_the_same'])
        old, new = (srf.decode(s.read('HALL.SRF'), 'HALL.SRF')
                    for s in (self.source, self.stage.source()))
        self.assertEqual(repr(old.minimap), repr(new.minimap))
        self.assertEqual(list(old.walls), list(new.walls))
        self.assertIn('NOHEIGHT', srf.flag_names(new.flags[report['slot']]))
        # Seen from inside: the engine draws triangles that turn this way.
        tris = new.verts[new.tris[report['slot']][..., 0]].astype(float)
        normal = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        inward = -(tris.mean(axis=1))
        self.assertTrue(((normal * inward)[:, :2].sum(axis=1) > 0).all())
        self.says('E_COLLISION', 'already', backdrop.build, self.load(),
                  self.stage)
        self.undone()

    def test_limits(self):
        for change, words in (({'radius': 30}, 'outside'),
                              ({'middle': [90, 0], 'radius': 60},
                               'holds 127')):
            self.says('E_LIMIT', words, backdrop.make, self.load(**change),
                      self.source)
        self.says('E_SKY', '=', self.load, texture={
            'id': 'KXWOOD.PCX', 'draw': {'draw': 'trees'}})


class Light(Studio):
    def test_material_light_and_geometry_are_told_apart(self):
        found = light.explain(self.source, 'HALL.SRF')
        slots = {s['slot']: s for s in found['slots']}
        self.assertEqual(slots[9]['geometry_flags'], ['NOHEIGHT'])
        self.assertEqual(slots[9]['material_flags'], ['ALPHATRANS'])
        self.assertIn('bright', slots[31]['light'])
        self.assertIn('lamps', found['not_possible_in_files'])

    def test_orders(self):
        self.assertEqual(light.orders([(1, 0, -1, .25)], [(0, 0, 5, 20, 90)]),
                         ['sun 1.0000 0.0000 -1.0000 0.2500',
                          'lamp 0.0000 0.0000 5.0000 20.0000 90.0000'])
        for suns, lamps in (([(0, 0, 0, .2)], []), ([(1, 0, 0, 3)], []),
                            ([], [(0, 0, 5, 0, 90)]), ([], [(1, 2)])):
            self.refused('E_UNSUPPORTED', light.orders, suns, lamps)


class Budget(Studio):
    def test_more_than_the_game_has(self):
        big = {**STONE, 'draw': {'draw': 'cobbles', 'size': 256}}
        materials.build([materials.load(self.write(big), self.source)],
                        self.stage)
        found = budget.judge(self.stage.source(), ['KXSTONE.PCX', 'WORM.DDD'],
                             self.source)['assets']
        self.assertTrue(any(w.startswith('video_bytes')
                            for w in found['KXSTONE.PCX']['warnings']))
        self.assertIn('nobody uses it', found['KXSTONE.PCX']['warnings'])
        self.assertEqual(found['WORM.DDD']['warnings'], [])

    def test_the_same_pixels_twice(self):
        self.assertIn(['GRASS.JPG', 'SKIN.JPG'], budget.twins(self.source))


class Effects(Studio):
    def one(self, **change):
        return effects.complete({**copy.deepcopy(RING), **change},
                                self.source)[0]

    def layer(self, **change):
        return self.one(layers=[{**RING['layers'][0], **change}])

    def test_the_forecast(self):
        d = self.one()
        line = d['forecast']['line']
        # Every 12 steps one that lives 25; and the anchor.
        self.assertEqual(max(line), 1 + math.ceil(25 / 12))
        self.assertEqual(line[-1], 0)
        self.assertEqual(d['forecast']['made'], 6)
        self.assertEqual(effects.warnings(d), [])

    def test_wrong_fields(self):
        for code, change, words in (
                ('E_EFFECT', {'version': 3}, 'schema'),
                ('E_EFFECT', {'id': 'test'}, 'capital'),
                ('E_EFFECT', {'damage': 5}, 'unknown field'),
                ('E_EFFECT', {'anchor': 'moon'}, 'character'),
                ('E_EFFECT', {'layers': []}, '1 to 16'),
                ('E_EFFECT', {'seconds': 0, 'again': 'stack'}, 'pile up'),
                ('E_EFFECT', {'while': {'state': 'xp', 'above': 1}},
                 'pstimer'),
                ('E_EFFECT', {'room_script': 'PXTEST'}, 'place'),
                ('E_MISSING', {'sounds': [{'file': 'BANG'}]}, 'BANG')):
            with self.subTest(change):
                self.says(code, words, self.one, **change)
        for code, change, words in (
                ('E_MISSING', {'images': '=NOPE'}, 'no such texture'),
                ('E_EFFECT', {'size': [[0.5, 1]]}, 'starts at 0'),
                ('E_EFFECT', {'colour': 'red'}, '#ffcc44'),
                ('E_EFFECT', {'seconds': 0}, '0.05'),
                ('E_EFFECT', {'move': {'with': 'anchor', 'turn': 9}},
                 'does nothing'),
                ('E_EFFECT', {'look': 'line', 'spin': 3, 'move': {'up': 1}},
                 'spin'),
                ('E_EFFECT', {'move': {'with': 'bone', 'bone': 'tail'}},
                 'tail'),
                ('E_EFFECT', {'on': 'end'}, 'until'),
                ('E_EFFECT', {'every': 0.001}, 'one step'),
                ('E_BUDGET', {'count': 64, 'every': 0.05, 'seconds': 1},
                 'at once')):
            with self.subTest(change):
                self.says(code, words, self.layer, **change)

    def test_useful_warnings(self):
        for change, words in (
                ({'count': 50}, 'rarely'), ({'size': 0.1}, 'dot'),
                ({'alpha': 20}, 'invisible'), ({'size': 1}, 'vanish')):
            found = ' '.join(effects.warnings(self.layer(**change)))
            self.assertIn(words, found)

    def test_variants_share_what_they_do_not_change(self):
        data = copy.deepcopy(RING)
        data['layers'][0]['colour'] = '#ff0000'
        data['variants'] = {'KXTESTB': {'recolour': {'#ff0000': '#0000ff'}}}
        a, b = effects.complete(data, self.source)
        self.assertEqual(a['textures'], b['textures'])
        self.assertNotEqual(effect_script.write(a), effect_script.write(b))
        data['variants']['KXTESTB'] = {'recolour': {'#123456': '#0000ff'}}
        self.says('E_EFFECT', 'no layer uses', effects.complete, data,
                  self.source)

    def test_scripts_are_reproducible_and_only_show(self):
        for path in sorted((EXAMPLES / 'effects').glob('*.json')):
            for d in effects.load(path):
                raw = effect_script.write(d)
                self.assertEqual(raw, effect_script.write(
                    [e for e in effects.load(path) if e['id'] == d['id']][0]))
                name = f'{d["id"]}.SRC'
                effect_script.only_shows(name, raw)
                made.check(name, raw)
                self.assertEqual(made.header(raw), effect_script.header(raw))
                self.assertIsNone(npc_script.header(raw))

    def test_a_script_that_does_more_is_refused(self):
        name, raw = 'KXTEST.SRC', effect_script.write(self.one())
        for line in ('actor.hits = 1', 'actor.pstimer = 60',
                     'DamageTarget(actor, 1)', 'i = RollDice(1, 6)',
                     'Spawn(CHARACTER, 0.0, 0.0, 0.0, 0)',
                     'SystemSet(SYS_CAMERA, 0, 0, 0)'):
            text = raw.replace(b'int Effect(int actor)\n',
                               b'int Effect(int actor)\n  ' + line.encode()
                               + b'\n')
            self.assertNotEqual(text, raw)
            with self.subTest(line):
                self.refused('E_SCRIPT', effect_script.only_shows, name, text)
                self.refused('E_SCRIPT', made.check, name, text)

    def test_into_a_test_tree_and_a_room(self):
        data = {**RING, 'anchor': 'place', 'room_script': 'PXTEST',
                'layers': [{**RING['layers'][0], 'move': {'up': 1}}]}
        found = effect_game.load([self.write(data)], self.source)
        self.says('E_MISSING', 'build it', effect_game.place, found[0],
                  self.stage, 'HALL.SRF', [(0, 0)])
        manifest, = effect_game.build(found, self.stage)
        self.assertEqual(manifest['written'],
                         ['=KXDOT.PCX', 'KXTEST.SRC', 'PXTEST.SRC'])
        self.says('E_PLACE', 'outside', effect_game.place, found[0],
                  self.stage, 'HALL.SRF', [(90, 0)])
        effect_game.place(found[0], self.stage, 'HALL.SRF', [(20, -8)])
        room = srf.decode(self.stage.source().read('HALL.SRF'), 'HALL.SRF')
        self.assertIn('PXTEST.RUN', [t.name for t in room.groups[0]])
        self.undone()

    def test_names_of_the_game_are_safe(self):
        data = {**RING, 'textures': {'=ICON.PCX': {'draw': 'ring'}},
                'layers': [{**RING['layers'][0], 'images': '=ICON'}]}
        self.says('E_COLLISION', '=ICON', effect_game.build, effect_game.load(
            [self.write(data)], self.source), self.stage)
        self.says('E_COLLISION', '', effect_game.build, effect_game.load(
            [self.write({**RING, 'id': 'PITEM'})], self.source), self.stage)


class Paint(unittest.TestCase):
    def test_every_shape_is_drawn_twice_alike(self):
        for shape in paint.SHAPES + paint.TILES + paint.LINES:
            name = 'KXA.PCX' if shape in paint.TILES else '=KXA.PCX'
            how = {'draw': shape, 'size': 32}
            raw, _ = paint.draw(how, name)
            self.assertEqual(raw, paint.draw(how, name)[0], shape)
            t = textures.decode(raw, name)
            if shape not in paint.TILES:
                part = 1 - textures.key_mask(t.rgb).mean()
                self.assertTrue(0.05 < part < 0.95, (shape, part))
                self.assertTrue(textures.key_mask(t.rgb)[0, 0])

    def test_a_row_of_trees_closes(self):
        p = paint.horizon({'draw': 'hills', 'size': 64, 'seed': 3})
        top = (p[..., 3] > 0).argmax(axis=0)
        self.assertLessEqual(abs(int(top[0]) - int(top[-1])), 2)


class Bench(Case):
    def studio(self, *words):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = studio.main([str(w) for w in words])
        return status, out.getvalue(), err.getvalue()

    def test_every_module_is_complete(self):
        found = modules.load()
        self.assertEqual(list(found)[:5], list(modules.ORDER))
        for name, m in found.items():
            self.assertTrue(m.TITLE and m.COMMANDS, name)
            self.assertTrue((HERE.parents[2] / m.DOC).is_file(), m.DOC)
        status, out, _ = self.studio()
        self.assertEqual(status, 0)
        for m in found.values():
            for command in m.COMMANDS:
                self.assertIn(command, out)

    def test_module_and_command(self):
        self.assertEqual(self.studio('materials', 'material', 'layers',
                                     'WORM', '--source', self.game)[0], 0)
        status, _, err = self.studio('effects', 'material', 'uses', 'SKIN')
        self.assertEqual(status, 2)
        self.assertIn('E_UNSUPPORTED', err)

    def test_wrong_use_is_explained(self):
        for words in (['material', 'uses', 'SKIN'],
                      ['material', 'apply', 'x.json', '--stage', self.dir],
                      ['sky', 'check'], ['effect', 'check'],
                      ['light', 'explain', self.game, 'NOPE'],
                      ['effect', 'check', 'gone.json', '--source',
                       self.game],
                      ['budget', self.game, 'NOTES.TXT']):
            status, _, err = self.studio(*words)
            self.assertEqual(status, 2, words)
            self.assertRegex(err, r'^\[E_[A-Z]+\]', words)
            self.assertIn(err.split(']')[0][1:], CODES)

    def test_the_game_does_not_carry_the_bench(self):
        status, out, _ = self.studio('doctor')
        self.assertTrue(json.loads(out)['apart_from_the_game']['ok'], status)

    def test_a_bench_that_travels_is_noticed(self):
        class Game:
            def __init__(self, *names):
                self.names = lambda: names
        studio.apart(Game('TOWN000.SRF', 'PRACE.RUN'))
        for name in ('KXWARD.RUN', '=KXCROS.PCX', 'MPKXSTON.PCX', 'A.PY'):
            with self.assertRaisesRegex(AssetError, 'E_PERMIT'):
                studio.apart(Game('TOWN000.SRF', name))
        build = self.dir / 'build.yml'
        for text, code in (('run: python3 tools/asset-pipeline/x.py',
                            'E_PERMIT'), (None, 'E_MISSING')):
            build.unlink(missing_ok=True)
            if text:
                build.write_text(text)
            with mock.patch.object(studio, 'BUILD', str(build)):
                with self.assertRaisesRegex(AssetError, code):
                    studio.apart()
