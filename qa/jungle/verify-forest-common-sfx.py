"""28 supplied WAVs, native OGG decode and real common actor callbacks.
Legacy music is not played by the QA-only driver; no scripted music edits."""
import hashlib,json,subprocess,sys
from pathlib import Path
from sfpipe import native,sdf
base='d35606ff7e78407c066b94635a32d31380b00245'
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
m=json.loads(Path('qa/jungle/forest-common-sfx-assets.json').read_text())
audio={f"datadir/{r['stem']}.OGG":r['ogg_sha'] for r in m['assets']}
assert len(audio)==28
for path,h in audio.items(): assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==h,path
changed=set(subprocess.check_output(['git','diff','--name-only',base,'HEAD']).decode().splitlines())
allowed=set(audio)|{'source/runsrc.c','source/kz_forest_mob_sfx.h','datadir/DEFINE.TXT'}|{f'datadir/{n}.SRC' for n in ('CJPCENT','CJPDRAG','CJPMONK','CJPTATU','CJPJAG','CJPPLANT','CJPGOLEM','CJHUNT')}
assert {p for p in changed if p.startswith(('source/','datadir/'))}==allowed,changed
print('PASS supplied 28 OGG byte hashes; all pre-existing assets, music mixer and scripts, quest engine, map, stats and saves untouched',flush=True)
a=sdf.open_source(root/'datafile.sdf').path
for party in [0,1,2,4]:
 p=out/('native-assets.txt' if not party else f'party-{party}.txt')
 cmd=f'commonsfxassets {p}' if not party else f'commonsfx {party} {p}'
 try:
  native.run(root/'sfpreview',a,['room JUNGLE00 WALLSET0 0 0 17 36 11 3 all',cmd],(64,48),timeout=1800)
 finally:
  if p.exists():print(p.read_text(),flush=True)
 if not party: assert p.read_text().count('PASS ')==28
 else:
  assert p.read_text().count('PASS ')==7
print('PASS all 28 supplied cue paths in 1/2/4 local players; actual native damage, committed attacks and death gates')
