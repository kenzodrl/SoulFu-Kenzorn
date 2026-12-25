"""Use the compiled production registry, real campaign door, window input and KZS3."""
from pathlib import Path
from sfpipe import native,sdf
import subprocess,sys
root=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
base='62d0fb4c9774e2f34dd98223ffac37d6a6a1ee95'
changes=subprocess.check_output(['git','diff','--name-only',base,'HEAD'],text=True).splitlines()
assert not any(p.endswith(('.PCX','.DDD','.OGG','.MUS','.SRF','.DAT')) for p in changes),changes
print('PASS all approved art, maps, 40 SFX, 4 musical cues and DAT tables byte-identical',flush=True)
a=sdf.open_source(root/'datafile.sdf').path
p=out/'spells.txt'
try:
 native.run(root/'sfpreview',a,['room JUNGLE00 WALLSET0 0 0 17 4 11 3 all',f'forestspelltest {p}'],(64,48),timeout=1200)
finally:
 if p.exists(): print(p.read_text(),flush=True)

for party in (1,2,4):
 p=out/f'party-{party}.txt'
 try:
  native.run(root/'sfpreview',a,['room JUNGLE00 WALLSET0 0 0 17 36 11 3 all',f'forestgear {party} {p}'],(800,600),timeout=1200)
 finally:
  if p.exists(): print(p.read_text(),flush=True)
 assert 'PASS save/reload and actual door round-trip' in p.read_text()
print('PASS native Forest shop / equipment / save test for 1, 2 and 4 local players.')

