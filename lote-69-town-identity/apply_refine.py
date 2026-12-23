"""Apply the exact map-tool-authored, reversible patch during the Windows build.
All input/output hashes are verified before touching the staged build tree.
The full map-tool validation is performed separately in town-rebuild-preview.
"""
from pathlib import Path
import base64,gzip,hashlib,json,re,sys
HERE=Path(__file__).resolve().parent
def facts(raw):return None if raw is None else {'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
def load():
    p=json.loads(gzip.decompress(base64.b64decode(''.join(f.read_text() for f in sorted(HERE.glob('patch.b64.*'))),validate=True)))
    assert p['schema']=='sfpipe-patch' and p['version']==1
    assert p['sha256']==hashlib.sha256(json.dumps({k:v for k,v in p.items() if k!='sha256'},sort_keys=True).encode()).hexdigest()
    assert p['sha256']=='aef52d824eddfae60ac82686affcc20eb43856c0408dee545795f22af22c3f5f'
    assert p['needs']==['collision']
    assert {f['name'] for f in p['files']}=={'TOWN000.SRF','KZPLAST.JPG','KZROOF1.JPG','KZROOF2.JPG','KZTRUNK.JPG'}
    assert all(f['before'] and f['after'] for f in p['files'])
    return p
def apply(root,reverse=False):
    root=Path(root);data=root/'datadir' if (root/'datadir').is_dir() else root
    p=load();out={}
    for f in p['files']:
        name=f['name'];assert not name.endswith('.PCX') or re.fullmatch(r'SKYBOX1[1-6]\.PCX',name)
        assert re.fullmatch(r'[A-Z0-9]{1,8}\.(JPG|PCX|SRF)',name)
        path=data/name;raw=path.read_bytes() if path.exists() else None
        start,end=(f['after'],f['before']) if reverse else (f['before'],f['after'])
        assert facts(raw)==start,(name,facts(raw),start)
        if start is None:new=base64.b64decode(f['new_file'],validate=True)
        elif end is None:new=None
        else:
            buf=[];at=shift=0
            for e in f['edits']:
                old,put=(base64.b64decode(e[k],validate=True) for k in (('new','old') if reverse else ('old','new')))
                place=e['at']+(shift if reverse else 0);assert place>=at and raw[place:place+len(old)]==old
                buf.extend((raw[at:place],put));at=place+len(old);shift+=len(old)-len(put) if reverse else 0
            new=b''.join((*buf,raw[at:]))
        assert facts(new)==end,(name,facts(new),end)
        out[path]=new
    for path,raw in out.items():
        if raw is None:path.unlink()
        else:path.write_bytes(raw)
    print('TOWN000: exact architectural identity patch '+('reversed' if reverse else 'applied')+'; '+str(len(out))+' assets verified')
if __name__=='__main__':apply(sys.argv[1],'--reverse' in sys.argv[2:])

