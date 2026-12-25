"""Visual-only correction: face winding + properly dressed native preview actor.
Verify all old triangles at identical coordinate+UV triples (winding ignored),
all old floor/door heights, routes, exact native collision hash and actual physics."""
from pathlib import Path
import hashlib,json,struct,subprocess,sys,math,collections
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from sfpipe import sdf,srf,native
base='9cb048c0375a761c961a3714cbc2cad2869fd095'
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(root/'datafile.sdf');manifest=json.loads(Path('qa/desert/basic-layout-manifest.json').read_text())
prior={m['stem']:m for m in json.loads(subprocess.check_output(['git','show',base+':qa/desert/basic-layout-manifest.json']))}
vertical=[m for m in manifest if m.get('vertical')]
wanted={f"datadir/{m['stem']}.SRF" for m in vertical}
changed=set(subprocess.check_output(['git','diff','--name-only',base,'HEAD']).decode().splitlines())
assert {p for p in changed if p.startswith(('source/','datadir/'))}==wanted and len(vertical)==5 and len(manifest)==22
old_hash={'DESERT08':'5982c9043b67881f','DESERT09':'dd9667e9d02bc0b8','DESERT10':'6784d6a025fc751d','DESERT15':'bd1b9449616c6388','DESBOSS0':'50109b0186ddc8f7'}
def canon(r,slot):
   return collections.Counter(tuple(sorted(tuple(int(x) for x in np.r_[r.verts[v],r.uvs[u]]) for v,u in t)) for t in r.tris[slot])
font=lambda size:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",size)
big,mid,small=font(32),font(23),font(19)
sheet=Image.new('RGB',(1560,5*445+93),(20,24,28));d=ImageDraw.Draw(sheet)
d.text((24,12),'DESERTO | desníveis reais — correção visual',font=big,fill='white')
d.text((24,55),'Provas nativas: escadas, salto e caixa. Material e formas ainda são graybox.',font=small,fill=(206,207,208))
proof_rows=[]
for i,m in enumerate(vertical):
 stem=m['stem'];raw=src.read(stem+'.SRF');assert hashlib.sha256(raw).hexdigest()==m['sha256'];r=srf.decode(raw,stem)
 old=srf.decode(subprocess.check_output(['git','show',base+':datadir/'+stem+'.SRF']),stem)
 for slot in range(32):assert canon(old,slot)==canon(r,slot),(stem,slot,'triangle coordinates or UV changed')
 assert [(tuple(old.verts[v]),f) for v,f in old.walls]==[(tuple(r.verts[v]),f) for v,f in r.walls]
 assert np.array_equal(old.verts[old.minimap],r.verts[r.minimap]) and np.array_equal(old.waypoints,r.waypoints)
 assert old.links==r.links and np.array_equal(old.routes,r.routes) and old.flags==r.flags and old.names==r.names and old.head==r.head
 assert not any(r.groups)
 print('PASS exact geometry, floor heights, coordinates+UV, doors, minimap and routes, only face winding',stem,flush=True)
 p=out/stem;state=out/(stem+'.state');proof=out/(stem+'-vertical-proof.txt');params=out/(stem+'-vertical-params.txt')
 v=m['vertical'];pp=v['proof'];sx=sy=ex=ey=0
 if pp['type']=='stair':
    st=v['stairs'][0];sx=(st['x0']+st['x1'])/2;sy=st['y0']-1.2;ex=sx;ey=st['y1']+1.2
 params.write_text(' '.join(map(str,[int(pp['type']=='crate'),*pp['hero'],*pp.get('crate',[0,0]),*pp['low'],*pp['high'],sx,sy,ex,ey])))
 cmds=[f'room {stem} WALLSET0 0 0 17 128 0 0 all',f'state {state}',f'desertvertical {params} {proof}','eye '+' '.join(map(str,pp['camera'])),f'view {p}-vertical']
 try:native.run(root/'sfpreview',src.path,cmds,(1200,900),timeout=900)
 finally:
    if proof.exists():print(stem,proof.read_text(),flush=True)
 assert state.read_text().splitlines()[0]=='collision '+old_hash[stem],(stem,'collision changed',state.read_text().splitlines()[0])
 assert 'PASS direct ' in proof.read_text() and ('PASS CPLAYER walked' in proof.read_text() if pp['type']=='stair' else 'PASS pushable original CCRATE' in proof.read_text()),stem
 image=native.picture(p.with_name(stem+'-vertical')).convert('RGB');image.save(out/(stem+'-vertical-corrigido.png'));image.thumbnail((890,420),Image.Resampling.LANCZOS)
 yy=93+i*445;d.rectangle((0,yy,1560,yy+444),fill=(30,35,40) if i%2==0 else (25,30,34))
 sheet.paste(image,(650+(890-image.width)//2,yy+12));d.text((22,yy+13),m['pt'],font=mid,fill='white')
 crate=pp['type']=='crate'
 lines=[('Desnível vertical: 8 pés (2,44 m)' if crate else 'Desnível vertical: 14 pés (4,27 m)'),('Caixa empurrável de 3 pés (0,91 m)' if crate else '22 degraus nativos, subida sem salto'),'Salto simples máximo: 5,625 pés (1,71 m)','Salto duplo máximo: 11,225 pés (3,42 m)','Margem de escalada do motor: 1,75 pés (0,53 m)',('Teste: salto direto falhou; caixa + salto de DEX2 chegou ao topo.' if crate else 'Teste: até salto duplo falhou; PLAYER subiu a escada.')]
 for j,line in enumerate(lines):d.text((22,yy+60+j*34),line,font=small,fill=(245,204,123) if j<2 else (206,221,206))
 proof_rows.append({'stem':stem,'geometry_identical':True,'native_collision_identical':old_hash[stem],'jump_and_walk_or_crate':'PASS'})
 print('PASS identical native collision and original physics; visually dressed CPLAYER',stem,old_hash[stem],flush=True)
sheet.save(out/'Deserto-desniveis-altos-corrigidos.png',optimize=True)
(out/'vertical-winding-proof.json').write_text(json.dumps(proof_rows,indent=2))
print('PASS 5 native winding-only corrections; all 22 geometry and collision preserved')
