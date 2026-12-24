#!/usr/bin/env python3
"""Native KO proof: preferred original, side-fall intermediate, relaxed legs."""
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont
from sfpipe import ddd,sdf,native,preview
program,archive,out=sys.argv[1:];out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(archive)
names=["JGMONOLD","JGMONMID","JGMONKEY"];labels=["ORIGINAL","LAST VERSION","RELAXED LEGS"]
ms=[ddd.decode(src.read(n+".DDD"),n)for n in names]
scene=lambda n:["clear","slot 0 "+n+" JGMONKT JGMONKT - - 16777215"]
seq=lambda m:preview.clip_frames(m,"ko_begin")+preview.clip_frames(m,"ko")
clips=[seq(m)for m in ms];font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",19)
orders=[];bounds=[]
for n,fs in zip(names,clips):
    p=out/(n+"-bounds.txt");bounds.append(p);orders+=scene(n)+["forget"]
    for f in fs:orders += [native.frame_order((f,1,1,0,0)),"measure"]
    orders+=["bounds "+str(p)]
native.run(program,archive,orders,(384,384))
pts=["point {} {} {}".format(*p)for q in bounds for p in preview.corners([[[float(v)for v in x.split()]for x in q.read_text().splitlines()]])]
orders=[];tasks=[]
angles=[("3-4",40,22),("side",90,8),("top",0,70)]
for tag,yaw,pitch in angles:
    for n,fs in zip(names,clips):
        orders+=scene(n)+["forget",*pts,f"aim {yaw} {pitch} 1.02"]
        frames=sorted(set(fs[::2]+[fs[-1]])) if tag!="top" else [fs[-1]]
        for f in frames:
            p=out/(f"{tag}-{n}-{f}");orders += [native.frame_order((f,1,1,0,0)),"shot "+str(p)];tasks.append((tag,n,f,p))
for tag,yaw,pitch in angles:
    orders+=scene(names[-1])+[native.frame_order((clips[-1][-1],1,1,0,0)),"forget","measure",f"aim {yaw} {pitch} 1","shot "+str(out/("final-"+tag))]
native.run(program,archive,orders,(384,384),timeout=900)
pics={(t,n,f):native.picture(p)for t,n,f,p in tasks}
def board(tag,frames):
    im=Image.new("RGB",(1152,420),(62,70,82));d=ImageDraw.Draw(im)
    for i,(n,f,label)in enumerate(zip(names,frames,labels)):
        x=pics[tag,n,f];im.paste(x,(i*384,30),x);d.text((i*384+9,6),label,font=font,fill=(255,244,222))
    return im
for tag,yaw,pitch in angles:
    board(tag,[fs[-1]for fs in clips]).save(out/("three-final-poses-"+tag+".png"))
    native.picture(out/("final-"+tag)).save(out/("final-"+tag+".png"))
    if tag=="top":continue
    timeline=list(range(0,max(len(fs)for fs in clips),2))
    ims=[board(tag,[fs[min(t,len(fs)-1)]if t<len(fs) else fs[-1]for fs in clips])for t in timeline]
    ims[0].save(out/("fall-three-versions-"+tag+".gif"),save_all=True,append_images=ims[1:],duration=[34]*(len(ims)-1)+[900],loop=0,optimize=True,disposal=2)
print("Native comparison finished.")
