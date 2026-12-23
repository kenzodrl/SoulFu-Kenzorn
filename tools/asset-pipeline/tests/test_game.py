"""Checks with the real game. Skipped unless these are set:

  SFPIPE_GAME      datafile.sdf or datadir of a test build
  SFPIPE_ORIGINAL  the same for the game without Kenzorn (optional)
  SFPIPE_PREVIEW   sfpreview made by native/build.py (engine checks)

Checks that need Blender are skipped when it is not installed.
"""
import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from .fixtures import Glb
import sfassets
from sfpipe import (assembly, blender, character_glb, ddd, flow, glb_export,
                    glb_import, gltf, inventory, native, preview, rig, sdf,
                    staging, textures)

GAME, ORIGINAL, PREVIEW = (os.environ.get(f'SFPIPE_{k}') for k in (
    'GAME', 'ORIGINAL', 'PREVIEW'))
JOBS = os.cpu_count() or 2
HAS_BLENDER = shutil.which(os.environ.get('SFPIPE_BLENDER', 'blender'))
# Originals and the Kenzorn models made from them. A bat flies in "jump".
CREATURES = '''WUFFANIM TRANCH BATANIM DRAGON KZDWOLF KZDSPID KZDBEAR KZDBAT
KZDDRACO'''.split()
CLIPS = ('walk', 'bash_left', 'bash_right', 'jump', 'jump_end')
# Long Bow, sword, throwing axe, Wildwood Bow, spear and a gnome vehicle.
RIGID = 'LBOW SWORD HATCHET KZWILDBW KZSPEAR TANKE'.split()


