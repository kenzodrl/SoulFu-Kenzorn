"""Render the native rest-model concept, independent of the campaign and AI."""
from pathlib import Path
import os,sys,json
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from sfpipe import native,sdf,ddd
out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
archive=Path(sys.argv[1]).resolve();a=sdf.open_source(archive)
m=ddd.decode(a.read("JROOTBOS.DDD"),"JROOTBOS")
v=m.shapes[0].verts.astype(float)*m.unit
assert m.shapes[0].triangles==4829 and len(v)==2636
assert len(m.shapes[0].bone_ids)==1 and len(m.frames)>1
assert np.min(v[:,2])>=0 and np.max(v[:,2])>11
assert m.shapes[0].layers[0].flags==16 and m.shapes[0].layers[0].alpha==255
preview=os.environ["SFPIPE_PREVIEW"]
def scene_own():
 return ["clear","slot 0 JROOTBOS JROOTCOL - - - 16777215","frames 1 1 1 0 0"]
def scene_original(script):
 return ["clear","byte 78 1",f"setup {script}","frames 1 1 1 0 0"]
bounds=[f"point {x} {y} {z}" for x in (-6.6,6.6) for y in (-3.5,3.5) for z in (0,12.2)]
orders=scene_own()+["measure",f"bounds {out/'guardian-posed.bounds'}"]
for name,yaw,pitch in [("front",0,7),("threequarter",35,13),("side",90,8),("rear",175,12)]:
 orders += [f"aim {yaw} {pitch} 1",f"shot {out/name}"]
for name,sc in [("guardian",scene_own()),("stone-golem",scene_original("CGOLEM")),("ogre",scene_original("COGRE"))]:
 orders += sc+bounds+["aim 20 9 1",f"shot {out/('scale-'+name)}"]
native.run(preview,archive,orders,size=(900,900))
for name in ["front","threequarter","side","rear","scale-guardian","scale-stone-golem","scale-ogre"]:
 im=native.picture(out/name);assert im.getchannel("A").getbbox(),name;im.save(out/(name+".png"))
panel=Image.new("RGB",(1350,500),"#eeeadc")
d=ImageDraw.Draw(panel);font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",23)
for i,(name,label)in enumerate([("scale-stone-golem","Stone Golem (original)"),("scale-ogre","Ogre (original)"),("scale-guardian","Ancient Root Guardian")]):
 im=Image.open(out/(name+".png")).convert("RGBA");im.thumbnail((450,450));panel.paste(im,(450*i,0),im);d.text((450*i+12,457),label,font=font,fill="#263228")
panel.save(out/"native-scale-comparison.png")
bounds_pose=(out/"guardian-posed.bounds").read_text()
meta={"model":"JROOTBOS","vertices":len(v),"triangles":m.shapes[0].triangles,"native_bounds":[v.min(0).tolist(),v.max(0).tolist()],"posed_bounds":bounds_pose,"rig":"one rigid native bone, original rest frames, no boss AI or gameplay","scale_comparison":"same eye orientation and identical authored camera bounding points applied to Guardian, original Stone Golem and original Ogre native models"}
(out/"native-concept.json").write_text(json.dumps(meta,indent=2))
print(json.dumps(meta))
