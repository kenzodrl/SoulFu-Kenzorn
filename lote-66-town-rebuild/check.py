from pathlib import Path
import sys,json,hashlib,numpy as np
P=Path(__file__).parent;sys.path.insert(0,str(P.parent/'town-pilot/pipeline'))
from sfpipe import sdf,srf,roomworld,patch
s=sdf.open_source(P.parent/'npc-lote60/smoke/datafile.sdf')
old=s.read('TOWN000.SRF');new=(P/'town-new.SRF').read_bytes()
b=srf.decode(old,'TOWN000.SRF');a=srf.decode(new,'TOWN000.SRF');files={f.name:f.read_bytes() for f in list((P/'compiled').glob('*.JPG'))+list((P/'compiled').glob('SKYBOX*.PCX'))};files['TOWN000.SRF']=new
overlay=patch.Overlay(s,files)
assert srf.encode(a)==new
roomworld.check_loaded(overlay,a,'TOWN000.SRF',b)
pieces,missing=roomworld.assemble(overlay,a,'TOWN000.SRF')
assert not missing
grid=roomworld.heightmap(a,pieces).astype(int)
print('Loaded:',roomworld.loaded_counts(a,pieces),'floor sq ft',roomworld.floor_area(grid) if hasattr(roomworld,'floor_area') else '-')
for i,t in enumerate(a.groups[0]):
 if t.name in ['CVILLAGE.RUN','PSHOP.RUN','CBARREL.RUN','CCRATES.RUN','CCRATE.RUN','CCHEST.RUN']:
  x,y,z=np.array(t.place)/256;hx,hy=round(x*4)+512,round(y*4)+512
  g=grid[hy,hx];print(t.name,t.detail&15,tuple(round(v,2) for v in (x,y,z)),'floor raw',g,'height',round(g/409.6,2))
print('Waypoints')
for x,y in a.waypoints/256:print(x,y,grid[round(y*4)+512,round(x*4)+512])
print('Game changes:',srf.compare(b,a)['gameplay'].keys())
d=patch.make(s,overlay,files,'Town reconstruction: expanded three-dimensional settlement')
print('Patch changes',d['needs'],d['sha256'])
print('check',patch.check(d,s,allow=d['needs'])[0]['changes_gameplay'])
print('reverse',patch.check(d,overlay,True)[0]['changes_gameplay'])
(P/'town-rebuild.patch.json').write_text(patch.to_text(d))
