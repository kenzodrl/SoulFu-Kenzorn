"""Native models, GLB export and import, with invented models."""
import copy
import json
import random
import tempfile
import unittest
from pathlib import Path

import numpy as np

from .fixtures import Glb, folder, worm
from sfpipe import convert, ddd, glb_export, glb_import, gltf, rig, sdf
from sfpipe.errors import AssetError
from sfpipe.glb_import import Options


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.source = sdf.open_source(folder(self.dir / 'game'))
        glb_export.export(self.source, 'WORM.DDD', self.dir / 'out')
        self.glb = self.dir / 'out' / 'WORM.glb'

    def refused(self, code, call, *words, **named):
        with self.assertRaises(AssetError) as caught:
            call(*words, **named)
        self.assertEqual(caught.exception.code, code, caught.exception)

    def back(self, **options):
        name, raw, report = glb_import.import_glb(self.glb, Options(**options))
        return ddd.decode(raw, name), report


class Native(Case):
    def test_same_bytes(self):
        raw = ddd.encode(worm())
        self.assertEqual(ddd.encode(ddd.decode(raw)), raw)
        ddd.check(ddd.decode(raw))

    def test_every_cut_is_refused(self):
        raw = ddd.encode(worm())
        for size in range(0, len(raw), 7):
            self.refused('E_TRUNCATED', ddd.decode, raw[:size])
        self.refused('E_TRAILING', ddd.decode, raw + b'x')

    def test_noise_never_crashes(self):
        raw, dice = ddd.encode(worm()), random.Random(52)
        for _ in range(400):
            bad = bytearray(raw)
            for _ in range(dice.choice((1, 3, 20))):
                bad[dice.randrange(len(bad))] = dice.randrange(256)
            try:
                ddd.check(ddd.decode(bytes(bad)))
            except AssetError:
                pass

    def test_faults(self):
        def broken(change):
            m = worm()
            change(m)
            return m
        s = lambda m: m.shapes[0]

        def put(target, at, value):
            target[at] = value
        for code, change in (
                ('E_INDEX', lambda m: put(s(m).layers[0].tris, (0, 0, 0), 20)),
                ('E_INDEX', lambda m: put(s(m).layers[2].tris, (0, 0, 1), 999)),
                ('E_JOINT', lambda m: put(s(m).bone_joints, (0, 1), 5)),
                ('E_JOINT', lambda m: put(s(m).binds, (0, 0), 3)),
                ('E_DEGENERATE', lambda m: put(
                    s(m).layers[0].tris, (0, 1), s(m).layers[0].tris[0, 0])),
                ('E_INDEX', lambda m: setattr(m.frames[0], 'base', 2)),
                ('E_ANIM', lambda m: setattr(m.frames[0], 'action', 200)),
                ('E_RIG', lambda m: setattr(m.frames[0], 'joints',
                                            m.frames[0].joints[:4])),
                ('E_JOINT', lambda m: put(m.frames[0].joints, 1,
                                          m.frames[0].joints[0])),
                ('E_RANGE', lambda m: setattr(m, 'scale', 70000)),
                ('E_LIMIT', lambda m: m.shapes.clear()),
                ('E_LIMIT', lambda m: m.frames.extend(m.frames * 6000))):
            with self.subTest(code=code):
                self.refused(code, ddd.check, broken(change))


class RoundTrip(Case):
    def test_no_edit(self):
        _, raw, report = glb_import.import_glb(self.glb)
        self.assertEqual(raw, self.source.read('WORM.DDD'))
        self.assertTrue(report['same_bytes'] and report['difference']['same'])

    def test_export_again_is_the_same_file(self):
        glb_export.export(self.source, 'WORM.DDD', self.dir / 'two')
        for path in sorted((self.dir / 'out').iterdir()):
            self.assertEqual(path.read_bytes(),
                             (self.dir / 'two' / path.name).read_bytes(), path)

    def test_pose_in_the_glb_is_the_pose_of_the_engine(self):
        """Skin the GLB as the glTF text says and compare with render.c."""
        m, scene = worm(), glb_import._Scene(gltf.Reader(self.glb))
        binds, clip = rig.bind_frames(m), None
        for n, (_, start, count) in enumerate(m.runs()):
            clip = glb_import._Clip(scene.glb, scene.glb.doc['animations'][n])
            world = scene.world(clip.at(np.arange(count) / rig.FPS), count)
            for i in range(count):
                f = m.frames[start + i]
                p = Glb(self.glb).mesh(f.base)
                a = {k: scene.glb.accessor(v) for k, v in
                     p['attributes'].items()}
                joints = scene.glb.group('skins')[f.base]['joints']
                k = np.stack([world[j][i] @ scene.inverse[j] for j in joints])
                spot = np.c_[a['POSITION'], np.ones(len(a['POSITION']))]
                got = sum(a['WEIGHTS_0'][:, w:w + 1] * np.einsum(
                    'nij,nj->ni', k[a['JOINTS_0'][:, w].astype(int)], spot)
                    [:, :3] for w in range(4))
                want = rig.to_gltf(rig.pose(m.shapes[f.base], m.frames[
                    binds[f.base]], f) * m.unit)[a['_NATIVE_V'].astype(int)]
                self.assertLess(np.abs(got - want).max(), 1e-3)


