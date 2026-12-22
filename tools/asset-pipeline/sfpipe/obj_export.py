"""Wavefront OBJ of one posed frame, for programs that read nothing better.

Shape and UV only: no skeleton, animation or native numbers. It cannot be
imported back as an edit; `convert` treats it as a new mesh.
"""
from pathlib import Path

from . import ddd, rig


def export(model, path, name, textures, frame=0):
    path = Path(path)
    f = model.frames[frame]
    shape = model.shapes[f.base]
    bind = model.frames[rig.bind_frames(model)[f.base]]
    points = rig.to_gltf(rig.pose(shape, bind, f) * model.unit)
    out = [f'# {name}, frame {frame} ({ddd.action_name(f.action)})',
           f'mtllib {path.stem}.mtl', f'o {name}']
    out += ['v {:.6f} {:.6f} {:.6f}'.format(*p) for p in points]
    out += [f'vt {u / ddd.UV_UNIT:.6f} {1 - v / ddd.UV_UNIT:.6f}'
            for u, v in shape.uvs.tolist()]
    materials = []
    for i, layer in enumerate(shape.layers):
        if not layer.mode or not len(layer.tris):
            continue
        out.append(f'usemtl L{i}')
        materials += [f'newmtl L{i}', 'Kd 1 1 1']
        if i < len(textures) and textures[i]:
            stem = textures[i].rsplit('.', 1)[0]
            materials.append(f'map_Kd textures/{stem}.png')
        out += ['f ' + ' '.join(f'{v + 1}/{t + 1}' for v, t in
                                (tri[0], tri[2], tri[1]))
                for tri in layer.tris.tolist()]
    path.write_text('\n'.join(out) + '\n', encoding='utf-8')
    path.with_suffix('.mtl').write_text('\n'.join(materials) + '\n',
                                        encoding='utf-8')
    return path
