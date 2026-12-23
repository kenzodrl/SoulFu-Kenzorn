"""Integrate the exact, validated Claude NPC patch; source, never precompiled RUN."""
import base64,gzip,hashlib,json,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
NAMES={n+'.SRC' for n in ('CNKGRDN','CNKSMTH','CNKMARK','CNKELF','CNKELDR','CNKFARM','CNKTRAV','CNKGRDS','KZNPC','KZTALK','KZFLAG')}
SHA='07040be879907ecbbadae73b4a8708d5ca8e48e6fec90c68fa7943fd839d496f'
def facts(raw):return None if raw is None else {'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
def load():
    p=json.loads(gzip.decompress(base64.b64decode(''.join(f.read_text() for f in sorted(HERE.glob('npcs.b64.*'))),validate=True)))
    assert p['schema']=='sfpipe-patch' and p['version']==1
    assert p['sha256']==SHA==hashlib.sha256(json.dumps({k:v for k,v in p.items() if k!='sha256'},sort_keys=True).encode()).hexdigest()
    assert p['needs']==['objects'] and set(f['name'] for f in p['files'])==NAMES|{'TOWN000.SRF'} and len(p['files'])==12
    assert all(f.get('allowed')==[] and f['before'] is None for f in p['files'] if f['name'] in NAMES)
    return p
def apply(root,reverse=False):
    root=Path(root);data=root/'datadir' if (root/'datadir').is_dir() else root;out={}
    for f in load()['files']:
        name=f['name'];path=data/name;raw=path.read_bytes() if path.exists() else None
        start,end=(f['after'],f['before']) if reverse else (f['before'],f['after'])
        if raw is not None and name in NAMES:raw=raw.replace(b'\0',b'\n').replace(b'\r\n',b'\n')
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
    print('TOWN000: exact Claude NPC patch '+('reversed' if reverse else 'applied')+', 8 residents + 3 shared scripts; 12 asset hashes checked')
if __name__=='__main__':apply(sys.argv[1],'--reverse' in sys.argv[2:])