class Missing(Case):
    def test_missing_texture(self):
        """The model is still exported, and the report names the hole."""
        sets = [{'textures': ['SKIN.JPG', 'GONE.PCX', None, None],
                 'colour': 0xFFFFFF}]
        report = glb_export.export(self.source, 'WORM.DDD', self.dir / 'm',
                                   sets)
        self.assertEqual(report['textures'], ['SKIN.JPG'])
        self.assertEqual(report['missing_textures'], ['GONE.PCX'])
        self.refused('E_MISSING', self.source.read, 'GONE.PCX')
        self.refused('E_MISSING', glb_export.export, self.source,
                     'WORM.DDD', self.dir / 'm', sets, 4)


class Edits(Case):
    def test_moved_vertices(self):
        g = Glb(self.glb)
        at = g.array(g.mesh(0)['attributes']['POSITION'])
        top = at[:, 1] > at[:, 1].max() - 0.01
        at[top, 1] += 0.5
        g.save()
        m, report = self.back()
        old = worm()
        moved = old.shapes[0].verts[:, 2] == 12000
        gap = (m.shapes[0].verts - old.shapes[0].verts) * m.unit
        # The same vertices in the layer that was not touched keep their
        # place, only layer 0 reaches the top ring here.
        self.assertTrue(np.allclose(gap[moved], [0, 0, 0.5], atol=2e-4))
        self.assertFalse(gap[~moved].any())
        d = report['difference']
        self.assertEqual([s['shape'] for s in d['shapes']], [0])
        self.assertEqual(d['clips'], [])
        for f, g_ in zip(old.frames, m.frames):
            self.assertTrue(np.array_equal(f.joints, g_.joints))

    def test_new_triangle_and_uv(self):
        g = Glb(self.glb)
        p = g.mesh(0)
        faces = g.array(p['indices'])
        faces[3:6] = faces[0:3][[1, 0, 2]]      # the other side of a face
        g.array(p['attributes']['TEXCOORD_0'])[0] += 0.25
        g.save()
        m, report = self.back()
        shape = report['difference']['shapes'][0]
        self.assertEqual(shape['layer_0_surface'], 'changed')
        self.assertEqual(m.shapes[0].triangles, worm().shapes[0].triangles)

    def test_changed_animation(self):
        g = Glb(self.glb)
        g.track('walk', 's0.b00', 'translation')[:, 1] += 0.25
        g.save()
        m, report = self.back()
        self.assertEqual([c['clip'] for c in report['difference']['clips']],
                         ['a001_walk'])
        old = worm()
        for i in range(4, 12):
            gap = (m.frames[i].joints - old.frames[i].joints) * m.unit
            self.assertTrue(np.allclose(gap[:4], [0, 0, 0.25], atol=2e-4))
            self.assertEqual(m.frames[i].events, old.frames[i].events)

    def test_missing_clip(self):
        g = Glb(self.glb)
        g.doc['animations'] = [a for a in g.doc['animations']
                               if 'walk' not in a['name']]
        g.save()
        self.refused('E_ANIM', self.back)
        m, report = self.back(keep_missing=True)
        self.assertTrue(report['same_bytes'])

    def _stretch(self, word):
        g = Glb(self.glb)
        done = set()
        for c in g.clip(word)['samplers']:
            if c['input'] not in done:
                g.array(c['input'])[:] *= 2
                done.add(c['input'])
        g.save()

    def test_new_length(self):
        self._stretch('walk')
        self.refused('E_ANIM', self.back)
        m, report = self.back(new_length=True)
        runs = m.runs()
        self.assertEqual([r[2] for r in runs], [4, 15, 5])
        steps = [f.events & 1 for f in m.frames[4:19]]
        self.assertEqual(sum(steps), 1)         # the footstep is still there

    def test_new_clip(self):
        g = Glb(self.glb)
        clip = copy.deepcopy(g.clip('walk'))
        clip['name'] = 'special_3'
        clip.pop('extras')
        g.doc['animations'].append(clip)
        g.save()
        self.refused('E_ANIM', self.back)
        m, _ = self.back(add_clips=True)
        self.assertEqual(ddd.action_name(m.runs()[-1][0]), 'special_3')
        self.assertEqual(m.runs()[-1][2], 8)

    def test_unknown_clip_name(self):
        g = Glb(self.glb)
        clip = copy.deepcopy(g.clip('walk'))
        clip['name'] = 'dancing'
        clip.pop('extras')
        g.doc['animations'].append(clip)
        g.save()
        self.refused('E_ANIM', self.back, add_clips=True)

    def test_bind_pose(self):
        g = Glb(self.glb)
        g.track('stand', 's0.b00', 'translation')[:, 1] += 1.0
        g.save()
        self.refused('E_RIG', self.back)
        m, report = self.back(rebind=True)
        old = worm()
        # The skin followed, so that other clips look the same as before.
        for i in (6, 9):
            a = rig.pose(old.shapes[0], old.frames[0], old.frames[i])
            b = rig.pose(m.shapes[0], m.frames[0], m.frames[i])
            self.assertLess(np.abs(a - b).max(), 3)

    def test_torn_skeleton(self):
        g = Glb(self.glb)
        g.track('walk', 's0.b02', 'translation')[:, 0] += 2.0
        g.save()
        self.refused('E_RIG', self.back)

    def test_rescale(self):
        g = Glb(self.glb)
        at = g.array(g.mesh(0)['attributes']['POSITION'])
        at[at[:, 1] > at[:, 1].max() - 0.01, 1] = 9.0
        g.save()
        self.refused('E_RANGE', self.back)
        m, report = self.back(rescale=True)
        self.assertGreater(m.scale, 5)
        self.assertAlmostEqual(m.shapes[0].verts[:, 2].max() * m.unit, 9.0, 2)
        old = worm()
        gap = old.frames[7].joints * old.unit - m.frames[7].joints * m.unit
        self.assertLess(np.abs(gap).max(), 1e-3)

    def test_three_bones(self):
        g = Glb(self.glb)
        a = g.mesh(0)['attributes']
        g.array(a['JOINTS_0'])[0, :3] = [0, 1, 2]
        g.array(a['WEIGHTS_0'])[0] = [0.5, 0.3, 0.2, 0]
        g.save()
        self.refused('E_WEIGHT', self.back)
        m, _ = self.back(reduce_weights=True)
        shape = m.shapes[0]
        row = next(i for i in range(len(shape.verts))
                   if shape.binds[i].tolist() == [0, 1])
        self.assertAlmostEqual(rig.weights_of(shape)[row, 0], 0.625, 1)

    def test_material_setup(self):
        g = Glb(self.glb)
        for m in g.doc['materials']:
            if m['extras']['sf_layer'] == 2:
                m['extras']['sf_alpha'] = 77
        g.save()
        m, _ = self.back()
        self.assertEqual({s.layers[2].alpha for s in m.shapes}, {77})


