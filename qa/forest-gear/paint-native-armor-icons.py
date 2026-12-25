from pathlib import Path
import io, numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from sfpipe import ddd,native
ROOT=Path('../forest-build/source-tree').resolve()
OUT=Path('forest-review').resolve();OUT.mkdir(exist_ok=True)
ARC=ROOT/'datafile.sdf'
# Native model parts rendered with the original PLAYER bone rig; only the
# desired armour parts are visible. No authoring of substitute 3D geometry.
player=ddd.decode(Path('datadir/PLAYER.DDD').read_bytes())
stand=next(i for i,f in enumerate(player.frames) if f.action==1)
scripts=[
 ['slot 6 FHHELM DBLACK FHHELM FHHELM FHHELM 16777215'],
 ['slot 2 FHBODY FHBODY FHBODY FHBODY FHBODY 16777215','slot 3 FHARMS FHARMS FHARMS FHARMS FHARMS 16777215'],
 ['slot 1 FHLEGS FHLEGS FHLEGS FHLEGS FHLEGS 16777215','slot 5 FHFEET FHFEET FHFEET FHFEET FHFEET 16777215']
]
cmd=[]
for i,parts in enumerate(scripts):
 for angle in [0,26,-26,180]:
  stem=OUT/f'armor-native-{i}-{angle}'
  cmd+=['clear','slot 0 PLAYER WHITE WHITE WHITE WHITE 16777215',*parts,f'frames {stand} 0 0 0 0','measure',f'aim {angle} 9 0.9',f'shot {stem}']
native.run(ROOT/'sfpreview',ARC,cmd,(500,500),timeout=210)
for i in range(3):
 for angle in [0,26,-26,180]:
  p=OUT/f'armor-native-{i}-{angle}'
  native.picture(p).save(p.with_suffix('.png'))

def paint(img,kind):
    # The native shape, pose, UVs and surface markings are kept. Add the
    # broad hand-painted light/shadow of the stock item icons, with small
    # leather/cloth grain and glints. The exterior outline is NOT blurred.
    a=np.array(img.convert('RGBA'),dtype=np.float32)/255
    alpha=a[:,:,3]; rgb=a[:,:,:3]; h,w=alpha.shape
    yy,xx=np.mgrid[:h,:w];x=xx/max(w-1,1);y=yy/max(h-1,1)
    mask=Image.fromarray(np.uint8(alpha*255))
    edge=np.array(mask.filter(ImageFilter.MinFilter(9)),np.float32)/255
    # Interior dark line work is very gently softened, while the opaque
    # black silhouette and truly dark face opening remain dark.
    lum=rgb@np.array([.299,.587,.114],np.float32)
    dark=(lum<.13)&(edge>.99)
    if kind==0: dark &= ~((x>.22)&(x<.80)&(y>.58))
    non_dark=((lum>.13)&(alpha>.85)).astype(np.float32)
    def blur(v,r):
      return np.array(Image.fromarray(np.uint8(np.clip(v,0,1)*255)).filter(ImageFilter.GaussianBlur(r)),np.float32)/255
    amount=blur(non_dark,4)
    for k in range(3):
      nearby=blur(rgb[:,:,k]*non_dark,4)/np.maximum(amount,.001)
      mix=dark*np.clip(amount-.12,0,.55)*.54
      rgb[:,:,k]=rgb[:,:,k]*(1-mix)+nearby*mix
    # Diffuse light gradient follows the rounded/curved surface.
    glow=np.exp(-(((x-.28)/.48)**2+((y-.20)/.43)**2))
    shade=.74+.34*(1-x)+.18*(1-y)+.24*glow
    # Sculpted broad glints on pale bark/leather and cool jade.
    material=np.max(rgb,axis=2)-np.min(rgb,axis=2)
    green=(rgb[:,:,1]>rgb[:,:,0]*1.05)&(rgb[:,:,1]>rgb[:,:,2]*1.08)
    brown=(rgb[:,:,0]>rgb[:,:,1]*1.13)&(rgb[:,:,1]>rgb[:,:,2]*1.17)
    jade=(rgb[:,:,1]>rgb[:,:,0]*1.17)&(rgb[:,:,2]>rgb[:,:,0]*1.02)
    # Texture variations remain low-frequency at the final 64px size.
    rng=np.random.default_rng(1907+kind)
    n1=np.array(Image.fromarray(rng.integers(0,256,(32,32),dtype=np.uint8)).resize((w,h),Image.Resampling.BICUBIC),np.float32)/255-.5
    n2=np.array(Image.fromarray(rng.integers(0,256,(64,64),dtype=np.uint8)).resize((w,h),Image.Resampling.BILINEAR),np.float32)/255-.5
    leathergrain=.10*np.sin((x*25+.8*np.sin(y*17))*np.pi*2)+.09*n1
    clothgrain=.07*n2+.05*np.sin((x+y)*34*np.pi)
    grain=(.10*n1+.05*n2)+np.where(brown,leathergrain,np.where(green,clothgrain,0))
    active=(edge>.97)&(lum>.13)
    shade=shade+grain
    rgb=np.where(active[:,:,None],np.clip(rgb*shade[:,:,None]+(glow*active*jade*.08)[:,:,None],0,1),rgb)
    # Broader value range and gently warmed highlight, matching SoulFu
    # painted inventory cards. Keep actual forest palette rather than metal.
    rgb=np.where(active[:,:,None],np.clip((rgb-.30)*1.13+.33,0,1),rgb)
    rgb[:,:,0]=np.clip(rgb[:,:,0]+active*glow*.018,0,1)
    return Image.fromarray(np.uint8(np.round(np.dstack([rgb,alpha])*255)),'RGBA')
