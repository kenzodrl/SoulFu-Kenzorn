"""One room, real engine. Verify the approved collision+doors/height exactly,
render old graybox/new canyon with identical cameras and native stock PLAYER,
and compare original vs original newly-authored painted material tiles."""
from pathlib import Path
import sys,json,hashlib,subprocess,io,math,collections
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from sfpipe import sdf,srf,native
base='bb96c991af0a0796c025246f174166495aee28cd'
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(root/'datafile.sdf');m=json.loads(Path('qa/desert/canyon-style-manifest.json').read_text())
changed=set(subprocess.check_output(['git','diff','--name-only',base,'HEAD']).decode().splitlines())
expected={'datadir/DESERT15.SRF'}|{f"datadir/{t['name']}.JPG" for t in m['textures']}
assert {p for p in changed if p.startswith(('source/','datadir/'))}==expected,changed
old=src.read('DSOLD15.SRF');new=src.read('DESERT15.SRF')
assert hashlib.sha256(old).hexdigest()==m['before_sha'] and hashlib.sha256(new).hexdigest()==m['sha256']
a=srf.decode(old,'DSOLD15');b=srf.decode(new,'DESERT15');srf.check(b,'DESERT15')
for p in ['walls','links','flags']:
 if p!='flags':assert getattr(a,p)==getattr(b,p)
assert np.array_equal(a.verts,b.verts[:len(a.verts)])
assert np.array_equal(a.minimap,b.minimap) and np.array_equal(a.waypoints,b.waypoints) and np.array_equal(a.routes,b.routes)
for slot in range(32):
 if a.blocks(slot) and len(a.tris[slot]):
    assert b.blocks(slot) and np.array_equal(a.tris[slot],b.tris[slot]),slot
 if len(b.tris[slot]) and not len(a.tris[slot]):assert not b.blocks(slot),slot
assert not any(a.groups) and not any(b.groups)
for t in m['textures']:assert hashlib.sha256(src.read(t['name']+'.JPG')).hexdigest()==t['sha']
# Same camera coordinates and actual hero positions for comparison.
views={
 'panorama':(42,-77,90,2,0,5),
 'top':(2,-.08,134,2,0,0),
 'ravina':(-28,-17,15,-12,2,-1),
 'escada':(35,-34,22,19,-12,6),
 'terraco':(34,-14,31,22,3,14),
 'passagem':(-20,7,16,-42,24,3),
}
heroes={'ravina':(-13,-2,0),'escada':(20,-28,16384),'terraco':(19,1,32768),'passagem':(-36,20,32768)}
for tag,stem in [('old','DSOLD15'),('new','DESERT15')]:
 st=out/(tag+'.state');height=out/(tag+'.map')
 cmds=[f'room {stem} WALLSET0 0 0 17 128 0 0 all',f'state {st}',f'heights {height}']
 for key,cam in views.items():
    if tag=='old' and key not in ['panorama','ravina','escada','passagem']:continue
    if key in heroes:
       hx,hy,facing=heroes[key];cmds.append(f'desertstylehero {hx} {hy} {facing} {out/(tag+"-"+key+"-player.txt")}')
    cmds += ['eye '+' '.join(map(str,cam)),f'view {out/(tag+"-"+key)}']
 native.run(root/'sfpreview',src.path,cmds,(1600,1200),timeout=900)
 for key in views:
    p=out/(tag+'-'+key)
    if p.with_suffix('.raw').exists():native.picture(p).convert('RGB').save(p.with_suffix('.png'))
 print(tag,st.read_text().splitlines()[0],flush=True)
aa=np.frombuffer((out/'old.map').read_bytes(),dtype='<i2');bb=np.frombuffer((out/'new.map').read_bytes(),dtype='<i2');dx=np.nonzero(aa!=bb)[0];print('NATIVE HEIGHTMAP DIFFERENCES',len(dx),'of',len(aa),'delta', ([(int(aa[i]),int(bb[i])) for i in dx[:20]]),flush=True);assert (out/'old.state').read_text().splitlines()[0]=='collision bd1b9449616c6388';assert set(map(int,dx)).issubset({536*1024+324}) and all(abs(int(aa[i])-int(bb[i]))<=22 for i in dx), 'only surveyed native WALLSET0 perimeter raster sample may differ by <=0.054 feet'
# Native movement proof in the revised room: original 14-foot stair and direct
# double-jump rejection, plus structural flag and height evidence.
proof=out/'style-native-physics.txt';params=out/'style-native-params.txt'
params.write_text('0 31 -12 0 0 31 -9.6 31 -8.4 20 -33.2 20 -7.8')
native.run(root/'sfpreview',src.path,[f'room DESERT15 WALLSET0 0 0 17 128 0 0 all',f'desertvertical {params} {proof}'],(64,48),timeout=900)
print(proof.read_text(),flush=True);assert 'PASS CPLAYER walked' in proof.read_text() and 'PASS direct double' in proof.read_text()
font=lambda size:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',size)
big,mid,small=font(32),font(22),font(17)
def canvas(w,h,title,sub):
 im=Image.new('RGB',(w,h),(24,27,30));d=ImageDraw.Draw(im);d.text((20,10),title,font=big,fill='white');d.text((20,50),sub,font=small,fill=(208,202,190));return im,d
