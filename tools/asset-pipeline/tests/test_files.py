"""Textures, archives, test trees and the command line, without the game."""
import contextlib
import io
import json
import os
import random
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from .fixtures import folder, indexed, jpeg, worm
import sfassets
from sfpipe import ddd, sdf, staging, textures
from sfpipe.errors import CODES, AssetError


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.game = folder(self.dir / 'game')
        self.before = {p.name: p.read_bytes() for p in self.game.iterdir()}
        self.source = sdf.open_source(self.game)

    def tearDown(self):
        """Whatever a test does, the original stays as it was."""
        self.assertEqual(self.before, {p.name: p.read_bytes()
                                       for p in self.game.iterdir()})

    def refused(self, code, call, *words, **named):
        with self.assertRaises(AssetError) as caught:
            call(*words, **named)
        self.assertEqual(caught.exception.code, code, caught.exception)

    def run_tool(self, *words):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = sfassets.main([str(w) for w in words])
        return status, out.getvalue(), err.getvalue()

    def tool(self, *words):
        status, out, err = self.run_tool(*words)
        self.assertEqual(status, 0, err)
        return json.loads(out)


class Textures(Case):
    def test_palette_round_trip(self):
        for name in ('=ICON.PCX', 'FLAT.PCX'):
            old = textures.decode(self.source.read(name), name)
            raw, report = textures.import_rgba(textures.edit_view(old), name,
                                               old)
            new = textures.decode(raw, name)
            self.assertTrue(np.array_equal(old.rgb, new.rgb))
            self.assertTrue(np.array_equal(old.indices, new.indices))
            self.assertTrue(np.array_equal(old.palette, new.palette))

    def test_alpha(self):
        old = textures.decode(indexed(), '=ICON.PCX')
        alpha = textures.edit_view(old)[..., 3]
        self.assertTrue((alpha[:3] == 0).all() and (alpha[3:, 3:] == 255).all())
        flat = textures.decode(indexed(False), 'FLAT.PCX')
        self.assertTrue((textures.edit_view(flat)[..., 3] == 255).all())

    def test_new_colour_and_hole(self):
        old = textures.decode(indexed(), '=ICON.PCX')
        rgba = textures.edit_view(old)
        rgba[20:30, 10:20, :3] = [12, 230, 231]
        rgba[40:44, 10:20, 3] = 0
        raw, report = textures.import_rgba(rgba, '=ICON.PCX', old)
        shown = textures.edit_view(textures.decode(raw, '=ICON.PCX'))
        self.assertTrue(np.array_equal(shown[..., 3], rgba[..., 3]))
        solid = rgba[..., 3] > 0
        self.assertTrue(np.array_equal(shown[solid], rgba[solid]))

    def test_jpeg(self):
        old = textures.decode(jpeg(), 'SKIN.JPG')
        rgba = textures.edit_view(old)
        rgba[8:24, 8:24, 0] = 240
        raw, report = textures.import_rgba(rgba, 'SKIN.JPG', old)
        self.assertLess(report['mean_error'], textures.JPEG_MEAN_ERROR)
        kept, report = textures.import_rgba(textures.edit_view(old),
                                            'SKIN.JPG', old,
                                            keep_original_bytes=True)
        self.assertEqual(kept, old.raw)
        self.assertIn('no pixel changed', report['method'])

    def test_refusals(self):
        raw = indexed()
        old = textures.decode(raw, '=ICON.PCX')
        rgba = textures.edit_view(old)
        for size in range(0, len(raw), 41):
            with self.assertRaises(AssetError):
                textures.decode(raw[:size], '=ICON.PCX')
        with self.assertRaises(AssetError):
            textures.decode(jpeg()[:300], 'SKIN.JPG')
        solid = rgba.copy()
        solid[..., 3] = 255
        go = textures.import_rgba
        self.refused('E_TEXTURE', go, solid, '=ICON.PCX', old)
        self.refused('E_TEXTURE', go, rgba, 'FLAT.PCX')
        self.refused('E_TEXTURE', go, rgba[:33], '=ICON.PCX', old)
        self.refused('E_TEXTURE', go, rgba[:32], '=ICON.PCX', old)
        self.refused('E_NAME', go, rgba, 'WAYTOOLONGNAME.PCX')
        wide = np.zeros((1024, 64, 4), np.uint8)
        self.refused('E_TEXTURE', go, wide, '=WIDE.PCX')

    def test_noise_never_crashes(self):
        dice = random.Random(52)
        for raw, name in ((indexed(), '=ICON.PCX'), (jpeg(), 'SKIN.JPG')):
            for _ in range(150):
                bad = bytearray(raw)
                for _ in range(dice.choice((1, 4, 30))):
                    bad[dice.randrange(len(bad))] = dice.randrange(256)
                try:
                    textures.decode(bytes(bad), name)
                except AssetError:
                    pass


