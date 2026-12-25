"""Native visual redesign of JUNGBOS1 only; three inert quest altars.
No encounter, reward, campaign, AI or player-control code is installed."""
from pathlib import Path
import sys,hashlib,subprocess,json,struct,math
import numpy as np
from PIL import Image,ImageDraw
from sfpipe import srf,sdf,ddd,native,room_preview
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True);src=sdf.open_source(root/'datafile.sdf')
base='e1c6526bfdc6d9aa1fdc74de90302680849d2b26';stem='JUNGBOS1';oldraw=subprocess.check_output(['git','show',base+':datadir/'+stem+'.SRF']);raw=src.read(stem+'.SRF');old=srf.decode(oldraw,stem+' old');new=srf.decode(raw,stem+' new');srf.check(new,stem,known=old)
assert hashlib.sha256(raw).hexdigest()=='37fa54a5dcc0bc00b1820e27faaff6d28e52e5a50619977deaf06113d6b35751'
assert np.array_equal(old.verts,new.verts[:len(old.verts)]) and np.array_equal(old.uvs,new.uvs[:len(old.uvs)])
assert old.walls==new.walls and np.array_equal(old.waypoints,new.waypoints) and np.array_equal(old.routes,new.routes) and old.links==new.links and np.array_equal(old.minimap,new.minimap)
assert [[x.pack()for x in g]for g in old.groups]==[[x.pack()for x in g]for g in new.groups]
assert old.head==new.head and old.title==new.title
for s in [11,13,14,15,16,17,21,23,24,25,28]:assert np.array_equal(old.tris[s],new.tris[s]),s
assert np.array_equal(old.tris[12],new.tris[12][:len(old.tris[12])])
for s in ['ELFTWN0']+['JUNGLE%02d'%i for i in range(13)]+['JUNGBOS0','JUNGSHRN','JUNGCAV0']:
 assert src.read(s+'.SRF')==subprocess.check_output(['git','show',base+':datadir/'+s+'.SRF']),s
oldmeta=subprocess.check_output(['git','show',base+':datadir/JNGOCC15.DAT']);meta=src.read('JNGOCC15.DAT')
assert meta[:4]==oldmeta[:4] and meta[6:len(oldmeta)]==oldmeta[6:] and not any(meta[len(oldmeta):])
assert struct.unpack_from('>H',meta,4)[0]==len(new.verts)
assert src.read('JNGEDG14.DAT')==subprocess.check_output(['git','show',base+':datadir/JNGEDG14.DAT'])
def area(room,slots):
 n=0.
 for s in slots:
  x=room.verts[room.tris[s][:,:,0],:2]/256;a=x[:,1]-x[:,0];b=x[:,2]-x[:,0];n+=float(np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0]).sum()/2)
 return n
area0=area(old,[7,8,9]);area1=area(new,[7,8,9,19,20,22]);assert abs(area0-area1)<.10,(area0,area1)
assert new.triangles()<60000 and len(new.verts)<60000
boss=src.read('JROOTBOS.DDD');assert hashlib.sha256(boss).hexdigest()=='13f96ff16f9b8541ac97d0a51dc7b814f21c8bf5a49fc3e5936ef1b9c15f447c';model=ddd.decode(boss,'exact approved boss');assert len(model.frames)==456
first=room_preview.orders(src,stem+'.SRF',out/'room',{},ticks=0)[0]
orders=[first,f'state {out}/before.state',f'guardiangroundprobe {out}/combat-floor.txt',f'guardianvisual 0 -1 0 -32 49152 {out}/guardian-placement.txt','guardianpose 306 0 -1',
 'eye 0 -87 84 0 -1 2',f'view {out}/arena-overview',
 'eye 0 -6 118 0 -1 0',f'view {out}/arena-plan',
 'eye -23 -40 25 0 -1 5',f'view {out}/arena-arrival',
 'guardianhero 0 -14 16384','eye -18 -29 22 0 -1 6',f'view {out}/guardian-slumber',
 'guardianpose 401 0 -1',f'view {out}/guardian-awake',
 'guardianpose 306 0 -1']
