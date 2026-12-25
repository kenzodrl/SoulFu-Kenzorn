"""Actual native SRF marker proof. No combat/campaign; old placeholders replaced."""
from pathlib import Path
import sys,subprocess,json,hashlib,math,collections
import numpy as np
from sfpipe import native,sdf,srf
from PIL import Image,ImageDraw
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
from sfpipe import room_preview
source=sdf.open_source(root/'datafile.sdf')
plan=json.loads(Path('qa/jungle/jungle-mob-placement.json').read_text())
specs={s['stem']:s for s in json.loads(Path('qa/town/jungle-region-manifest.json').read_text())['rooms']}
def git(ref,p):return subprocess.check_output(['git','show',ref+':'+p])
for q in plan['models']:
 for nm in [q['name']+'.DDD',q['texture']+'.JPG']:
  assert source.read(nm)==Path('datadir',nm).read_bytes()
 # Git blob IDs of approved donor assets checked independently by workflow.
for stem in ['ELFTWN0','JUNGBOS0','JUNGBOS1','JUNGSHRN','JUNGCAV0']:
 assert source.read(stem+'.SRF')==git(plan['base'],'datadir/'+stem+'.SRF'),stem
total=collections.Counter();actual=collections.Counter();results=[]
for room in plan['rooms']:
 stem=room['stem'];spec=specs[stem];folder=out/stem;folder.mkdir(exist_ok=True)
 pts=room['points'];raw=source.read(stem+'.SRF');old=git(plan['base'],'datadir/'+stem+'.SRF')
 assert hashlib.sha256(raw).hexdigest()==room['sha']
 a,b=srf.decode(old,stem),srf.decode(raw,stem)
 # Geometry, waypoints, door polygons, native minimap and tree ownership whole bytes unchanged.
 offset=int.from_bytes(old[76:80],'big')
 assert old[:offset+2]==raw[:offset+2],(stem,'geometry/header bytes')
 assert len(a.groups)==len(b.groups)==1
 stale={'CSNAKE.RUN','CGRUBBUG.RUN','CTRANCH.RUN','CBAT.RUN'}
 assert not any(x.name in stale for x in b.groups[0])
 for j,o in enumerate(a.groups[0]):
  if o.name not in stale:assert o.pack()==b.groups[0][j].pack(),(stem,o.name,'prop record changed')
 for q in pts:
  o=b.groups[0][q['recordIndex']];assert o.name==q['name'] and o.team==0 and o.detail==q['detail']
  assert tuple(x/256 for x in o.place)==tuple(q['pos'])
  assert q['pathDistance']>=q['radius']+1.7-1e-6 and q['gateDistance']>=q['radius']+9 and q['propDistance']>=q['radius']+2.3
  for r in pts:
   if q is not r:assert math.dist(q['pos'][:2],r['pos'][:2])>=q['radius']+r['radius']+1.8-1e-6
  total[q['name']]+=1
 assert sum(q['questSeal'] for q in pts)==int(stem in ['JUNGLE01','JUNGLE03','JUNGLE10'])
 first=room_preview.orders(source,stem+'.SRF',folder/'room',{},ticks=0)[0]
 def order(seed):
  w=first.split();w[5]=str(seed);return ' '.join(w)
 def read(p):
  data=[]
  for line in p.read_text().splitlines():
   n,m,x,y,z,h,i=line.split();data.append(dict(name=n+'.RUN',model=m,pos=[float(x),float(y),float(z)],floor=float(h),number=int(i)))
  return data
 def check(chars):
  found=[]
  for o in chars:
   q=next((q for q in pts if q['name']==o['name'] and math.dist(q['pos'][:2],o['pos'][:2])<.10),None)
   assert q and o['model']==q['model'],(stem,o)
   assert abs(o['pos'][2]-o['floor']-(1.3 if o['model']=='JGDRAGON' else 0))<.17,(stem,o,'native floor')
   assert abs(o['pos'][2]-q['pos'][2])<1.12,(stem,o,q,'authored elevation')
   found.append(q['recordIndex'])
  assert all(q['recordIndex'] in found for q in pts if q['detail']==240),(stem,'guaranteed native actor absent')
  return set(found)
 # The native preview harness has a finite per-process object reserve;
 # repeatedly reloading beyond 10 rooms can leave all actors absent.
 # Fresh runs of four seeds keep actual SRF spawn validation isolated.
 seen=set();counts=[]
 for seeds in ([7,19,37,61],[13,97,139,211],[251,173,83,41]):
  commands=[]
  for seed in seeds:commands += [order(seed),f'mobplacementstate {folder}/seed-{seed}.txt']
  native.run(root/'sfpreview',source.path,commands,(64,48),timeout=900)
  for seed in seeds:
   ch=read(folder/f'seed-{seed}.txt');seen|=check(ch);counts.append((len(ch),seed))
  if len(seen)==len(pts):break
 assert len(seen)==len(pts),(stem,len(seen),len(pts),'candidate not seen in native seed sample')
 _,seed=max(counts);chars=read(folder/f'seed-{seed}.txt')
 for o in chars:actual[o['name']]+=1
 overview=spec['overview'].split(',')
 orders=[order(seed),f'mobplacementstate {folder}/native-actors.txt','eye '+' '.join(overview),f'view {folder}/overview']
 # Real game-height close: group camera facing from near room axis at actual support height.
 def close(o,tag):
  x,y,z=o['pos'];dx=-x;dy=-y;L=math.hypot(dx,dy)or 1;ux,uy=dx/L,dy/L
  target=z+1.4 if o['model']!='JGGOLEM' else z+3
  D=16 if o['model']=='JGGOLEM' else 14
  eye=(x+ux*D-uy*4,y+uy*D+ux*4,z+10.5,x,y,target)
  orders.extend(['eye '+' '.join(f'{v:.3f}'for v in eye),f'view {folder}/{tag}'])
 golem=next((o for o in chars if o['model']=='JGGOLEM'),None)
 group=max(chars,key=lambda o:sum(math.dist(o['pos'][:2],q['pos'][:2])<15 for q in chars))
 close(group,'encounter')
 if golem:close(golem,'seal-golem')
 # Two actual candidate native views at alternate orientation for diverse species.
 other=max(chars,key=lambda o:math.dist(o['pos'][:2],group['pos'][:2]))
 close(other,'other-pack')
 native.run(root/'sfpreview',source.path,orders,(1024,768),timeout=900)
 for f in folder.glob('*.raw'):
  native.picture(f.with_suffix('')).convert('RGB').save(f.with_suffix('.png'))
 for p in folder.glob('seed-*.txt'):p.unlink()
 results.append(dict(stem=stem,count=len(pts),expected=sum(q['probability'] for q in pts),native_count=len(chars),seed=seed,all_candidates_observed=len(seen),nav_area=room['navArea'],native=chars))
 print(stem,len(pts),'candidates /',round(sum(q['probability'] for q in pts),2),'expected /',len(chars),'native, all candidates observed in seed sample',flush=True)
assert sum(total.values())==96 and total['CJPGOLEM.RUN']==3
(out/'native-mob-placement-report.json').write_text(json.dumps(dict(species=dict(total),native_selected_seed=dict(actual),rooms=results),indent=2))
# Native overview contact sheet for quick comparison of all rooms.
sheet=Image.new('RGB',(960,5*260),(30,35,38));draw=ImageDraw.Draw(sheet)
for j,r in enumerate(results):
 im=Image.open(out/r['stem']/'overview.png');im.thumbnail((316,232))
 x=j%3*320;y=j//3*260;sheet.paste(im,(x,y+22))
 draw.text((x+8,y+5),f"{r['stem']} - {r['native_count']} in native sample",fill='white')
sheet.save(out/'all-13-native-overviews.png')
