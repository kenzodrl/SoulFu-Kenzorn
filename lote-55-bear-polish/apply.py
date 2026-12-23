"""Apply the exact asset delta produced by the Lote 52 authoring pipeline.
No third-party dependencies during the Windows build. Fail if base art changed.
"""
from pathlib import Path
from hashlib import sha256
import base64,json,zlib,sys
PAYLOAD=json.loads(Path(__file__).with_name('payload.json').read_text())
def decode(s):return zlib.decompress(base64.b64decode(s))
def transform(name, raw, reverse=False):
    p=PAYLOAD[name]
    expected=p['after' if reverse else 'before']
    target=p['before' if reverse else 'after']
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f'{name}: unexpected base SHA; re-export from the correct upstream asset')
    if p['mode']=='splice-xor':
        off=p['prefix_after_size' if reverse else 'prefix_before_size']
        prefix=decode(p['prefix_before' if reverse else 'prefix_after'])
        payload=decode(p['payload'])
        tail=raw[off:]
        assert len(payload)==len(tail)
        result=prefix+bytes(a^b for a,b in zip(payload,tail))
    elif p['mode']=='xor':
        payload=decode(p['payload'])
        assert len(payload)==len(raw)
        result=bytes(a^b for a,b in zip(payload,raw))
    else:
        result=decode(p['original' if reverse else 'payload'])
    assert sha256(result).hexdigest()==target
    return result
def apply(data, reverse=False):
    data=Path(data)
    staged={name:transform(name,(data/name).read_bytes(),reverse) for name in PAYLOAD}
    for name,raw in staged.items(): (data/name).write_bytes(raw)
    print('BEAR REDESIGN: validated exact model and texture SHA-256')
if __name__=='__main__': apply(sys.argv[1], '--reverse' in sys.argv[2:])
