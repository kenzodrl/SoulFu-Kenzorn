
"""Focused native canyon visual refinement: exact physical game data and door events."""
from pathlib import Path
import sys,json,hashlib,subprocess,importlib.util,io,collections
import numpy as np
from sfpipe import sdf,srf,native
from PIL import Image,ImageDraw,ImageFont
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(root/'datafile.sdf');base='a3c3b9352ee7da4e738df59e6c833059dd17fcff'
m=json.loads(Path('qa/desert/rock-refinement-manifest.json').read_text())
changed=set(subprocess.check_output(['git','diff','--name-only',base,'HEAD']).decode().splitlines())
expected={'datadir/DESERT15.SRF','source/charact.c'}|{f"datadir/{t['name']}.JPG"for t in m['textures']}
assert {p for p in changed if p.startswith(('datadir/','source/'))}==expected,changed
old=src.read('DSOLD15.SRF');new=src.read('DESERT15.SRF')
assert hashlib.sha256(old).hexdigest()==m['before_sha'] and hashlib.sha256(new).hexdigest()==m['sha256']
a=srf.decode(old,'old');b=srf.decode(new,'new');srf.check(b,'DESERT15')
assert a.walls==b.walls and a.links==b.links and a.groups==b.groups
for key in ('minimap','waypoints','routes'):assert np.array_equal(getattr(a,key),getattr(b,key))
assert len([f for v,f in b.walls if f&15==5])==3
assert np.array_equal(a.verts,b.verts[:len(a.verts)]) and np.array_equal(a.uvs,b.uvs[:len(a.uvs)])
for slot in range(32):
 if a.blocks(slot) and len(a.tris[slot]):assert b.blocks(slot) and np.array_equal(a.tris[slot],b.tris[slot]),slot
 if slot not in (15,20,21,23,24,27):assert np.array_equal(a.tris[slot],b.tris[slot]),slot
 if slot not in (21,24,27):assert a.flags[slot]==b.flags[slot] and a.names[slot]==b.names[slot],slot
assert np.array_equal(a.tris[26],b.tris[26]) and a.names[26]==b.names[26]
for t in m['textures']:assert hashlib.sha256(src.read(t['name']+'.JPG')).hexdigest()==t['sha256']
# Reproduction checks exact approved stairs and physical geometry. No remesh
# of the stair volumes or unrelated decoration is permitted.
sys.path.insert(0,str(Path('qa/town').resolve()))
def module(name,path):
 sp=importlib.util.spec_from_file_location(name,path);res=importlib.util.module_from_spec(sp);sp.loader.exec_module(res);return res
mod=module('rock_patch','qa/desert/rock-refinement-author.py');stylemod=module('canyon_b','qa/desert/canyon-style-author.py');mod.StyleMesh=stylemod.StyleMesh
gray=subprocess.check_output(['git','show','bb96c991af0a0796c025246f174166495aee28cd:datadir/DESERT15.SRF'])
style=subprocess.check_output(['git','show','548cda666edabc86c87ffacdff585da8cda990e5:datadir/DESERT15.SRF'])
assert hashlib.sha256(gray).hexdigest()==m['gray_sha'] and hashlib.sha256(style).hexdigest()==m['style_sha']
cfg=next(x for x in json.loads(Path('qa/desert/basic-layout-specs.json').read_text())if x['stem']=='DESERT15')
r,meta=mod.refine(a,srf.decode(style,'style'),m['marks'],cfg,srf.decode(gray,'gray'))
assert srf.encode(r)==new
# Native screenshots with all three actual selected open-door actors present.
# Unlike old hero-only previews, the marker does not delete those doors.
views={
 'panorama':((42,-77,90,2,0,5),None),
 'ravina':((-28,-17,15,-12,2,-1),(-13,-2,0)),
 'west':((-20,7,16,-42,24,3),(-36,20,32768)),
 'north':((12,15,15,2.5,38.5,3),(2.5,31,16384)),
 'south':((8,-17,15,5,-40.5,3),(5,-33,49152)),
 'rocks':((-17,-8,16,-32,-24,5),(-27,-16,32768)),
 'stair':((35,-34,22,19,-12,6),(20,-28,16384)),
}
for tag,stem in [('before','DSOLD15'),('after','DESERT15')]:
 # Native selected wall IDs 0,1,2 (7,35,44 respectively).
 cmds=[f'room {stem} WALLSET0 0 0 17 128 0 0 7,35,44,255,255',f'heights {out/(tag+".map")}',f'rockdoors {int(tag=="after")} {out/(tag+"-doors.txt")}']
 for key,(cam,hero)in views.items():
   if hero:
     hx,hy,face=hero;cmds.append(f'rockhero {hx} {hy} {face} {out/(tag+"-"+key+"-player.txt")}')
   cmds += ['eye '+' '.join(map(str,cam)),f'view {out/(tag+"-"+key)}']
 native.run(root/'sfpreview',src.path,cmds,(1600,1200),timeout=300)
 for key in views:
   p=out/(tag+'-'+key);native.picture(p).convert('RGB').save(p.with_suffix('.png'))
 print((out/(tag+'-doors.txt')).read_text(),flush=True)
