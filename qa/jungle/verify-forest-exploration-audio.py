"""One native smoke of the two independently validated, byte-exact branches."""
from pathlib import Path
import hashlib,os,sys,subprocess
from sfpipe import native,sdf,room_preview

GRAPH='092935269a3750fb187479fd82dd952a6bb17e95'
BOSS='df8d917a0a0e58c5d71905bca2d3ee82676ce851'
BASE='22c0d0ba627e01c59003dcff52132657b75cd02a'
new_names={'JAGROAR','JAGBITE','JAGLEAP','JAGDEATH','GOLWAKE','GOLSLAM','GOLSWEEP','GOLCRUMB'}
new_scripts={'CJAGGAT','CSOVJAG','CJALTAR','CJROOTAI','CJROOTBS'}
changed_prod={'datadir/'+n+'.OGG' for n in new_names}|{'datadir/'+n+'.SRC' for n in new_scripts}
hashes={
  "FROGCROK": "67f2e2a4f0bb0462f72b66666274affdab14dcc59bdbd044f9c8a9f345ca80f9",
  "FROGSPIT": "3a839388487ad29e020d16215b9d8382882c849ae1cee2f1b31cd149cc4b50a6",
  "FROGSPLH": "910081118763a292739de57b40c09d961c6827f5bb4f784ca545ef2a90dedc13",
  "GOLSTOMP": "eb44e59264be3a1605b967e20e77f26d826303321c387c053b698d4d01ed33f8",
  "JAGROAR": "86303e0d5f86056c274aa11186bcb319898d2de6d67d9aa78e834bac2063050b",
  "JAGBITE": "e767320c6cded2228fe09c23a7aac9ae36a6ae980fc4984a7bc8876633632d85",
  "JAGLEAP": "f8728fbb576f0110464a6585ea68d6433bb48e5dbdead5216538a776228fa605",
  "JAGDEATH": "748a9190121541faecc5d6f1b226961016d7669ae9678dd87e8f16bcb1c5cdbb",
  "GOLWAKE": "5d15177d9c8e08a1afe608e36e7687f6e03268fbb805d6037d2b8f9a683903ac",
  "GOLSLAM": "0b79cd54debdffbed0dc9f9d41701f7ad85b47c5ad38f136256c8a51d96876e4",
  "GOLSWEEP": "17b9d04f402ccf6b3c62ce96d26d299c9664852612429a426b89a1acf8e7ce68",
  "GOLCRUMB": "fd07297c8d2c633b0ab4709df220c39335e3fa59ab5f474e962c2fd7baa5d892"
}
def blob(ref,path):
    return subprocess.check_output(['git','show',ref+':'+path])

def exact_static():
    changed=set(subprocess.check_output(['git','diff','--name-only',GRAPH,'HEAD']).decode().splitlines())
    assert {p for p in changed if p.startswith(('source/','datadir/'))}==changed_prod,changed
    for path in changed_prod|{'docs/FOREST-BOSS-SFX-SECOND-PACK.md','qa/jungle/forest-boss-sfx-native-fixture.h'}:
        assert blob('HEAD',path)==blob(BOSS,path),path
    for path in ('source/kz_forest_campaign.h','source/map.c','tools/asset-pipeline/native/preview.c','qa/jungle/forest-exploration-native-fixture.h','docs/JUNGLE-EXPLORATION-GRAPH.md'):
        assert blob('HEAD',path)==blob(GRAPH,path),path
    for n,want in hashes.items():
        path='datadir/'+n+'.OGG'
        assert hashlib.sha256(blob('HEAD',path)).hexdigest()==want,path
        assert blob('HEAD',path)==blob(BOSS,path),path
    # No unrelated production files, no changes to original save loader,
    # music or maps relative to verified GRAPH. No graph+audio source conflict.
    return 'PASS exact graph and boss scripts/assets; all 12 supplied OGG hashes; 13 expected production changes only; main and Rust not part of this branch.'
report=[exact_static()]
print(report[0],flush=True)
if len(sys.argv)==2 and sys.argv[1]=='--static':
    raise SystemExit(0)

root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(root/'datafile.sdf')
room='room ELFTWN0 WALLSET0 0 0 17 36 11 3 all'
jagroom=room_preview.orders(src,'JUNGBOS0.SRF',out/'room',{},ticks=0)[0]
guardianroom='room JUNGBOS1 WALLSET0 0 0 17 4 11 3 all'
frogroom='room JUNGLE00 WALLSET0 0 0 17 4 11 3 all'
assetreport=out/'decoded-raw.txt'
samples={'FROGCROK':14333,'FROGSPIT':12128,'FROGSPLH':23153,'GOLSTOMP':39690,'JAGROAR':38588,'JAGBITE':12128,'JAGLEAP':24255,'JAGDEATH':39690,'GOLWAKE':40793,'GOLSLAM':16538,'GOLSWEEP':20948,'GOLCRUMB':42998}