class Archives(Case):
    def test_pack_and_read(self):
        path = self.dir / 'x.sdf'
        sdf.write_archive(self.source, path)
        packed = sdf.open_source(path)
        self.assertEqual(sorted(packed.names()), sorted(self.source.names()))
        self.assertEqual(packed.read('WORM.DDD'), self.before['WORM.DDD'])
        self.assertEqual(sdf.text(packed.read('NOTES.TXT')),
                         'first\nsecond\n')
        raw = path.read_bytes()
        for size in (0, 40, 70, 200, len(raw) - 1):
            path.write_bytes(raw[:size])
            self.refused('E_SDF', sdf.open_source, path)

    def test_long_names_that_meet(self):
        other = self.dir / 'other'
        other.mkdir()
        for name in ('LONGNAME1.PCX', 'LONGNAME2.PCX'):
            (other / name).write_bytes(indexed(False))
        self.refused('E_COLLISION', sdf.open_source, other)


class Trees(Case):
    def setUp(self):
        super().setUp()
        self.stage = staging.new(self.dir / 'stage', self.source)
        m = worm()
        m.shapes[0].verts[16:, 2] += 500
        self.model = ddd.encode(m)

    def test_apply_verify_revert(self):
        s = self.stage
        s.apply('WORM.DDD', self.model)
        s.apply('WORM.DDD', self.before['WORM.DDD'])
        s.apply('WORM.DDD', self.model)
        s.apply('KZNEW.PCX', indexed(False))
        s = staging.Stage(s.path)               # read again from the disk
        self.assertEqual(s.verify(), [])
        self.assertEqual(s.source().read('WORM.DDD'), self.model)
        path = s.package()
        self.assertEqual(sdf.open_source(path).read('WORM.DDD'), self.model)
        self.assertEqual(s.revert('WORM.DDD'), ['WORM.DDD'] * 3)
        self.assertEqual(s.source().read('WORM.DDD'), self.before['WORM.DDD'])
        s.revert()
        self.assertNotIn('KZNEW.PCX', s.source())
        self.assertEqual(s.verify(), [])

    def test_refusals(self):
        s, model = self.stage, self.model
        self.refused('E_TRUNCATED', s.apply, 'WORM.DDD', model[:-1])
        self.refused('E_NAME', s.apply, '../WORM.DDD', model)
        self.refused('E_NAME', s.apply, 'worm.ddd', model)
        self.refused('E_UNSUPPORTED', s.apply, 'NOTES.TXT', b'')
        self.refused('E_COLLISION', s.apply, 'SKIN.PCX', indexed(False))
        self.refused('E_COLLISION', s.apply, 'WORM.DDD', model, '', False)
        self.refused('E_MISSING', s.apply, 'KZNEW.DDD', model, '', True)
        self.refused('E_MISSING', s.revert, 'WORM.DDD')
        self.refused('E_PROTECTED', staging.new, self.dir / 'stage',
                     self.source)
        self.refused('E_PROTECTED', staging.new, self.game / 'x', self.source)
        self.refused('E_PROTECTED', staging.new, self.dir / 'datadir' / 'x',
                     self.source)
        self.assertEqual(s.changes, [])
        self.assertEqual(s.verify(), [])

    def test_changes_from_outside(self):
        s = self.stage
        s.apply('WORM.DDD', self.model)
        (s.tree / 'WORM.DDD').write_bytes(self.model + b'x')
        (s.tree / 'FLAT.PCX').write_bytes(b'')
        (s.tree / 'EXTRA.PCX').write_bytes(indexed(False))
        self.assertEqual(len(s.verify()), 3)
        self.refused('E_MANIFEST', s.revert)
        self.refused('E_MANIFEST', s.package)

    def test_two_trees_do_not_meet(self):
        other = staging.new(self.dir / 'other', self.source)
        self.stage.apply('WORM.DDD', self.model)
        self.assertEqual(other.source().read('WORM.DDD'),
                         self.before['WORM.DDD'])
        self.assertEqual(other.changes, [])

    def test_damaged_manifest(self):
        self.stage.apply('WORM.DDD', self.model)
        file = self.stage.path / 'manifest.json'
        data = json.loads(file.read_text())
        name = {**data, 'changes': [{**data['changes'][0],
                                     'name': '../../WORM.DDD'}]}
        for bad in ('{', '[]', '{}', json.dumps({**data, 'version': 9}),
                    json.dumps(name)):
            file.write_text(bad)
            self.refused('E_MANIFEST', staging.Stage, self.stage.path)


