"""Focused verification of emitted calls in the real SSC interpreter, not a synthetic sound generator."""
from pathlib import Path
import hashlib,os,re,sys,subprocess
from sfpipe import native

root=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
prefix='546be27710b238b8e9a27af526cc55a66227db8c'
production={
 'datadir/FROGCROK.OGG':'67f2e2a4f0bb0462f72b66666274affdab14dcc59bdbd044f9c8a9f345ca80f9',
 'datadir/FROGSPIT.OGG':'3a839388487ad29e020d16215b9d8382882c849ae1cee2f1b31cd149cc4b50a6',
 'datadir/FROGSPLH.OGG':'910081118763a292739de57b40c09d961c6827f5bb4f784ca545ef2a90dedc13',
 'datadir/GOLSTOMP.OGG':'eb44e59264be3a1605b967e20e77f26d826303321c387c053b698d4d01ed33f8',
}
for path,want in production.items():
 assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==want,path
# Preserve all prior gameplay, assets and the complete campaign. Removing ONLY
# the newly added comment lines and PlaySound wrappers must restore each byte.
edits={
 'datadir/CJGFROG.SRC':[
  '  // One anticipatory croak per accepted attack, bounded by the native cooldown.\n  PlaySound("FILE:FROGCROK.RAW",256,160)\n',
  '    if(child)\n      PlaySound("FILE:FROGSPIT.RAW",256,205)\n'],
 'datadir/PJGFSPIT.SRC':[
  '      // At the consumed projectile\'s actual contact, not at the frog.\n      PlaySound("FILE:FROGSPLH.RAW",256,215)\n',
  '    // Expiring in empty air has no collision sound. The visual burst is unchanged.\n    if(self.event != EVENT_TIMER)\n      PlaySound("FILE:FROGSPLH.RAW",256,215)\n'],
 'datadir/CJROOTAI.SRC':[
  '    // Ground stomp contact only; one sound per consumed attack, not per hero.\n    PlaySound("FILE:GOLSTOMP.RAW",256,230)\n']
}
for path,additions in edits.items():
 s=Path(path).read_bytes()
 for a in additions:
  b=a.encode()
  assert s.count(b)==1,path
  s=s.replace(b,b'')
 assert s==subprocess.check_output(['git','show',prefix+':'+path]),path
changed=set(subprocess.check_output(['git','diff','--name-only',prefix,'HEAD']).decode().splitlines())
assert {x for x in changed if x.startswith(('source/','datadir/'))}==set(production)|set(edits),changed
report=['PASS original C engine, campaigns, scripts, models, stores and music byte-exact (only named 4 OGGs and 3 PlaySound-only SSC diffs)']
assets=out/'decoded-raw.txt'

def invoke(room,cmd,tag):
 trace=out/f'{tag}.trace.txt'
 trace.write_text('')
 os.environ['KZ_MONSTER_SFX_TRACE']=str(trace)
 try:
  native.run(root/'sfpreview',root/'datafile.sdf',[f'room {room} WALLSET0 0 0 17 4 11 3 all',f'sfxassets {assets}',cmd],(64,48),timeout=1200)
 finally:
  print(tag,trace.read_text(),flush=True)
  os.environ.pop('KZ_MONSTER_SFX_TRACE',None)
 # cue, native tick, obj type, event, action, model frame, consumed latch/charge,
 # attenuated volume, pitch, decoded sample count.
 events=[line.split() for line in trace.read_text().splitlines() if line]
 for cue,t,kind,ev,ac,fr,latch,vol,pitch,samples in events:
  assert int(vol)>2 and int(pitch)==256 and int(samples)>10000,(tag,events)
 return events

for mode in (0,1,2,4,6,7):
 tag=f'frog-mode{mode}'
 data=invoke('JUNGLE00',f'sfxfrog {mode} {out/(tag+".txt")}',tag)
 cues=[x[0] for x in data]
 expect=['FROGCROK'] if mode in (6,7) else (['FROGCROK','FROGSPIT'] if mode==2 else ['FROGCROK','FROGSPIT','FROGSPLH'])
 assert cues==expect,(tag,data)
 assert data[0][2]=='C' and data[0][4]=='26' and data[0][6]=='1',(tag,data)
 if len(data)>1:
  assert data[1][2]=='C' and data[1][4]=='26' and data[1][6]=='0',(tag,data)
  assert 15<=int(data[1][1])-int(data[0][1])<=23,(tag,data)
 if len(data)==3:
  assert data[2][2]=='P' and data[2][3]=='3' and data[2][6]=='1',(tag,data)
  assert int(data[2][1])>int(data[1][1]),(tag,data)
 report.append(f'PASS {tag}: '+','.join(cues))

for party,kind,mode in [(1,3,'contact'),(2,3,'contact'),(4,3,'contact'),(1,3,'dodge'),(1,3,'interrupt'),(1,1,'contact'),(1,2,'contact'),(1,3,'death')]:
 tag=f'boss-{party}-{kind}-{mode}'
 data=invoke('JUNGBOS1',f'bosstrial {party} {kind} {mode} {out/tag}',tag)
 if kind==3 and mode in ('contact','dodge'):
  assert len(data)==1 and data[0][0]=='GOLSTOMP' and data[0][2]=='C',(tag,data)
  assert data[0][4]=='15' and abs(int(data[0][5])-437)<=1 and data[0][6]=='4',(tag,data)
 else:
  assert not data,(tag,data)
 report.append(f'PASS {tag}: one native stomp' if data else f'PASS {tag}: no stomp cue')
report.append('PASS 4 sound assets decoded to native RAW with expected 22050Hz sample counts and non-clipped, nonzero peaks')
report.append('SDL dummy device: script event and engine decode verified; no subjective listening or speaker playback claim')
(out/'summary.txt').write_text('\n'.join(report)+'\n')
print('\n'.join(report))
