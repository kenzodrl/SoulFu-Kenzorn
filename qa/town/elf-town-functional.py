#!/usr/bin/env python3
"""Author only The Verdant Ruins' native shop markers, ambient residents and sign panels.
No game runtime Python. Reproduce exact SRF and coupled tree-owner DAT from approved graph head."""
from pathlib import Path
import subprocess,struct,math,argparse,hashlib
import numpy as np
from sfpipe import srf
from PIL import Image,ImageDraw
from io import BytesIO
import base64, json
def signs(raw):
    def art(name):
        im=Image.open(BytesIO(raw[name])).convert("RGBA")
        pix=im.load()
        for y in range(im.height):
            for x in range(im.width):
                r,g,b,a=pix[x,y]
                if r>225 and g<35 and b>225:pix[x,y]=(r,g,b,0)
        return im
    atlas=Image.new("RGBA",(512,256),(55,55,44,255));d=ImageDraw.Draw(atlas)
    font=art("=ASCII")
    icons=[art("=IHEAL"),art("=IBOW"),art("=IBODY2"),art("=ISPELL")]
    icons[3].alpha_composite(art("=OTANGLE").resize((30,30),Image.Resampling.NEAREST),(17,17))
    for n,label in enumerate(("SUPPLIES","ARCHERY","ARMOR","SANCTUARY")):
        x=(n%2)*256;y=(n//2)*128
        c=((130,145,90),(167,147,93),(117,150,145),(105,154,111))[n]
        d.rounded_rectangle((x+2,y+3,x+253,y+124),radius=9,fill=(80,76,58),outline=(30,33,27),width=4)
        d.rounded_rectangle((x+8,y+9,x+247,y+118),radius=6,fill=(56,62,46),outline=(180,158,111),width=3)
        d.rounded_rectangle((x+14,y+15,x+241,y+112),radius=4,outline=c,width=3)
        d.line((x+79,y+25,x+79,y+101),fill=(173,153,107),width=2)
        atlas.alpha_composite(icons[n].resize((60,60),Image.Resampling.NEAREST),(x+15,y+33))
        step=16 if len(label)<=8 else 15
        left=x+84+(157-len(label)*step)//2
        for j,ch in enumerate(label):
            cp=ord(ch);cx=(cp%16)*16;cy=(cp//16)*16
            glyph=font.crop((cx,cy,cx+16,cy+16)).resize((step+1,26),Image.Resampling.NEAREST)
            atlas.alpha_composite(glyph,(left+j*step,y+49))
        for xx in (x+19,x+237):
            for yy in (y+20,y+108):
                d.ellipse((xx-2,yy-2,xx+2,yy+2),fill=(145,128,73),outline=(42,43,32))
    buf=BytesIO();atlas.convert("RGB").save(buf,"JPEG",quality=97,subsampling=0)
    return buf.getvalue()

BASE="16866a768422efc87b4d0b90848355ebbdc72107"
SHOPS=[{"kind":0,"name":"SUPPLIES","pos":[-31.4,-1.8,1.85],"facing":128,"sign":[-35.4,-0.7,6.4,2.3,1.15]},{"kind":1,"name":"ARCHERY","pos":[-32.5,19.5,4],"facing":128,"sign":[-27.85,21.1,8.4,2.8,1.4]},{"kind":2,"name":"ARMOR","pos":[25.8,1,2.352],"facing":128,"sign":[29.6,2.5,6.55,1.9,0.95]},{"kind":3,"name":"SANCTUARY","pos":[27.4,26.6,6.75],"facing":128,"sign":[23.42,27.9,11.2,1.96,0.98]}]
RESIDENTS=[{"role":0,"name":"Provisioner","pos":[-37,-4.5,0.646],"facing":0},{"role":1,"name":"Archery Instructor","pos":[-36.7,19,4],"facing":156},{"role":2,"name":"Forest Scout","pos":[-23.5,18.5,4],"facing":192},{"role":3,"name":"Armorer","pos":[34,-2.5,1.062],"facing":0},{"role":4,"name":"Herbalist","pos":[18.5,26,5.102],"facing":192},{"role":5,"name":"Druid Reader","pos":[31,24,5.102],"facing":128},{"role":6,"name":"Grove Elder","pos":[-14,12,5.051],"facing":128},{"role":7,"name":"Grove Guard","pos":[-11,-34,0.171],"facing":192},{"role":0,"name":"Provisioner","pos":[-18,5,0.886],"facing":192},{"role":2,"name":"Forest Scout","pos":[17,5,2.352],"facing":0},{"role":7,"name":"Grove Guard","pos":[10,39,4.523],"facing":192}]
def q(v):return math.floor(v*256+.5)
def git(path):return subprocess.check_output(["git","show",BASE+":"+path])
def gen(out,assets):
    raw=git("datadir/ELFTWN0.SRF");r=srf.decode(raw,"ELFTWN0");assert len(r.groups)==1 and len(r.groups[0])==4 and not len(r.tris[25])
    oldverts,olduvs=len(r.verts),len(r.uvs)
    verts=[];uv=[];tri=[]
    for i,shop in enumerate(SHOPS):
        x,y,z,w,h=shop["sign"]
        for p in [(x-w/2,y,z-h/2),(x+w/2,y,z-h/2),(x+w/2,y,z+h/2),(x-w/2,y,z+h/2)]:
            verts.append([q(v)for v in p])
        x0=(i%2)*.5+.008;y0=(i//2)*.5+.008;x1=x0+.484;y1=y0+.484
        for p in [(x1,y1),(x0,y1),(x0,y0),(x1,y0)]:uv.append([q(v)for v in p])
        for t in [(0,1,2),(0,2,3)]:tri.append([(oldverts+i*4+j,olduvs+i*4+j)for j in t])
    r.verts=np.concatenate((r.verts,np.array(verts,np.int64)))
    r.uvs=np.concatenate((r.uvs,np.array(uv,np.int64)))
    r.tris[25]=np.array(tri,np.int64)
    r.flags[25]=35;r.names[25]=b"ELRSIGN\0"
    for sh in SHOPS:
        r.groups[0].append(srf.Thing(b"PSHOP.RUN".ljust(13,b'\0'),240+sh["kind"],2,sh["facing"],tuple(q(x)for x in sh["pos"])))
    for sh in RESIDENTS:
        r.groups[0].append(srf.Thing(b"CELFRES.RUN".ljust(13,b'\0'),248+sh["role"],0,sh["facing"],tuple(q(x)for x in sh["pos"])))
    rnew=srf.encode(r);srf.check(r,"ELFTWN0",srf.decode(raw,"base"))
    meta=bytearray(git("datadir/JNGOCC00.DAT"))
    assert meta[:4]==b"JTO1" and struct.unpack_from(">H",meta,4)[0]==oldverts
    struct.pack_into(">H",meta,4,len(r.verts));meta.extend(bytes(16))
    raw_art={name:(assets/(name+".PCX")).read_bytes()for name in ("=ASCII","=IHEAL","=IBOW","=IBODY2","=ISPELL","=OTANGLE")}
    out.mkdir(parents=True,exist_ok=True)
    for n,b in [("ELFTWN0.SRF",rnew),("JNGOCC00.DAT",meta),("ELRSIGN.JPG",signs(raw_art))]:
        (out/n).write_bytes(b);print(n,hashlib.sha256(b).hexdigest())
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--assets",type=Path,default=Path("datadir"));a=p.parse_args();gen(a.out,a.assets)