@unittest.skipUnless(GAME, 'SFPIPE_GAME is not set')
class Game(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = sdf.open_source(GAME)
        cls.world = assembly.open_world(cls.source)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

    def model(self, name):
        return ddd.decode(self.source.read(f'{name}.DDD'), name)

    # ---- A and the whole round trip
    def test_every_asset_comes_back(self):
        for path in filter(None, (GAME, ORIGINAL)):
            report = flow.verify_round_trip(sdf.open_source(path), (), JOBS)
            self.assertEqual(report['different'], {})
            self.assertGreater(report['models'], 250)
            self.assertEqual(report['models_same_bytes'], report['models'])
            self.assertEqual(report['rooms'], 146)
            self.assertEqual(report['rooms_same_bytes'], 146)
            self.assertLess(report['jpeg_encoded_again']
                            ['largest_mean_error'], textures.JPEG_MEAN_ERROR)

    def test_inventory(self):
        a, b = (inventory.build(self.source) for _ in range(2))
        self.assertEqual(json.dumps(a), json.dumps(b))
        self.assertEqual(len(a['assets']), len(self.source.names()))
        by_name = {x['name']: x for x in a['assets']}
        self.assertIn('LONG BOW', by_name['LBOW.DDD']['friendly'])
        self.assertIn('=ILBOW.PCX', by_name)
        self.assertGreater(len(by_name['WOODSHIN.JPG']['used_by']), 5)
        self.assertFalse([x['name'] for x in a['assets'] if 'problem' in x])
        for words, name in ((['wildwood'], 'KZWILDBW.DDD'),
                            (['=GONNE'], '=GONNE.PCX')):
            self.assertIn(name, [x['name'] for x in inventory.search(a,
                                                                     words)])

    # ---- C and D: real edits, for weapons, vehicle and creatures
    def edit(self, name, change, **options):
        glb_export.export(self.source, f'{name}.DDD', self.dir / name)
        path = self.dir / name / f'{name}.glb'
        g = Glb(path)
        change(g)
        g.save()
        _, raw, report, _ = flow.import_file(
            path, glb_import.Options(**options))
        return ddd.decode(raw, name), report['difference']

    def test_moved_vertices_of_rigid_models(self):
        def move(g):
            for m in g.doc['meshes']:
                for p in m['primitives']:
                    at = g.array(p['attributes']['POSITION'])
                    at[:, 1] += 0.05 * (at[:, 0] > 0)
        for name in RIGID:
            if f'{name}.DDD' not in self.source:
                continue
            with self.subTest(name):
                old = self.model(name)
                new, difference = self.edit(name, move)
                self.assertTrue(difference['shapes'])
                self.assertEqual(difference['clips'], [])
                for s, t in zip(old.shapes, new.shapes):
                    self.assertEqual(s.triangles, t.triangles)
                    self.assertTrue(np.array_equal(s.joint_sizes,
                                                   t.joint_sizes))
                for f, g in zip(old.frames, new.frames):
                    self.assertTrue(np.array_equal(f.joints, g.joints))

    def test_changed_clip_of_creatures(self):
        for name in CREATURES:
            if f'{name}.DDD' not in self.source:
                continue
            old = self.model(name)
            labels = [f'a{r:03}_{ddd.action_name(a)}'
                      for r, (a, _, _) in enumerate(old.runs())
                      if ddd.action_name(a) in CLIPS]

            def raise_all(g):
                for shape in range(len(old.shapes)):
                    roots = [b for b, p in enumerate(rig.parents(
                        old.shapes[shape])) if p is None]
                    for b in roots:
                        for label in labels:
                            g.track(label, f's{shape}.b{b:02} ',
                                    'translation')[:, 1] += 0.3
            with self.subTest(name):
                new, difference = self.edit(name, raise_all)
                self.assertGreater(len(labels), 1 if name != 'BATANIM' else 0)
                self.assertEqual([c['clip'] for c in difference['clips']],
                                 labels)
                self.assertEqual(difference['shapes'], [])
                for c in difference['clips']:
                    self.assertAlmostEqual(c['largest_joint_move'], 0.3, 2)
                self.assertEqual([f.events for f in new.frames],
                                 [f.events for f in old.frames])

    # ---- through Blender
    @unittest.skipUnless(HAS_BLENDER, 'Blender is not installed')
    def test_blender(self):
        edit = self.dir / 'edit.py'
        edit.write_text('import bpy\n'
                        'for m in bpy.data.meshes:\n'
                        '    if len(m.uv_layers):\n'
                        '        for v in m.vertices:\n'
                        '            v.co.z += 0.04 * (v.co.x > 0)\n')
        for name in ('LBOW', 'TRANCH', 'KZWILDBW'):
            if f'{name}.DDD' not in self.source:
                continue
            with self.subTest(name):
                flow.export(self.source, self.dir, [name], blend=True)
                path = self.dir / name / f'{name}.blend'
                _, _, report, _ = flow.import_file(path)
                self.assertTrue(report['difference']['same'])
                blender.bridge('run', path, edit)
                _, _, report, _ = flow.import_file(path)
                d = report['difference']
                self.assertTrue(d['shapes'])
                self.assertEqual(d['clips'], [])

    @unittest.skipUnless(HAS_BLENDER, 'Blender is not installed')
    def test_foreign_mesh(self):
        flow.export(self.source, self.dir, ['SWORD'], obj=True)
        files, report = flow.convert_file(
            self.source, self.dir / 'SWORD' / 'SWORD.obj', 'LBOW', 'KZTEST',
            60, turn=(0, 0, 0))
        self.assertEqual(files[-1][0], 'KZTEST.DDD')
        self.assertLessEqual(report['triangles'][1], 60)
        ddd.check(ddd.decode(files[-1][1]))

    # ---- E: what the scripts put together, against the engine
    LOOKS = [('CPLAYER', {'class_': 0, 'eqright': 152, 'eqleft': 48}),
             ('CPLAYER', {'class_': 4, 'eqleft': 60}),
             ('CPLAYER', {'class_': 3, 'eqright': 8}),
             ('CPLAYER', {'class_': 8, 'eqleft': 134}),
             ('CPLAYER', {'class_': 8, 'byte_218': 1}),
             ('CWUFF', {}), ('CDRAGON', {}), ('CTRANCH', {}), ('CBAT', {})]

    @unittest.skipUnless(PREVIEW, 'SFPIPE_PREVIEW is not set')
    def test_characters_look_like_the_engine(self):
        """Vertices of the assembled GLB against those the game draws."""
        orders, work = [], []
        for n, (script, values) in enumerate(self.LOOKS):
            if values.get('class_', 0) >= 8 and \
                    'CLASS_DRUID' not in self.world.defines:
                continue
            values = {'team': 2, **values}
            found = assembly.character(self.world, script, **values)
            made = character_glb.export(self.source, found, self.dir,
                                        f'look{n}')
            orders += native.scene_of_script(self.world, script, **values)
            for i, clip in enumerate(made['clips'][1:4], 1):
                k, dump = clip['frames'] // 2, self.dir / f'dump{len(work)}'
                orders += [native.frame_order((clip['start'] + k, 1, 1, 0,
                                               0)), f'dump {dump}']
                work.append((n, i, k, dump))
        native.run(PREVIEW, self.source.path, orders)
        for n, i, k, dump in work:
            got = skinned(self.dir / f'look{n}.glb', i, k)
            shown = {p['part']: p['vertices'] for p in native.read_dump(dump)
                     if len(p['vertices'])}
            self.assertEqual(set(got), set(shown), self.LOOKS[n])
            for part, points in got.items():
                engine = rig.to_gltf(shown[part])
                gap = np.linalg.norm(points[:, None] - engine[None], axis=2)
                self.assertLess(gap.min(axis=1).max(), 0.1,
                                (self.LOOKS[n], part, i))

    # ---- G: edited assets in the engine
    @unittest.skipUnless(PREVIEW, 'SFPIPE_PREVIEW is not set')
    def test_edits_reach_the_engine(self):
        """One texture, one weapon and one animated creature."""
        stage = staging.new(self.dir / 'stage', self.source)
        paint = 'DYELLOW.PCX'          # the body of this creature
        flow.export(self.source, self.dir, [paint, 'LBOW', 'TRANCH'])
        old = textures.decode(self.source.read(paint), paint)
        rgba = textures.edit_view(old)
        rgba[..., :3] = rgba[..., [2, 1, 0]]
        raw, _ = textures.import_rgba(rgba, paint, old)
        stage.apply(paint, raw)
        for name, change in (('LBOW', self._taller), ('TRANCH', self._hop)):
            path = self.dir / name / f'{name}.glb'
            g = Glb(path)
            change(g)
            g.save()
            stage.apply(f'{name}.DDD', flow.import_file(path)[1])
        archive = stage.package()
        self.assertEqual(stage.verify(), [])
        model = self.model('TRANCH')
        frame = preview.motion_frames(model, 'walk')[1][2]
        shots = {}
        for label, path in (('old', self.source.path), ('new', archive)):
            orders = native.scene_of_script(self.world, 'CTRANCH') + [
                native.frame_order((frame, 0, 0, 0, 0)),
                f'dump {self.dir / label}.creature', 'measure',
                'aim 35 15 1', f'shot {self.dir / label}.creature']
            orders += native.scene_of_pieces([{
                'part': 'base', 'model': 'LBOW.DDD', 'colour': 0xFFFFFF,
                'textures': ['WOODSHIN.JPG'] * 4}]) + [
                    f'dump {self.dir / label}.weapon']
            native.run(PREVIEW, path, orders)
            shots[label] = [native.read_dump(
                f'{self.dir / label}.{what}')[0]['vertices']
                for what in ('creature', 'weapon')]
            shots[label].append(np.asarray(native.picture(
                f'{self.dir / label}.creature')).astype(int))
        lift = shots['new'][0] - shots['old'][0]
        self.assertTrue(np.allclose(lift[:, 2], 0.5, atol=0.01))
        self.assertTrue(np.allclose(lift[:, :2], 0, atol=0.01))
        self.assertAlmostEqual(shots['new'][1][:, 2].max()
                               - shots['old'][1][:, 2].max(), 0.2, 2)
        self.assertGreater(np.abs(shots['new'][2] - shots['old'][2]).max(), 60)

    def test_preview_command(self):
        """From an archive, from plain folders and from a test tree."""
        for label in ('one', 'two'):
            (self.dir / label).mkdir()
            for name in self.source.names():
                (self.dir / label / name).write_bytes(self.source.read(name))
        paint = textures.decode(self.source.read('DYELLOW.PCX'),
                                'DYELLOW.PCX')
        rgba = textures.edit_view(paint)
        rgba[..., :3] = rgba[..., [2, 1, 0]]
        raw, _ = textures.import_rgba(rgba, 'DYELLOW.PCX', paint)
        (self.dir / 'two' / 'DYELLOW.PCX').write_bytes(raw)
        tree = staging.new(self.dir / 'tree', self.source)
        tree.apply('DYELLOW.PCX', raw)
        seen = []
        for after, before in (('two', self.dir / 'one'),
                              ('tree', self.source.path)):
            out = self.dir / f'pictures-{after}'
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(sfassets.main([
                    'preview', 'CTRANCH', str(out), '--source',
                    str(self.dir / after), '--before', str(before),
                    '--program', PREVIEW]), 0)
            seen.append([np.asarray(Image.open(
                out / f'CTRANCH-{when}-3-4.png').convert('RGB')).astype(int)
                for when in ('before', 'after')])
            self.assertEqual(list(out.glob('*.sdf')), [])
        self.assertTrue(np.array_equal(seen[0][0], seen[1][0]))
        self.assertTrue(np.array_equal(seen[0][1], seen[1][1]))
        self.assertGreater(np.abs(seen[0][0] - seen[0][1]).max(), 60)

    def test_gallery_command(self):
        """The same pictures from an archive and from a plain folder."""
        plain = self.dir / 'plain'
        plain.mkdir()
        for name in self.source.names():
            (plain / name).write_bytes(self.source.read(name))
        shots = []
        for source in (self.source.path, plain):
            out = self.dir / f'gallery-{len(shots)}'
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(sfassets.main([
                    'gallery', str(source), str(out), '--only', 'LBOW',
                    '--jobs', '2', '--program', PREVIEW]), 0)
            self.assertIn('LONG BOW', (out / 'data.js').read_text())
            shots.append({p.name: np.asarray(Image.open(p)).tobytes()
                          for p in (out / 'img').glob('*.png')})
        self.assertEqual(len(shots[0]), 8)
        self.assertEqual(shots[0], shots[1])

    @staticmethod
    def _taller(g):
        for m in g.doc['meshes']:
            tops = [g.array(p['attributes']['POSITION']) for p in
                    m['primitives']]
            top = max(t[:, 1].max() for t in tops)
            for t in tops:
                t[t[:, 1] > top - 0.05, 1] += 0.2

    def _hop(self, g):
        shape = self.model('TRANCH').shapes[0]
        for b, p in enumerate(rig.parents(shape)):
            if p is None:
                g.track('walk', f's0.b{b:02} ', 'translation')[:, 1] += 0.5


def skinned(path, clip, k):
    """Points of every part of a GLB at one key, by the rules of glTF."""
    g = gltf.Reader(path)
    nodes = g.group('nodes')
    rest = {'translation': [0, 0, 0], 'rotation': [0, 0, 0, 1],
            'scale': [1, 1, 1]}
    pose = [{p: np.array(n.get(p, d), float) for p, d in rest.items()}
            for n in nodes]
    a = g.group('animations')[clip]
    for c in a['channels']:
        values = g.accessor(a['samplers'][c['sampler']]['output'])
        pose[c['target']['node']][c['target']['path']] = \
            values[k].astype(float)
    world, todo = {}, [(n, np.eye(4)) for n in g.doc['scenes'][0]['nodes']]
    while todo:
        n, above = todo.pop()
        world[n] = above @ rig.compose(*(pose[n][p] for p in rest))
        todo += [(c, world[n]) for c in nodes[n].get('children', ())]
    out = {}
    for n, node in enumerate(nodes):
        if 'mesh' not in node:
            continue
        points = []
        for p in g.group('meshes')[node['mesh']]['primitives']:
            at = g.accessor(p['attributes']['POSITION']).astype(float)
            at = np.c_[at, np.ones(len(at))]
            if 'skin' not in node:
                points.append((at @ world[n].T)[:, :3])
                continue
            skin = g.group('skins')[node['skin']]
            back = np.swapaxes(g.accessor(
                skin['inverseBindMatrices']).reshape(-1, 4, 4), 1, 2)
            k_ = np.stack([world[j] @ m for j, m in zip(skin['joints'],
                                                        back)])
            joints = g.accessor(p['attributes']['JOINTS_0']).astype(int)
            weight = g.accessor(p['attributes']['WEIGHTS_0'])
            points.append(np.einsum('nk,nkij,nj->ni', weight, k_[joints],
                                    at)[:, :3])
        out[node['extras']['sf_part']] = np.concatenate(points)
    return out


if __name__ == '__main__':
    unittest.main()
