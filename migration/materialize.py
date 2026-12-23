"""One-time reversible materialization of verified Kenzorn source from the stable build.
Copies actual tracked upstream source plus Kenzorn's generated headers, and
the exact shipped source/art data, not the compiled RUNs. No patch replay
is needed in the eventual normal build. No branch other than the migration
is modified. The validated original package remains the comparison baseline.
"""
import hashlib, os, pathlib, shutil, subprocess, sys
from pathlib import Path
root=Path.cwd()
tree=Path(sys.argv[1]).resolve()
ref=Path(sys.argv[2]).resolve()
native=Path(sys.argv[3]).resolve()
out=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def paths(p):return {f.name:f for f in p.iterdir() if f.is_file()}
a,b=paths(ref),paths(native)
assert a.keys()==b.keys(),(sorted(a.keys()-b.keys()),sorted(b.keys()-a.keys()))
changed=[n for n in sorted(a) if sha(a[n])!=sha(b[n])]
print('Reference verified asset names:',len(a),'differences:',changed)
# Script source must match exactly. Linux/Windows compiler bytecode and
# platform ImageMagick builds may yield different encodings of art. Preserve
# the actual released asset bytes rather than regenerate them.
bad=[n for n in changed if n.endswith('.SRC') and a[n].read_bytes().replace(b'\r\n',b'\n')!=b[n].read_bytes().replace(b'\r\n',b'\n')]
assert not bad,('script source divergence',bad)
assert len(a)==2031,(len(a),len(b)) # 2005 before menu + 26 new menu assets
def copy(src,dest):
    dest=Path(dest)
    if dest.exists():
        assert dest.is_file() and src.is_file() and sha(src)==sha(dest),('unexpected destination collision',str(dest))
    else:
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(src,dest)
    out.append(dest.relative_to(root).as_posix())
def tracked(directory):
    for raw in subprocess.check_output(['git','-C',str(directory),'ls-files','--stage','-z']).split(b'\0'):
        if not raw:continue
        meta,name=raw.split(b'\t',1)
        mode=meta.split()[0].decode();name=name.decode()
        if mode=='160000':
            yield name,True
        else:yield name,False
def vendored(directory,prefix):
    for n,is_sub in tracked(directory):
        src=directory/n;dest=prefix/n
        if is_sub:vendored(src,dest)
        elif src.is_file():copy(src,dest)
for name,is_sub in tracked(tree):
    src=tree/name
    top=name.split('/')[0]
    if top=='datadir' or top in ('.github','.gitignore','.gitmodules','.gitattributes'):continue
    if is_sub:
        if src.is_dir() and (src/'.git').exists():vendored(src,root/name)
        else:print('Uninitialized optional submodule:',name)
        continue
    # Original documentation is preserved without overwriting project docs.
    dest=root/name
    if top.lower().startswith('readme') or top in ('notes','docs') or dest.exists():
        dest=root/'upstream-reference'/name
    if src.is_file():copy(src,dest)
# New Kenzorn engine source/header files are not tracked in the upstream clone.
ignore={'sfpipe-main.c','sfpipe-preview.c','probe.c','input-qa.c','runsrc-priest-probe.c'}
for p in (tree/'source').rglob('*'):
    if p.is_file() and p.suffix.lower() in ('.c','.h','.inc','.cpp','.cc','.hpp','.asm') and p.name not in ignore:
        dest=root/'source'/p.relative_to(tree/'source')
        if not dest.exists():copy(p,dest)
        else:assert sha(p)==sha(dest),str(dest)
for n in sorted(a):
    if n.endswith('.RUN'):continue # compiled by the standard SSC build
    copy(a[n],root/'datadir'/n)
manifest=root/'docs'/'CONSOLIDATED-V0385-BASELINE.sha256'
manifest.write_text(''.join(f'{sha(p)}  {n}\n' for n,p in sorted(a.items())))
out.append(manifest.relative_to(root).as_posix())
report=root/'docs'/'CONSOLIDATED-V0385.md'
report.write_text('# Kenzorn v0.38.5 source consolidation\n\n'
    'Stable reference commit: `becca3ddf5db4ad445a6185353bc909c7ac13952`.\n'
    'The original checked and released data archive was extracted with the native packer. '
    'All non-RUN resources in datadir retain exact released bytes; RUN bytecode is compiled from source. '
    'Motor source and pinned vendor submodules originate from the verified patch reconstruction. '
    'The native reconstruction has identical asset names and source scripts.\n\n'
    f'Reference: {len(a)} files; native encoding differences: {len(changed)}.\n\n'
    + '\n'.join('- '+n for n in changed)+'\n')
out.append(report.relative_to(root).as_posix())
assert (root/'source/soulfu.c').is_file() and (root/'datadir/TOWN000.SRF').is_file()
assert (root/'Makefile.mingw64').is_file() and (root/'ssc/Makefile').is_file()
print('Materialized',len(set(out)),'tracked source and asset files')
Path(os.environ['RUNNER_TEMP'],'kenzorn-materialized-paths').write_bytes(b'\0'.join(p.encode() for p in sorted(set(out)))+b'\0')
