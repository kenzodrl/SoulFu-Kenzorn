"""Native, same-camera scale sheet. No gameplay objects are spawned."""
import sys,json
from pathlib import Path
from PIL import Image,ImageDraw
from sfpipe import ddd,sdf,native,preview
out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(sys.argv[1]);exe=sys.argv[3]
titles=[("JGFROG","JGFROGT","POISON FROG"),("JGCENTI","JGCENTT","GIANT CENTIPEDE"),("JGJAGUAR","JGJAGUT","SHADOW JAGUAR"),("JGPLANT","JGPLANTT","CARNIVOROUS PLANT"),("JGGOLEM","JGGOLEMT","STONE GUARDIAN")]
models=[ddd.decode(src.read(name+".DDD"),name)for name,_,_ in titles]
# Fixed world bounds apply to all camera captures; the actual engine
# renders each prototype at the same scale and facing. Transparent
# native shots are placed side by side, not resized individually.
bounds=[[-2.2,-4.1,-.10],[2.2,4.1,5.3]]
corners=preview.corners([bounds]);groups=[]
for (name,tex,label),m in zip(titles,models):
    piece={"part":"base","model":name+".DDD","textures":[tex+".JPG",tex+".JPG",None,None],"colour":0xffffff}
    stem=out/(name+"-scale")
    scene=native.scene_of_pieces([piece])
    scene += [native.frame_order((1,1,1,0,0)),"measure"]+["point {} {} {}".format(*p)for p in corners]+["aim 35 18 1","shot "+str(stem)]
    groups.append((scene,{"scale":str(stem)}))
preview.take(exe,src.path,groups,(420,420),1)
sheet=Image.new("RGBA",(420*5,472),(57,65,77,255));d=ImageDraw.Draw(sheet)
for i,((name,tex,label),m) in enumerate(zip(titles,models)):
    im=Image.open(out/(name+"-scale.png")).convert("RGBA");sheet.alpha_composite(im,(i*420,0))
    d.text((i*420+12,424),label,fill=(255,255,255))
    bounds=m.shapes[0].verts*m.unit
    h=bounds[:,2].max()-bounds[:,2].min()
    d.text((i*420+12,444),f"Height: {h:.2f} native units",fill=(207,213,219))
sheet.save(out/"JUNGLE-NATIVE-SCALE.png")
