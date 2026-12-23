"""Pack the generated art against the exact original data tree, reversibly."""
from pathlib import Path
from dataclasses import replace
import json,base64,zlib,hashlib
from sfpipe import ddd
root=Path(__file__).parent;assets={}
def enc(x):return base64.b64encode(zlib.compress(x,9)).decode()
def sha(x):return hashlib.sha256(x).hexdigest()
def pref(x):return len(ddd.encode(replace(ddd.decode(x),frames=[],trailing=b'')))
for p in sorted((root/'art').iterdir()):
    new=p.read_bytes(); base=root/'stage/tree'/p.name
    old=base.read_bytes() if base.is_file() else None
    e={'before':sha(old) if old is not None else None,'after':sha(new)}
    if old is None:e.update(mode='new',zlib=enc(new))
    elif len(old)==len(new):e.update(mode='xor',zlib=enc(bytes(x^y for x,y in zip(old,new))))
    elif p.suffix=='.PCX':e.update(mode='replace',zlib=enc(new),reverse_zlib=enc(old))
    else:
        i,j=pref(old),pref(new);assert len(old)-i==len(new)-j
        e.update(mode='splice-xor',prefix_before_size=i,prefix_after_size=j,prefix_before=enc(old[:i]),prefix_after=enc(new[:j]),zlib=enc(bytes(x^y for x,y in zip(old[i:],new[j:]))))
    assets[p.name]=e
(root/'payload.json').write_text(json.dumps(assets,separators=(',',':')))
