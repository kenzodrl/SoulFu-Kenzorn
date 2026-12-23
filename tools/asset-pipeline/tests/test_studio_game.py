"""Effects, materials, sky and light in the real engine. Needs the same
settings as test_game.py; what is missing is skipped."""
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

import sfassets
from .fixtures import HERE
from .test_game import GAME, PREVIEW
from sfpipe import (backdrop, effect_game, effect_view, lab, light, materials,
                    native, npc_game, patch, room_preview, sdf, sky, staging,
                    textures)

EXAMPLES = HERE.parent / 'examples'
COMPILER = os.environ.get('SFPIPE_SSC') or (
    PREVIEW and Path(PREVIEW).with_name('ssc') / 'ssc')


@unittest.skipUnless(GAME, 'SFPIPE_GAME is not set')
class RealAssets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = sdf.open_source(GAME)

    def test_every_palette_variant_keeps_pixels_and_transparency(self):
        change = {'hue': 140, 'tint': ['#806040', 0.4]}
        done = 0
        for name in self.source.names():
            stem = name[:-4]
            if not name.endswith('.PCX') or \
                    textures.alpha_rule(stem) == 'not_drawn':
                continue
            try:
                old = textures.decode(self.source.read(name), name)
            except sdf.AssetError:
                continue            # a file that the game cannot read either
            if old.palette is None:
                continue
            raw, _ = materials.make({'id': name, 'from': name, 'change':
                                     change, 'flags': []}, self.source)
            new = textures.decode(raw, name)
            self.assertEqual(old.size, new.size)
            if textures.is_keyed(stem):
                self.assertTrue(np.array_equal(
                    textures.key_mask(old.rgb), textures.key_mask(new.rgb)),
                    name)
            else:
                self.assertTrue(np.array_equal(old.indices, new.indices),
                                name)
            done += 1
        self.assertGreater(done, 150)

    def test_the_floor_of_the_town(self):
        d = materials.load(EXAMPLES / 'materials/stone.json', self.source)
        found = materials.uses(self.source, 'MPFL07A.JPG')
        self.assertGreater(len(found['rooms_that_show_it']), 50)
        with tempfile.TemporaryDirectory() as temp:
            stage = staging.new(Path(temp) / 'stage', self.source)
            materials.build([d], stage)
            report = materials.apply(d, stage, 'TOWN000.SRF', 7)
            self.assertTrue(report['plays_the_same'])
            after = stage.source()
            changed = [n for n in after.names() if n not in self.source
                       or after.read(n) != self.source.read(n)]
            self.assertEqual(sorted(changed), ['MPKXSTON.PCX', 'TOWN000.SRF'])
            data = patch.make(self.source, after, title='floor')
            # A floor is only a look: nothing has to be allowed.
            self.assertEqual(data['needs'], [])
            patch.to_stage(data, stage, back=True)
            self.assertEqual(stage.source().read('TOWN000.SRF'),
                             self.source.read('TOWN000.SRF'))
            self.assertNotIn('MPKXSTON.PCX', stage.source())

    def test_scenery_around_the_town(self):
        d = backdrop.load(EXAMPLES / 'skies/treeline.json', self.source)
        _, report = backdrop.make(d, self.source)
        self.assertTrue(report['plays_the_same'])

    def test_the_example_sky_fits(self):
        d = sky.load(EXAMPLES / 'skies/valley.json')
        raws, _, report = sky.check(d, self.source)
        self.assertTrue(report['fits'], report['edges'])
        self.assertEqual(raws, sky.check(d, self.source)[0])
        self.assertEqual(sky.rooms(self.source), ['TOWN000.SRF'])

    def test_the_sky_of_the_game_comes_back(self):
        with tempfile.TemporaryDirectory() as temp:
            stage = staging.new(Path(temp) / 'stage', self.source)
            out = sky.export(self.source, Path(temp) / 'sky')
            d = sky.load(out['definition'])
            self.assertEqual(sky.build(d, stage)['written'], [])
            # Its own bad edge may stay, a worse one may not.
            path = Path(temp) / 'sky/SKYBOX13.png'
            image = Image.open(path).convert('RGB')
            Image.eval(image, lambda v: 255 - v).save(path)
            with self.assertRaisesRegex(sdf.AssetError, 'E_SKY'):
                sky.build(d, stage)

    def test_the_audit_reads_every_particle_script(self):
        found = effect_game.audit(self.source)
        self.assertGreater(len(found), 80)
        self.assertFalse(any(e['made_by_the_studio'] for e in found))


