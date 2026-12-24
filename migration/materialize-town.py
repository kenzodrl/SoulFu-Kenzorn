#!/usr/bin/env python3
"""One-time migration of actual tested city files into the direct source tree.
No upstream patch replay. Exact package + authoring checksums are required.
"""
from pathlib import Path
import base64, hashlib, json, sys
root=Path.cwd()
data=root/'datadir'
preview=Path(sys.argv[1])
oldpath,newpath=map(Path,sys.argv[2:4])
sha=lambda b:hashlib.sha256(b).hexdigest()
def facts(b):return {'sha256':sha(b),'bytes':len(b)}
expected=json.loads((root/'migration/town-preview-assets.json').read_text())
def patch(path,hash_,semantic):
    raw=path.read_bytes()
    assert sha(raw)==hash_
    p=json.loads(raw)
    assert p['schema']=='sfpipe-patch' and p['version']==1
    assert p['sha256']==semantic==sha(json.dumps({k:v for k,v in p.items() if k!='sha256'},sort_keys=True).encode())
    return {f['name']:f for f in p['files']}
old=patch(oldpath,'aa4f741f345ff1498641229163e5aadb34c1988125ebe0509a66056ad6124798','3728632767a0a4159e796632f4c32d92f7f6e28e44a10d00ea2fe2e686d1034d')
new=patch(newpath,'336632126903e0a04b2324fcc97bc905c6db156ce5fc9797fe4f1701f8137649','918724ee7ce27ca96bd5336ce47434c4474c1730cc2c9ced73ca4e701ec9ab99')
assert set(old)==set(new) and all(old[n]['before']==new[n]['before'] for n in old)
assert [n for n in old if old[n]['after']!=new[n]['after']]==['TOWN000.SRF']
def apply(raw,f,reverse=False):
    start,end=(f['after'],f['before']) if reverse else (f['before'],f['after'])
    assert facts(raw)==start
    at=shift=0;chunks=[]
    for e in f['edits']:
        a,b=(base64.b64decode(e[k],validate=True) for k in (('new','old') if reverse else ('old','new')))
        place=e['at']+shift
        assert place>=at and raw[place:place+len(a)]==a
        chunks.extend((raw[at:place],b));at=place+len(a)
        if reverse:shift+=len(a)-len(b)
    result=b''.join((*chunks,raw[at:]))
    assert facts(result)==end
    return result
stable={p.name:sha(p.read_bytes()) for p in data.iterdir() if p.is_file() and p.suffix!='.RUN'}
release={n:h for line in (root/'docs/CONSOLIDATED-V0385-BASELINE.sha256').read_text().splitlines() for h,n in [line.split('  ')] if not n.endswith('.RUN')}
assert stable==release,'Canonical stable asset snapshot changed'
candidate={p.name:sha(p.read_bytes()) for p in preview.iterdir() if p.is_file() and p.suffix!='.RUN'}
assert set(stable)<=set(candidate)
diff={n:h for n,h in candidate.items() if stable.get(n)!=h}
assert diff==expected,('Unexpected city asset differences', sorted(set(diff)^set(expected)))
assert len(diff)==83 and len(set(candidate)-set(stable))==74
town=apply(apply((preview/'TOWN000.SRF').read_bytes(),old['TOWN000.SRF'],True),new['TOWN000.SRF'])
assert sha(town)=='69545a6101bae4004ca64b9e046add0d35e012db4cb98e4bb5cb03f27edfbcc8'
assert set(diff)==set(expected)
for name,h in sorted(diff.items()):
    raw=town if name=='TOWN000.SRF' else (preview/name).read_bytes()
    if name!='TOWN000.SRF':assert sha(raw)==h
    (data/name).write_bytes(raw)
final={p.name:sha(p.read_bytes()) for p in data.iterdir() if p.is_file()}
assert not any(n.endswith('.RUN') for n in final)
assert all(final[n]==h for n,h in stable.items() if n not in diff)
assert len(final)==1829
ledger={'canonical_base':'cc1475d68b0ce5b90db18e7bf6959b7e4d70e8e1','validated_preview':'d6c00cc2b27abe3f75b6d487446831ec5849fa53','latest_town_authoring':'c332ac1c2eb3714c0893058fcb1d4fccacc8a81e','changes':[{ 'name':n,'stable':stable.get(n),'preview':diff[n],'final':final[n]} for n in sorted(diff)]}
(root/'docs/TOWN-CONSOLIDATED-ASSETS.json').write_text(json.dumps(ledger,indent=2)+'\n')
print('PASS materialized 74 new and 9 changed city assets; all unchanged stable files byte-identical')
print('PASS latest town SRF',facts(town))
