"""Static, rig-posed GLBs to compare the actual geometry at the same native stand pose."""
from dataclasses import replace
from pathlib import Path
import sys
import numpy as np
from sfpipe import ddd,rig,gltf,sdf,assembly,preview
from sfpipe.glb_export import _Materials,_primitives
src=sdf.open_source(sys.argv[1]);sp=sys.argv[2];out=Path(sys.argv[3]);form=int(sys.argv[4])
c=assembly.character(assembly.open_world(src),sp,**({'class_':8,'byte_218':form} if sp=='CPLAYER' else {'eqcol01':0}))
pieces={p['part']:p for p in c['pieces']}
base=ddd.decode(src.read(pieces['base']['model']))
frame=base.frames[preview.rest_frame(base)]
body=base.shapes[frame.base]
w=gltf.Writer('SoulFu static reference comparison');nodes=[]
for part,p in pieces.items():
    m=ddd.decode(src.read(p['model']));bf=m.frames[0]; shape=m.shapes[bf.base]
    if not len(shape.verts):continue
    rel=base.unit/m.unit
    f=replace(frame,joints=frame.joints.astype(float)*rel)
    # Native skinning in model units, with the base's posed joints scaled to this part.
    pos=rig.pose(shape,bf,f,body)
    newsh=replace(shape,verts=pos)
    mat=_Materials(w,src,p['textures'],p['colour'])
    prim=_primitives(w,newsh,0,m,mat)
    for pr in prim:
        for attr in ('JOINTS_0','WEIGHTS_0','_NATIVE_V','_NATIVE_UV','_ANCHOR'):
            pr['attributes'].pop(attr,None)
    if not prim:continue
    mesh=w.add('meshes',{'name':part,'primitives':prim})
    nodes.append(w.add('nodes',{'mesh':mesh,'name':part}))
w.doc['scenes']=[{'name':sp,'nodes':nodes}];w.doc['scene']=0
out.parent.mkdir(parents=True,exist_ok=True);w.save(out)