class Commands(Case):
    def test_model(self):
        tree = self.dir / 'tree'
        self.tool('stage', 'new', tree, self.game)
        got = self.tool('export', self.game, self.dir / 'out', 'worm')
        report = self.tool('import', got['exported'][0]['edit'], '--stage',
                           tree, '--out', self.dir / 'result')
        self.assertTrue(report['same_bytes'])
        report = self.tool('import', got['exported'][0]['edit'], '--stage',
                           tree, '--name', 'KZWORM.DDD', '--out',
                           self.dir / 'result')
        self.assertEqual(report['applied']['name'], 'KZWORM.DDD')
        self.assertEqual(self.tool('verify', tree)['problems'], [])
        self.tool('stage', 'package', tree)
        self.assertEqual(len(self.tool('stage', 'revert', tree)['reverted']),
                         2)

    def test_texture(self):
        self.tool('export', self.game, self.dir / 'out', '=ICON')
        path = self.dir / 'out' / 'textures' / '=ICON.png'
        with Image.open(path) as im:
            im = im.convert('RGBA')
        im.paste((9, 9, 200, 255), (12, 12, 20, 20))
        im.save(path)
        report = self.tool('import', path)
        self.assertEqual(report['difference']['pixels'], 64)
        self.assertTrue(Path(report['before_after']).is_file())
        self.assertNotEqual(Path(report['file']).read_bytes(),
                            self.before['=ICON.PCX'])

    def test_round_trip_and_extract(self):
        report = self.tool('verify', self.game, '--round-trip')
        self.assertEqual(report['models_same_bytes'], 1)
        self.assertEqual(report['textures'], 3)
        self.assertEqual(report['different'], {})
        self.tool('extract', self.game, self.dir / 'raw', '--png')
        for name, raw in self.before.items():
            self.assertEqual((self.dir / 'raw' / name).read_bytes(), raw)

    def test_exit_codes(self):
        kept = os.environ.pop('SFPIPE_PREVIEW', None)
        if kept:
            self.addCleanup(os.environ.__setitem__, 'SFPIPE_PREVIEW', kept)
        bad = self.dir / 'BAD.DDD'
        bad.write_bytes(self.before['WORM.DDD'][:50])
        for words, code in (
                (('export', self.game, self.dir / 'o', 'NOTHING'),
                 'E_MISSING'),
                (('export', self.game, self.game, 'WORM'), 'E_PROTECTED'),
                (('extract', self.game, self.game / 'x'), 'E_PROTECTED'),
                (('verify', bad), 'E_TRUNCATED'),
                (('verify', self.dir / 'none'), 'E_MISSING'),
                (('import', self.dir / 'none.glb'), 'E_MISSING'),
                (('stage', 'status', self.dir), 'E_MANIFEST'),
                (('preview', 'WORM', self.dir / 'p', '--source', self.game),
                 'E_TOOL')):
            status, _, err = self.run_tool(*words)
            self.assertEqual((status, err.split(']')[0][1:]), (2, code), err)

    def test_every_code_is_listed(self):
        import re
        here = Path(sfassets.__file__).parent
        used = set()
        self.assertTrue(all(CODES.values()))
        for path in (*here.glob('sfpipe/*.py'), here / 'sfassets.py'):
            used |= set(re.findall(r"'(E_[A-Z]+)'", path.read_text()))
        self.assertEqual(used - set(CODES), set())


if __name__ == '__main__':
    unittest.main()