def frame_template(i):
   # The current framed armor icon already has exact original border
   # bytes. Remove only its interior item illustration; replicate native
   # green, diagonally lit armor-class background, never a second border.
   old=Image.open(Path('datadir')/f'=FG{i:02d}.PCX')
   pal=np.asarray(old.getpalette(),dtype=np.uint8).reshape(256,3)
   base_idx=np.array(old,dtype=np.uint8)
   rgb=old.convert('RGB');a=np.array(rgb)
   for y in range(13,51):
      for x in range(13,51):
         col=np.array([90,202,70] if x+y<63 else [34,150,18],np.int16)
         if x<=14 or y<=14:col-=9
         if x>=49 or y>=49:col-=13
         a[y,x]=np.clip(col,0,255)
   return Image.fromarray(a,'RGB'),base_idx,pal
def encode_with_preserved_frame(i,render):
    bg,indices,pal=frame_template(i)
    render=render.crop(render.getbbox())
    render=paint(render,i)
    render.save(OUT/f'armor-painted-{i}.png')
    # Stock icons use generous interior size (art sometimes overlays inside
    # the gold border). Fill 40px maximum, aligned to native 64px center.
    render.thumbnail((42,42),Image.Resampling.LANCZOS)
    off=((64-render.width)//2,(64-render.height)//2)
    image=bg.copy();image.paste(render,off,render)
    image.save(OUT/f'armor-truecolor-{i}.png')
    rgb=np.array(image)
    # Preserve every unoccluded frame pixel exactly, including alpha key
    # at the corner. Allocate remaining palette indices to painted art.
    changed=np.zeros((64,64),bool);changed[13:51,13:51]=True
    am=np.array(render.getchannel('A'))>0
    changed[off[1]:off[1]+render.height,off[0]:off[0]+render.width] |= am
    used=set(indices[~changed].tolist());free=[k for k in range(256) if k not in used]
    pixels=rgb[changed]
    sample=Image.fromarray(pixels.reshape(1,-1,3),'RGB')
    q=sample.quantize(colors=len(free),method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
    qpal=np.asarray(q.getpalette(),dtype=np.uint8).reshape(-1,3)
    for j,k in enumerate(free):pal[k]=qpal[j]
    outidx=indices.copy();outidx[changed]=np.asarray(free,dtype=np.uint8)[np.asarray(q).ravel()]
    out=Image.fromarray(outidx,'P');out.putpalette(pal.flatten().tolist())
    p=OUT/f'=FG{i:02d}.PCX';out.save(p)
    assert Image.open(p).size==(64,64)
    # A 64x64 sprite, not big-image reskin; compare through exact palette.
    return out.convert('RGB')
names=['Canopy Helm','Barkscale Cuirass','Trailguard Greaves']
# Native facing front: choose front/three-quarter based on projected silhouette
# and no facial image; each component render is always an actual asset.
new=[]
for i in range(3):
 angle=[26,26,-26][i]
 im=Image.open(OUT/f'armor-native-{i}-{angle}.png')
 assert im.getbbox()
 new.append(encode_with_preserved_frame(i,im))
sheet=Image.new('RGB',(1080,760),'#eae4cf');d=ImageDraw.Draw(sheet)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',18)
for i,n in enumerate(names):
 x=i*360;d.text((x+12,12),n,font=font,fill='#153929')
 sources=[Image.open(Path('datadir')/['=IHELM2.PCX','=IBODY2.PCX','=ILEGS2.PCX'][i]).convert('RGB'),Image.open(Path('datadir')/f'=FG{i:02d}.PCX').convert('RGB'),new[i]]
 for k,(lab,im) in enumerate(zip(['Original','Previous','Native asset + painted light'],sources)):
  y=48+k*233
  im=im.convert('RGBA');px=np.array(im);px[:,:,3]=np.where((px[:,:,0]>200)&(px[:,:,1]<60)&(px[:,:,2]>200),0,255);im=Image.fromarray(px,'RGBA')
  large=im.resize((182,182),Image.Resampling.NEAREST);sheet.paste(large,(x+12,y),large);sheet.paste(im,(x+228,y+55),im);d.text((x+12,y+186),lab,font=font,fill='#153929');d.text((x+228,y+121),'64px',font=font,fill='#153929')
sheet.save(OUT/'Armor-icons-painted-comparison.png')
