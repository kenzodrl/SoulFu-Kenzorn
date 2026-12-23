"""Apply exact previously rendered/tested town patch only in the isolated preview build."""
from pathlib import Path
import base64, hashlib, json, sys
root=Path(sys.argv[1])
patch_path=Path(sys.argv[2])
def facts(raw):return None if raw is None else {'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
assert hashlib.sha256(patch_path.read_bytes()).hexdigest()=='aa4f741f345ff1498641229163e5aadb34c1988125ebe0509a66056ad6124798'
p=json.loads(patch_path.read_text())
assert p['schema']=='sfpipe-patch' and p['version']==1
assert p['sha256']=='3728632767a0a4159e796632f4c32d92f7f6e28e44a10d00ea2fe2e686d1034d'==hashlib.sha256(json.dumps({k:v for k,v in p.items() if k!='sha256'},sort_keys=True).encode()).hexdigest()
assert set(p['needs'])=={'collision','objects','walls','waypoints'}
expected=set('KZBARK2.JPG KZINNSGN.JPG KZLEAF2.JPG KZPAVING.JPG KZPLAST.JPG KZPLAZA0.JPG KZROOF1.JPG KZROOF2.JPG KZSAND00.JPG KZSMBASE.JPG KZSMFORG.JPG KZSMROOF.JPG KZSMWOOD.JPG KZTREE2.JPG KZTRUNK.JPG KZWALL02.JPG LITEKZGL.JPG KZINTABL.DDD CNKMANC.SRC CNKMANL.SRC TOWN000.SRF'.split())
assert set(f['name'] for f in p['files'])==expected
out={}
for f in p['files']:
    path=root/'datadir'/f['name']
    raw=path.read_bytes() if path.exists() else None
    assert facts(raw)==f['before'],(f['name'],facts(raw),f['before'])
    if raw is None:new=base64.b64decode(f['new_file'],validate=True)
    else:
        at=0;buf=[]
        for e in f['edits']:
            old,new=map(lambda k:base64.b64decode(e[k],validate=True),('old','new'))
            place=e['at']
            assert place>=at and raw[place:place+len(old)]==old
            buf.extend((raw[at:place],new));at=place+len(old)
        new=b''.join((*buf,raw[at:]))
    assert facts(new)==f['after'],f['name']
    out[path]=new
for path,new in out.items():path.write_bytes(new)
print('PASS exact native-validated town, 21 asset hashes')
# Preview saves and configuration must never touch a player's stable campaign.
# Existing isolated regression profile paths remain deliberately unchanged.
path=root/'source/soulfu.c'
s=path.read_text(encoding='latin1')
old='    size_t needed = strlen(home) + strlen(filename) + 10;'
new='''    const char *profile = ".soulfu";
#ifdef _WIN32
    if(!getenv("KZ_TEST_PROFILE")) profile=".soulfu-town-preview";
#endif
    size_t needed = strlen(home) + strlen(filename) + strlen(profile) + 3;'''
assert s.count(old)==1
s=s.replace(old,new)
for a,b in [('"％s/.soulfu", home','"％s/％s", home, profile'),('"％s/.soulfu/％s", home, filename','"％s/％s/％s", home, profile, filename')]:
    a=a.replace('％','%');b=b.replace('％','%')
    assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
path.write_text(s,encoding='latin1')
print('PASS Windows preview uses .soulfu-town-preview for actual users')
