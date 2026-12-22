"""Regenerate the Priest's radial frame from its painted shapes. Requires Inkscape and Pillow."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import base64,hashlib,io,json,math,struct,subprocess
here=Path(__file__).parent
coords=((64,21),(101.5,42.5),(101.5,85.5),(64,107),(26.5,85.5),(26.5,42.5))
def render(name,body,side):
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">{body}</svg>'
    path=here/(name.lower()+'.svg')
    path.write_text(svg)
    raw=subprocess.check_output(['inkscape',str(path),'--export-type=png','--export-width=512','--export-filename=-'],stderr=subprocess.DEVNULL)
    return Image.open(io.BytesIO(raw)).convert('RGBA').resize((side,side),Image.Resampling.LANCZOS)
def encode(name,im):
    n=im.width
    image=im.convert('RGB').quantize(colors=46,method=Image.Quantize.MEDIANCUT)
    palette=bytes((255,0,255))+bytes(image.getpalette()[:138])
    pixels=bytes(v+1 if a>=148 else 0 for v,a in zip(image.getdata(),im.getchannel('A').getdata()))
    assert pixels[0]==pixels[n-1]==pixels[-1]==0 and len(set(pixels)) >= 8
    h=bytearray(128)
    h[:4]=bytes((10,5,1,8)); h[65]=1
    for offset,v in [(8,n-1),(10,n-1),(12,72),(14,72),(66,n),(68,1),(70,n),(72,n)]:
        struct.pack_into('<H',h,offset,v)
    raw=bytes(h)+pixels+b'\x0c'+palette+bytes(768-len(palette))
    return {'name':f'=KP{name}.PCX','size':n,'sha256':hashlib.sha256(raw).hexdigest(),'base64':base64.b64encode(raw).decode()}
art='<path d="M64 4l29 9 25 27 5 27-10 29-25 23-24 5-28-8-25-25-6-28 7-28 23-22z" fill="#36231f" stroke="#1d1415" stroke-width="5" stroke-linejoin="round"/>'
art+='<path d="M64 7l28 9 24 25 4 25-9 27-24 22-23 6-27-8-23-23-6-27 7-26 22-21z" fill="#50332a" stroke="#915f3b" stroke-width="2.7" stroke-linejoin="round"/>'
art+='<path d="M17 37l22-19 25-9 26 8 21 22M16 90l23 21 25 8 23-6 21-19" fill="none" stroke="#bf8950" stroke-opacity=".70" stroke-width="1.3" stroke-linecap="round"/>'
art+='<path d="M26 46L64 112 101 85 101.5 43 64 19z" fill="#3e2924" stroke="#31201f" stroke-width="1.2"/>'
art+='<path d="M45 51q19-7 38 0l5 13-5 14q-19 8-38 0l-5-14z" fill="#23191a" stroke="#a16d3d" stroke-width="1.8" stroke-linejoin="round"/>'
art+='<path d="M50 53q14-5 28 0M49 77q15 6 30 0" fill="none" stroke="#694429" stroke-width="1.2" stroke-linecap="round"/>'
for x,y in coords:
    art+=f'<g transform="translate({x},{y})"><circle r="15.0" fill="#22181a" stroke="#1c1414" stroke-width="2.3"/><circle r="13.6" fill="#342521" stroke="#9c673a" stroke-width="1.6"/><path d="M-10 -7q10-10 20 0" stroke="#c69352" stroke-width="1.6" fill="none" stroke-linecap="round"/><path d="M-9 9q9 7 18 0" stroke="#513328" stroke-width="1.6" fill="none" stroke-linecap="round"/><path d="M-1.4 -14.1l1.4-1.3 1.4 1.3-1.4 1.4z" fill="#e1b56e"/></g>'
focus='<circle cx="64" cy="64" r="58" fill="#21161a" stroke="#201417" stroke-width="5"/><circle cx="64" cy="64" r="53" fill="#593228" stroke="#cf8b44" stroke-width="6"/><path d="M24 44q40-56 80 0" fill="none" stroke="#ffe2a1" stroke-width="7" stroke-linecap="round"/><path d="M26 87q38 46 76 0" fill="none" stroke="#af622f" stroke-width="5" stroke-linecap="round"/><path d="M56 10l8-7 8 7-8 7z" fill="#fff1b6" stroke="#8c4d2a" stroke-width="2.5"/>'
frame=render('FRAME',art,128)
lit=render('FOCUS',focus,64)
assets=[encode('FRAME',frame),encode('FOCUS',lit)]
(here/'wheel-trim.json').write_text(json.dumps(assets,indent=2)+'\n')
def pasted(dst,src,x,y,side):
    if src.mode != 'RGBA':
        mask=Image.frombytes('L',src.size,bytes(255 if v else 0 for v in src.getdata()))
        src=src.convert('RGBA');src.putalpha(mask)
    target=src.resize((side,side),Image.Resampling.LANCZOS)
    dst.alpha_composite(target,(round(x-side/2),round(y-side/2)))
glyphs=json.loads((here/'cartoon-assets.json').read_text())
preview=Image.new('RGBA',(456,458),'#463b30');draw=ImageDraw.Draw(preview)
ft=ImageFont.truetype('DejaVuSans-Bold.ttf',19)
sm=ImageFont.truetype('DejaVuSans.ttf',12)
draw.text((22,16),'Priest • nova roda',font=ft,fill='#ffe0a0')
draw.text((23,43),'Prévia de interface • sem alterações nos controles',font=sm,fill='#eed7b3')
pasted(preview,frame,228,251,354)
for i,(x,y) in enumerate(coords):
    X=228+(x-64)*354/128;Y=251+(y-64)*354/128
    if i==2:pasted(preview,lit,X,Y,88)
    img=Image.open(io.BytesIO(base64.b64decode(glyphs[i]['base64'])))
    pasted(preview,img,X,Y,70 if i!=2 else 79)
draw.text((228,237),'Ward',font=ft,fill='#ffe2a1',anchor='mm')
draw.text((228,256),'2 Mana',font=sm,fill='#fff2ce',anchor='mm')
draw.text((228,273),'Release to cast',font=sm,fill='#e9c9a6',anchor='mm')
preview.convert('RGB').save(here/'Priest-Nova-Roda.png')
