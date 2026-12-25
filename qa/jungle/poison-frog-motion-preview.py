#!/usr/bin/env python3
"""Real native DDD motion renders, with fixed same-angle world cameras."""
from pathlib import Path
import sys,json,itertools,numpy as np
from PIL import Image,ImageDraw,ImageFont
from sfpipe import ddd,sdf,native,preview
program,archive,out=sys.argv[1:];out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
source=sdf.open_source(archive)
frog=ddd.decode(source.read("JGFROG.DDD"),"frog")
old=ddd.decode(source.read("JGFROLD.DDD"),"old")
new_scene=["clear","slot 0 JGFROG JGFROGT JGFROGT - - 16777215"]
old_scene=["clear","slot 0 JGFROLD JGFROGT JGFROGT - - 16777215"]
def frames(m,acts):return [f for a in acts for f in preview.clip_frames(m,a)]
def pose(n):return native.frame_order((n,0,0,0,0))
def sample(seq,n=7):return [seq[round(i*(len(seq)-1)/(n-1))]for i in range(n)]
font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",17)
small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",14)
groups=[("idle",["stand"]),("hop",["walk"]),("pounce",["bash_right"]),("venom-release",["magic"]),("hurt",["stun_begin","stun","stun_end"]),("defeat",["ko_begin","ko"])]
refs=[("Slime","CSLIME","SLIME",["walk"]),("Tranch","CTRANCH","TRANCH",["bash_right"]),("Grub Bug","CGRUBBUG","GRUBBUG",["stun_begin","stun","stun_end"])]
scenes={"frog":new_scene,"old":old_scene};models={"frog":frog,"old":old}
for label,actor,base,acts in refs:
    models[label]=ddd.decode(source.read(base+".DDD"),base)
    scenes[label]=["clear","byte 78 1","byte 240 0",f"setup {actor}"]
seq={name:frames(frog,acts)for name,acts in groups}
seq["old-idle"]=frames(old,["stand"])
for label,_,_,acts in refs:seq[label]=frames(models[label],acts)
for name,q in seq.items():assert q,(name,q)
bounds={};orders=[]
for name,q in seq.items():
    scene=scenes[name] if name in scenes else (old_scene if name=="old-idle" else new_scene)
    p=out/(name.replace(" ","-")+"-bounds.txt");bounds[name]=p
    orders+=scene+["forget"]
    for f in q:orders +=[pose(f),"measure"]
    orders+=["bounds "+str(p)]
native.run(program,archive,orders,(384,384),timeout=900)
def bb(p):return np.loadtxt(p).reshape(2,3)
def points(names):
    b=[bb(bounds[name])for name in names];lo=np.min([x[0]for x in b],axis=0);hi=np.max([x[1]for x in b],axis=0)
    return ["point %.5f %.5f %.5f"%p for p in itertools.product(*zip(lo,hi))]
shared=points([n for n,_ in groups]+["old-idle"])
orders=[];jobs=[]
for name,acts in groups+[("old-idle",["stand"])]:
    fs=seq[name];m=old if name=="old-idle"else frog
    chosen=sorted(set(fs[::2])|set(sample(fs))|{fs[-1]}|{f for f in fs if m.frames[f].events&8})
    scene=old_scene if name=="old-idle" else new_scene
    for tag,yaw,pitch in [("3-4",35,18),("side",90,9)]:
        orders+=scene+["forget",*shared,f"aim {yaw} {pitch} 1.07"]
        for f in chosen:
            stem=out/(f"{name}-{tag}-{f}");orders +=[pose(f),"shot "+str(stem)];jobs.append((name,tag,f,stem))
# Reference clips use one same world-space framing for frog and donors.
reference=points(["hop","pounce","hurt"]+[x[0]for x in refs])
pairs=[("hop","Slime"),("pounce","Tranch"),("hurt","Grub Bug")]
for a,b in pairs:
    for name in (a,b):
        fs=seq[name];chosen=sample(fs)
        scene=scenes.get(name,new_scene)
        orders+=scene+["forget",*reference,"aim 90 9 1.07"]
        for f in chosen:
            stem=out/(f"reference-{name.replace(' ','-')}-{f}");orders +=[pose(f),"shot "+str(stem)];jobs.append((name,"reference",f,stem))
native.run(program,archive,orders,(384,384),timeout=900)
pics={}
for name,tag,f,p in jobs:
    im=native.picture(p).convert("RGBA");assert im.getchannel("A").getbbox(),(name,tag,f)
    pics[name,tag,f]=im
def canvas(im,caption,tick):
    out=Image.new("RGB",(384,436),(56,65,74));d=ImageDraw.Draw(out);out.paste(im,(0,28),im)
    d.text((10,6),caption,fill=(250,244,224),font=font);d.text((10,415),tick,fill=(223,232,227),font=small)
    return out
for name,_ in groups:
    fs=seq[name]
    for tag in ("3-4","side"):
        q=sorted(f for n,z,f in pics if n==name and z==tag)
        imgs=[]
        for f in q:
            idx=fs.index(f);event=frog.frames[f].events & 8
            imgs.append(canvas(pics[name,tag,f],name.replace("-"," ").upper(),f"Frame {idx}"+("   RELEASE" if event else "")))
        duration=[max(40,round((q[i+1]-f)*1000/60)) if i<len(q)-1 else (600 if name=="defeat" else 100) for i,f in enumerate(q)]
        imgs[0].save(out/f"frog-{name}-{tag}.gif",save_all=True,append_images=imgs[1:],duration=duration,loop=0,optimize=True,disposal=2)
        s=sample(fs);sheet=Image.new("RGB",(384*7,436),(56,65,74))
        for i,f in enumerate(s):
            sheet.paste(canvas(pics[name,tag,f],name.upper(),f"Frame {fs.index(f)}"),(384*i,0))
        sheet.save(out/f"frog-{name}-{tag}-sheet.png")
# The approved previous frog and new idle share exact camera; proof is
# intentionally separate from motion to show its appearance unchanged.
board=Image.new("RGB",(768,872),(56,65,74))
for row,tag in enumerate(("3-4","side")):
    for col,name in enumerate(("old-idle","idle")):
        f=seq[name][0];board.paste(canvas(pics[name,tag,f],("APPROVED"if col==0 else "RERIGGED"),tag),(col*384,row*436))
board.save(out/"frog-preserved-appearance.png")
# Same native side camera and world scale for all references.
board=Image.new("RGB",(384*7,436*6),(56,65,74))
for i,(a,b)in enumerate(pairs):
    for row,name in enumerate((a,b)):
        for col,f in enumerate(sample(seq[name])):
            board.paste(canvas(pics[name,"reference",f],name.upper(),f"Frame {seq[name].index(f)}"),(col*384,(i*2+row)*436))
board.save(out/"frog-native-reference-comparison.png")
(out/"frog-native-bounds.json").write_text(json.dumps({n:bb(p).tolist()for n,p in bounds.items()},indent=2))
print("PASS real native frog animation frames, two camera angles, actual original references, and approved appearance comparison.")
