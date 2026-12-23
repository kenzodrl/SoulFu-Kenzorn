"""Author distinct Wildshape assets without changing the original monsters."""
from pathlib import Path
import sys,json,hashlib,base64,zlib
import numpy as np
from sfpipe import ddd,textures
from PIL import Image
root=Path(__file__).parent
src=root/'stage/tree'; out=root/'art'; out.mkdir(exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def smooth(x,a,b):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def texture(name,source,shadow,light):
    tex=textures.decode((src/source).read_bytes(),source)
    rgb=tex.rgb.astype(float); lum=rgb.mean(axis=2)
    t=(lum-lum.min())/max(1.,lum.max()-lum.min())
    pix=np.rint(np.asarray(shadow)[None,None,:]*(1-t[:,:,None])+np.asarray(light)[None,None,:]*t[:,:,None]).astype(np.uint8)
    im=Image.fromarray(pix).quantize(colors=64,dither=Image.Dither.NONE)
    pal=np.array((im.getpalette()+[0]*768)[:768],np.uint8).reshape(256,3)
    (out/name).write_bytes(textures.encode_pcx(np.array(im),pal))
    chk=textures.decode((out/name).read_bytes(),name)
    assert chk.size==tex.size
def model(source,target,fn):
    raw=(src/source).read_bytes(); m=ddd.decode(raw,source); s=m.shapes[0]
    verts=s.verts.astype(float)*m.unit
    v=fn(verts.copy(),s)
    assert np.isfinite(v).all()
    s.verts=np.rint(v/m.unit).astype(np.int16)
    assert np.max(np.abs(v/m.unit))<32768
    ret=ddd.encode(m); chk=ddd.decode(ret,target)
    assert ddd.encode(chk)==ret and len(chk.frames)==len(m.frames)
    (out/target).write_bytes(ret)
def wolf(v,s):
    x,y,z=v.T; mane=smooth(z,.70,2.1)*(1-smooth(abs(x),1.15,2.25))*smooth(y,-4.5,-2)*(1-smooth(y,.5,1.7))
    v[:,0]=x*(1+.16*mane);v[:,2]=z+.40*mane
    return v
def spider(v,s):
    x,y,z=v.T;abd=smooth(-y,.45,1.95)*smooth(z,1.05,2.1)
    v[:,0]=x*(1+.13*abd);v[:,2]=z+.28*abd
    return v
def bat(v,s):
    x,y,z=v.T; ear=smooth(z,2.78,3.28)*smooth(abs(x),.25,.68)*(1-smooth(abs(x),1.0,1.6))
    v[:,2]=z+.36*ear;v[:,0]=x*(1+.10*ear)
    wing=smooth(abs(x),3.2,6.5);v[:,0]+=np.sign(x)*.28*wing
    return v
def draco(v,s):
    x,y,z=v.T
    # accent the horns, not the eye decals; retain all 212 frames
    horn=np.zeros(len(v)); ids=np.unique(s.layers[1].tris[:,:,0])
    horn[ids]=smooth(y[ids],6.4,8.7)*smooth(z[ids],5.7,6.7)
    v[:,2]=z+.30*horn;v[:,0]=x*(1+.10*horn)
    # a slightly broader silhouette without changing bones or hitbox
    wing=smooth(abs(x),5.0,11.0)
    v[:,0]+=np.sign(x)*.42*wing
    return v
# Individual colourways, all tied to warm natural accents instead of enemy palettes.
texture('KZWLFUR.PCX','DORANGE.PCX',(47,53,53),(102,116,109))
texture('KZWLMANE.PCX','LORANGE.JPG',(101,75,48),(226,196,141))
texture('KZSPBARK.PCX','DORANGE.PCX',(46,61,35),(102,127,67))
texture('KZSPGOLD.PCX','MUSHI.JPG',(121,83,38),(230,185,102))
texture('KZBTSLAT.PCX','DORANGE.PCX',(40,49,59),(85,110,123))
texture('KZBTGOLD.PCX','YELLOW.PCX',(118,75,31),(236,174,75))
texture('KZDRJADE.PCX','DGREEN.PCX',(24,75,62),(66,148,117))
texture('KZDRIVRY.PCX','YELLOW.PCX',(143,107,51),(250,221,157))
model('WUFFBODY.DDD','KZDWFBOD.DDD',wolf)
model('KZDSPID.DDD','KZDSPID.DDD',spider)
model('BAT.DDD','KZDBTBOD.DDD',bat)
model('KZDDRACO.DDD','KZDDRACO.DDD',draco)
print([(p.name,len(p.read_bytes())) for p in out.iterdir()])
