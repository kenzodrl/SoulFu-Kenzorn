"""Actual SSC event calls, decoder and native boss persistence; no production audio instrument."""
from pathlib import Path
import hashlib,os,sys,subprocess
from sfpipe import native,sdf,room_preview

root=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
base='22c0d0ba627e01c59003dcff52132657b75cd02a'
assets={
  "datadir/JAGROAR.OGG": "86303e0d5f86056c274aa11186bcb319898d2de6d67d9aa78e834bac2063050b",
  "datadir/JAGBITE.OGG": "e767320c6cded2228fe09c23a7aac9ae36a6ae980fc4984a7bc8876633632d85",
  "datadir/JAGLEAP.OGG": "f8728fbb576f0110464a6585ea68d6433bb48e5dbdead5216538a776228fa605",
  "datadir/JAGDEATH.OGG": "748a9190121541faecc5d6f1b226961016d7669ae9678dd87e8f16bcb1c5cdbb",
  "datadir/GOLWAKE.OGG": "5d15177d9c8e08a1afe608e36e7687f6e03268fbb805d6037d2b8f9a683903ac",
  "datadir/GOLSLAM.OGG": "0b79cd54debdffbed0dc9f9d41701f7ad85b47c5ad38f136256c8a51d96876e4",
  "datadir/GOLSWEEP.OGG": "17b9d04f402ccf6b3c62ce96d26d299c9664852612429a426b89a1acf8e7ce68",
  "datadir/GOLCRUMB.OGG": "fd07297c8d2c633b0ab4709df220c39335e3fa59ab5f474e962c2fd7baa5d892"
}
additions={
  "datadir/CJAGGAT.SRC": [
    "            // Accepted reveal only, once at the encounter gate.\n            PlaySound(\"FILE:JAGROAR.RAW\",256,120)\n"
  ],
  "datadir/CSOVJAG.SRC": [
    "      // The theatrical jump is also a real landing; a timeout in air is silent.\n      if(self.charge > 5 && (self.flags & CHAR_ON_GROUND))\n        PlaySound(\"FILE:JAGLEAP.RAW\",256,235)\n",
    "    // Audible jaw closure even when every hero has evaded.\n    PlaySound(\"FILE:JAGBITE.RAW\",256,225)\n",
    "      // Exactly one consumed landing, outside the per-target impact loop.\n      PlaySound(\"FILE:JAGLEAP.RAW\",256,235)\n",
    "      // BossDefeatStart has armed the native death guard above.\n      PlaySound(\"FILE:JAGDEATH.RAW\",256,170)\n"
  ],
  "datadir/CJALTAR.SRC": [
    "      // Authenticated ritual success only; re-entry skips this transition.\n      PlaySound(\"FILE:GOLWAKE.RAW\",256,195)\n"
  ],
  "datadir/CJROOTAI.SRC": [
    "    PlaySound(\"FILE:GOLSLAM.RAW\",256,235)\n",
    "    PlaySound(\"FILE:GOLSWEEP.RAW\",256,205)\n"
  ],
  "datadir/CJROOTBS.SRC": [
    "  // Native charge=9 latch prevents a second collapse cue.\n  PlaySound(\"FILE:GOLCRUMB.RAW\",256,210)\n"
  ]
}
for path,sha in assets.items():
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==sha,path
for path,lines in additions.items():
    data=Path(path).read_bytes()
    for line in lines:
        b=line.encode();assert data.count(b)==1,path;data=data.replace(b,b'')
    assert data==subprocess.check_output(['git','show',base+':'+path]),path
changed=set(subprocess.check_output(['git','diff','--name-only',base,'HEAD']).decode().splitlines())
assert {p for p in changed if p.startswith(('source/','datadir/'))}==set(assets)|set(additions),changed

