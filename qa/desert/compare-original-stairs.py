"""Visual comparison only: same native engine, unmodified source SRFs."""
from pathlib import Path
import sys,subprocess,json,hashlib
from sfpipe import sdf,srf,native
from PIL import Image,ImageFont,ImageDraw
import numpy as np
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(root/'datafile.sdf')
assert not subprocess.check_output(['git','diff','--name-only','548cda666edabc86c87ffacdff585da8cda990e5','HEAD','--','datadir','source']).strip()
o=srf.decode(src.read('CELLR001.SRF'),'CELLR001');d=srf.decode(src.read('DESERT15.SRF'),'DESERT15')
assert hashlib.sha1(b'blob '+str(len(src.read('CELLR001.SRF'))).encode()+b'\0'+src.read('CELLR001.SRF')).hexdigest()=='6ffe56db496c3e53406e80c542c350762d5fbfc2'
def horizontals(room,slot,xlo,xhi,ylo,yhi):
 rows=[]
 for tr in room.tris[slot]:
  pts=room.verts[tr[:,0]]/256.
  if np.ptp(pts[:,2])>1e-6:continue
  x,y,z=pts.mean(axis=0)
  if xlo<x<xhi and ylo<y<yhi:rows.append((float(z),pts.tolist()))
 return rows
orig=horizontals(o,5,-5,8,5.5,22.6)
z=sorted(set(v[0]for v in orig));print('Original CELLR001 horizontal stair elevations:',z,flush=True)
assert all(t in z for t in [-8.078125,-7.078125,-6.078125,-5.078125,-4.078125,-3.078125,-2.078125,-1.078125])
# Near-matched cameras (same vector to target: 16, -/+22, 16 feet; original
# staircase descends in +Y, desert ascends in +Y).
views={
 'original':('CELLR001','WALLSET0',1,(1.5,22.8,32768),(17.5,36,12,1.5,14,-4)),
 'original-alt':('CELLR001','WALLSET0',1,(1.5,20.9,32768),(17.5,32,12,1.5,14,-4)),
 'desert':('DESERT15','WALLSET0',0,(20,-28,16384),(35,-34,22,19,-12,6)),
}
for tag,(stem,wall,area,hero,cam) in views.items():
 hx,hy,face=hero;p=out/tag
 native.run(root/'sfpreview',src.path,[f'room {stem} {wall} 0 0 17 128 {area} 0 all',f'desertstylehero {hx} {hy} {face} {out/(tag+"-player.txt")}', 'eye '+' '.join(map(str,cam)),f'view {p}'],(1600,1200),timeout=180)
 native.picture(p).convert('RGB').save(p.with_suffix('.png'))
 print((out/(tag+'-player.txt')).read_text(),flush=True)
font=lambda size:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',size)
im=Image.new('RGB',(1720,880),(24,27,30));dr=ImageDraw.Draw(im);dr.text((22,12),'ESCADAS | SoulFu original × proposta do deserto',font=font(34),fill='white')
dr.text((22,57),'Mesmo motor nativo e personagem; escala aproximada por câmera equivalente. Medidas em pés do motor.',font=font(18),fill=(218,208,190))
for j,(tag,title,lines) in enumerate([
 ('original','ORIGINAL — Cellar (CELLR001)', ['Desnível: ~9,08 pés | 9 espelhos (aprox. 1 pé)','Piso dos degraus: ~2 pés | largura: ~11,3 pés','Leve irregularidade, alto contraste e conexão com o piso.']),
 ('desert','PROPOSTA — Ravina (DESERT15)', ['Desnível: 14 pés | 22 espelhos (0,636 pé)','Piso: 1,045 pé | largura: 12 pés','Degraus rasos/densos, muros laterais retos, textura suave.'])
]):
 x=j*860;dr.text((x+15,91),title,font=font(25),fill='white')
 pic=Image.open(out/(tag+'.png'));pic.thumbnail((830,623),Image.Resampling.LANCZOS);im.paste(pic,(x+(860-pic.width)//2,130))
 for i,l in enumerate(lines):dr.text((x+15,765+i*34),l,font=font(19),fill='white')
im.save(out/'Deserto-escada-comparativo-SoulFu.png',optimize=True)
(out/'stair-measures.json').write_text(json.dumps({'original':'CELLR001','original_git_blob':'6ffe56db496c3e53406e80c542c350762d5fbfc2','original_tread_levels_feet':z,'desert':'DESERT15','desert_rise_feet':14,'desert_risers':22,'desert_riser_feet':14/22,'desert_tread_feet':23/22,'desert_width_feet':12,'source_assets_unchanged':True},indent=2))
