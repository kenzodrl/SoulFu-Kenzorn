"""Icon-only paint function used on native item render artifact 17853210345.
No model or material files are changed; the final P-mode 64x64 PCX uses the exact original-class frame palette entries and alpha key outside the rendered item.
Inputs: cropped actual native armor component screenshots. Pillow+NumPy+SciPy authoring only."""
import numpy as np
from PIL import Image
def paint_detail(img,kind):
    # Paint at 240px across the larger dimension, then supersample down
    # to the actual 64px game sprite. The source silhouette is native.
    from scipy.ndimage import gaussian_filter,distance_transform_edt
    img=img.crop(img.getbbox());s=240/max(img.size)
    a=np.array(img.resize(tuple(max(1,round(x*s)) for x in img.size),Image.Resampling.LANCZOS).convert('RGBA'),dtype=np.float32)/255
    alpha=a[:,:,3];rgb=a[:,:,:3].copy();h,w=alpha.shape
    yy,xx=np.mgrid[:h,:w];x=xx/max(w-1,1);y=yy/max(h-1,1)
    lum=rgb@np.array([.299,.587,.114],np.float32)
    opaque=alpha>.90
    cavity=(lum<.10)
    if kind==0:cavity &= ((y>.48)&(x>.15)&(x<.86))|(distance_transform_edt(opaque)<2)
    ext=distance_transform_edt(opaque)
    active=opaque & ~cavity & (lum>.08)
    # Surface identity drives paint. Rounded light painterly gradient
    # is independent for cap, torso/arm, boot/greave rather than one flat tint.
    green=active&(rgb[:,:,1]>rgb[:,:,0]*1.03)&(rgb[:,:,1]>rgb[:,:,2]*1.03)
    leather=active&(rgb[:,:,0]>rgb[:,:,1]*1.07)&(rgb[:,:,1]>rgb[:,:,2]*1.10)
    jade=active&(rgb[:,:,1]>rgb[:,:,0]*1.12)&(rgb[:,:,2]>rgb[:,:,0]*1.03)
    cloth=active&~leather&~jade
    # Blend broad primary colour without crossing actual model edges;
    # soften angular per-face bands, preserve painted scales and stitching.
    src=rgb.copy()
    for group in [green,leather,jade,active&~green&~leather&~jade]:
       weight=gaussian_filter(group.astype(np.float32),2.7)
       for k in range(3):
          local=gaussian_filter(src[:,:,k]*group,2.7)/np.maximum(weight,.001)
          rgb[:,:,k]=np.where(group,.58*src[:,:,k]+.42*local,rgb[:,:,k])
    # Surface valleys and curved highlight are baked within dark silhouette.
    def spot(cx,cy,rx,ry):return np.exp(-(((x-cx)/rx)**2+((y-cy)/ry)**2))
    if kind==0:
        light=.66*spot(.30,.24,.38,.27)+.15*spot(.72,.37,.23,.31)
        shadow=.23*spot(.79,.59,.41,.49)
    elif kind==1:
        light=.55*spot(.29,.23,.30,.35)+.36*spot(.75,.21,.22,.32)+.24*spot(.25,.60,.20,.33)
        shadow=.18*spot(.65,.84,.42,.35)
    else:
        light=.51*spot(.24,.36,.22,.47)+.39*spot(.65,.32,.23,.44)+.20*spot(.23,.85,.27,.16)+.18*spot(.67,.81,.22,.20)
        shadow=.18*spot(.77,.66,.27,.38)
    # Deep dye shadows and larger continuous bright bands, like the
    # stock armor art; leather warm, leaf panels warm green, gem cool.
    warm=np.stack([np.where(leather,1.,.81),np.where(leather,.81,.94),np.where(leather,.48,.56)],axis=2)
    warm=np.where(jade[:,:,None],np.array([.52,.94,.83]),warm)
    diffuse=np.clip(.78+.28*(1-x)+.18*(1-y)-shadow,.65,1.22)
    rgb=np.where(active[:,:,None],rgb*diffuse[:,:,None]+(warm-rgb)*light[:,:,None],rgb)
    # Pen-painted edge highlights and faint seams pick out the large
    # existing scale geometry, not new doodles. Grain is fine at 64px.
    dy,dx=np.gradient(gaussian_filter(lum,1.4))
    edge=np.clip((dx+dy)*15,0,.18)+np.clip(-(dx+dy)*10,0,.10)*.28
    edge*=active*np.clip(ext/2.8,0,1)
    rgb=np.where(active[:,:,None],rgb+(warm-rgb)*edge[:,:,None],rgb)
    rng=np.random.default_rng(2026+kind)
    noise=rng.normal(0,1,(h,w))
    n1=gaussian_filter(noise,3.8);n1=n1/max(np.std(n1),.001)
    n2=gaussian_filter(noise,.85);n2=n2/max(np.std(n2),.001)
    # Organic bark fibres, slight diagonal leather marks, and a subtle
    # canvas grain at roughly one or two screen pixels in the final image.
    grain=np.where(leather,.034*np.sin((x*21+1.5*np.sin(y*9))*np.pi*2)+.020*n1,
                  np.where(green,.022*np.sin((x*19+y*6+.6*np.sin(y*10))*np.pi*2)+.021*n1,.024*n1))
    grain+=.010*n2
    rgb=np.where(active[:,:,None],rgb+grain[:,:,None],rgb)
    # Keep black exterior edge. Soften only bulky inside line pixels
    # by receiving a little neighboring pigment, not by blurring the rim.
    internal=opaque&(ext>4)&(lum<.16)&~cavity
    weight=gaussian_filter(active.astype(np.float32),3)
    for k in range(3):
        near=gaussian_filter(rgb[:,:,k]*active,3)/np.maximum(weight,.001)
        mix=internal*np.clip(weight-.30,0,.55)*.8
        rgb[:,:,k]=rgb[:,:,k]*(1-mix)+near*mix
    # Hand-painted details on the actual source surface, clipped to
    # silhouette and never to transparent gaps/black face opening.
    from PIL import ImageDraw
    canvas=Image.new('RGBA',(w,h),(0,0,0,0));d=ImageDraw.Draw(canvas)
    def line(points,col,width=.012):
        pts=[(round(px*w),round(py*h)) for px,py in points]
        d.line(pts,fill=col,width=max(1,round(width*max(w,h))),joint='curve')
    def oval(px,py,rx,ry,col):
        d.ellipse((round((px-rx)*w),round((py-ry)*h),round((px+rx)*w),round((py+ry)*h)),fill=col)
    if kind==0:
        # Smooth dome glints, leaf vein and old stitching on leather edge.
        line([(.12,.37),(.17,.24),(.28,.17),(.42,.14)],(212,231,154,185),.018)
        line([(.17,.42),(.23,.33),(.34,.25),(.44,.20)],(182,211,129,116),.011)
        line([(.34,.38),(.41,.30),(.47,.23)],(205,230,153,160),.012)
        line([(.47,.23),(.45,.33),(.49,.40),(.46,.48)],(67,110,55,175),.012)
        line([(.24,.49),(.39,.51),(.61,.49),(.76,.45)],(194,167,100,155),.012)
        line([(.22,.87),(.34,.92),(.53,.91),(.66,.87)],(145,193,116,184),.016)
        line([(.23,.82),(.29,.86),(.42,.87)],(84,145,86,190),.010)
        for k in range(4):oval(.79+k*.015,.54+k*.021,.010,.008,(222,178,104,178))
    elif kind==1:
        # Shoulder and layered bark scales. Deliberately painted edges
        # plus copper stitches make individual scales/strap read at 64px.
        line([(.07,.35),(.12,.21),(.22,.17),(.27,.25)],(203,221,141,182),.017)
        line([(.72,.19),(.82,.25),(.90,.36)],(188,217,133,183),.018)
        for y0 in [.17,.33,.47]:
            line([(.28,y0),(.36,y0-.025),(.43,y0+.018),(.49,y0-.014),(.56,y0+.016),(.66,y0-.02)],(196,218,135,176),.012)
            line([(.32,y0+.045),(.43,y0+.066),(.54,y0+.056),(.64,y0+.041)],(31,67,46,165),.010)
        for k in range(6):
            px=.31+k*.048;py=.10+k*.056
            line([(px-.020,py+.013),(px+.018,py-.013)],(242,194,116,220),.010)
        line([(.29,.51),(.40,.55),(.57,.55),(.68,.49)],(226,176,101,197),.014)
        line([(.35,.29),(.42,.35),(.48,.31)],(174,237,181,191),.013)
        for sign in [0,1]:
            x0=.095 if sign==0 else .84
            line([(x0-.02,.68),(x0+.08,.69),(x0+.09,.77)],(215,162,92,192),.012)
            for k in range(3):line([(x0+k*.026,.79),(x0+k*.026,.82)],(237,195,115,189),.010)
    else:
        # Leather panels, belt carving, worn soles and shin-highlights
        # follow the exact native connected trousers/boot silhouette.
        line([(.27,.11),(.40,.08),(.61,.08),(.73,.13)],(226,177,106,205),.016)
        line([(.25,.20),(.45,.23),(.65,.20),(.76,.15)],(202,223,137,198),.012)
        line([(.25,.31),(.33,.34),(.43,.31)],(239,191,110,184),.014)
        line([(.51,.31),(.63,.34),(.75,.29)],(237,191,111,179),.014)
        line([(.18,.52),(.26,.61),(.34,.62),(.42,.58)],(195,220,132,202),.018)
        line([(.53,.54),(.63,.60),(.75,.58),(.84,.52)],(195,219,131,200),.018)
        line([(.18,.70),(.26,.75),(.36,.75),(.42,.71)],(233,184,113,195),.013)
        line([(.55,.70),(.67,.75),(.77,.72)],(230,182,105,192),.013)
        line([(.14,.87),(.24,.91),(.38,.90)],(238,191,115,197),.012)
        line([(.64,.88),(.73,.91),(.87,.87)],(233,181,108,191),.012)
        for px in [.31,.38,.64,.71]:oval(px,.16,.012,.012,(236,200,125,186))
    brush=np.array(canvas,dtype=np.float32)/255
    m=brush[:,:,3]*active*np.clip(ext/3,0,1)
    rgb=rgb*(1-m[:,:,None])+brush[:,:,:3]*m[:,:,None]
    rgb=np.clip(rgb,0,1)
    return Image.fromarray(np.uint8(np.round(np.dstack([rgb,alpha])*255)),'RGBA')
