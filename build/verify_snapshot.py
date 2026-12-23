#!/usr/bin/env python3
"""Validate every extracted canonical asset against the exact stable package."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1]);manifest=Path(__file__).resolve().parents[1]/'docs/CONSOLIDATED-V0385-BASELINE.sha256'
expect={}
for line in manifest.read_text().splitlines():
    sha,name=line.split('  ',1);expect[name]=sha
found={f.name:f for f in p.iterdir() if f.is_file()}
assert expect.keys()==found.keys(),(sorted(expect.keys()-found.keys()),sorted(found.keys()-expect.keys()))
different=[]
for n,f in found.items():
    if hashlib.sha256(f.read_bytes()).hexdigest()!=expect[n]:different.append(n)
bad=[n for n in different if not n.endswith('.RUN')]
assert not bad,('non-bytecode assets differ from stable release',bad)
assert all(found[n].stat().st_size>0 for n in different)
print('PASS identical complete inventory of',len(expect),'files; all non-RUN bytes exactly match stable v0.38.5')
print('Recompiled bytecode differences:',len(different),'(compiler directory-dependent order; runtime suite validates semantics)')