@unittest.skipUnless(GAME and PREVIEW, 'SFPIPE_PREVIEW is not set')
class Engine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = sdf.open_source(GAME)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

    @unittest.skipUnless(COMPILER and Path(COMPILER).is_file(), 'no compiler')
    def test_effects_only_show(self):
        """Every example against the same scene without it."""
        found = effect_game.load(sorted((EXAMPLES / 'effects').glob(
            '*.json')), self.source)
        extra = effect_game.together(self.source, found, COMPILER)
        self.assertEqual({n for n in extra if n.endswith('.RUN')},
                         {n[:-3] + 'RUN' for n in extra
                          if n.endswith('.SRC')})
        with lab.archive(self.source, extra) as archive, \
                ThreadPoolExecutor(2) as pool:
            for d, proof in zip(found, pool.map(
                    lambda d: effect_view.prove(d, archive, PREVIEW,
                                                self.dir), found)):
                with self.subTest(d['id']):
                    self.assertTrue(proof['ok'], proof)

    @unittest.skipUnless(COMPILER and Path(COMPILER).is_file(), 'no compiler')
    def test_the_proof_notices_what_an_effect_must_not_do(self):
        """The same comparison with a script that takes health and dice: the
        proof is worth something only if this one fails."""
        d, = effect_game.load([EXAMPLES / 'effects/mend.json'], self.source)
        extra = effect_game.together(self.source, [d], COMPILER)
        name, start = f'{d["id"]}.SRC', b'  if(!actor)\n    return NULL\n'
        self.assertEqual(extra[name].count(start), 1)

        def broken(line):
            bad = {**extra, name: extra[name].replace(
                start, start + b'  ' + line.encode() + b'\n')}
            bad.update(npc_game.compile_scripts(patch.Overlay(
                self.source, bad), [name], COMPILER))
            with lab.archive(self.source, bad) as archive:
                return effect_view.prove(d, archive, PREVIEW, self.dir)
        for line, field in (('actor.hits = actor.hits - 1',
                             'characters_untouched'),
                            ('child = RollDice(1, 6)',
                             'takes_no_random_numbers')):
            proof = broken(line)
            self.assertFalse(proof[field], proof)
            self.assertFalse(proof['ok'])

    def test_faces_lie_where_the_tool_says(self):
        """Six plain colours, and the engine looks at each of them."""
        colours = dict(zip(sky.FILES, ('#ff0000', '#00ff00', '#0000ff',
                                       '#ffff00', '#ff00ff', '#00ffff')))
        faces = {n: np.full((64, 64, 3), [int(c[i:i + 2], 16) for i in
                                          (1, 3, 5)], np.uint8)
                 for n, c in colours.items()}
        archive = sky.open_with(self.source, sky.natives(faces, self.source),
                                self.dir)
        turn = sky.seen_from({}, self.source)['TOWN000.SRF']['turned_by']
        eye, looks = (17, 12, 60), {}
        for name in sky.FILES:
            middle = sky.CORNERS[list(sky.FACES[name])].mean(axis=0)
            a = np.radians(-turn)
            x, y = middle[:2] / 200
            way = np.array([x * np.cos(a) - y * np.sin(a),
                            x * np.sin(a) + y * np.cos(a), middle[2] / 100])
            if name != 'SKYBOX16':          # below is the ground
                looks[name] = (eye, tuple(np.array(eye) + 40 * way
                                          + [.1, 0, 0]))
        stem = self.dir / 'look'
        native.run(PREVIEW, archive.path, room_preview.orders(
            archive, 'TOWN000.SRF', stem, looks, ticks=1), (64, 48))
        for name in looks:
            picture = np.asarray(native.picture(f'{stem}-{name}').convert(
                'RGB'))
            self.assertLess(np.abs(picture[22, 32].astype(int)
                                   - faces[name][0, 0]).max(), 40, name)

    def test_light_prototype_changes_only_light(self):
        report = light.prototype(
            self.source, PREVIEW, self.dir, 'TOWN000.SRF',
            [(1, .5, -.4, .1)], [(8, 0, 6, 30, 120)], size=128)
        self.assertTrue(report['plays_the_same'])
        rows = np.asarray(Image.open(report['sheet']).convert('RGB'), int)
        half = len(rows) // 2
        self.assertGreater(np.abs(rows[:half] - rows[half:half * 2]).mean(),
                           1)

    def test_the_fixed_light_of_the_game_is_what_we_say(self):
        """The prototype with the numbers of the game changes nothing."""
        report = light.prototype(self.source, PREVIEW, self.dir,
                                 'TOWN000.SRF', [(*light.SUN, light.AMBIENT)],
                                 size=128)
        rows = np.asarray(Image.open(report['sheet']).convert('RGB'), int)
        half = len(rows) // 2
        # Only the words beside the pictures differ.
        self.assertEqual(int(np.abs(rows[:half, 120:] - rows[
            half:half * 2, 120:]).max()), 0)

    def test_the_command_line(self):
        self.assertEqual(sfassets.main([
            'material', 'preview', str(EXAMPLES / 'materials/stone.json'),
            '--source', GAME, '--room', 'TOWN000', '--slot', '7', '--size',
            '128', '--out', str(self.dir / 'm'), '--program', PREVIEW]), 0)
        self.assertTrue((self.dir / 'm/TOWN000-sheet.png').is_file())


if __name__ == '__main__':
    unittest.main()
