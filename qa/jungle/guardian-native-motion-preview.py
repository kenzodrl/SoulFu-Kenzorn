#!/usr/bin/env python3
"""Actual native SoulFu guardian motion, donor comparison and pose proof."""
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont,ImageChops
from sfpipe import ddd,sdf,native,preview
program,archive,out=sys.argv[1:];out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(archive)
models={"guardian":"JGGOLEM","old":"JGGOLLOD","porc":"PORCANIM","skulton":"SKULANIM"}
actor={"porc":"CPORC","skulton":"CSKULTON"}
ms={k:ddd.decode(src.read(n+".DDD"),n)for k,n in models.items()}
def scene(k):
    if k in actor:return ["clear","byte 78 1","byte 240 0","setup "+actor[k]]
    return ["clear","slot 0 "+models[k]+" JGGOLEMT JGGOLEMT - - 16777215"]
def frames(k,acts):return [i for a in acts for i in preview.clip_frames(ms[k],a)]
font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",19)
small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",15)
specs=[
 ("idle",["stand"],None,None,[("3-4",40,24)]),
 ("walk",["walk"],"porc",["walk"],[("3-4",40,26),("side",90,10),("top",0,70)]),
 ("attack",["bash_right"],"skulton",["bash_right"],[("3-4",35,25),("side",90,12)]),
 ("hurt",["stun_begin","stun","stun_end"],"porc",["stun_begin","stun","stun_end"],[("3-4",35,24)]),
 ("death",["ko_begin","ko"],"skulton",["ko_begin","ko"],[("3-4",35,25),("side",90,10)]),
 ("recover",["ko_end"],None,None,[("3-4",35,24)])]
def sampled(fs):return sorted(set(fs[::2]+[fs[-1]]))
orders=[];bounds={}
for label,acts,don,da,angles in specs:
    for k,aa in [("guardian",acts)]+([(don,da)]if don else []):
        fs=frames(k,aa);b=out/(label+"-"+k+"-bounds.txt");bounds[(label,k)]=b
        orders+=scene(k)+["forget"]
        for f in fs:orders+=[native.frame_order((f,1,1,0,0)),"measure"]
        orders+=["bounds "+str(b)]
# Compare exact bind/rest pose before and after with same model scale.
for k in ("old","guardian"):
    b=out/("rest-"+k+"-bounds.txt");bounds[("rest",k)]=b
    orders+=scene(k)+["forget",native.frame_order((0,1,1,0,0)),"measure","bounds "+str(b)]
native.run(program,archive,orders,(448,448))
def points(label,keys):
    return ["point {} {} {}".format(*p)for k in keys for p in preview.corners([[[float(x)for x in line.split()]for line in bounds[(label,k)].read_text().splitlines()]])]
orders=[];tasks=[]
for label,acts,don,da,angles in specs:
    entries=[("guardian",acts)]+([(don,da)]if don else [])
    pts=points(label,[k for k,_ in entries])
    for tag,yaw,pitch in angles:
        for k,aa in entries:
            fs=frames(k,aa);ss=sorted(set(sampled(fs)+[f for f in fs if ms[k].frames[f].events&8]))
            orders+=scene(k)+["forget",*pts,f"aim {yaw} {pitch} 1.03"]
            for f in ss:
                p=out/(f"{label}-{tag}-{k}-{f}");orders += [native.frame_order((f,1,1,0,0)),"shot "+str(p)];tasks.append((label,tag,k,f,p))
for k in ("old","guardian"):
    orders+=scene(k)+["forget",*points("rest",["old","guardian"]),"aim 35 22 1",native.frame_order((0,1,1,0,0)),"shot "+str(out/("rest-"+k))]
native.run(program,archive,orders,(448,448),timeout=900)
pics={(l,t,k,f):native.picture(p)for l,t,k,f,p in tasks}
def board(label,tag,entries,ff):
    im=Image.new("RGB",(448*len(entries),486),(62,70,82));d=ImageDraw.Draw(im)
    for i,((k,aa),f)in enumerate(zip(entries,ff)):
        p=pics[label,tag,k,f];im.paste(p,(448*i,27),p);d.text((448*i+8,4),k.upper(),font=font,fill=(255,244,222))
        d.text((448*i+8,458),f"Frame {frames(k,aa).index(f)}"+(" CONTACT"if ms[k].frames[f].events&8 else ""),font=small,fill="white")
    return im