class Refused(Case):
    def edit(self, change):
        g = Glb(self.glb)
        change(g)
        g.save()

    def test_faults(self):
        original = self.glb.read_bytes()
        first = lambda g: g.mesh(0)['attributes']

        def put(array, at, value):
            array[at] = value
        for code, change in (
                ('E_INDEX', lambda g: put(g.array(g.mesh(0)['indices']), 0,
                                          60000)),
                ('E_RANGE', lambda g: put(g.array(first(g)['POSITION']), 0,
                                          1000)),
                ('E_RANGE', lambda g: put(g.array(first(g)['POSITION']), 0,
                                          float('nan'))),
                ('E_RANGE', lambda g: put(g.array(first(g)['TEXCOORD_0']), 0,
                                          500)),
                ('E_JOINT', lambda g: put(g.array(first(g)['JOINTS_0']),
                                          (0, 0), 99)),
                ('E_JOINT', lambda g: put(g.array(first(g)['JOINTS_0']),
                                          (0, 0), 6)),
                ('E_WEIGHT', lambda g: put(g.array(first(g)['WEIGHTS_0']), 0,
                                           0)),
                ('E_WEIGHT', lambda g: first(g).pop('WEIGHTS_0')),
                ('E_GLB', lambda g: g.doc['materials'][0].update(
                    name='paint', extras={})),
                ('E_GLB', lambda g: g.mesh(0).pop('material')),
                ('E_GLB', lambda g: g.doc['nodes'][0].update(
                    children=[4000])),
                ('E_GLB', lambda g: g.doc['nodes'][1].update(children=[0])),
                ('E_UNSUPPORTED', lambda g: g.mesh(0).update(mode=1)),
                ('E_UNSUPPORTED', lambda g: g.doc.update(
                    extensionsRequired=['KHR_draco_mesh_compression'])),
                ('E_JOINT', lambda g: [n.update(name='x') for n in
                                     g.doc['nodes'] if '.b01' in n['name']]),
        ):
            self.glb.write_bytes(original)
            self.edit(change)
            with self.subTest(code=code):
                self.refused(code, self.back)

    def test_files(self):
        raw = self.glb.read_bytes()
        self.glb.write_bytes(raw[:-9])
        self.refused('E_TRUNCATED', self.back)
        self.glb.write_bytes(b'not a model')
        self.refused('E_GLB', self.back)
        self.glb.write_bytes(raw)
        side = self.glb.with_name('WORM.model.json')
        text = side.read_text()
        data = json.loads(text)
        for bad in ('{', '[]', '{}', json.dumps({**data, 'version': 99}),
                    json.dumps({k: v for k, v in data.items()
                                if k != 'native_sha256'})):
            side.write_text(bad)
            self.refused('E_SIDECAR', self.back)
        side.write_text(text)
        kept = self.glb.with_name('WORM.native.DDD')
        kept.write_bytes(kept.read_bytes()[:-1] + b'x')
        self.refused('E_SIDECAR', self.back)
        kept.unlink()
        self.refused('E_SIDECAR', self.back)

    def test_noise_never_crashes(self):
        """Random damage in the JSON part ends in a clear refusal or loads."""
        g, dice = Glb(self.glb), random.Random(52)
        text = json.dumps(g.doc)
        values = (None, -1, 10 ** 6, 'x', [], {}, 1.5, True)
        for _ in range(250):
            doc = json.loads(text)
            spot = doc
            while True:             # walk down to a random leaf
                key = dice.choice(list(spot) if isinstance(spot, dict)
                                  else range(len(spot)))
                if isinstance(spot[key], (dict, list)) and spot[key] and \
                        dice.random() < 0.85:
                    spot = spot[key]
                    continue
                break
            if dice.random() < 0.3:
                del spot[key]
            else:
                spot[key] = dice.choice(values)
            g.doc = doc
            g.save()
            try:
                self.back()
            except AssetError:
                pass


