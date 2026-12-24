"""Extract exact original Wuff skin vertices in native standing pose for authoring. No source model alterations."""
from pathlib import Path
import json,sys,hashlib
import numpy as np
from sfpipe import ddd,sdf,native
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
arc=root/'datafile.sdf';src=sdf.open_source(str(arc))
m=ddd.decode(src.read('WUFFANIM.DDD'),'WUFFANIM');st,n=next((st,n)for act,st,n in m.runs()if act==1);frame=st+min(3,n-1)
native.run(root/'sfpreview',arc,['clear','byte 78 1','byte 240 0','setup CWUFF',native.frame_order((frame,0,0,0,0)),f'dump {out}/wuff-native-posed.txt'],(360,360))
parts=native.read_dump(out/'wuff-native-posed.txt')
B=next(p for p in parts if p['model']=='WUFFBODY.DDD')
raw=src.read('WUFFBODY.DDD');w=ddd.decode(raw,'WUFFBODY')
assert len(B['vertices'])==len(w.shapes[0].verts)==285
# Actual native model world orientation +Y front, same coordinate system.
o=dict(frame=frame,source_sha256=hashlib.sha256(raw).hexdigest(),vertices=B['vertices'].tolist(),bounds=[B['vertices'].min(0).tolist(),B['vertices'].max(0).tolist()])
(out/'wuff-native-pose.json').write_text(json.dumps(o,separators=(',',':')))
print(o['bounds'],frame,[(p['part'],p['model'],len(p['vertices']))for p in parts])
