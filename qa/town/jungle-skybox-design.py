"""Deterministic native tropical skybox set 2 for SoulFu's rectangular sky volume.
All six faces sample one continuous directional environment and use one indexed palette.
No source photographs or external assets. PCX faces only are runtime data.
"""
import math,random,io
import numpy as np
from PIL import Image,ImageDraw
N=512
M=1792
rng=random.Random(73019)
# Top-down canopy artwork: irregular overlapping, shaded broadleaf crowns, not a photographic tile.
field=Image.new("RGB",(M,M),(37,65,44))
draw=ImageDraw.Draw(field)
palette=[(43,78,45),(51,91,47),(63,104,50),(73,113,57),(83,120,63),(48,88,54),(64,103,62),(89,124,69),(55,95,48),(68,112,61)]
def polygon(cx,cy,rx,ry,phase,rough,n=11):
    return [(cx+math.cos(phase+i*math.tau/n)*rx*(1+rough*math.sin(i*2.11+phase)),cy+math.sin(phase+i*math.tau/n)*ry*(1+rough*math.cos(i*1.87-phase)))for i in range(n)]
def shade(c,t):return tuple(max(0,min(255,round(x*t)))for x in c)
# Dense random distribution with locally varied crown sizes and species. Wrap all drawing at tile boundaries.
crowns=[]
for i in range(1800):
    x=rng.uniform(0,M);y=rng.uniform(0,M);rad=rng.uniform(17,36)*(1.30 if i%13==0 else 1)
    crowns.append((x,y,rad,rad*rng.uniform(.70,1.13),rng.uniform(0,math.tau),rng.choice(palette),rng.uniform(.08,.21)))
for cx,cy,rx,ry,phase,c,rough in crowns:
    for ox in (-M,0,M):
      for oy in (-M,0,M):
        x=cx+ox;y=cy+oy
        if x+rx*1.6<0 or x-rx*1.6>M or y+ry*1.6<0 or y-ry*1.6>M:continue
        draw.polygon(polygon(x+rx*.09,y+ry*.12,rx*1.08,ry*1.06,phase,rough),fill=shade(c,.64))
        draw.polygon(polygon(x,y,rx,ry,phase,rough),fill=shade(c,.80))
        draw.polygon(polygon(x-rx*.06,y-ry*.06,rx*.91,ry*.90,phase,rough),fill=c)
        # Three individual leaf-cluster facets create a hand-painted, softly cel-shaded canopy.
        for j,a in enumerate((phase+.35,phase+2.36,phase+4.57)):
          px=x+math.cos(a)*rx*.38;py=y+math.sin(a)*ry*.38
          draw.polygon(polygon(px,py,rx*.51,ry*.52,a,.10,8),fill=shade(c,1.10 if j==0 else .93 if j==2 else 1.035))
        draw.polygon(polygon(x-rx*.22,y-ry*.22,rx*.34,ry*.31,phase+.3,.08,7),fill=shade(c,1.17))
field=np.asarray(field,np.float32)
# One seamless cylindrical skyline painting. Layered broadleaf crowns, occasional emergent trunks,
# and clear tropical silhouettes; no vertical color bands or photographic mountains.
PW,PH=4096,2048
skyline=Image.new("RGBA",(PW,PH),(0,0,0,0))
sd=ImageDraw.Draw(skyline)
def xy(a,e):return ((a+math.pi)/math.tau*PW,(math.pi/2-e)/math.pi*PH)
def wrapped_crown(dr,x,y,rx,ry,c,phase,depth,seed):
    gen=random.Random(seed)
    def shape(cx,cy,sx,sy,rr,col,n=13):
        dr.polygon(polygon(cx,cy,sx,sy,phase,rr,n),fill=col)
    for ox in (-PW,0,PW):
      xx=x+ox
      if xx+rx*2<0 or xx-rx*2>PW:continue
      # Shadow crown and four organic rounded lobes. Native-cartoon color planes without hard vertical strips.
      shape(xx,y+ry*.11,rx*1.06,ry*1.10,.12,shade(c,.83))
      shape(xx,y,rx,ry,.14,c)
      for j,(dx,dy,sx,sy) in enumerate([(-.41,.04,.63,.65),(.02,-.30,.66,.73),(.42,.02,.58,.62),(.05,.28,.76,.65)]):
          cc=shade(c,1.09 if j==1 else .96 if j==3 else 1.015)
          shape(xx+rx*dx,y+ry*dy,rx*sx,ry*sy,.10,cc,11)
      if depth>=2:
          shape(xx-rx*.21,y-ry*.29,rx*.42,ry*.30,.10,shade(c,1.13),9)
