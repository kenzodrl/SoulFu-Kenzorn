#!/usr/bin/env python3
"""Build from checked-in game files, not from a clone or patch sequence.
CI stages into an isolated folder because existing regression harnesses use
that path. Developers may build directly in the canonical repository root.
"""
import shutil, subprocess, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]).resolve()
assert out!=root and (not out.exists() or not any(out.iterdir())),out
dirs={'source','datadir','packaging','language','ssc','sdp','slc','s3mc','sbca','mus2xm'}
files={'common.mk','resource.rc','Manual.htm','Chest.ico','soulfu.jpg'}
count=0
for p in subprocess.check_output(['git','-C',str(root),'ls-files','-z']).split(b'\0'):
    if not p:continue
    p=Path(p.decode())
    if p.parts[0] not in dirs and p.name not in files and not (len(p.parts)==1 and p.name.startswith('Makefile')):continue
    src=root/p
    if not src.is_file():continue
    dest=out/p;dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(src,dest)
    count+=1
for f in ('source/soulfu.c','datadir/TOWN000.SRF','datadir/WMAIN.SRC','Makefile','Makefile.mingw64','ssc/Makefile','sdp/Makefile','resource.rc','Chest.ico','soulfu.jpg','Manual.htm','packaging/license.txt'):
    assert (out/f).is_file(),f
assert not list((out/'datadir').glob('*.RUN')),'Compiled RUNs must be generated, not staged'
print('Staged',count,'directly versioned files; no upstream clone, no patch replay')
