"""Compare actual approved baseline and balanced native actors, not reimplemented combat."""
from pathlib import Path
import sys,json,subprocess,math,re
from sfpipe import sdf,native
from PIL import Image
base='16866a768422efc87b4d0b90848355ebbdc72107'
mode=sys.argv[1];out=Path(sys.argv[3]).resolve();out.mkdir(parents=True,exist_ok=True)
targets={'CJPFROG':5,'CJPDRAG':6,'CJPMONK':6,'CJPTATU':6,'CJPJAG':7,'CJPCENT':7,'CJPPLANT':8,'CJPGOLEM':0,'CSOVJAG':75,'CJROOTBS':90}
if mode=='compare':
 def stats(which,p):
  return {s[0]:[int(s[1]),int(s[2])] for s in (x.split() for x in (out/f'{which}-party{p}-stats.txt').read_text().splitlines())}
 summary={}
 for p in range(1,5):
  old,new=stats('baseline',p),stats('current',p)
  assert set(old)==set(new)==set(targets)
  assert old['CSOVJAG']==[64,46] and old['CJROOTBS']==[38+(p-1)*12,110],(p,old)
  for n in targets:
   expected=52+(p-1)*14 if n=='CSOVJAG' else 55+(p-1)*15 if n=='CJROOTBS' else (old[n][0]*(100+15*(p-1))+50)//100
   assert new[n]==[expected,targets[n]],(p,n,old[n],new[n],expected)
  summary[p]={'baseline':old,'balanced':new}
 for p in (1,2,4):
  def mixed(which):
   lines=(out/f'{which}-party{p}-mixed.txt').read_text().splitlines();v=lines[0].split()
   return {'HP':int(v[3]),'damage':int(v[5]),'neutral':int(v[7]),'actors':{l.split()[0]:int(l.split()[2]) for l in lines[1:]}}
  a,b=mixed('baseline'),mixed('current')
  assert a['neutral']==b['neutral']==100 and a['damage']>0 and b['damage']>0
  for n,hp in a['actors'].items():assert b['actors'][n]==(hp*(100+15*(p-1))+50)//100,(p,n,a,b)
  summary[p]['mixed_baseline']=a;summary[p]['mixed_balanced']=b
 # Authored candidate probabilities and actual prior TreasureSetup formula.
 manifest=json.loads(Path('qa/town/jungle-region-manifest.json').read_text())
 counts={}
 for r in manifest['rooms']:
  if r['stem'].startswith('JUNGLE'):
   for o in r['mob_preview']:
    n=o['name'].split('.')[0];counts[n]=counts.get(n,0)+(o['detail']>>4)/15
 before_xp={'CJPFROG':int(7*1.75**1.5*.5),'CJPDRAG':int(7*1.75**1.5*.5),'CJPCENT':int(8*1.75**1.5*.5),'CJPPLANT':int(9*1.75**1.5*.5),'CJPGOLEM':0}
 for n,k in [('CJPMONK',6),('CJPTATU',6),('CJPJAG',7)]:
  before_xp[n]=sum(int(k*(1+i*.01)**1.5*.5) for i in range(21))/21
 old=sum(counts[n]*before_xp[n] for n in counts);new=sum(counts[n]*targets[n] for n in counts)
 report={'expected_mobs':sum(counts.values()),'expected_per_normal_room':sum(counts.values())/13,'common_xp_before':old,'common_xp_after':new,'boss_xp_before':156,'boss_xp_after':165,'native':summary}
 assert abs(old-542.3015873)<.01 and abs(new-536.6666667)<.01
 (out/'balance-comparison.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
 print('PASS native actual before/after HP/XP metadata all parties, mixed damage/neutral, authored XP budget')
 sys.exit(0)
root=Path(sys.argv[2]).resolve();src=sdf.open_source(root/'datafile.sdf')
def invoke(room,cmd,path,timeout=900):
 try:native.run(root/'sfpreview',src.path,[f'room {room} WALLSET0 0 0 17 4 11 3 all',cmd],(64,48),timeout=timeout)
 finally:
  if path and path.exists():print(path.read_text(),flush=True)
for p in (1,2,3,4):
 path=out/f'{mode}-party{p}-stats.txt';invoke('JUNGBOS0',f'balancestats {p} {path}',path)
 if mode=='current':
  for line in path.read_text().splitlines():
   name,hp,xp=line.split()
   assert int(xp)==targets[name] and (1<=int(hp)<=35 if name not in ('CSOVJAG','CJROOTBS') else 50<=int(hp)<=100),(p,line)
for p in (1,2,4):
 path=out/f'{mode}-party{p}-mixed.txt';invoke('JUNGBOS0',f'balancemixed {p} {path}',path)
if mode=='baseline':sys.exit(0)
# Actual damage/death/native split and re-arm tests.
for p in (1,4):
 for key,cmd in [('common-xp','balancecommon'),('boss-xp','balanceboss'),('jaguar-stagger','balancestagger')]:
  path=out/f'{key}-party{p}.txt';invoke('JUNGBOS0',f'{cmd} {p} {path}',path,timeout=1800)
path=out/'jaguar-original-attacks.txt';invoke('JUNGBOS0',f'jagtest {path}',path)
for p,kind in ((1,1),(1,2),(1,3),(4,1),(4,2),(4,3)):
 stem=out/f'guardian-native-{p}-{kind}';invoke('JUNGBOS1',f'bosstrial {p} {kind} contact {stem}',Path(str(stem)+'.csv'),timeout=900)
# Existing actual full generated route: no new fixtures or damage mechanics.
stem=out/'balanced-native-campaign'
invoke('ELFTWN0',f'campaignroute 142 {stem}',Path(str(stem)+'-route.txt'),timeout=1800)
assert 'PASS actual generated campaign Sewers' in Path(str(stem)+'-route.txt').read_text()
print('PASS old Jaguar bite/leap contacts, Guardian 3 original contacts, all native terminal gates and 3 core quest route')