for label,acts,don,da,angles in specs:
    fs=frames("guardian",acts);entry=[("guardian",acts)];entries=entry+([(don,da)]if don else [])
    for tag,yaw,pitch in angles:
        sa=sorted(set(sampled(fs)+[f for f in fs if ms["guardian"].frames[f].events&8]))
        imgs=[board(label,tag,entry,[f])for f in sa]
        delays=[max(33,round((sa[i+1]-f)*1000/60))if i<len(sa)-1 else 600 if label=="death" else 34 for i,f in enumerate(sa)]
        imgs[0].save(out/(f"{label}-{tag}.gif"),save_all=True,append_images=imgs[1:],duration=delays,loop=0,optimize=True,disposal=2)
        picks=[sa[round(i*(len(sa)-1)/6)]for i in range(7)]
        event=next((f for f in fs if ms["guardian"].frames[f].events&8),None)
        if event is not None:picks[min(range(7),key=lambda i:abs(picks[i]-event))]=event
        sheet=Image.new("RGB",(448*7,486),(62,70,82))
        for i,f in enumerate(picks):sheet.paste(board(label,tag,entry,[f]),(448*i,0))
        sheet.save(out/(f"{label}-{tag}-contact-sheet.png"))
        if don:
            fb=frames(don,da);sb=sorted(set(sampled(fb)+[f for f in fb if ms[don].frames[f].events&8]))
            ims=[board(label,tag,entries,[f,sb[round(i*(len(sb)-1)/max(1,len(sa)-1))]])for i,f in enumerate(sa)]
            ims[0].save(out/(f"{label}-{tag}-native-donor.gif"),save_all=True,append_images=ims[1:],duration=delays,loop=0,optimize=True,disposal=2)
# Prove appearance at bind rest unchanged; renderer output is authoritative.
a=native.picture(out/"rest-old");b=native.picture(out/"rest-guardian");im=Image.new("RGB",(896,482),(62,70,82));d=ImageDraw.Draw(im)
for i,(p,name)in enumerate([(a,"APPROVED MODEL"),(b,"ARTICULATED RIG")]):
    im.paste(p,(448*i,25),p);d.text((448*i+8,4),name,font=font,fill="white")
im.save(out/"approved-rest-comparison.png")
for label,acts in [("death",["ko"]),("attack",["bash_right"])]:
    f=frames("guardian",acts)[-1]if label=="death" else next(f for f in frames("guardian",acts)if ms["guardian"].frames[f].events&8)
    pics[label,"3-4","guardian",f].save(out/(label+"-final-or-contact.png"))
print("Native guardian motion proof complete.")

# Native player, old static GOLEM and Ogre share one camera. Never use
# model dimensions from a different camera to claim relative size.
size=[("Stone guardian",scene("guardian")+[native.frame_order((1,0,0,0,0))]),
      ("Soldier",["clear","byte 78 2","byte 204 0","setup CPLAYER",native.frame_order((next(i for i,f in enumerate(ddd.decode(src.read("PLAYER.DDD"),"hero").frames)if f.action==1),0,0,0,0))]),
      ("Ogre",["clear","byte 78 1","byte 240 0","setup COGRE",native.frame_order((1,0,0,0,0))]),
      ("Original Golem (static)",["clear","byte 78 1","byte 240 0","setup CGOLEM",native.frame_order((0,0,0,0,0))])]
orders=[];bb=[]
for i,(name,sc)in enumerate(size):
    p=out/f"size-{i}.txt";bb.append(p);orders+=sc+["forget","measure","bounds "+str(p)]
native.run(program,archive,orders,(448,448))
vals=[[[float(x)for x in line.split()]for line in p.read_text().splitlines()]for p in bb]
pts=["point {} {} {}".format(*p)for b in vals for p in preview.corners([b])]
orders=[]
for i,(name,sc)in enumerate(size):orders+=sc+["forget",*pts,"aim 35 18 1","shot "+str(out/f"size-{i}")]
native.run(program,archive,orders,(448,448))
im=Image.new("RGB",(448*len(size),480),(62,70,82));d=ImageDraw.Draw(im)
for i,((name,sc),b)in enumerate(zip(size,vals)):
    p=native.picture(out/f"size-{i}");im.paste(p,(448*i,25),p);d.text((448*i+8,4),f"{name} | {b[1][2]-b[0][2]:.2f}",font=font,fill="white")
im.save(out/"guardian-native-size-comparison.png")
ratio=(vals[0][1][2]-vals[0][0][2])/(vals[1][1][2]-vals[1][0][2]);assert 1.50<=ratio<=1.70,ratio
