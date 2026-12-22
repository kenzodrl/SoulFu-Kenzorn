"""Apply the exact asset delta produced by the Lote 52 authoring pipeline.
No third-party dependencies during the Windows build. Fail if base art changed.
"""
from pathlib import Path
from hashlib import sha256
import base64,json,zlib,sys
PAYLOAD=json.loads(Path(__file__).with_name('payload.json').read_text())
def transform(name, raw, reverse=False):
    p=PAYLOAD[name]
    expected=p['after' if reverse else 'before']
    target=p['before' if reverse else 'after']
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f'{name}: unexpected base SHA; re-export from the correct upstream asset')
    if p['mode']=='xor':
        payload=zlib.decompress(base64.b64decode(p['payload']))
        assert len(payload)==len(raw)
        result=bytes(a^b for a,b in zip(payload,raw))
    else:
        result=zlib.decompress(base64.b64decode(p['original' if reverse else 'payload']))
    assert sha256(result).hexdigest()==target
    return result
def apply(data, reverse=False):
    data=Path(data)
    staged={name:transform(name,(data/name).read_bytes(),reverse) for name in PAYLOAD}
    for name,raw in staged.items(): (data/name).write_bytes(raw)
    print('BEAR POLISH: validated exact model and texture SHA-256')
if __name__=='__main__': apply(sys.argv[1], '--reverse' in sys.argv[2:])