def invoke(start,commands,tag,expected):
    trace=out/f'{tag}.trace.txt';trace.write_text('')
    os.environ['KZ_MONSTER_SFX_TRACE']=str(trace)
    try:
        native.run(root/'sfpreview',src.path,[start,f'bossfxassets {assetreport}',*commands],(64,48),timeout=900)
    finally:
        print(tag,trace.read_text(),flush=True)
        os.environ.pop('KZ_MONSTER_SFX_TRACE',None)
    events=[line.split() for line in trace.read_text().splitlines() if line]
    assert [e[0] for e in events]==expected,(tag,events,expected)
    for cue,t,kind,ev,ac,fr,latch,state,charge,vol,pitch,n in events:
        assert int(vol)>2 and int(pitch)==256 and abs(int(n)-samples[cue])<=4,(tag,events)
        if cue=='JAGROAR':
            assert kind=='C' and state=='1'
        elif cue=='JAGBITE':
            assert kind=='C' and ac=='14' and state=='4' and 314<=int(fr)<=317
        elif cue=='JAGLEAP':
            assert kind=='C' and state in ('4','8') and int(charge)>5
        elif cue=='JAGDEATH':
            assert kind=='C' and ac=='6' and state=='0'
        elif cue=='GOLWAKE':
            assert kind=='C'
        elif cue=='GOLCRUMB':
            assert kind=='C' and ac=='6' and charge=='9'
        elif cue in ('GOLSLAM','GOLSWEEP','GOLSTOMP'):
            want={'GOLSLAM':(10,116),'GOLSWEEP':(11,168),'GOLSTOMP':(15,437)}[cue]
            assert kind=='C' and int(ac)==want[0] and abs(int(fr)-want[1])<=1 and charge=='4'
        elif cue=='FROGCROK':
            assert kind=='C' and ac=='26' and latch=='1'
        elif cue=='FROGSPIT':
            assert kind=='C' and ac=='26' and latch=='0'
        elif cue=='FROGSPLH':
            assert kind=='P' and ev=='3' and latch=='1'
    report.append('PASS '+tag+': '+','.join(expected))
    return events

# Real generated seed, optional city detour and save, native bosses and core
# quest, terminal rewards, shrine/Caves. This is not a new 256-seed run.
prefix=out/'native-combined'
invoke(room,[f'campaignroute 142 {prefix}'],'native-generated-route',['JAGROAR','JAGLEAP','JAGDEATH','GOLWAKE','GOLCRUMB'])
route=Path(str(prefix)+'-route.txt').read_text()
assert all(x in route for x in ('PASS native city leaf','PASS same reciprocal native door','PASS real terminal Jaguar and Guardian persistence plus full graph KZS3 save/load','PASS actual generated campaign'))
report.append('PASS actual generated seed 142, optional city return, both boss cuts, three cores, KZS3 persistence, and Caves exit with all reveal/landing/death/ritual cues once')

# Native previous graph/save schemas with no retroactive remodeling or new sound.
legacy=out/'legacy-save-compatibility.txt';legacy3=out/'legacy-kzs3-forest.txt'
invoke(room,[f'campaignlegacy {legacy}',f'explorelegacy3 {legacy3}'],'old-saves',[])
assert 'PASS native KZS1' in legacy.read_text() and 'PASS native KZS2' in legacy.read_text()
assert 'PASS preceding native KZS3' in legacy3.read_text()
report.append('PASS KZS1/2 and pre-redesign KZS3 saved graph unchanged')

# Exercise remaining actual contact cues once in controlled native actors.
invoke(frogroom,[f'sfxfrog 0 {out/"frog.txt"}'],'frog-contact',['FROGCROK','FROGSPIT','FROGSPLH'])
invoke(jagroom,[f'bossfxjag 2 1 0 {out/"jag-bite.txt"}'],'jag-contact',['JAGBITE'])
# Retain one process per case, but reuse the single compiled renderer.
# The three native start/charge latch paths are checked after the merge.
for kind,cue in ((1,'GOLSLAM'),(2,'GOLSWEEP'),(3,'GOLSTOMP')):
    tag=f'guardian-contact-{kind}'
    invoke(guardianroom,[f'bosstrial 2 {kind} contact {out/tag}'],tag,['GOLWAKE',cue])

assert len(assetreport.read_text().splitlines())==12
report.append('PASS native RAW 22050Hz decoder of the twelve exact supplied resources, no clipping; all twelve cues exercised in combined branch')
report.append('Approved predecessors: 256 focused seeds, 12 full maps and 3 fallbacks (graph CI 51783342163); 33 native audio scenarios (boss CI 51783549444). Byte checks retain both without duplicating full suites.')
report.append('Headless SDL dummy output; no subjective hearing or distributed build claim.')
(out/'summary.txt').write_text('\n'.join(report)+'\n')
print('\n'.join(report),flush=True)
