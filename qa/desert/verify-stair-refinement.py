"""Focused native staircase revision: exact doors/paths, local geometry only."""
from pathlib import Path
import subprocess,sys,json,hashlib,importlib.util,math
from sfpipe import sdf,srf,native
from PIL import Image,ImageFont,ImageDraw
import numpy as np
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(root/'datafile.sdf');base='548cda666edabc86c87ffacdff585da8cda990e5'
m=json.loads(Path('qa/desert/stair-refinement-manifest.json').read_text())
changed=set(subprocess.check_output(['git','diff','--name-only',base,'HEAD']).decode().splitlines())
assert {p for p in changed if p.startswith(('datadir/','source/'))}=={'datadir/DESERT15.SRF','datadir/DSSTEP.JPG'}
old=src.read('DSOLD15.SRF');new=src.read('DESERT15.SRF')
assert hashlib.sha256(old).hexdigest()==m['before_sha'] and hashlib.sha256(new).hexdigest()==m['sha256']
assert hashlib.sha256(src.read('DSSTEP.JPG')).hexdigest()==m['texture_sha']
a=srf.decode(old,'before');b=srf.decode(new,'after');srf.check(b,'after')
assert a.walls==b.walls and a.links==b.links and np.array_equal(a.waypoints,b.waypoints) and np.array_equal(a.routes,b.routes) and np.array_equal(a.minimap,b.minimap)
assert np.array_equal(a.verts,b.verts[:len(a.verts)]) and np.array_equal(a.uvs,b.uvs[:len(a.uvs)])
assert len([f for v,f in b.walls if f&15==5])==3
assert a.groups==b.groups
assert all(a.flags[i]==b.flags[i] and a.names[i]==b.names[i] for i in range(32) if i!=26)
# Reproduce exact committed local patch with original graybox bytes.
gray=subprocess.check_output(['git','show','bb96c991af0a0796c025246f174166495aee28cd:datadir/DESERT15.SRF'])
assert hashlib.sha256(gray).hexdigest()==m['gray_before_sha']
spec=importlib.util.spec_from_file_location('stair_patch','qa/desert/stair-refinement-author.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
rr,detail=mod.patch(a,srf.decode(gray,'gray'))
assert srf.encode(rr)==new and detail['shifted_column_faces']==48
# Physically unchanged author triangles outside the rectangles (and moved prop).
from collections import Counter
def remote(t,r):
 p=r.verts[np.array(t)[:,0]]/256.
 for st in m['stairs']:
    if not (np.max(p[:,0])<st['x0']-1e-8 or np.min(p[:,0])>st['x1']+1e-8 or np.max(p[:,1])<st['y0']-1e-8 or np.min(p[:,1])>st['y1']+1e-8):return False
 return True
for slot in (7,8,9,10):
 aa=Counter(tuple(map(tuple,t.tolist()))for t in a.tris[slot] if remote(t,a));bb=Counter(tuple(map(tuple,t.tolist()))for t in b.tris[slot] if remote(t,b))
 assert all(bb[k]>=v for k,v in aa.items()),slot
views={
 'original':('CELLR001',1,(1.5,22.8,32768),(17.5,36,12,1.5,14,-4)),
 'before-south':('DSOLD15',0,(20,-28,16384),(35,-34,22,19,-12,6)),
 'after-south':('DESERT15',0,(20,-28,16384),(35,-34,22,19,-12,6)),
 'before-north':('DSOLD15',0,(16,27,49152),(33,37,23,17,15,7)),
 'after-north':('DESERT15',0,(16,29,49152),(33,37,23,17,15,7)),
}
for tag,(stem,area,hero,cam) in views.items():
 hx,hy,face=hero;p=out/tag
 cmds=[f'room {stem} WALLSET0 0 0 17 128 {area} 0 all']
 if tag in ('before-south','after-south'):cmds+=[f'heights {out/(tag+".map")}',f'state {out/(tag+".state")}']
 cmds +=[f'desertstylehero {hx} {hy} {face} {out/(tag+"-player.txt")}', 'eye '+' '.join(map(str,cam)),f'view {p}']
 native.run(root/'sfpreview',src.path,cmds,(1600,1200),timeout=180)
 native.picture(p).convert('RGB').save(p.with_suffix('.png'))
aa=np.frombuffer((out/'before-south.map').read_bytes(),dtype='<i2').reshape(1024,1024)
bb=np.frombuffer((out/'after-south.map').read_bytes(),dtype='<i2').reshape(1024,1024)
yy,xx=np.mgrid[0:1024,0:1024];xx=(xx-512)/4.;yy=(yy-512)/4.
mask=np.zeros((1024,1024),bool)
for st in m['stairs']:mask|=(xx>=st['x0']-0.6)&(xx<=st['x1']+.6)&(yy>=st['y0']-.6)&(yy<=st['y1']+.6)
diff=np.abs(aa.astype(int)-bb.astype(int))*40/16384
outside=diff[~mask];print('Native height outside cut: changed',int(np.count_nonzero(outside)),'max feet',float(outside.max()),flush=True)
assert float(outside.max())<=.20 and np.count_nonzero(outside)<500, 'unrelated collision changed outside both stair cuts'
def ht(x,y):return int(bb[int((y+.125)*4+512),int((x+.125)*4+512)])*40/16384
for st in m['stairs']:
 y=np.linspace(st['y0'],st['y1'],15);mid=(y[:-1]+y[1:])/2.;x=(st['x0']+st['x1'])/2
 expected=list(range(1,15))if st['up']else list(range(13,-1,-1))
 for dx in (-3,0,3):
   h=[ht(x+dx,p)for p in mid];assert max(abs(q-w)for q,w in zip(h,expected))<.08,(st['id'],dx,h,expected)
 print('14 step heights',st['id'],[round(ht(x,p),3)for p in mid], 'tread ft',(st['y1']-st['y0'])/14,flush=True)
assert abs(ht(20,-34))<.15 and abs(ht(16,33.25))<.15
assert abs(ht(20,-6.75)-14)<.15 and abs(ht(16,7.4)-14)<.15
# Three door centers and portal approach samples must stay exactly same.
for vv,f in b.walls:
 if f&15==5:
   ix=b.walls.index((vv,f));p=b.verts[[b.walls[ix-1][0],vv],:2]/256.
   center=p.mean(axis=0)
   for px,py in [center,(center[0]*.97,center[1]*.97)]:
      iy=int((py+.125)*4+512);ix=int((px+.125)*4+512);assert aa[iy,ix]==bb[iy,ix]
# Both physical stair walks and full unchanged 14ft ledge jump rejection.
for tag,params in [('south','0 31 -12 0 0 31 -9.6 31 -8.4 20 -34.0 20 -6.4'),('north','0 31 -12 0 0 31 -9.6 31 -8.4 16 32.5 16 6.6')]:
 p=out/(tag+'-params.txt');q=out/(tag+'-physics.txt');p.write_text(params)
 native.run(root/'sfpreview',src.path,[f'room DESERT15 WALLSET0 0 0 17 128 0 0 all',f'desertvertical {p} {q}'],(64,48),timeout=180)
 proof=q.read_text();print(tag,proof,flush=True);assert 'PASS direct double' in proof and 'PASS CPLAYER walked' in proof
font=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',n)
def sheet(names,title,sub,filename):
 W=1720;H=90+math.ceil(len(names)/2)*650;im=Image.new('RGB',(W,H),(24,27,30));dr=ImageDraw.Draw(im);dr.text((20,10),title,font=font(32),fill='white');dr.text((20,52),sub,font=font(18),fill=(218,208,190))
 for i,(tag,label)in enumerate(names):
   x=(i%2)*860;y=90+(i//2)*650
   dr.text((x+12,y+3),label,font=font(23),fill='white')
   pic=Image.open(out/(tag+'.png'));pic.thumbnail((836,617),Image.Resampling.LANCZOS);im.paste(pic,(x+(860-pic.width)//2,y+31))
 im.save(out/filename,optimize=True)
sheet([('original','SoulFu original | Cellar'),('after-south','Deserto | escada sul refeita'),('before-south','Antes | 22 degraus'),('after-south','Depois | 14 degraus / 1 pé de espelho')],'Escada do deserto — referência e evolução','Mesma câmera de comparação, personagem nativo. 14 pés de desnível permanecem.','Deserto-escadas-refinadas-original.png')
sheet([('before-south','Sul | antes'),('after-south','Sul | depois (1,86 pé de piso)'),('before-north','Norte | antes'),('after-north','Norte | depois (1,80 pé de piso)')],'Ravina | as duas escadarias refeitas','Mesmas posições, largura 12 pés. Blocos de arenito, juntas escuras, patamares e portas mantidos.','Deserto-escadas-refinadas-antes-depois.png')
(out/'proof.json').write_text(json.dumps({'room':'DESERT15','sha':m['sha256'],'stairs':m['stairs'],'risers':14,'rise_ft':14,'outside_height_samples_changed':int(np.count_nonzero(outside)),'outside_max_diff_feet':float(outside.max()),'doors':3,'walks_pass':2,'direct_double_jump_blocked':True,'shifted_column_faces':48},indent=2))
print('PASS localized two staircases, native 14-foot climb, 3 actual gates, unchanged remote terrain and doors',flush=True)
