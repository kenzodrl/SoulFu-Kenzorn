"""Regenerate the six indexed spell sprites and a side-by-side preview. Requires Inkscape and Pillow."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import io,subprocess,base64,hashlib,json,struct
p=Path(__file__).parent
O='#2a191b'
icons={
'BOLT':('Holy Bolt', '''
<path class="ink" fill="#b8642c" d="M5 53l18-18-8 1L35 17l10-4 7 9-5 10-14 9 5-8-20 15z"/>
<path fill="#efa542" d="M8 51l24-22-10 4 17-14 8-2 4 5-9 9-13 6 6-7z"/>
<path fill="#ffdc77" d="M17 43l24-24 4 2-9 9-7 2z"/>
<path class="ink" fill="#ffc854" d="M49 5q3 8 8 9l4 2-6 3q-4 3-5 9l-3-8-9-3 8-4z"/>
<path fill="#fff4c6" d="M49 8l2 7 6 1-6 2-1 6-2-6-6-2 5-1z"/>
'''),
'SANC':('Sanctuary', '''
<path class="ink" fill="#276f61" d="M5 46c5-8 17-11 27-11 13 0 23 4 28 10 3 8-9 13-27 14C16 60 3 55 5 46z"/>
<path fill="#54ad82" d="M7 45c7-6 15-8 26-8 13 0 21 4 24 8-1 5-10 9-24 9-11 0-22-3-26-9z"/>
<path fill="none" stroke="#c8ef9c" stroke-width="2.7" stroke-linecap="round" d="M13 45c4 5 22 8 37 1"/>
<path class="ink" fill="#f4d474" d="M27 11q5-4 11-1l1 11 9-1q4 4 1 11l-10 1-1 13q-5 5-11 0l-1-13-10 1q-4-4-1-12l12-1z"/>
<path fill="#fff1ae" d="M29 12l6-1 1 12 11-1 1 4-13 2-1 15-5 1-1-16-11 1v-5l12-1z"/>
'''),
'WARD':('Ward', '''
<path class="ink" fill="#315e70" d="M9 15q13-2 23-10 11 7 24 9l-3 19Q49 49 32 59 14 50 11 34z"/>
<path fill="#447f95" d="M12 17Q22 15 32 8q9 7 20 9l-4 17Q45 47 32 55 17 47 14 35z"/>
<path fill="#619ca9" d="M13 19q10-2 18-9l-1 14q-4 12-15 14z"/>
<path fill="#294e65" d="M52 19l-5 21q-4 9-15 15l-7-6q18-7 23-27z"/>
<path d="M16 22q9-3 16-8m16 7q-3 19-13 27" fill="none" stroke="#d8a959" stroke-width="2.5" stroke-linecap="round"/>
<path class="ink thin" fill="#efb24f" d="M28 21q4-1 8 0v8l9-1-1 8-8 1v9l-8 1V37l-9 1 1-9h8z"/>
<path fill="#fff0a1" d="M30 22h4v9l8-1v3l-8 1v9h-4v-9l-8 1v-4l8-1z"/>
'''),
'CLNS':('Cleanse', '''
<path class="ink" fill="#368b91" d="M35 7c5 13 16 21 19 32 4 12-4 20-17 20-12 0-18-7-17-18 1-11 10-18 15-34z"/>
<path fill="#65c6bb" d="M35 12c5 12 12 19 16 28 3 8-4 14-12 14-11 1-16-6-16-13 1-11 10-17 12-29z"/>
<path d="M28 40q-3 8 5 9" fill="none" stroke="#e3f4b1" stroke-width="3.5" stroke-linecap="round"/>
<path class="ink thin" fill="#ffe29a" d="M16 9l2 7 8 3-8 2-2 7-3-7-7-2 7-3z"/>
'''),
'BLES':('Bless', '''
<path class="ink" fill="#af5731" d="M19 12q11-8 20-5 10 4 17 0l-4 10 4 11q-8 4-19 0-10-3-17 4z"/>
<path fill="#dc9850" d="M20 13q12-8 19-4 7 4 14 1l-4 7 3 8q-6 3-13 0-10-4-19 2z"/>
<path fill="#f8cd70" d="M23 13q7-4 17-2 7 3 10 1l-3 6q-7 0-12-3-6-3-12 2z"/>
<path class="ink thin" fill="#fff0ac" d="M33 12l3 5 6 1-5 2 1 5-5-3-5 3 1-5-4-3 6-1z"/>
<path class="ink" fill="#b97537" d="M17 5q5 0 5 4l-2 48q-4 4-8-1l3-47z"/>
<path d="M17 10l-2 45" stroke="#f5ca73" stroke-linecap="round" stroke-width="2.4"/>
'''),
'CONS':('Consecration', '''
<path class="ink" fill="#ad5b32" d="M5 46q8-7 27-9 18 1 26 7 6 9-6 13-9 4-22 4-19-1-26-8-3-3 1-7z"/>
<path fill="#e38c42" d="M7 47q9-7 25-8 18 1 25 7 4 6-9 10-10 3-17 2-22-1-24-11z"/>
<path d="M12 49q16 10 40-1" fill="none" stroke="#ffcb61" stroke-linecap="round" stroke-width="3"/>
<path class="ink" fill="#f4ab4f" d="M12 22l9 7 9 17-9-5zM24 11l7 6 6 26-6-2zM36 5l6 9-3 29-5 2zM51 14l2 10-10 20-6 2zM58 28l-2 10-11 10-6-1z"/>
<path fill="none" stroke="#ffedaa" stroke-width="2" stroke-linecap="round" d="M16 28l9 13m3-23l6 21m4-27l-1 28m13-20l-8 20m13-6l-10 11"/>
''')}
def svg(body):
 return f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><style>.ink{{stroke:{O};stroke-width:3.6;stroke-linejoin:round;stroke-linecap:round}}.thin{{stroke-width:2.2}}</style>{body}</svg>'
def pcx(im):
 # SoulFu keys palette slot zero, PCX byte-per-pixel and power-of-two dimensions.
 w,h=im.size
 rgb=im.convert('RGB').quantize(colors=42,method=Image.Quantize.MEDIANCUT)
 pal=rgb.getpalette()[:126]
 colors=[(255,0,255)]+[tuple(pal[i:i+3]) for i in range(0,len(pal),3)]
 pixels=[i+1 if a>=148 else 0 for i,a in zip(rgb.getdata(),im.getchannel('A').getdata())]
 assert len(set(pixels))>=7 and all(pixels[j]==0 for j in [0,w-1,w*(h-1),w*h-1])
 header=bytearray(128)
 header[:4]=bytes((10,5,1,8))
 for off,val in [(8,w-1),(10,h-1),(12,72),(14,72),(66,w),(68,1),(70,w),(72,h)]: struct.pack_into('<H',header,off,val)
 header[65]=1
 palb=bytes(c for trip in colors for c in trip)
 return bytes(header)+bytes(pixels)+b'\x0c'+palb+b'\x00'*(768-len(palb))
old={x['name'][3:-4]:x for x in json.loads((p/'assets.json').read_text())}
assets=[]
im=Image.new('RGB',(960,320),'#362823')
d=ImageDraw.Draw(im)
title=ImageFont.truetype('DejaVuSans-Bold.ttf',22)
label=ImageFont.truetype('DejaVuSans.ttf',15)
d.text((28,11),'Priest • roda de magias',font=title,fill='#ffe4a1')
d.text((30,48),'Primeira roda',font=label,fill='#dbc7a7')
d.text((30,156),'Novo acabamento',font=label,fill='#dbc7a7')
for i,(code,(name,body)) in enumerate(icons.items()):
 s=svg(body)
 (p/f'{code.lower()}.svg').write_text(s)
 raw_img=subprocess.check_output(['inkscape',str(p/f'{code.lower()}.svg'),'--export-type=png','--export-width=256','--export-filename=-'],stderr=subprocess.DEVNULL)
 big=Image.open(io.BytesIO(raw_img)).convert('RGBA')
 side=64 if code=='WARD' else 32
 small=big.resize((side,side),Image.Resampling.LANCZOS)
 data=pcx(small)
 asset_name=f'=KP{code}.PCX'
 (p/asset_name).write_bytes(data)
 assets.append({'name':asset_name,'size':side,'sha256':hashlib.sha256(data).hexdigest(),'base64':base64.b64encode(data).decode()})
 orig=Image.open(io.BytesIO(base64.b64decode(old[code]['base64'])))
 actual=Image.open(io.BytesIO(data))
 for j,asset in enumerate((orig,actual)):
  y=74+109*j; x=48+i*151
  d.rounded_rectangle((x-11,y-6,x+92,y+77),radius=14,fill='#231d1c',outline='#65442e',width=2)
  pic=asset.convert('RGB').resize((76,76),Image.Resampling.NEAREST)
  mask=Image.frombytes('L',asset.size,bytes(255 if v else 0 for v in asset.getdata())).resize((76,76),Image.Resampling.NEAREST)
  im.paste(pic,(x+3,y-2),mask)
 d.text((48+i*151,274),name,font=label,fill='#ffdfa1')
im.save(p/'Priest-Roda-Cartunizada.png')
(p/'cartoon-assets.json').write_text(json.dumps(assets,indent=2)+'\n')
