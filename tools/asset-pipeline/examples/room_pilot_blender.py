"""The edit of room_pilot.py, done inside Blender.

  blender -b --python blender/bridge.py -- run edit/TOWN000/TOWN000.blend \\
      examples/room_pilot_blender.py

By hand: choose the material, open Material Properties > Custom Properties,
and change sf_texture and sf_flags there.
"""
import bpy

slots = {m['sf_slot']: m for m in bpy.data.materials if 'sf_slot' in m}
slots[10]['sf_texture'] = 'FLOOR'
slots[8]['sf_flags'] += ' SMOOTH'
