#!/usr/bin/env python3
"""Authoring-only visual geometry and room-local art; input is exact prior native asset archive. No game script edits."""
import copy,math,io
import numpy as np
from sfpipe import sdf,srf
def sample(room,pts,slots=(0,4,5,6,7,17)):
    pts=np.asarray(pts,dtype=float).reshape(-1,2);z=np.full(len(pts),-999.); material=np.full(len(pts),-1)
    for i in slots:
        for t in room.verts[room.tris[i][...,0]]/256.:
            a,b,c=t[:,:2];u=b-a;v=c-a;w=pts-a;d=u[0]*v[1]-u[1]*v[0]
            if abs(d)<1e-10:continue
            m=(w[:,0]*v[1]-w[:,1]*v[0])/d;n=(u[0]*w[:,1]-u[1]*w[:,0])/d
            zz=t[0,2]*(1-m-n)+t[1,2]*m+t[2,2]*n
            yes=(m>=-1e-6)&(n>=-1e-6)&(1-m-n>=-1e-6)&(zz>=z-.01)
            z[yes]=zz[yes];material[yes]=i
    return z,material



import copy,math
import numpy as np
class Edit:
    def __init__(self,room):
        self.room=room;self.v=list(map(tuple,room.verts));self.uv=list(map(tuple,room.uvs))
        self.t=[list(map(tuple,x)) for x in room.tris]
        self.vm={v:i for i,v in enumerate(self.v)};self.um={v:i for i,v in enumerate(self.uv)}
    def vi(self,p):
        q=tuple(round(float(x)*256) for x in p)
        if q not in self.vm:self.vm[q]=len(self.v);self.v.append(q)
        return self.vm[q]
    def ui(self,p):
        q=tuple(round(float(x)*256) for x in p)
        if q not in self.um:self.um[q]=len(self.uv);self.uv.append(q)
        return self.um[q]
    def tri(self,s,p,uv):
        if np.linalg.norm(np.cross(np.asarray(p[1])-p[0],np.asarray(p[2])-p[0]))<.0001:return
        self.t[s].append(tuple((self.vi(x),self.ui(y)) for x,y in zip(p,uv)))
    def quad(self,s,p,uv=None,double=False):
        if uv is None:uv=[(0,0),(1,0),(1,1),(0,1)]
        for k in [(0,1,2),(0,2,3)]:
            self.tri(s,[p[i] for i in k],[uv[i] for i in k])
            if double:self.tri(s,[p[i] for i in k[::-1]],[uv[i] for i in k[::-1]])
    def finish(self):
        self.room.verts=np.asarray(self.v,np.int64);self.room.uvs=np.asarray(self.uv,np.int64)
        self.room.tris=[np.asarray(x,np.int64).reshape(-1,3,2) for x in self.t]
        return self.room