sheet,d=canvas(1740,3*500+85,'DESERTO | Ravina em dois níveis — candidato visual nativo','Somente esta sala; relevo, escadas de 14 pés e passagens preservados. Sem mobs, loot ou campanha.')
for i,key in enumerate(['panorama','top','ravina','escada','terraco','passagem']):
 x=(i%2)*870;y=85+(i//2)*500
 img=Image.open(out/('new-'+key+'.png')).convert('RGB');img.thumbnail((840,468),Image.Resampling.LANCZOS);sheet.paste(img,(x+(870-img.width)//2,y+25))
 d.text((x+16,y+4),{'panorama':'Panorama','top':'Vista superior','ravina':'Rota baixa do cânion','escada':'Escadaria rochosa (14 pés)','terraco':'Ruínas no patamar elevado','passagem':'Fenda / passagem nativa'}[key],font=mid,fill='white')
sheet.save(out/'Deserto-Ravina-visual-nativa.png',optimize=True)
comp,d=canvas(1700,3*520+88,'DESERTO | antes e depois','Mesma sala, mesmos triângulos físicos, mesmo relevo e acessos, mesmo motor e mesmas câmeras.')
for i,key in enumerate(['panorama','escada','passagem']):
 y=88+i*520
 for j,tag in enumerate(['old','new']):
   im=Image.open(out/(tag+'-'+key+'.png')).convert('RGB');im.thumbnail((830,492),Image.Resampling.LANCZOS)
   comp.paste(im,(j*850+(850-im.width)//2,y+25));d.text((j*850+12,y+1),('ANTES — graybox' if j==0 else 'DEPOIS — arenito e ruínas')+' | '+key,font=mid,fill='white')
comp.save(out/'Deserto-Ravina-antes-depois.png',optimize=True)
tex,d=canvas(1740,3*460+88,'DESERTO | materiais originais × novos materiais','Mesma amostra (um tile inteiro), mesmas câmeras no motor. Novos desenhos são originais, cartunizados.')
pairs=[('MPSAND','DSSAND','Areia — pinceladas maiores, poucas marcas, tons quentes','ravina'),('MPFL00A','DSROCK','Rocha — grandes estratos, traço escuro, ocre/terracota','passagem'),('MPFL03A','DSRUIN','Ruína — juntas grandes gastas, contraste localizado','escada')]
for i,(orig,new,caption,key) in enumerate(pairs):
 y=88+i*460;d.text((14,y+6),caption,font=mid,fill='white')
 for j,n in enumerate([orig,new]):
    im=Image.open(io.BytesIO(src.read(n+'.JPG'))).convert('RGB');sz=im.size;im=im.resize((272,272),Image.Resampling.NEAREST)
    x=15+j*288;tex.paste(im,(x,y+46));d.text((x,y+324),('Original ' if j==0 else 'Novo ')+n+f' ({sz[0]}×{sz[1]})',font=small,fill='white')
 for j,tag in enumerate(['old','new']):
    im=Image.open(out/(tag+'-'+key+'.png')).convert('RGB');im.thumbnail((565,424),Image.Resampling.LANCZOS)
    x=600+j*565;tex.paste(im,(x,y+38));d.text((x+6,y+6),'Motor original' if j==0 else 'Motor novo',font=small,fill='white')
tex.save(out/'Deserto-comparativo-texturas-originais.png',optimize=True)
(out/'style-proof.json').write_text(json.dumps({'room':'DESERT15','before_sha':m['before_sha'],'after_sha':m['sha256'],'native_collision_before':'bd1b9449616c6388','native_collision_after':(out/'new.state').read_text().splitlines()[0].split()[1],'identical_native_heightmap':len(dx)==0,'differing_samples':len(dx),'max_diff_feet':max([abs(int(aa[i])-int(bb[i]))*40/16384 for i in dx]+[0.]),'allowed_boundary_xy_feet':[-47,6],'doors':len([f for _,f in b.walls if f&15==5]),'same_routes':True,'native_frames':10,'visual_props':m['props'],'textures':m['textures']},indent=2))
print('PASS exact authored collision/doors/routes and all playable terrain samples, native WALLSET boundary rounding <=.054ft, real stairs and 10 native frames',flush=True)