class Foreign(Case):
    def plain(self, change=None):
        w = gltf.Writer('test')
        s = worm().shapes[0]
        points = rig.to_gltf(s.verts * 0.001).astype(np.float32)
        faces = s.layers[0].tris[..., 0][:, [0, 2, 1]].astype(np.uint16)
        w.add('materials', {'name': 'paint', 'pbrMetallicRoughness': {
            'baseColorFactor': [0.8, 0.1, 0.1, 1]}})
        w.add('meshes', {'primitives': [{
            'attributes': {'POSITION': w.accessor(
                points, 'VEC3', gltf.VERTICES, True)},
            'indices': w.accessor(faces.reshape(-1), 'SCALAR', gltf.INDICES),
            'material': 0}]})
        w.add('nodes', {'mesh': 0})
        w.doc['scenes'], w.doc['scene'] = [{'nodes': [0]}], 0
        path = self.dir / 'foreign.glb'
        w.save(path)
        return path

    def test_becomes_a_native_model(self):
        made, files, report = convert.convert(self.plain(), worm(),
                                              'NEWWORM.DDD')
        ddd.check(ddd.decode(ddd.encode(made)))
        self.assertEqual(len(made.frames), len(worm().frames))
        self.assertGreater(made.shapes[0].triangles, 20)
        self.assertEqual(len(files), 1)

    def test_limits(self):
        self.refused('E_LIMIT', convert.convert, self.plain(), worm(),
                     'NEWWORM.DDD', max_triangles=5)


if __name__ == '__main__':
    unittest.main()
