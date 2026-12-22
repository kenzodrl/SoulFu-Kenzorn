import bpy,json,sys
from pathlib import Path
source,dest=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=source)
positions=[];faces=[];colors=[];keys={}
def srgb(v):
 return round((12.92*v if v<=.0031308 else 1.055*v**(1/2.4)-.055)*255)
def coord(p):
 q=(-p.x*7760,-p.y*5920,max(0,p.z*6050))
 return tuple(round(v/32)*32 for v in q)
def idx(v):
 if v not in keys:keys[v]=len(positions);positions.append(v)
 return keys[v]
for o in bpy.context.scene.objects:
 if o.type!='MESH':continue
 main=o.name.startswith('Forestback')
 if main:
  bpy.context.view_layer.objects.active=o
  mod=o.modifiers.new('Broad planar facets','DECIMATE')
  mod.ratio=.76;mod.use_collapse_triangulate=True
  bpy.ops.object.modifier_apply(modifier=mod.name)
 elif len(o.data.polygons)>125:
  bpy.context.view_layer.objects.active=o
  mod=o.modifiers.new('Simplify paint decal','DECIMATE')
  mod.ratio=.46;mod.use_collapse_triangulate=True
  bpy.ops.object.modifier_apply(modifier=mod.name)
 o.data.calc_loop_triangles()
 for t in o.data.loop_triangles:
  rgb=tuple(srgb(x) for x in o.data.materials[t.material_index].diffuse_color[:3])
  if rgb not in colors:colors.append(rgb)
  p=[coord(o.matrix_world@o.data.vertices[v].co) for v in t.vertices]
  if len(set(p))!=3:continue
  faces.append([*(idx(v) for v in p), colors.index(rgb), 0 if main else 1])
with open(dest,'w') as f:json.dump({'v':positions,'f':faces,'c':colors},f,separators=(',',':'))
print('mesh summary',len(positions),len(faces),len(colors))
for side in (-1,1):
 for band in (-1,1):
  pts=[p for p in positions if p[2]<450 and p[0]*side>200 and p[1]*band>600]
  if pts:print('paw',side,band,len(pts),[round(sum(v[k] for v in pts)/len(pts)) for k in range(3)])
