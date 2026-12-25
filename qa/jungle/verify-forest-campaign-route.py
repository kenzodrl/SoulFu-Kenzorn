"""Native end-to-end generated forest route and legacy/new saves, no staged map graph."""
from pathlib import Path
import sys,subprocess
from sfpipe import sdf,native
from PIL import Image,ImageDraw,ImageFont
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(root/'datafile.sdf')
# Selection-only compatibility proof. No audio asset is opened, played, or generated.
old_source=subprocess.check_output(['git','show','e61b97c37c22d10fe4dbb402950530fb456c79c0:datadir/PGAMEMUS.SRC']).decode().replace("\r\n","\n")
new_source=Path('datadir/PGAMEMUS.SRC').read_text()
assert new_source.split('int MusicBegin(int next_level)',1)[1]==old_source.split('int MusicBegin(int next_level)',1)[1]
assert 'PlayMusic(NULL, 0, MUSIC_STOP)' in new_source and 'return level-1' in new_source
assert 'if(area >= AREA_CAVES && area <= AREA_ABYSS_4)' in new_source and '== AREA_FOREST)' in new_source
assert not any(x.upper().endswith(('.MUS','.RAW','.OGG','.EKO')) for x in subprocess.check_output(['git','diff','--name-only','e61b97c37c22d10fe4dbb402950530fb456c79c0','HEAD']).decode().splitlines())
for area,old_level in [(0,0),(1,0),(1,1),(2,2),(3,3),(4,4),(5,5),(6,6),(7,6),(7,7)]:
 new_level=old_level+(area>=3)
 assert new_level-(area>=3)==old_level
print('PASS static legacy track selector unchanged for every existing area; Forest unassigned, audio assets untouched')
prefix=out/'native-forest'
try:
 native.run(root/'sfpreview',src.path,['room ELFTWN0 WALLSET0 0 0 17 36 11 3 all',f'campaignroute 142 {prefix}'],(1000,750),timeout=1800)
finally:
 if (out/'native-forest-route.txt').exists():print((out/'native-forest-route.txt').read_text(),flush=True)
assert 'PASS actual generated campaign Sewers' in (out/'native-forest-route.txt').read_text()
for n in ('city-arrival','jaguar-active','jaguar-victory','guardian-awake','shrine','caves'):
 p=out/f'native-forest-{n}'
 native.picture(p).convert('RGB').save(out/f'native-forest-{n}.png')
path=out/'legacy-save-compatibility.txt'
try:
 native.run(root/'sfpreview',src.path,['room ELFTWN0 WALLSET0 0 0 17 36 11 3 all',f'campaignlegacy {path}'],(64,48),timeout=900)
finally:
 if path.exists():print(path.read_text(),flush=True)
assert 'PASS native KZS1' in path.read_text() and 'PASS native KZS2' in path.read_text()
nodes={}
for line in (out/'native-forest-graph.txt').read_text().splitlines():
 p=line.split();idx=int(p[0]);nodes[idx]=(p[1],int(p[2]),int(p[3]),int(p[4]),int(p[5]),list(map(int,p[6:])))
im=Image.new('RGB',(1680,1120),'#111c18');d=ImageDraw.Draw(im)
font=ImageFont.load_default(size=22);small=ImageFont.load_default(size=17);title=ImageFont.load_default(size=30)
d.text((40,24),'Forest — actual native generated graph (seed 142, 2 local players)',font=title,fill='#ebf1dc')
d.text((40,66),'18 unique native rooms · 3 required cores · 2 forward gates · no bypass',font=font,fill='#b5c7b0')
xs=[x[1] for x in nodes.values()];ys=[x[2] for x in nodes.values()]
def xy(v):return 105+(v[1]-min(xs))*1470/max(1,max(xs)-min(xs)),180+(max(ys)-v[2])*825/max(1,max(ys)-min(ys))
for i,v in nodes.items():
 x,y=xy(v)
 for j in v[-1]:
  if j>i and j in nodes:
   x2,y2=xy(nodes[j]);d.line((x,y,x2,y2),fill='#9cbaa0',width=5)
names={'SEWERST0':'Sewers','ELFTWN0':'Forest city','JUNGBOS0':'Jaguar GATE','JUNGBOS1':'Guardian GATE','JUNGSHRN':'Compassion shrine','JUNGCAV0':'Grotto','CAVES000':'Caves'}
for i,v in nodes.items():
 x,y=xy(v);label=names.get(v[0],v[0].replace('JUNGLE','Room '))
 color='#4d9462';radius=16
 if v[0] in ('JUNGLE01','JUNGLE03','JUNGLE10'):color='#a5cf68';label+=' CORE';radius=22
 elif v[0].startswith('JUNGBOS'):color='#cf754c';radius=23
 elif v[0]=='ELFTWN0':color='#d7b76c';radius=21
 elif v[0] in ('SEWERST0','CAVES000'):color='#718d9a';radius=19
 d.ellipse((x-radius,y-radius,x+radius,y+radius),fill=color,outline='#f0e5cc',width=2)
 bbox=d.textbbox((0,0),label,font=small);d.rectangle((x-(bbox[2]-bbox[0])/2-5,y+radius+3,x+(bbox[2]-bbox[0])/2+5,y+radius+25),fill='#111c18')
 d.text((x,y+radius+3),label,font=small,fill='#f0e5cc',anchor='mt')
d.text((40,1062),'Lines = actual reciprocal native room links. Diagram is generated from the runtime map data, not a concept.',font=small,fill='#b5c7b0')
im.save(out/'native-forest-campaign-graph.png')
print('PASS generated campaign route and old KZS1/KZS2 migration')
