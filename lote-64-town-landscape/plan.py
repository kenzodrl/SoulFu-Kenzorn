from pathlib import Path
import sys,json,hashlib
import numpy as np
sys.path.insert(0,str(Path(__file__).parent/'pipeline'))
from sfpipe import sdf,srf,roomworld,patch
P=Path(__file__).parent
source=sdf.open_source(P.parent/'npc-lote60/smoke/datafile.sdf')
old=source.read('TOWN000.SRF');before=srf.decode(old,'TOWN000.SRF');room=srf.decode(old,'TOWN000.SRF')
assert srf.encode(before)==old
assert room.texture(1)=='=MPWL00A' and room.texture(16)=='FENCE'
# New texture names only, keep original shared textures untouched.
room.names[1]=b'=KZSTONE'
room.names[16]=b'KZLOWWL\0'
new=srf.encode(room);changes=srf.compare(before,room)
assert not changes['gameplay'] and not changes['counts']
print(changes)
files={p.name:p.read_bytes() for p in (P/'compiled').iterdir() if p.suffix in ('.PCX','.JPG')}
files['TOWN000.SRF']=new
overlay=patch.Overlay(source,files)
oldmap=roomworld.heightmap(before,roomworld.assemble(source,before,'TOWN000.SRF')[0])
newmap=roomworld.heightmap(room,roomworld.assemble(overlay,room,'TOWN000.SRF')[0])
assert np.array_equal(oldmap,newmap)
d=patch.make(source,overlay,files,'Town pilot: stone perimeter and painted valley')
assert d['needs']==[]
print('Patch:',d['sha256'])
assert all(f.get('room',{}).get('collision_map',[0,0])[0]==f.get('room',{}).get('collision_map',[0,0])[1] for f in d['files'])
(P/'town-landscape.patch.json').write_text(patch.to_text(d))
print('check',patch.check(d,source)[0]);print('reverse',patch.check(d,overlay,True)[0])
# Efficient native-game integration wrapper payload: exact pre/post hashes plus compressed bytes.
import base64,zlib
payload={name:{'before':hashlib.sha256(source.read(name)).hexdigest() if name in source else None,'after':hashlib.sha256(data).hexdigest(),'zlib':base64.b64encode(zlib.compress(data,9)).decode()} for name,data in files.items()}
(P/'payload.json').write_text(json.dumps(payload,indent=2)+'\n')
print('Assets',[(n,len(data)) for n,data in files.items()])
