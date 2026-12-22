"""Real change of one animation: the creature hops while it walks.

  blender -b --factory-startup --python blender/bridge.py -- run TRANCH.blend \
      examples/hop.py

Only the clip named CLIP changes. Bones without a parent carry the others, so
moving them moves the whole body.
"""
import math

import bpy
from mathutils import Vector

CLIP, HEIGHT = 'walk', 1.5

rig = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
clip = next(a for a in bpy.data.actions if CLIP in a.name)
for bone in rig.data.bones:
    if bone.parent:
        continue
    turn = bone.matrix_local.to_3x3().inverted()
    for curve in clip.fcurves:
        if curve.data_path != f'pose.bones["{bone.name}"].location':
            continue
        first, last = curve.range()
        for key in curve.keyframe_points:
            part = (key.co[0] - first) / (last - first)
            up = turn @ Vector((0, 0, HEIGHT * abs(math.sin(2 * math.pi
                                                            * part))))
            for point in (key.co, key.handle_left, key.handle_right):
                point[1] += up[curve.array_index]
print('edited', clip.name)
