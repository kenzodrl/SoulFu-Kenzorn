"""Runs inside Blender, without a window:

  blender -b --factory-startup --python bridge.py -- open  MODEL.glb MODEL.blend
  blender -b --factory-startup --python bridge.py -- save  MODEL.blend MODEL.glb
  blender -b --factory-startup --python bridge.py -- mesh  ANY.obj MESH.glb 2000
  blender -b --factory-startup --python bridge.py -- run   MODEL.blend EDIT.py
  blender -b --factory-startup --python bridge.py -- render MODEL.blend OUT 40 1

`open` keeps names, clips and native numbers so that `save` gives a GLB that
the importer accepts. `mesh` turns a foreign file into a plain GLB with at most
that many triangles. `run` carries out an edit script and saves the scene.
`render` takes pictures that show the edit file, not the look of the game.
Only Blender's own add-ons are used.
"""
import math
import os
import sys

import addon_utils
import bpy

FPS = 125                       # two Blender frames for each native frame


def known(operator, wanted):
    """Keyword arguments that this version of the add-on really has."""
    names = set(operator.get_rna_type().properties.keys())
    return {k: v for k, v in wanted.items() if k in names}


def open_glb(source, target):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable('io_scene_gltf2')
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = FPS, 1.0
    operator = bpy.ops.import_scene.gltf
    operator(filepath=source, **known(operator, {
        'merge_vertices': False, 'bone_heuristic': 'BLENDER',
        'guess_original_bind_pose': False, 'import_pack_images': True}))
    # The clips end where their own last key is.
    ends = [a.frame_range[1] for a in bpy.data.actions]
    scene.frame_start, scene.frame_end = 0, int(max(ends or [0]))
    bpy.ops.wm.save_as_mainfile(filepath=target, compress=True)


def save_glb(source, target):
    bpy.ops.wm.open_mainfile(filepath=source)
    addon_utils.enable('io_scene_gltf2')
    scene = bpy.context.scene
    if scene.render.fps != FPS or scene.render.fps_base != 1.0:
        raise SystemExit(f'E_ANIM: the scene must stay at {FPS} fps')
    for o in scene.objects:
        if o.mode != 'OBJECT':
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.mode_set(mode='OBJECT')
        # An action being edited sits outside the tracks and would be lost.
        data = o.animation_data
        if data and data.action:
            used = {s.action for t in data.nla_tracks for s in t.strips}
            if data.action not in used:
                track = data.nla_tracks.new()
                track.name = data.action.name
                track.strips.new(data.action.name,
                                 int(data.action.frame_range[0]), data.action)
            data.action = None
        if data:
            data.use_tweak_mode = False
    # A room has no skeleton, so modifiers can be carried out for it.
    rigged = any(o.type == 'ARMATURE' for o in scene.objects)
    operator = bpy.ops.export_scene.gltf
    operator(filepath=target, **known(operator, {
        'export_format': 'GLB', 'export_extras': True,
        'export_attributes': True, 'export_normals': True,
        'export_animation_mode': 'NLA_TRACKS', 'export_animations': True,
        'export_force_sampling': True, 'export_frame_step': 1,
        'export_optimize_animation_size': False,
        'export_rest_position_armature': True, 'export_def_bones': False,
        'export_all_influences': True, 'export_apply': not rigged,
        'export_skins': True, 'export_image_format': 'AUTO',
        'export_yup': True, 'export_cameras': False,
        'export_lights': False}))


