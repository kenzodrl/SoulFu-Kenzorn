"""Real change of a mesh: a taller bow with a spike on its largest faces.

Run it on an exported .blend:
  blender -b --factory-startup --python blender/bridge.py -- run LBOW.blend \
      examples/bow_spikes.py

It works on every shape (holstered, in the hand, shooting) and changes both
the place of old vertices and the list of triangles.
"""
import bmesh
import bpy

TALLER, SPIKE = 1.35, 0.35

for o in bpy.context.scene.objects:
    if o.type != 'MESH' or '.mesh' not in o.name:
        continue                        # skip the helper shapes of the bones
    mesh = bmesh.new()
    mesh.from_mesh(o.data)
    height = [v.co.z for v in mesh.verts]
    middle = (min(height) + max(height)) / 2
    for v in mesh.verts:
        v.co.z = middle + (v.co.z - middle) * TALLER
    mesh.normal_update()
    faces = sorted((f for f in mesh.faces if f.material_index == 0),
                   key=lambda f: -f.calc_area())[:4]
    for face in faces:
        out = face.normal.copy()
        tip = bmesh.ops.poke(mesh, faces=[face])['verts'][0]
        tip.co += out * SPIKE           # weights and UV come from the face
    mesh.to_mesh(o.data)
    mesh.free()
    print('edited', o.name, len(o.data.polygons), 'triangles')
