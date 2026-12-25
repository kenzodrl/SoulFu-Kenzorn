#!/usr/bin/env python3
"""Actual native SoulFu armadillo motion, donor comparison and pose proof."""
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont,ImageChops
from sfpipe import ddd,sdf,native,preview
program,archive,out=sys.argv[1:];out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(archive)
models={"armadillo":"JGTATU","old":"JGTATOLD","kitten":"KITTANIM","wuff":"WUFFANIM"}
actor={"kitten":"CKITTEN","wuff":"CWUFF"}
ms={k:ddd.decode(src.read(n+".DDD"),n)for k,n in models.items()}
def scene(k):
    if k in actor:return ["clear","byte 78 1","byte 240 0","setup "+actor[k]]
    return ["clear","slot 0 "+models[k]+" JGTATUT JGTATUT - - 16777215"]
def frames(k,acts):return [i for a in acts for i in preview.clip_frames(ms[k],a)]
font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",19)
small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",15)
specs=[
 ("idle",["stand"],None,None,[("3-4",40,24)]),
 ("walk",["walk"],"kitten",["walk"],[("3-4",40,26),("side",90,10),("top",0,70)]),
 ("attack",["bash_left"],None,None,[("3-4",35,25),("side",90,10),("front",0,12)]),
 ("curl",["block_begin","block","block_end"],"wuff",["block_begin","block","block_end"],[("3-4",35,25),("side",90,10)]),
 ("hurt",["stun_begin","stun","stun_end"],"kitten",["stun_begin","stun","stun_end"],[("3-4",35,24)]),
 ("death",["ko_begin","ko"],"kitten",["ko_begin","ko"],[("3-4",35,25),("side",90,10)]),
 ("recover",["ko_end"],None,None,[("3-4",35,24)])]
def sampled(fs):return sorted(set(fs[::2]+[fs[-1]]))
orders=[];bounds={}
for label,acts,don,da,angles in specs:
    for k,aa in [("armadillo",acts)]+([(don,da)]if don else []):
        fs=frames(k,aa);b=out/(label+"-"+k+"-bounds.txt");bounds[(label,k)]=b
        orders+=scene(k)+["forget"]
        for f in fs:orders+=[native.frame_order((f,1,1,0,0)),"measure"]
        orders+=["bounds "+str(b)]
# Compare exact bind/rest pose before and after with same model scale.
for k in ("old","armadillo"):
    b=out/("rest-"+k+"-bounds.txt");bounds[("rest",k)]=b
    orders+=scene(k)+["forget",native.frame_order((0,1,1,0,0)),"measure","bounds "+str(b)]
native.run(program,archive,orders,(448,448))
def points(label,keys):
    return ["point {} {} {}".format(*p)for k in keys for p in preview.corners([[[float(x)for x in line.split()]for line in bounds[(label,k)].read_text().splitlines()]])]
orders=[];tasks=[]
for label,acts,don,da,angles in specs:
    entries=[("armadillo",acts)]+([(don,da)]if don else [])
    pts=points(label,[k for k,_ in entries])
    for tag,yaw,pitch in angles:
        for k,aa in entries:
            fs=frames(k,aa);ss=sorted(set(sampled(fs)+[f for f in fs if ms[k].frames[f].events&8]))
            orders+=scene(k)+["forget",*pts,f"aim {yaw} {pitch} 1.03"]
            for f in ss:
                p=out/(f"{label}-{tag}-{k}-{f}");orders += [native.frame_order((f,1,1,0,0)),"shot "+str(p)];tasks.append((label,tag,k,f,p))
for k in ("old","armadillo"):
    orders+=scene(k)+["forget",*points("rest",["old","armadillo"]),"aim 35 22 1",native.frame_order((0,1,1,0,0)),"shot "+str(out/("rest-"+k))]
native.run(program,archive,orders,(448,448),timeout=900)
pics={(l,t,k,f):native.picture(p)for l,t,k,f,p in tasks}
def board(label,tag,entries,ff):
    im=Image.new("RGB",(448*len(entries),486),(62,70,82));d=ImageDraw.Draw(im)
    for i,((k,aa),f)in enumerate(zip(entries,ff)):
        p=pics[label,tag,k,f];im.paste(p,(448*i,27),p);d.text((448*i+8,4),k.upper(),font=font,fill=(255,244,222))
        d.text((448*i+8,458),f"Frame {frames(k,aa).index(f)}"+(" CONTACT"if ms[k].frames[f].events&8 else ""),font=small,fill="white")
    return im
for label,acts,don,da,angles in specs:
    fs=frames("armadillo",acts);entry=[("armadillo",acts)];entries=entry+([(don,da)]if don else [])
    for tag,yaw,pitch in angles:
        sa=sorted(set(sampled(fs)+[f for f in fs if ms["armadillo"].frames[f].events&8]))
        imgs=[board(label,tag,entry,[f])for f in sa]
        delays=[max(33,round((sa[i+1]-f)*1000/60))if i<len(sa)-1 else 600 if label=="death" else 34 for i,f in enumerate(sa)]
        imgs[0].save(out/(f"{label}-{tag}.gif"),save_all=True,append_images=imgs[1:],duration=delays,loop=0,optimize=True,disposal=2)
        picks=[sa[round(i*(len(sa)-1)/6)]for i in range(7)]
        event=next((f for f in fs if ms["armadillo"].frames[f].events&8),None)
        if event is not None:picks[min(range(7),key=lambda i:abs(picks[i]-event))]=event
        sheet=Image.new("RGB",(448*7,486),(62,70,82))
        for i,f in enumerate(picks):sheet.paste(board(label,tag,entry,[f]),(448*i,0))
        sheet.save(out/(f"{label}-{tag}-contact-sheet.png"))
        if don:
            fb=frames(don,da);sb=sorted(set(sampled(fb)+[f for f in fb if ms[don].frames[f].events&8]))
            ims=[board(label,tag,entries,[f,sb[round(i*(len(sb)-1)/max(1,len(sa)-1))]])for i,f in enumerate(sa)]
            ims[0].save(out/(f"{label}-{tag}-native-donor.gif"),save_all=True,append_images=ims[1:],duration=delays,loop=0,optimize=True,disposal=2)
# Prove appearance at bind rest unchanged; renderer output is authoritative.
a=native.picture(out/"rest-old");b=native.picture(out/"rest-armadillo");im=Image.new("RGB",(896,482),(62,70,82));d=ImageDraw.Draw(im)
for i,(p,name)in enumerate([(a,"APPROVED MODEL"),(b,"ARTICULATED RIG")]):
    im.paste(p,(448*i,25),p);d.text((448*i+8,4),name,font=font,fill="white")
im.save(out/"approved-rest-comparison.png")
for label,acts in [("death",["ko"]),("attack",["bash_left"])]:
    f=frames("armadillo",acts)[-1]if label=="death" else next(f for f in frames("armadillo",acts)if ms["armadillo"].frames[f].events&8)
    pics[label,"3-4","armadillo",f].save(out/(label+"-final-or-contact.png"))
print("Native armadillo motion proof complete.")