def polish(room,srf):
    before=copy.deepcopy(room);B=Edit(room)
    # Direct native room resources only. Existing approved 3D buildings,
    # decoration assets and all script/object records remain untouched.
    room.names[6]=b"KZTSIGN".ljust(8,b"\0")
    room.names[27]=b"KZTPLAZ".ljust(8,b"\0")
    # Replace the tiny original general-store icon plane only. Keep its
    # wooden backing and all structural timbers. Other old crests stay.
    old_general=set(range(33732,33736))
    prev=before.verts[before.tris[3][sorted(old_general),:,0]]/256.
    assert np.all(abs(prev[:,:,1]+50.07)<.03)
    B.t[3]=[tri for i,tri in enumerate(B.t[3]) if i not in old_general]
    def plaque(c,front,w,h,k,depth=.22):
        x,y,z=c;fx,fy=front
        # Right vector for the viewer facing the facade.
        sx,sy=-fy,fx
        def P(a,b,f):return (x+sx*a+fx*f,y+sy*a+fy*f,z+b)
        frontpts=[P(-w/2,-h/2,0),P(w/2,-h/2,0),P(w/2,h/2,0),P(-w/2,h/2,0)]
        backpts=[P(-w/2,-h/2,-depth),P(w/2,-h/2,-depth),P(w/2,h/2,-depth),P(-w/2,h/2,-depth)]
        u0=(256*(k%2)+4)/512.;u1=(256*(k%2)+251)/512.
        v0=(128*(k//2)+26)/512.;v1=(128*(k//2)+101)/512.
        B.quad(6,frontpts,[(u1,v1),(u0,v1),(u0,v0),(u1,v0)],double=True)
        # Shallow physical wooden plaque edge, attached to actual lintel.
        uv=[(.016,.016),(.234,.016),(.234,.234),(.016,.234)]
        for i in range(4):
            j=(i+1)%4;B.quad(3,[frontpts[i],frontpts[j],backpts[j],backpts[i]],uv,double=False)
    plaque((-8.10,-50.025,8.26),(0,1),6.35,1.83,3,.24)
    plaque((-52.05,-18.04,7.47),(0,1),6.20,1.79,4,.25)
    plaque((30.,-34.94,8.43),(0,1),6.35,1.85,5,.33)
    plaque((-50.16,15.,10.29),(1,0),5.48,1.66,6,.30)
    block=tuple(i for i in range(32) if before.blocks(i))
    # A few deliberately paved micro-approaches tie the front thresholds
    # into the original street material. Gravel courtyards and grass
    # flower beds elsewhere remain as approved.
    def path(x0,y0,x1,y1,nx,ny,heading):
        xs=np.linspace(x0,x1,nx+1);ys=np.linspace(y0,y1,ny+1)
        pts=[(x,y) for y in ys for x in xs]
        zz,slots=sample(before,pts,block)
        assert np.min(zz)>-.5 and np.max(zz)<1.0,(x0,y0,x1,y1,zz)
        z=zz.reshape((ny+1,nx+1))+.036
        for j in range(ny):
            for i in range(nx):
                p=[(xs[i],ys[j],z[j,i]),(xs[i+1],ys[j],z[j,i+1]),
                   (xs[i+1],ys[j+1],z[j+1,i+1]),(xs[i],ys[j+1],z[j+1,i])]
                # Existing SoulFu paving repeats every 12 native feet.
                uv=[(v/12.+3.5733,-u/12.-.6667) if heading=="general" else ((v/12.,-u/12.) if heading=="north" else (u/12.,v/12.)) for u,v,w in p]
                B.quad(13,p,uv)
    path(-10.65,-49.73,-5.35,-40.0,2,7,"general")
    path(27.35,-34.50,32.65,-25.80,2,6,"north")
    path(-54.5,-17.90,-34.20,-14.10,10,2,"east")
    # Match the existing stone vault approaches, not grassy strips
    # against the two real gates. Non-height overlay and stone/trim
    # jambs only; native portal scripts, wall flags and collision stay.
    for gate in (3,7):
        a,c=[before.verts[j,:2].astype(float)/256 for j in [gate-1,gate]]
        tangent=(c-a)/np.linalg.norm(c-a);out=np.array([tangent[1],-tangent[0]]);center=(a+c)/2
        def G(x,y,z):
            q=center+tangent*x+out*y
            return (float(q[0]),float(q[1]),float(z))
        # Fit side paving to existing actual gate deck edge heights.
        # y -7,-4,-1,0,5. Taper towards interior intersection.
        cross=[(-7,5.0,5.65),(-4,5.34,6.46),(-1,5.69,6.55),(0,5.8,6.55),(5,5.8,6.55)] if gate==3 else [(-7,5.0,5.65),(-4,5.34,7.18),(-1,5.69,7.18),(0,5.8,7.18),(5,5.8,7.18)]
        h=[(.92,1.29),(1.15,1.36),(1.26,1.38),(1.68,1.68),(1.68,1.68)] if gate==3 else [(.80,.79),(1.04,1.03),(1.17,1.16),(1.68,1.68),(1.68,1.68)]
        for side in (-1,1):
            for k in range(len(cross)-1):
                y0,w0,e0=cross[k];y1,w1,e1=cross[k+1];z0=h[k][side>0]+.012;z1=h[k+1][side>0]+.012
                p=[G(side*w0,y0,z0),G(side*e0,y0,z0),G(side*e1,y1,z1),G(side*w1,y1,z1)]
                uv=[(v/12.,u/12.) for u,v in [(side*w0,y0),(side*e0,y0),(side*e1,y1),(side*w1,y1)]]
                if side>0:p=p[::-1];uv=uv[::-1]
                B.quad(13,p,uv)
        if gate==7:
            # Full-width masonry floor in the vault, to exactly the
            # 7.2ft arch jamb. Close narrow grassy edge with a stone
            # skirting outside the existing traversable deck.
            for side in (-1,1):
                x=side*7.17
                B.quad(25,[G(x,-4.55,.12),G(x,4.70,.12),G(x,4.70,1.99),G(x,-4.55,1.99)],
                       [(0,0),(1.15,0),(1.15,.26),(0,.26)],double=True)
                l,r=sorted((side*6.91,side*7.22))
                B.quad(25,[G(l,4.70,.12),G(r,4.70,.12),G(r,4.70,1.99),G(l,4.70,1.99)],
                       [(0,0),(.04,0),(.04,.26),(0,.26)],double=True)
            # The original cap has vertical front/back fascia at local
            # y +/-4.95 but the arch walls end at +/-4.6. Its underside
            # was absent. Fill exactly that narrow ledge so an upward
            # viewing ray cannot see the sky/tower roof through it.
            for y0,y1 in ((-4.97,-4.58),(4.58,4.97)):
                B.quad(25,[G(-13.45,y0,19.79),G(13.45,y0,19.79),
                           G(13.45,y1,19.79),G(-13.45,y1,19.79)],
                       [(0,0),(2.69,0),(2.69,.039),(0,.039)],double=True)
            # Ray tracing the actual visible green rectangle showed an
            # aperture BELOW the original far castle front at local
            # outward y=24: the wall begins at z=0, but background
            # terrain behind it lies below grade. Continue its exact
            # native masonry and UV scale down to its buried foundation.
            B.quad(25,[G(16.,24.,-3.0),G(-16.,24.,-3.0),
                       G(-16.,24.,0.0),G(16.,24.,0.0)],
                   [(0.,-.3),(3.2,-.3),(3.2,0.),(0.,0.)],double=True)
            # Retaining foundation apron in front of far castle wall:
            # the exposed low grass between the vault deck and facade
            # was also visible. Dress both wings in the same masonry,
            # below the actual elevated route and outside its width.
            for l,r in ((-16.,-6.12),(6.12,16.)):
                B.quad(25,[G(l,12.,.25),G(r,12.,.25),
                           G(r,24.,.25),G(l,24.,.25)],
                           [(0,0),(1,0),(1,1.2),(0,1.2)],double=True)
                B.quad(25,[G(l,12.,-1.5),G(r,12.,-1.5),
                           G(r,12.,.25),G(l,12.,.25)],
                           [(0,-.175),(1,-.175),(1,0),(0,0)],double=True)
        if gate==3:
            # The existing decorative arena portcullis at outward 7.8
            # has visible sky slits beside its jambs. Fill only sides
            # beyond the true room transition with native stone.
            for side in (-1,1):
                l,r=sorted((side*4.67,side*7.22))
                p=[G(l,7.74,1.65),G(r,7.74,1.65),G(r,7.74,13.55),G(l,7.74,13.55)]
                B.quad(25,p,[(0,0),((r-l)/7.6,0),((r-l)/7.6,1.55),(0,1.55)],double=True)
    # Native lakeside path ends a short distance before the boardwalk.
    # Extend the existing real wooden deck to a small shore landing,
    # following actual terrain height then meeting the original deck at
    # its exact height. Preserve natural shoreline, original boat and water.
    pier=[(44.55,1.03),(45.70,1.03),(47.00,.36)]
    for (y0,z0),(y1,z1) in zip(pier,pier[1:]):
        p=[(-51.,y0,z0),(-45.,y0,z0),(-45.,y1,z1),(-51.,y1,z1)]
        B.quad(26,p,[(x/12,y/12) for x,y,z in p])
        for x in (-51.,-45.):
            B.quad(3,[(x,y0,z0-.23),(x,y1,z1-.23),(x,y1,z1),(x,y0,z0)],
                   [(.016,.016),(.234,.016),(.234,.234),(.016,.234)],double=True)
    # Two discreet native timber supports under new shore landing.
    for x in (-50.72,-45.28):
        y=46.30;z=.72
        corners=[(x-.18,y-.18),(x+.18,y-.18),(x+.18,y+.18),(x-.18,y+.18)]
        for i in range(4):
            j=(i+1)%4;a,c=corners[i],corners[j]
            B.quad(3,[(a[0],a[1],-.72),(c[0],c[1],-.72),(c[0],c[1],z),(a[0],a[1],z)],
                   [(.016,.016),(.234,.016),(.234,.234),(.016,.234)])
    room=B.finish()
    assert room.triangles()<65500,(room.triangles())
    assert [(o.name,o.detail,o.facing,o.place) for g in room.groups for o in g]==[(o.name,o.detail,o.facing,o.place) for g in before.groups for o in g]
    assert room.head==before.head and room.title==before.title and room.walls==before.walls
    assert np.array_equal(room.minimap,before.minimap)
    # Only non-height signs/paint and a tiny real pier extension alter
    # surfaces; all previous solid geometry remains coordinates/UV exact.
    for i in range(32):
        if i==3:continue
        if i in (6,13,25,26):
            assert np.array_equal(room.tris[i][:len(before.tris[i])],before.tris[i])
        else:assert np.array_equal(room.tris[i],before.tris[i])
    assert np.array_equal(room.verts[:len(before.verts)],before.verts)
    assert np.array_equal(room.uvs[:len(before.uvs)],before.uvs)
    p=np.array([(-48.,y) for y in [44.55,45.,45.7,46.3,47.,48.]])
    z,_=sample(room,p,block)
    assert np.max(abs(np.diff(z)))<.65,(z)
    # The baseline contains 952 exact repeated triangle records with the
    # SAME winding and UV indices (not the intentional reverse faces).
    # The native assembled mesh counter is 16-bit, so keep one copy of
    # each identical oriented record. Geometry/UV/visible architecture
    # and all oppositely oriented faces remain unchanged.
    duplicates=0
    for slot,ts in enumerate(room.tris):
        seen=set();keep=[]
        for tri in ts:
            t=tuple(tuple(map(int,p)) for p in tri)
            key=min(t,t[1:]+t[:1],t[2:]+t[:2])
            if key in seen:duplicates+=1
            else:seen.add(key);keep.append(tri)
        room.tris[slot]=np.asarray(keep,dtype=np.int64).reshape(-1,3,2)
    assert duplicates==952,(duplicates,room.triangles())
    # Three old reed shoots (five triangle cones each) are visibly
    # intersecting the native pier decking. Remove only these exact
    # decorative faces; preserve surrounding shoreline vegetation.
    reeds=room.verts[room.tris[28][1387:1402,:,0]]/256.
    assert reeds.shape==(15,3,3)
    assert reeds[:,:,0].min()>-49 and reeds[:,:,0].max()<-47
    assert reeds[:,:,1].min()>47.5 and reeds[:,:,1].max()<49
    assert reeds[:,:,2].min()<-1 and reeds[:,:,2].max()>1
    room.tris[28]=np.concatenate((room.tris[28][:1387],room.tris[28][1402:]),axis=0)
    assert room.triangles()<64600
    return room

from PIL import Image,ImageDraw,ImageOps,ImageEnhance
import numpy as np,io,math
def img(name):return Image.open(io.BytesIO(archive.read(name))).convert("RGBA")
def jpg(im):
 b=io.BytesIO();im.convert("RGB").save(b,"JPEG",quality=96,subsampling=0);return b.getvalue()
def native(name):
 im=img(name+".PCX");px=np.array(im)
 px[(px[:,:,0]>225)&(px[:,:,1]<35)&(px[:,:,2]>225),3]=0
 return Image.fromarray(px,"RGBA")
font=None
def title(im,txt,cx,cy,w,h=27,step=18):
 glyphs=[]
 for ch in txt:
  cp=ord(ch);x=(cp%16)*16;y=(cp//16)*16
  glyphs.append(font.crop((x,y,x+16,y+16)).resize((step+1,h),Image.Resampling.NEAREST))
 x=int(cx-(len(glyphs)*step+1)/2);y=int(cy-h/2)
 for i,g in enumerate(glyphs):im.alpha_composite(g,(x+i*step,y))
def signs():
 im=img("KZINNSGN.JPG")
 # Preserve exact existing approved recruitment and pet illustrations.
 # Replace just arena title with exact game's ASCII.
 d=ImageDraw.Draw(im)
 red=tuple(np.round(np.asarray(im.crop((310,17,455,25))).mean(axis=(0,1))).astype(int))
 d.rectangle((304,30,462,99),fill=red,outline=None)
 title(im,"ARENA",384,66,150,44,27)
 # Native actual items sold by the four storefronts.
 icons=[native("=IHEAL"),native("=ISWORD"),native("=IBODY2"),native("=ISPELL")]
 icons[3].alpha_composite(native("=OMISSIL").resize((30,30),Image.Resampling.NEAREST),(17,17))
 # Cell 3 / 4 / 5 / 6, tapered, wide plaque band inside each 128px row.
 labels=["SUPPLIES","WEAPONS","ARMOR","MAGIC"]
 colors=[(98,123,66),(139,68,47),(91,111,137),(107,74,143)]
 wood=img("KZSMWOOD.JPG").crop((6,5,122,120)).transpose(Image.Transpose.ROTATE_90)
 wood=ImageEnhance.Brightness(wood).enhance(.75).resize((248,76),Image.Resampling.BILINEAR)
 for i,(label,icon,col) in enumerate(zip(labels,icons,colors)):
  k=i+3;x=(k%2)*256;y=(k//2)*128
  # Only this rectangle is mapped on the new facade; leave the rest dark.
  d.rectangle((x,y,x+255,y+127),fill=(57,35,24))
  im.alpha_composite(wood,(x+4,y+26))
  d.rounded_rectangle((x+4,y+26,x+251,y+101),radius=5,outline=(15,12,12),width=5)
  d.rounded_rectangle((x+9,y+31,x+246,y+96),radius=4,outline=(212,161,82),width=3)
  d.rounded_rectangle((x+14,y+36,x+241,y+91),radius=3,outline=col,width=2)
  im.alpha_composite(icon.resize((55,55),Image.Resampling.NEAREST),(x+17,y+37))
  d.line((x+78,y+35,x+78,y+92),fill=(195,143,77),width=2)
  title(im,label,x+161,y+64,160,27,18)
  for xx in (x+13,x+242):
   for yy in (y+33,y+94):d.ellipse((xx-2,yy-2,xx+2,yy+2),fill=(82,57,32),outline=(20,15,13))
 return jpg(im)
def plaza():
 # Same native cartoon cut-stone surface as adjoining streets, at
 # plaza scale. No random tan/gray checkerboard.
 base=img("KZPAVING.JPG").resize((128,128),Image.Resampling.LANCZOS)
 p=Image.new("RGBA",(512,512))
 for y in range(0,512,128):
  for x in range(0,512,128):p.alpha_composite(base,(x,y))
 # Stone border derived from same pavement, not a different material.
 dark=ImageEnhance.Brightness(p).enhance(.76)
 mask=Image.new("L",(512,512),0);dr=ImageDraw.Draw(mask)
 dr.rectangle((0,0,511,511),fill=255);dr.rectangle((32,32,479,479),fill=0)
 p=Image.composite(dark,p,mask)
 d=ImageDraw.Draw(p);d.rectangle((31,31,480,480),outline=(91,76,56),width=3)
 # Existing room-local medieval compass medallion, now as subdued
 # engraved limestone at map center, not a giant colored floor graphic.
 original=img("KZINNSGN.JPG").crop((258,256,510,508)).resize((136,136),Image.Resampling.LANCZOS)
 gray=ImageOps.grayscale(original)
 stone=ImageOps.colorize(gray,(54,52,49),(195,186,161)).convert("RGBA")
 mm=Image.new("L",(136,136),0);m=ImageDraw.Draw(mm);m.ellipse((3,3,132,132),fill=232)
 stone.putalpha(mm);p.alpha_composite(stone,(188,188))
 d=ImageDraw.Draw(p);d.ellipse((187,187,325,325),outline=(73,64,51),width=4);d.ellipse((191,191,321,321),outline=(151,137,109),width=2)
 return jpg(p)

if __name__=='__main__':
    import pathlib,argparse,hashlib
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('outdir',type=pathlib.Path);args=p.parse_args();archive=sdf.open_source(args.source)
    raw=archive.read('TOWN000.SRF');assert hashlib.sha256(raw).hexdigest()=='494da2a4ab157d34c3154c377cbb3b0ab283b7d86cc50dd146bf52484e1c85eb'
    font=native('=ASCII');args.outdir.mkdir(parents=True,exist_ok=True)
    new=polish(srf.decode(raw,'TOWN000.SRF'),srf)
    (args.outdir/'TOWN000.SRF').write_bytes(srf.encode(new))
    (args.outdir/'KZTSIGN.JPG').write_bytes(signs())
    (args.outdir/'KZTPLAZ.JPG').write_bytes(plaza())