# Broad overlapping crowns form a horizon of jungle, with progressively nearer larger silhouettes.
layer_specs=[
(172,1008,14,25,[(153,172,129),(144,164,119),(161,176,138),(139,160,120)]),
(134,1012,19,34,[(115,145,100),(124,151,104),(107,138,101),(133,157,112)]),
(108,1023,24,44,[(81,119,74),(94,132,81),(71,111,72),(100,135,84)]),
(83,1041,34,60,[(52,90,50),(67,105,59),(74,113,60),(60,101,57),(81,117,64)])]
for depth,(count,ybase,radlo,radhi,cols) in enumerate(layer_specs):
    gen=random.Random(2281+depth*31)
    # Layer base fills under overlapping leaves with one softly graded forest color, not separate vertical tree strips.
    basec=tuple(round(sum(c[i] for c in cols)/len(cols))for i in range(3))
    sd.rectangle((0,ybase+9,PW-1,PH-1),fill=basec+(255,))
    # Distant emergent crowns and trunks visible among the broad tropical canopy.
    for i in range(count):
        x=(i+gen.uniform(-.4,.4))*PW/count;rx=gen.uniform(radlo,radhi);ry=rx*gen.uniform(.52,.84)
        y=ybase-ry*gen.uniform(.50,.95)-6*math.sin(x/PW*math.tau*5+depth)
        if i%13==0:
            y-=ry*.80
            for off in (-PW,0,PW):
                cx=x+off
                sd.line([(cx,y+ry*.15),(cx+rx*.09,y+ry*2.0)],fill=shade(basec,.78)+(255,),width=max(2,int(rx*.10)))
            rx*=1.1
        c=gen.choice(cols)
        wrapped_crown(sd,x,y,rx,ry,c,gen.uniform(0,math.tau),depth,depth*1000+i)
    # Extra low crown bands blend downward toward the top-view jungle field.
    for i in range(count//2):
        x=(i+gen.uniform(-.48,.48))*PW/(count//2);rx=gen.uniform(radlo*1.25,radhi*1.35);ry=rx*gen.uniform(.50,.78)
        y=ybase+gen.uniform(22,61)
        wrapped_crown(sd,x,y,rx,ry,gen.choice(cols),gen.uniform(0,math.tau),depth,17000+depth*1000+i)
# Sparse distant emergent palms and occasional big rainforest crown; curved feather-like fronds.
for i in range(12):
    a=-math.pi+(i+rng.uniform(-.42,.42))*math.tau/12;h=rng.uniform(.13,.22);bend=rng.uniform(-.028,.028)
    col=rng.choice([(76,112,72,235),(65,103,68,235),(93,127,82,230),(81,116,77,235)])
    for wrap in (-math.tau,0,math.tau):
        aa=a+wrap;p0=xy(aa,-.045);p1=xy(aa+bend*.4,h*.48);p2=xy(aa+bend,h)
        sd.line([p0,p1,p2],fill=col,width=3)
        for j in range(7):
            d=(j-3)*rng.uniform(.009,.018);length=abs(d)+rng.uniform(.016,.025);sign=-1 if d<0 else 1
            # Curved palm rachis with narrow individual lobes; varied height/angle/length, not arrow-like flags.
            upper=[];lower=[];arch=rng.uniform(.018,.042);drop=rng.uniform(.019,.042)
            for k in range(13):
                t=k/12;az=aa+bend+sign*length*t;el=h+arch*math.sin(math.pi*t)-drop*t*t
                width=.0062*math.sin(math.pi*t)**.75*(1-.36*t)
                upper.append(xy(az,el+width));lower.append(xy(az,el-width))
                if k in (3,5,7,9):
                    leaf=.008*(1-t);sd.polygon([xy(az,el),xy(az+sign*.006,el+leaf),xy(az+sign*.012,el-.003),xy(az+.001,el-.007)],fill=col)
            sd.polygon(upper+lower[::-1],fill=col)
# Distinct broadleaf emergent crowns break the skyline on less palm-heavy aspects.
for i in range(9):
    x=(i+rng.uniform(-.43,.43))*PW/9;rx=rng.uniform(24,45);ry=rx*.57;y=rng.uniform(929,966);c=rng.choice([(91,128,83),(82,121,76),(106,141,92)])
    for off in (-PW,0,PW):sd.line([(x+off,y+ry),(x+off+rx*.07,1014)],fill=shade(c,.83)+(255,),width=3)
    wrapped_crown(sd,x,y,rx,ry,c,rng.uniform(0,math.tau),2,2500+i)
skyline=np.asarray(skyline,np.float32)
# Rays match actual SKYBOX_X/Y/Z dimensions and native DrawSkyBox UV corner order exactly.
V=np.array([[-200,-200,-100],[-200,-200,100],[-200,200,100],[-200,200,-100],[200,-200,-100],[200,-200,100],[200,200,100],[200,200,-100]],float)
F=[[1,2,6,5],[5,4,0,1],[3,0,4,7],[6,7,4,5],[1,0,3,2],[2,3,7,6]]
ASSETS=[5,4,6,3,1,2] # LoadSkyBoxTextures inverse face assignment
def sample_direction(vec):
    x,y,z=vec[:,:,0],vec[:,:,1],vec[:,:,2]
    a=np.arctan2(y,x);e=np.arctan2(z,np.hypot(x,y))
    # A warm humid turquoise sky, gentle diffuse cloud banks, no distant mountains.
    s=np.clip((e+.015)/1.24,0,1)
    horizon=np.array([198,211,169],float);zenith=np.array([105,164,177],float)
    sky=horizon[None,None,:]*(1-s[:,:,None])+zenith[None,None,:]*s[:,:,None]
    cloud=(np.sin(a*3.0+np.sin(e*5.3)*1.8)+.59*np.sin(a*7.0+e*7.8+1.9)+.32*np.cos(a*13.0-e*8.0)+.21*np.sin(a*21.0+e*13.0))
    cloud=np.clip((cloud-.38)*.63,0,1)*np.exp(-((e-.31)/.41)**2)*np.clip((e-.08)/.16,0,1)
    sky=sky*(1-cloud[:,:,None]*.68)+np.array([232,232,198],float)[None,None,:]*(cloud[:,:,None]*.68)
    # Perspective sample of canopy ground. A genuine directional field is continuous at face edges and both poles.
    dist=40/np.maximum(.005,-np.sin(e));pr=dist*np.cos(e)
    tx=np.mod(np.cos(a)*pr*6.3+M*.51,M);ty=np.mod(np.sin(a)*pr*6.3+M*.48,M)
    xi=np.floor(tx).astype(int);yi=np.floor(ty).astype(int);fx=tx-xi;fy=ty-yi
    ground=(field[yi,xi]*(1-fx)[:,:,None]*(1-fy)[:,:,None]+field[yi,(xi+1)%M]*fx[:,:,None]*(1-fy)[:,:,None]+field[(yi+1)%M,xi]*(1-fx)[:,:,None]*fy[:,:,None]+field[(yi+1)%M,(xi+1)%M]*fx[:,:,None]*fy[:,:,None])
    fog=np.clip((dist-45)/500,0,.83)
    ground=ground*(1-fog[:,:,None])+np.array([120,149,105],float)[None,None,:]*fog[:,:,None]
    img=sky.copy()
    below=e<-.040
    # Feather only the natural distance haze band; no horizontal picture edge.
    fade=np.clip((-e-.04)/.065,0,1)
    img=img*(1-fade[:,:,None])+ground*fade[:,:,None]
    # Blend the one wrapped canopy skyline into the directional treetop field with depth haze.
    px=np.floor((a+math.pi)/math.tau*PW).astype(int)%PW
    py=np.clip(np.floor((math.pi/2-e)/math.pi*PH).astype(int),0,PH-1)
    p=skyline[py,px];pa=p[:,:,3:4]/255*np.clip((e+.23)/.15,0,1)[:,:,None]
    img=img*(1-pa)+p[:,:,:3]*pa
    return np.uint8(np.clip(img,0,255))
def faces():
    u,v=np.meshgrid(np.linspace(0,1,N),np.linspace(0,1,N))
    out={}
    for i,indices in enumerate(F):
        a,b,c,d=V[indices]
        ray=(1-u)[:,:,None]*(1-v)[:,:,None]*a+(1-u)[:,:,None]*v[:,:,None]*b+u[:,:,None]*v[:,:,None]*c+u[:,:,None]*(1-v)[:,:,None]*d
        out[ASSETS[i]]=Image.fromarray(sample_direction(ray),"RGB")
    # One palette across all six faces ensures shared edge pixels retain identical indexed colors.
    montage=Image.new("RGB",(N*3,N*2))
    for k in range(1,7):montage.paste(out[k],((k-1)%3*N,(k-1)//3*N))
    indexed=montage.quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
    return {k:indexed.crop(((k-1)%3*N,(k-1)//3*N,(k-1)%3*N+N,(k-1)//3*N+N))for k in range(1,7)}
def write_faces(out):
    out.mkdir(parents=True,exist_ok=True)
    for k,im in faces().items():im.save(out/f"SKYBOX2{k}.PCX","PCX")
if __name__=="__main__":
    from pathlib import Path
    import argparse
    p=argparse.ArgumentParser();p.add_argument("out",type=Path);a=p.parse_args();write_faces(a.out)
