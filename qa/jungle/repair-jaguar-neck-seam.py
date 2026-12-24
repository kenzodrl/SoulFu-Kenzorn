"""Repair only the 42 original skin faces exposed as a black backface patch
during the original Wuff howl. No vertex, UV, binding, pose or texture edit."""
from pathlib import Path
import sys,hashlib
import numpy as np
from sfpipe import ddd

def fix(raw):
    m=ddd.decode(raw,'approved');s=m.shapes[0];p=s.verts*m.unit
    layer=s.layers[0];l1=s.layers[1]
    sel=[]
    for i,t in enumerate(layer.tris):
        c=p[t[:,0]].mean(0)
        if 600<=i<946 and abs(c[0])<1.30 and 1.4<c[1]<3.4 and 2.2<c[2]<3.75:
            sel.append(i)
    assert len(sel)==42 and len(l1.tris)==0
    selected=layer.tris[sel].copy();mask=np.ones(len(layer.tris),bool);mask[sel]=False
    layer.tris=layer.tris[mask]
    l1.tris=selected;l1.flags=layer.flags|ddd.NO_LINE|ddd.NOCULL;l1.mode=layer.mode
    ddd.check(m,'throat')
    return ddd.encode(m)
if __name__=='__main__':
    raw=fix(Path(sys.argv[1]).read_bytes())
    assert hashlib.sha256(raw).hexdigest()=='49705069e31a2102feb31796cf44fb005ebbf4bbefcb781420e34487c94ef542'
    Path(sys.argv[2]).write_bytes(raw)