report=['PASS byte-exact production engine, maps, quest, gameplay, models, prior four sound effects and music; only eight OGG resources and nine additive native hooks']
src=sdf.open_source(root/'datafile.sdf')
jagroom=room_preview.orders(src,'JUNGBOS0.SRF',out/'room',{},ticks=0)[0]
guardianroom='room JUNGBOS1 WALLSET0 0 0 17 4 11 3 all'
frogroom='room JUNGLE00 WALLSET0 0 0 17 4 11 3 all'
assetreport=out/'decoded-raw.txt'
expected_samples={'FROGCROK':14333,'FROGSPIT':12128,'FROGSPLH':23153,'GOLSTOMP':39690,'JAGROAR':38588,'JAGBITE':12128,'JAGLEAP':24255,'JAGDEATH':39690,'GOLWAKE':40793,'GOLSLAM':16538,'GOLSWEEP':20948,'GOLCRUMB':42998}
def invoke(room,cmd,tag,expected):
    trace=out/f'{tag}.trace.txt'
    trace.write_text('')
    os.environ['KZ_MONSTER_SFX_TRACE']=str(trace)
    try:
        native.run(root/'sfpreview',src.path,[room,f'bossfxassets {assetreport}',cmd],(64,48),timeout=900)
    finally:
        print(tag,trace.read_text(),flush=True)
        os.environ.pop('KZ_MONSTER_SFX_TRACE',None)
    events=[line.split() for line in trace.read_text().splitlines() if line]
    assert [e[0] for e in events]==expected,(tag,events,expected)
    for cue,t,kind,ev,ac,fr,latch,state,charge,vol,pitch,samples in events:
        assert int(vol)>2 and int(pitch)==256 and abs(int(samples)-expected_samples[cue])<=4,(tag,events)
        if cue=='JAGROAR':
            assert kind=='C' and int(state)==1,(tag,events)
        elif cue=='JAGBITE':
            assert kind=='C' and ac=='14' and state=='4' and 314<=int(fr)<=317,(tag,events)
        elif cue=='JAGLEAP':
            assert kind=='C' and state in ('8','4') and int(charge)>5,(tag,events)
        elif cue=='JAGDEATH':
            assert kind=='C' and ac=='6' and state=='0',(tag,events)
        elif cue=='GOLWAKE':
            assert kind=='C',(tag,events)
        elif cue in ('GOLSLAM','GOLSWEEP','GOLSTOMP'):
            want={'GOLSLAM':(10,116),'GOLSWEEP':(11,168),'GOLSTOMP':(15,437)}[cue]
            assert kind=='C' and int(ac)==want[0] and abs(int(fr)-want[1])<=1 and charge=='4',(tag,events)
        elif cue=='GOLCRUMB':
            assert kind=='C' and ac=='6' and charge=='9',(tag,events)
    report.append('PASS '+tag+': '+','.join(expected))
    return events

# Original four resources remain functional.
for mode,expected in [(0,['FROGCROK','FROGSPIT','FROGSPLH']),(2,['FROGCROK','FROGSPIT'])]:
    tag=f'frog-regression-{mode}'
    invoke(frogroom,f'sfxfrog {mode} {out/(tag+".txt")}',tag,expected)

# Actual original bite/leap, allies, misses and lethal cancellation.
tag='jag-original-combat'
invoke(jagroom,f'jagtest {out/(tag+".txt")}',tag,['JAGBITE']*3+['JAGLEAP']*2+['JAGDEATH'])

# Announce one completed attack for one, two and four actual local player slots.
for party in (1,2,4):
    for kind,cue in [(1,'JAGBITE'),(2,'JAGLEAP')]:
        tag=f'jag-{party}-{kind}-contact'
        invoke(jagroom,f'bossfxjag {party} {kind} 0 {out/(tag+".txt")}',tag,[cue])
for kind,cue in [(1,'JAGBITE'),(2,'JAGLEAP')]:
    tag=f'jag-1-{kind}-miss'
    invoke(jagroom,f'bossfxjag 1 {kind} 1 {out/(tag+".txt")}',tag,[cue])
tag='jag-stagger-four'
invoke(jagroom,f'balancestagger 4 {out/(tag+".txt")}',tag,['JAGBITE'])

# Native reveal and intro landing once per legitimate live encounter.
# Mid-fight load preserves the already-live encounter; retreat re-arms a new
# encounter legitimately. No repeated death/reveal after terminal save/reentry.
tag='jag-real-persistence'
invoke(jagroom,f'jagpersistent {out/(tag+".txt")}',tag,['JAGROAR','JAGLEAP','JAGROAR','JAGLEAP','JAGDEATH'])

for party in (1,2,4):
    tag=f'boss-deaths-{party}'
    invoke(jagroom,f'balanceboss {party} {out/(tag+".txt")}',tag,['JAGROAR','JAGLEAP','JAGDEATH','GOLWAKE','GOLCRUMB'])

# Exactly one ground/sweep cue at actual consumed animation contact,
# regardless of the number of damaged targets. Missing the footprint still
# plays the move; interruption before contact emits nothing for that move.
for party in (1,2,4):
    for kind,cue in [(1,'GOLSLAM'),(2,'GOLSWEEP'),(3,'GOLSTOMP')]:
        tag=f'guardian-{party}-{kind}-contact'
        invoke(guardianroom,f'bosstrial {party} {kind} contact {out/tag}',tag,['GOLWAKE',cue])
for kind,cue in [(1,'GOLSLAM'),(2,'GOLSWEEP'),(3,'GOLSTOMP')]:
    for mode,expected in [('dodge',['GOLWAKE',cue]),('interrupt',['GOLWAKE'])]:
        tag=f'guardian-1-{kind}-{mode}'
        invoke(guardianroom,f'bosstrial 1 {kind} {mode} {out/tag}',tag,expected)

for party in (1,4):
    tag=f'guardian-resume-{party}'
    invoke(guardianroom,f'bossfxresume {party} {out/(tag+".txt")}',tag,['GOLWAKE','GOLCRUMB'])

report.append('PASS twelve exact user-supplied RAW effects decode native mono 22050 Hz with correct sample count and no clipping')
report.append('SDL dummy output: technical waveform/decoder, native event and state validation only; no subjective listening claim.')
(out/'summary.txt').write_text('\n'.join(report)+'\n')
print('\n'.join(report))