aa=np.frombuffer((out/'before.map').read_bytes(),dtype='<i2');bb=np.frombuffer((out/'after.map').read_bytes(),dtype='<i2')
print('native sample differences',np.count_nonzero(aa!=bb),'of',len(aa),flush=True);assert np.array_equal(aa,bb)
# Ignore the sole authorized visual pass number; native actor coordinates,
# IDs, rotation, collision dimensions, flags and action must match.
before=(out/'before-doors.txt').read_text().replace('pass=7 xy','pass=255 xy')
assert before==(out/'after-doors.txt').read_text(),(before,(out/'after-doors.txt').read_text())
for i in range(3):
 p=out/f'trigger-{i}.txt'
 native.run(root/'sfpreview',src.path,[f'room DESERT15 WALLSET0 0 0 17 128 0 0 7,35,44,255,255',f'rocktrigger {i} {p}'],(64,48),timeout=120)
 print(p.read_text(),flush=True);assert f'PASS actual CDOOR id={i}'in p.read_text()
# Native original texture comparison (Caves original wall plus old and new).
font=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',n)
def sheet(keys,title,sub,name):
 im=Image.new('RGB',(1720,90+len(keys)*650),(24,27,30));dr=ImageDraw.Draw(im);dr.text((20,10),title,font=font(32),fill='white');dr.text((20,52),sub,font=font(18),fill=(220,210,190))
 for i,key in enumerate(keys):
   y=90+i*650
   for j,tag in enumerate(('before','after')):
     x=j*860;dr.text((x+15,y+5),('Antes' if j==0 else 'Depois')+' | '+{'panorama':'panorama','ravina':'trilha da ravina','west':'passagem oeste','north':'passagem norte','south':'passagem sul','rocks':'formações rochosas','stair':'escada aprovada'}[key],font=font(23),fill='white')
     pic=Image.open(out/(tag+'-'+key+'.png'));pic.thumbnail((836,617),Image.Resampling.LANCZOS);im.paste(pic,(x+(860-pic.width)//2,y+31))
 im.save(out/name,optimize=True)
sheet(['panorama','ravina','rocks'],'DESERTO | cânion e rochedos refinados','Só DESERT15 — mesma geometria física e escadas; quatro famílias de rocha e estratos fraturados.','Deserto-Ravina-rochedos-antes-depois.png')
sheet(['west','north','south'],'DESERTO | três passagens de arenito','Mesmas três portas nativas ativas; apenas o modelo redundante de OPEN_DOOR é ocultado.','Deserto-Ravina-tres-passagens.png')
sheet(['stair'],'DESERTO | escadas aprovadas preservadas','Mesmos 14 degraus, 14 pés, faces/UV/textura idênticos; somente rocha circundante muda.','Deserto-Ravina-escada-preservada.png')
im=Image.new('RGB',(1740,515),(24,27,30));dr=ImageDraw.Draw(im);dr.text((20,10),'DESERTO | pedra original × novas texturas pintadas',font=font(31),fill='white');dr.text((20,52),'Cada amostra: um tile completo na mesma escala visual. Estratos grandes, juntas e trincas assimétricas.',font=font(18),fill=(220,210,190))
for i,(name,label)in enumerate([('MPWL08A','Caves original'),('DSROCK','Arenito anterior'),('DSCLIF','Novo paredão'),('DSRCK2','Novo estrato alternativo'),('DSRCK3','Novo topo fraturado')]):
 p=Image.open(io.BytesIO(src.read(name+'.JPG'))).convert('RGB').resize((320,320),Image.Resampling.NEAREST);x=10+i*345;im.paste(p,(x,100));dr.text((x,429),label,font=font(18),fill='white');dr.text((x,460),name,font=font(15),fill=(190,185,174))
im.save(out/'Deserto-Ravina-comparativo-rocha.png',optimize=True)
(out/'proof.json').write_text(json.dumps({'room':'DESERT15','new_sha':m['sha256'],'native_height_samples_exact':len(aa),'physical_triangles_unchanged':True,'stairs_faces_uv_material_unchanged':True,'wall_door_ids':[7,35,44],'actual_door_hit_triggers':3,'closed_door_draw_control':True,'rock_families':m['rock_families'],'other_assets_unchanged':True},indent=2))
print('PASS all height samples, approved staircase faces/UV, 3 CDOOR native hit transitions, closed CDOOR unaffected',flush=True)
