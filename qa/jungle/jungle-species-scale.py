"""Same native camera scale for the jungle species and one original hero."""
from pathlib import Path
import sys
from PIL import Image,ImageDraw
from sfpipe import native
program,archive,out=sys.argv[1:]
out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
names=[("HERO",["clear","byte 78 2","setup CPLAYER","frames 1 0 0 0 0"]),
       ("JGFROG",["clear","slot 0 JGFROG JGFROGT JGFROGT - - 16777215","frames 1 0 0 0 0"]),
       ("JGMONKEY",["clear","slot 0 JGMONKEY JGMONKT JGMONKT - - 16777215","frames 1 0 0 0 0"]),
       ("JGDRAGON",["clear","slot 0 JGDRAGON JGDRAGT JGDRAGT JGDRAGT - 16777215","frames 1 0 0 0 0"]),
       ("JGTATU",["clear","slot 0 JGTATU JGTATUT JGTATUT - - 16777215","frames 1 0 0 0 0"])]
orders=[]
for n,scene in names:
    orders+=scene+["forget"]
    orders+=["point %s %s %s"%(x,y,z)for x in [-3.5,3.5] for y in [-3.5,3.5] for z in [0,5.9]]
    orders+=["aim 35 18 1.48","shot "+str(out/(n+"-scale"))]
native.run(program,archive,orders,(512,512))
sheet=Image.new("RGB",(512*len(names),544),(57,61,69));d=ImageDraw.Draw(sheet)
for i,(n,_) in enumerate(names):
    img=native.picture(out/(n+"-scale"));img.save(out/(n+"-scale.png"));sheet.paste(img,(i*512,0),img);d.text((i*512+15,518),n,fill=(255,255,255))
sheet.save(out/"jungle-new-species-scale.png")

# Real upper-oblique native rendering of the wings and armored bands.
orders=[]
for n,scene in names[-2:]:
    orders+=scene+["measure","aim 35 67 1","shot "+str(out/(n+"-upper"))]
native.run(program,archive,orders,(768,768))
for n,_ in names[-2:]: native.picture(out/(n+"-upper")).save(out/(n+"-upper.png"))
