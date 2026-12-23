"""Only replace the approved Bear's two animation clips; verify exact base/result."""
from pathlib import Path
from hashlib import sha256
import base64,json,zlib,struct,sys
P=json.loads(Path(__file__).with_name('payload.json').read_text())
def H(x):return sha256(x).hexdigest()
def transform(raw, reverse=False):
    before,after=('after','before') if reverse else ('before','after')
    assert H(raw)==P[before], 'Unexpected approved bear bytes'
    start=P['offset']; end=P['new_end' if reverse else 'old_end']
    assert H(raw[start:end])==P['new_segment_sha256' if reverse else 'old_segment_sha256']
    data=zlib.decompress(base64.b64decode(P['reverse_zlib' if reverse else 'zlib']))
    out=bytearray(raw[:start]+data+raw[end:])
    struct.pack_into('>H',out,6,P[after+'_frames'])
    assert out[:6]==raw[:6] and out[8:start]==raw[8:start]
    assert H(out)==P[after]
    return bytes(out)
def apply(data):
    path=Path(data)/'KZDBEAR.DDD'
    raw=path.read_bytes();new=transform(raw)
    assert transform(new,True)==raw
    path.write_bytes(new)
    print('PASS Bear attack splice: approved mesh preserved, 31-frame sweep, 35-frame slam, 342 frames')
if __name__=='__main__':apply(sys.argv[1])
