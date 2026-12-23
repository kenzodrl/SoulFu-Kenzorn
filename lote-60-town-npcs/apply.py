"""Append only town resident records and install dedicated, small art assets."""
from pathlib import Path
import base64,hashlib,json,struct,sys,zlib
HERE=Path(__file__).parent
def sha(x):return hashlib.sha256(x).hexdigest()
def apply(root,reverse=False):
    data=Path(root)
    if (data/'datadir').is_dir():data=data/'datadir'
    p=json.loads((HERE/'payload.json').read_text());path=data/p['name'];raw=path.read_bytes()
    off=p['object_offset'];old=p['count_before'];new=p['count_after'];tail=bytes.fromhex(p['append_hex'])
    assert struct.unpack_from('>I',raw,76)[0]==off
    assert raw[off:off+2]==b'\x00\x01'
    assert len(tail)==22*(new-old)
    if reverse:
        assert sha(raw)==p['after'] and raw[off+2:off+4]==struct.pack('>H',new)
        assert raw.endswith(tail)
        fixed=raw[:off+2]+struct.pack('>H',old)+raw[off+4:-len(tail)]
        assert sha(fixed)==p['before']
        for name,meta in p['art'].items():
            f=data/name;assert sha(f.read_bytes())==meta['sha256'];f.unlink()
        (data/'CVILLAGE.SRC').unlink()
    else:
        assert sha(raw)==p['before'] and raw[off+2:off+4]==struct.pack('>H',old)
        assert len(raw)==off+4+22*old
        fixed=raw[:off+2]+struct.pack('>H',new)+raw[off+4:]+tail
        assert sha(fixed)==p['after']
        script=(HERE/'CVILLAGE.SRC').read_bytes()
        src=(data/'CPLAYER.SRC').read_bytes()
        if b'\0' in src:script=script.replace(b'\n',b'\0')
        elif b'\r\n' in src:script=script.replace(b'\n',b'\r\n')
        assert not (data/'CVILLAGE.SRC').exists()
        (data/'CVILLAGE.SRC').write_bytes(script)
        for name,meta in p['art'].items():
            f=data/name;assert not f.exists()
            asset=zlib.decompress(base64.b64decode(meta['zlib']))
            assert sha(asset)==meta['sha256'];f.write_bytes(asset)
    path.write_bytes(fixed)
    print('TOWN000: eight residents appended, original object numbers and all other room sections unchanged')
if __name__=='__main__':apply(sys.argv[1],'--reverse' in sys.argv[2:])
