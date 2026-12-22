from pathlib import Path
import tempfile,subprocess as sp,hashlib,zipfile,sys,shutil
here=Path(__file__).resolve().parent
version=(here/'VERSION').read_text().strip()
source=Path(sys.argv[1])
assert hashlib.sha256(source.read_bytes()).hexdigest()=='0e65fba76d1df1ae15dfe3ca6c6b5782612c85c488be2818bee45cc7e4e75c42'
with zipfile.ZipFile(source) as z: items={n:z.read(n) for n in z.namelist()}
def run(*args):
    r=sp.run(args,stdout=sp.PIPE,stderr=sp.STDOUT)
    if r.returncode or b'ERROR:' in r.stdout.upper():
        raise RuntimeError(r.stdout[-2500:])
    if args[0]!='sdp':print(r.stdout.decode('latin1').strip())
def contents(d):
    return {f.name:f.read_bytes() for f in d.iterdir()}
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    (d/'old.sdf').write_bytes(items['datafile.sdf'])
    run('sdp','-u','-n','-i',d/'old.sdf','-o',d/'original')
    stage=d/'original'
    before=contents(stage)
    work=d/'work'
    shutil.copytree(stage,work)
    names='STANDARD CSQUIRE WSAVE WLOADER WMAIN'.split()
    for n in names:(work/(n+'.RUN')).unlink()
    run(sys.executable,here/'stabilize.py',work)
    run('ssc','-c','-i',work)
    for n in names:
        for ext in ['SRC','RUN']:
            f=n+'.'+ext
            shutil.copyfile(work/f,stage/f)
    run('sdp','-p','-n','-i',stage,'-o',d/'new.sdf')
    run('sdp','-u','-n','-i',d/'new.sdf','-o',d/'check')
    after=contents(d/'check')
    assert len(before)==1866 and after==contents(stage) and before.keys()==after.keys()
    assert {k for k in before if before[k]!=after[k]}=={n+'.'+e for n in names for e in ['RUN','SRC']}
    assert ('Kenzorn v'+version).encode() in after['WMAIN.RUN']
    assert b'STANDARD.KZJUMP' in after['CSQUIRE.RUN'] and b'KZJUMP' in after['STANDARD.RUN']
    assert b'Overwrite?' in after['WSAVE.RUN']
    run(sys.executable,here/'tests.py',d/'check')
    items['datafile.sdf']=(d/'new.sdf').read_bytes()
items['KENZORN.txt']=(here/'LEIA-ME.md').read_bytes()
out=Path('SoulFu-Kenzorn-v'+version+'-Lote6-Windows-x64.zip')
with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for k,v in items.items():z.writestr(k,v)
with zipfile.ZipFile(out) as z:
    assert not z.testzip() and items=={k:z.read(k) for k in z.namelist()}
print(out,hashlib.sha256(out.read_bytes()).hexdigest())
