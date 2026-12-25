"""Native actual world generation and constrained forest graph proof."""
from pathlib import Path
import sys
from sfpipe import sdf,native
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(root/'datafile.sdf')
for party,n in ((1,86),(2,85),(4,85)):
 path=out/f'campaign-graph-party{party}.txt'
 try:native.run(root/'sfpreview',src.path,['room ELFTWN0 WALLSET0 0 0 17 36 11 3 all',f'campaigngraph {party} {n} {path}'],(64,48),timeout=1800)
 finally:
  if path.exists():print(path.read_text(),flush=True)
 assert path.read_text().count('FULL party=')==4
 assert path.read_text().count('FOCUSED party=')==n
 assert 'PASS native full MAPGEN' in path.read_text()
print('PASS 12 actual full campaigns + 256 native focused forest worlds + deterministic fallback per party')
