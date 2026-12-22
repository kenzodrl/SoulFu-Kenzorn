"""Runs inside Blender, without a window:

  blender -b --factory-startup --python bridge.py -- open  MODEL.glb MODEL.blend
  blender -b --factory-startup --python bridge.py -- save  MODEL.blend MODEL.glb

`open` keeps names, clips and native numbers so that `save` gives a GLB that
the importer accepts. Only Blender's own glTF add-on is used.
"""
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
    operator = bpy.ops.export_scene.gltf
    operator(filepath=target, **known(operator, {
        'export_format': 'GLB', 'export_extras': True,
        'export_attributes': True, 'export_normals': True,
        'export_animation_mode': 'NLA_TRACKS', 'export_animations': True,
        'export_force_sampling': True, 'export_frame_step': 1,
        'export_optimize_animation_size': False,
        'export_rest_position_armature': True, 'export_def_bones': False,
        'export_all_influences': True, 'export_apply': False,
        'export_skins': True, 'export_image_format': 'AUTO',
        'export_yup': True, 'export_cameras': False,
        'export_lights': False}))


if __name__ == '__main__':
    words = sys.argv[sys.argv.index('--') + 1:]
    {'open': open_glb, 'save': save_glb}[words[0]](*words[1:3])
