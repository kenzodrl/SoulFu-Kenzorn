#!/usr/bin/env python3
"""Same-camera native before/after attack and fall motion proof."""
from pathlib import Path
import sys,json
from PIL import Image,ImageDraw,ImageFont
from sfpipe import ddd,sdf,native,preview
program,archive,out=sys.argv[1:];out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(archive)
B=ddd.decode(src.read("JGMONOLD.DDD"),"before");A=ddd.decode(src.read("JGMONKEY.DDD"),"after")
before=["clear","slot 0 JGMONOLD JGMONKT JGMONKT - - 16777215"]
after=["clear","slot 0 JGMONKEY JGMONKT JGMONKT - - 16777215"]
def seq(m,acts):return [f for a in acts for f in preview.clip_frames(m,a)]
def sample(fs,n=7):return [fs[round(i*(len(fs)-1)/(n-1))]for i in range(n)]
def pose(sc,f):return list(sc)+[native.frame_order((f,1,1,0,0))]
font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",19)
small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",15)
specs=[
 ("swipe-right",["slash_right"],[(35,20),(10,65)]),
 ("swipe-left",["slash_left"],[(-35,20)]),
 ("pounce",["bash_left"],[(40,17),(90,12)]),
 ("fall",["ko_begin","ko"],[(40,17),(90,8)]),
 ("recover",["ko_end"],[(40,17)])]
compare=[];bounds=[]
for label,acts,angles in specs:
    fs0=seq(B,acts);fs1=seq(A,acts)
    timeline=list(range(0,max(len(fs0),len(fs1)),3))
    if timeline[-1]!=max(len(fs0),len(fs1))-1:timeline.append(max(len(fs0),len(fs1))-1)
    timeline=sorted(set(timeline)|{i for i,f in enumerate(fs0)if B.frames[f].events&8}|{i for i,f in enumerate(fs1)if A.frames[f].events&8})
    # Native contact frame is an explicit exact sample.
    f0=sorted(set(fs0[min(t,len(fs0)-1)]for t in timeline)|set(sample(fs0))|{f for f in fs0 if B.frames[f].events&8})
    f1=sorted(set(fs1[min(t,len(fs1)-1)]for t in timeline)|set(sample(fs1))|{f for f in fs1 if A.frames[f].events&8})
    for which,scene,ns in [("before",before,f0),("after",after,f1)]:
        p=out/(label+"-"+which+"-bounds.txt");bounds.append(p)
        compare+=scene+["forget"]
        for f in ns:compare += [native.frame_order((f,1,1,0,0)),"measure"]
        compare+=["bounds "+str(p)]
native.run(program,archive,compare,(384,384))
def bbox(p):return [[float(v)for v in x.split()]for x in p.read_text().splitlines()]
orders=[];tasks=[]
for label,acts,angles in specs:
    fs0=seq(B,acts);fs1=seq(A,acts)
    timeline=list(range(0,max(len(fs0),len(fs1)),3))
    if timeline[-1]!=max(len(fs0),len(fs1))-1:timeline.append(max(len(fs0),len(fs1))-1)
    timeline=sorted(set(timeline)|{i for i,f in enumerate(fs0)if B.frames[f].events&8}|{i for i,f in enumerate(fs1)if A.frames[f].events&8})
    f0=sorted(set(fs0[min(t,len(fs0)-1)]for t in timeline)|set(sample(fs0))|{f for f in fs0 if B.frames[f].events&8})
    f1=sorted(set(fs1[min(t,len(fs1)-1)]for t in timeline)|set(sample(fs1))|{f for f in fs1 if A.frames[f].events&8})
    pts=["point {} {} {}".format(*p)for q in ("before","after")for p in preview.corners([bbox(out/(label+"-"+q+"-bounds.txt"))])]
    for angle,(yaw,pitch)in enumerate(angles):
        for which,scene,ns in [("before",before,f0),("after",after,f1)]:
            orders+=scene+["forget",*pts,f"aim {yaw} {pitch} 1.04"]
            for f in ns:
                stem=out/(f"{label}-{angle}-{which}-{f}")
                orders += [native.frame_order((f,1,1,0,0)),"shot "+str(stem)]
                tasks.append((label,angle,which,f,stem))
# Close final grounded lateral pose at original native angle.
final=seq(A,["ko"])[0]
orders+=pose(after,final)+["measure","aim 90 8 1","shot "+str(out/"final-side-pose")]
orders+=pose(after,final)+["measure","aim 40 24 1","shot "+str(out/"final-3-4-pose")]
native.run(program,archive,orders,(384,384),timeout=900)
pics={(l,a,w,f):native.picture(p)for l,a,w,f,p in tasks}
for label,acts,angles in specs:
    fs0=seq(B,acts);fs1=seq(A,acts)
    timeline=list(range(0,max(len(fs0),len(fs1)),3))
    if timeline[-1]!=max(len(fs0),len(fs1))-1:timeline.append(max(len(fs0),len(fs1))-1)
    timeline=sorted(set(timeline)|{i for i,f in enumerate(fs0)if B.frames[f].events&8}|{i for i,f in enumerate(fs1)if A.frames[f].events&8})
    for angle,(yaw,pitch)in enumerate(angles):
        # Paired silent GIF uses the same elapsed source ticks and camera,
        # so actual shorter action is visible, holding final pose.
        imgs=[]
        for t in timeline:
            im=Image.new("RGB",(768,438),(62,70,82));d=ImageDraw.Draw(im)
            for i,(w,fs)in enumerate([("before",fs0),("after",fs1)]):
                f=fs[min(t,len(fs)-1)];p=pics[label,angle,w,f];im.paste(p,(i*384,26),p)
                d.text((i*384+12,5),w.upper(),font=font,fill=(255,244,222))
                event=(B if i==0 else A).frames[f].events&8
                d.text((i*384+10,410),f"Tick {min(t,len(fs)-1)}"+("  CONTACT"if event else ""),font=small,fill=(240,240,230))
            imgs.append(im)
        tag="3-4"if angle==0 else ("top"if pitch>40 else "side")
        durations=[max(40,round((timeline[i+1]-t)*1000/60))if i<len(timeline)-1 else (700 if label=="fall" else 160)for i,t in enumerate(timeline)]
        imgs[0].save(out/(f"{label}-{tag}-before-after.gif"),save_all=True,append_images=imgs[1:],duration=durations,loop=0,optimize=True,disposal=2)
        # Show phase samples in same camera. Contact tick is an exact
        # sample for both versions, highlighted among the other poses.
        width=384*7;sheet=Image.new("RGB",(width,836),(62,70,82));d=ImageDraw.Draw(sheet)
        for row,(w,fs,m)in enumerate([("before",fs0,B),("after",fs1,A)]):
            points=sample(fs);contact=next((f for f in fs if m.frames[f].events&8),None)
            if contact is not None:points[min(range(7),key=lambda i:abs(points[i]-contact))]=contact
            y=row*418;d.text((10,y+4),w.upper(),font=font,fill=(255,244,222))
            for i,f in enumerate(points):
                p=pics[label,angle,w,f];sheet.paste(p,(384*i,y+26),p)
                d.text((384*i+10,y+396),f"Tick {fs.index(f)}"+(" CONTACT"if f==contact else ""),font=small,fill=(235,235,235))
        sheet.save(out/(f"{label}-{tag}-contact-sheet.png"))
for name in ("final-side-pose","final-3-4-pose"):
    native.picture(out/name).save(out/(name+".png"))
for p in bounds:p.unlink()
print("Targeted attacks and non-rolling death comparison completed.")