def plain_mesh(source, target, limit='0'):
    """Any mesh that Blender reads, joined, in triangles and simplified."""
    kind = source.rsplit('.', 1)[-1].lower()
    if kind == 'blend':
        bpy.ops.wm.open_mainfile(filepath=source, use_scripts=False)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable('io_scene_gltf2')
    if kind in ('glb', 'gltf'):
        bpy.ops.import_scene.gltf(filepath=source)
    elif kind == 'obj':
        bpy.ops.wm.obj_import(filepath=source)
    elif kind == 'stl':
        bpy.ops.wm.stl_import(filepath=source) if hasattr(
            bpy.ops.wm, 'stl_import') else bpy.ops.import_mesh.stl(
                filepath=source)
    elif kind == 'fbx':
        addon_utils.enable('io_scene_fbx')
        bpy.ops.import_scene.fbx(filepath=source)
    elif kind != 'blend':
        raise SystemExit(f'E_UNSUPPORTED: .{kind}')
    view = bpy.context.view_layer
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH'
              and not o.hide_render]
    if not meshes:
        raise SystemExit('E_GLB: no mesh in the file')

    def count():
        view.update()
        graph = bpy.context.evaluated_depsgraph_get()
        total = 0
        for o in meshes:
            data = o.evaluated_get(graph).to_mesh()
            data.calc_loop_triangles()
            total += len(data.loop_triangles)
        return total
    before, limit = count(), int(limit)
    if limit and before > limit:
        tools = []
        for o in meshes:
            tools.append(o.modifiers.new('simplify', 'DECIMATE'))
            tools[-1].use_collapse_triangulate = True
        # The result is rarely exact: search the ratio.
        low, high, best = 0.0, 1.0, None
        for _ in range(12):
            ratio = (low + high) / 2
            for t in tools:
                t.ratio = ratio
            now = count()
            if now <= limit:
                low = ratio
                if best is None or now > best[0]:
                    best = now, ratio
            else:
                high = ratio
        if best is None or best[0] < limit / 2:
            raise SystemExit(f'E_LIMIT: cannot be simplified from {before} to '
                             f'about {limit} triangles without falling apart')
        for t in tools:
            t.ratio = best[1]
    print(f'SFPIPE triangles {before} {count()}')
    for o in bpy.context.scene.objects:
        o.select_set(o in meshes)
    operator = bpy.ops.export_scene.gltf
    operator(filepath=target, **known(operator, {
        'export_format': 'GLB', 'use_selection': True, 'export_apply': True,
        'export_animations': False, 'export_skins': False,
        'export_morph': False, 'export_yup': True,
        'export_image_format': 'AUTO'}))


def run_edit(blend, script):
    """Carry out an edit script on a .blend made by `open`."""
    bpy.ops.wm.open_mainfile(filepath=blend)
    with open(script, encoding='utf-8') as f:
        code = compile(f.read(), script, 'exec')
    exec(code, {'__name__': 'sfpipe_edit', 'bpy': bpy})
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)


def render(blend, folder, frame='0', shape=None, clip=None):
    """Four pictures of the edit file, one per side. Shapes of a model stand
    in the same place; `shape` shows only one of them. `clip` is a native
    action such as stand; without it the skeleton is as it was left."""
    bpy.ops.wm.open_mainfile(filepath=blend)
    scene = bpy.context.scene
    for o in scene.objects:
        data = o.animation_data
        for track in data.nla_tracks if data and clip else ():
            if track.name.split('_', 1)[-1] == clip:
                data.action = None
                track.is_solo = True
    scene.frame_set(int(frame))
    os.makedirs(folder, exist_ok=True)
    shown = [o for o in scene.objects if o.type == 'MESH' and (
        shape in (None, '') or o.name.startswith(f's{shape}.'))
        and not o.name.startswith('ref.sky')]
    for o in scene.objects:
        o.hide_render = o not in shown
    posed = bpy.context.evaluated_depsgraph_get() if clip else None
    corners = [o.matrix_world @ v.co for o in shown for v in (
        o.evaluated_get(posed) if clip else o).data.vertices]
    if not corners:
        raise SystemExit('E_GLB: nothing to show')
    low = [min(c[i] for c in corners) for i in range(3)]
    high = [max(c[i] for c in corners) for i in range(3)]
    middle = [(a + b) / 2 for a, b in zip(low, high)]
    reach = max(b - a for a, b in zip(low, high)) or 1
    camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
    camera.data.type, camera.data.ortho_scale = 'ORTHO', reach * 1.5
    camera.data.clip_end = reach * 20
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.color_type = 'TEXTURE'
    scene.display.shading.light = 'FLAT'
    scene.display.shading.show_backface_culling = False
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = 320
    for name, yaw, pitch in (('front', 0, 8), ('side', 90, 8),
                             ('back', 180, 8), ('3-4', 35, 18)):
        a, b = math.radians(yaw), math.radians(pitch)
        away = (math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b),
                math.sin(b))
        camera.location = [m + d * reach * 5 for m, d in zip(middle, away)]
        camera.rotation_euler = (math.pi / 2 - b, 0, a)
        scene.render.filepath = os.path.join(folder, f'blender-{name}.png')
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    words = sys.argv[sys.argv.index('--') + 1:]
    {'open': open_glb, 'save': save_glb, 'mesh': plain_mesh, 'run': run_edit,
     'render': render}[words[0]](*words[1:])
