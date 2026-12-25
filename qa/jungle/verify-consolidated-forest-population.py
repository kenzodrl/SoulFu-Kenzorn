"""Native integration of seven species plus the three actual quest guardians."""
from pathlib import Path
import sys,subprocess,hashlib,json,math,collections
from PIL import Image,ImageDraw
from sfpipe import sdf,srf,native,room_preview
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(root/'datafile.sdf')
base='08a361312382a5b95fe9a840761d1dadc9a5bdad'
latest='ff6dda0b76e65d31c6524e9b784e049a83b3bcd9'
def git(p):return subprocess.check_output(['git','show',base+':'+p])
specs={s['stem']:s for s in json.loads(Path('qa/town/jungle-region-manifest.json').read_text())['rooms']}
plan=json.loads(Path('qa/jungle/jungle-mob-placement.json').read_text())
pins={"JGFROG.DDD":"e435b1e69522918f8dd2ca6aaae0706a95e34512","JGFROGT.JPG":"53dae25b26189a5d23534613c532266c90aeeb43","JGCENTI.DDD":"52aa6bddb1effdf8fd09b21ae0101f6c24c58546","JGCENTT.JPG":"314fb03d853b645e3507bf0d033a33656be84ed9","JGJAGUAR.DDD":"3f6f7f497e12b2a0811fa4ca7ced55ac9d2d0ce5","JGJAGUT.JPG":"6f112e18456e360ee123158092f578d797b8f812","JGPLANT.DDD":"ad4bb811b24c55c63122ae12d9344d967ebc1068","JGPLANTT.JPG":"88f90fc7388e92a78f49db926061710ce255b705","JGGOLEM.DDD":"2c00cc5b12f83bd098e47d7235b579b953ebb51a","JGGOLEMT.JPG":"61ad360ea59e46396dc271062233f0b5563a916a","JGMONKEY.DDD":"6be6c2bd4ea5a5d3110042182f0548132fe39d98","JGMONKT.JPG":"da73f1d17ab53caa64d05fd7a150c3ae73315da2","JGDRAGON.DDD":"aa417531b08a92d0fea019dae4c534ed96cb82f5","JGDRAGT.JPG":"7f6034a67f0f2c2899aaac36dc802548b6882573","JGTATU.DDD":"c62f7e5f70863159d81ea980a14a4c627163a462","JGTATUT.JPG":"258c68f906b7ac5fde14a648863a51db4938bf40"}
for name,h in pins.items():
 raw=src.read(name)
 assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==h,name
for n in ['ELFTWN0','JUNGBOS0','JUNGBOS1','JUNGSHRN','JUNGCAV0']:
 assert src.read(n+'.SRF')==subprocess.check_output(['git','show',latest+':datadir/'+n+'.SRF']),n
