"""Read actual packaged native assets and validate the append-only town patch."""
from pathlib import Path
from hashlib import sha256
import json,struct,sys
from sfpipe import sdf,ddd,assembly,textures
p=Path(__file__).parent;info=json.loads((p/'payload.json').read_text());src=sdf.open_source(sys.argv[1])
raw=src.read('TOWN000.SRF');assert sha256(raw).hexdigest()==info['after']
off=info['object_offset'];tail=bytes.fromhex(info['append_hex']);assert raw.endswith(tail)
old=raw[:off+2]+struct.pack('>H',info['count_before'])+raw[off+4:-len(tail)]
assert sha256(old).hexdigest()==info['before']
for name,meta in info['art'].items():
 data=src.read(name);assert sha256(data).hexdigest()==meta['sha256']
 if name.endswith('.DDD'):ddd.check(ddd.decode(data,name),name)
 else:textures.decode(data,name)
assert 'CVILLAGE.RUN' in src
w=assembly.open_world(src);report={}
for role,_,_,_,label in info['roles']:
 c=assembly.character(w,'CVILLAGE',eqcol01=role<<5,team=0)
 assert c['name']==label,(role,c['name'])
 assert c['pieces'] and c['pieces'][0]['part']=='base'
 if role==1:assert any(x['model']=='KZAPRON.DDD' for x in c['pieces'])
 if role==5:assert any(x['model']=='KZV5HAT.DDD' for x in c['pieces'])
 expected=['KZGUARDT','KZSMITHT','KZMARKT','KZELFT','KZELDERT','KZFARMT','KZWANDT','KZGUARDT'][role]+'.DDD'
 assert any(x['part']=='chest' and x['model']==expected for x in c['pieces']),(role,c['pieces'])
 if role not in (0,7):
  assert any(x['part']=='head' and x['model']==f'KZV{role}FACE.DDD' for x in c['pieces'])
  assert any(x['part']=='eyes' and x['model']==f'KZV{role}EYE.DDD' for x in c['pieces'])
 report[role]=c
Path(sys.argv[2]).write_text(json.dumps(report,indent=2))
print("PASS append-only native town and eight visual assemblies")