altars=json.loads(Path('qa/jungle/guardian-arena-altar-plan.json').read_text())['altars']
for a in altars:
 i,x,y,z=a['id'],a['x'],a['y'],a['base'];hx,hy=a['approach'];facing=int(math.atan2(y-hy,x-hx)*65536/(2*math.pi))%65536
 cx=x+9 if x<0 else x-9
 orders += [f'guardianhero {hx:.3f} {hy:.3f} {facing}',f'eye {cx:.3f} {y-10:.3f} {z+11:.3f} {x:.3f} {y:.3f} {z+1:.3f}',f'view {out}/altar-{i}']
orders += ['guardianhero 0 -14 16384','eye -17 -27 20 0 -1 6']
wake=list(range(306,402,3))
for i,f in enumerate(wake):orders +=[f'guardianpose {f} 0 -1',f'view {out}/wake-{i:02d}']
native.run(root/'sfpreview',src.path,orders,(1024,768),timeout=900)
ground=np.loadtxt(out/'combat-floor.txt')
oldfirst=room_preview.orders(src,'JUNGBOLD.SRF',out/'oldroom',{},ticks=0)[0]
native.run(root/'sfpreview',src.path,[oldfirst,f'guardiangroundprobe {out}/original-combat-floor.txt'],(320,320))
oldground=np.loadtxt(out/'original-combat-floor.txt');delta=np.abs(ground[:,2]-oldground[:,2]);core=ground[np.hypot(ground[:,0],ground[:,1]+1)<=12]
print('Native floor delta',float(delta.max()),'original span',float(np.ptp(oldground[:,2])),'new span',float(np.ptp(ground[:,2])),'core span',float(np.ptp(core[:,2])),ground[delta.argmax()].tolist())
assert delta.max()<.16,(ground[delta.argmax()],oldground[delta.argmax()])
assert np.ptp(core[:,2])<.7,np.ptp(core[:,2])
def pic(stem):return native.picture(out/stem).convert('RGB')
for n in ['arena-overview','arena-plan','arena-arrival','guardian-slumber','guardian-awake','altar-1','altar-2','altar-3']:pic(n).save(out/(n+'.png'))
# Native arena/altar views are staged concept only, then the existing
# approved awakening. This is not a hidden implemented quest.
frames=[];duration=[]
def append(n,caption,ms):
 im=Image.open(out/(n+'.png')).convert('RGB') if (out/(n+'.png')).exists() else pic(n);im.thumbnail((480,360));bg=Image.new('RGB',(480,394),(32,40,34));bg.paste(im,(0,30));d=ImageDraw.Draw(bg);d.text((8,8),caption,fill='white');frames.append(bg.quantize(colors=112));duration.append(ms)
append('arena-arrival','CONCEITO VISUAL - chegada ao santuario',1400)
append('altar-1','1/3 - Altar ocidental (ativacao futura)',1400)
append('altar-2','2/3 - Altar oriental (ativacao futura)',1400)
append('altar-3','3/3 - Altar do terraco (ativacao futura)',1400)
for i,f in enumerate(wake):append(f'wake-{i:02d}','CONCEITO VISUAL - despertar do Guardiao',105 if i<len(wake)-1 else 1000)
frames[0].save(out/'guardian-arena-start-concept.gif',save_all=True,append_images=frames[1:],duration=duration,loop=0,optimize=True)
report=dict(room=stem,room_sha256=hashlib.sha256(raw).hexdigest(),boss_sha256=hashlib.sha256(boss).hexdigest(),vertices=len(new.verts),triangles=new.triangles(),door_count=sum((f&15)>=3 for _,f in new.walls),exact_other_17_rooms=True,exact_all_object_records=True,object_count=sum(len(g)for g in new.groups),old_floor_area=area0,new_floor_area=area1,central_floor_height_span=float(np.ptp(core[:,2])),broad_court_height_span=float(np.ptp(ground[:,2])),native_floor_max_delta=float(delta.max()),central_probe_count=len(ground),tree_ownership_preserved=True,altars=altars,start_staged_visual_only=True)
(out/'native-guardian-arena-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