counts=collections.Counter();observed=collections.Counter();summary=[]
for room in plan['rooms']:
 stem=room['stem'];folder=out/stem;folder.mkdir(exist_ok=True)
 a=git('datadir/'+stem+'.SRF');b=src.read(stem+'.SRF')
 assert hashlib.sha256(b).hexdigest()==room['sha']
 assert b==subprocess.check_output(['git','show',latest+':datadir/'+stem+'.SRF'])
 offset=int.from_bytes(a[76:80],'big')
 assert len(a)==len(b) and a[:offset+4]==b[:offset+4]
 old=srf.decode(a,stem);new=srf.decode(b,stem)
 active=0
 for j,(p,q) in enumerate(zip(old.groups[0],new.groups[0])):
  if p.name.startswith('CJP') and p.name!='CJPGOLEM.RUN':
   assert p.team==0 and q.team==1 and p.pack()[:14]==q.pack()[:14] and p.pack()[15:]==q.pack()[15:],(stem,p.name)
   active+=1;counts[p.name]+=1
  else:assert p.pack()==q.pack(),(stem,p.name)
 assert sum(q.name=='CJPGOLEM.RUN' for q in new.groups[0])==int(stem in ['JUNGLE01','JUNGLE03','JUNGLE10'])
 first=room_preview.orders(src,stem+'.SRF',folder/'room',{},ticks=0)[0]
 w=first.split();w[5]='7';order=' '.join(w)
 # Genuine native SRF spawn and initial model/texture/team check, then actual
 # runtime idle (no player; defensive null-target guards must be safe).
 cmds=[order,f'mobplacementstate {folder}/native-actors.txt',f'state {folder}/initial.state','tick 20',f'mobplacementstate {folder}/native-idle.txt',f'state {folder}/idle.state','eye '+' '.join(specs[stem]['overview'].split(',')),f'view {folder}/overview']
 native.run(root/'sfpreview',src.path,cmds,(800,600),timeout=900)
 state=(folder/'native-actors.txt').read_text().splitlines()
 pts=room['points'];seen=set()
 for line in state:
  name,model,x,y,z,floor,id,team,hp=line.split();pos=[float(x),float(y),float(z)]
  q=next((q for q in pts if q['name']==name+'.RUN' and math.dist(q['pos'][:2],pos[:2])<.15),None)
  assert q and model==q['model'],(stem,line)
  assert int(team)==1
  assert int(hp)==20 if q['questSeal'] else int(hp)>1
  assert q['recordIndex'] not in seen
  seen.add(q['recordIndex']);observed[q['name']]+=1
 assert all(q['recordIndex'] in seen for q in pts if q['detail']==240),(stem,'guaranteed monster absent')
 # Collect all probabilistic actors over actual native seed samples, not
 # merely authored records. Each run stays below native actor reserve limit.
 for seeds in ((19,37,61,97),(13,139,211,251),(173,83,41,53)):
  if len(seen)==len(pts):break
  orders=[]
  for sd in seeds:
   w=first.split();w[5]=str(sd)
   orders += [' '.join(w),f'mobplacementstate {folder}/seed-{sd}.txt']
  native.run(root/'sfpreview',src.path,orders,(64,48),timeout=900)
  for sd in seeds:
   for line in (folder/f'seed-{sd}.txt').read_text().splitlines():
    name,model,x,y,z,floor,id,team,hp=line.split();pos=[float(x),float(y),float(z)]
    q=next((q for q in pts if q['name']==name+'.RUN' and math.dist(q['pos'][:2],pos[:2])<.15),None)
    assert q and model==q['model'] and int(team)==1,(stem,line)
    assert int(hp)==20 if q['questSeal'] else int(hp)>1
    if q['recordIndex'] not in seen:observed[q['name']]+=1
    seen.add(q['recordIndex'])
 assert len(seen)==len(pts),(stem,'not all actual native spawn markers observed',len(seen),len(pts))
 idle=(folder/'native-idle.txt').read_text().splitlines()
 assert len(idle)==len(state),(stem,'actor removed by idle tick')
 native.picture(folder/'overview').convert('RGB').save(folder/'overview.png')
 print(stem,'authored',len(pts),'native observed',len(state),'active authored',active,'20 idle ticks',flush=True)
 summary.append(dict(room=stem,authored=len(pts),native_spawned=len(state),active_authored=active))
assert sum(counts.values())==93
assert len(counts)==7
assert observed['CJPGOLEM.RUN']==3 and sum(observed.values())==96,observed
print('actual active markers',dict(counts),'all native observed across seeds',dict(observed))
# Repeat only a focused integration subset of approved frog test using actual
# SRF alias (single launch, ally in path, interruption).
first=room_preview.orders(src,'JUNGLE00.SRF',out/'frog',{},ticks=0)[0]
native.run(root/'sfpreview',src.path,[first,f'integrationfrog {out}/native-frog-compatibility.txt'],(64,48),timeout=900)
print((out/'native-frog-compatibility.txt').read_text())
first=room_preview.orders(src,'JUNGBOS1.SRF',out/'mixed',{},ticks=0)[0]
native.run(root/'sfpreview',src.path,[first,f'integrationdragon {out}/native-dragon-long-chase.txt'],(64,48),timeout=900)
print((out/'native-dragon-long-chase.txt').read_text())
for party in [1,2,4]:
 native.run(root/'sfpreview',src.path,[first,f'integrationmix {party} {int(party==4)} {out}/mixed-party{party}'],(800,600),timeout=900)
 print((out/f'mixed-party{party}.txt').read_text())
images=[native.picture(out/f'mixed-party4-{j:02d}').convert('RGB')for j in range(23)]
for j in (2,7,12,19):images[j].save(out/f'mixed-party4-{j:02d}.png')
gif=[im.resize((480,360),Image.Resampling.LANCZOS).quantize(colors=128)for im in images]
gif[0].save(out/'mixed-party4-native.gif',save_all=True,append_images=gif[1:],duration=67,loop=0,optimize=True)
assert (out/'mixed-party4-native.gif').stat().st_size<5_000_000
# Overview contact sheet actual native.
sheet=Image.new('RGB',(960,5*260),(30,35,38));draw=ImageDraw.Draw(sheet)
for j,r in enumerate(summary):
 im=Image.open(out/r['room']/'overview.png');im.thumbnail((316,232))
 x=j%3*320;y=j//3*260;sheet.paste(im,(x,y+22));draw.text((x+8,y+5),f"{r['room']} / {r['native_spawned']} native",fill='white')
sheet.save(out/'all-13-native-hostile-overviews.png')
(out/'integration-report.json').write_text(json.dumps(dict(authored=dict(counts),observed=dict(observed),rooms=summary),indent=2))
