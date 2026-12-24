#!/usr/bin/env python3
"""Native animation proof; all frames drawn by SoulFu's sfpreview.
Sample exact authored action tracks, keep one camera per comparison.
"""
from pathlib import Path
import sys,json
from PIL import Image,ImageDraw,ImageFont
from sfpipe import ddd,sdf,native,preview
program,archive,out=sys.argv[1:];out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(archive)
M=ddd.decode(src.read("JGMONKEY.DDD"),"JGMONKEY")
W=ddd.decode(src.read("WUFFANIM.DDD"),"WUFFANIM");P=ddd.decode(src.read("PORCANIM.DDD"),"PORCANIM")
def frames(m,name):
    return preview.clip_frames(m,name)
monkey=["clear","slot 0 JGMONKEY JGMONKT JGMONKT - - 16777215"]
old=["clear","slot 0 JGMONOLD JGMONKT JGMONKT - - 16777215"]
wuff=["clear","byte 78 1","byte 240 0","setup CWUFF"]
porc=["clear","byte 78 1","byte 240 0","setup CPORC"]
def pose(scene,f):return list(scene)+[native.frame_order((f,1,1,0,0))]
def sample(fs,count=7):
    return [fs[round(i*(len(fs)-1)/(count-1))]for i in range(count)]
def seq(m,acts):return [f for a in acts for f in frames(m,a)]
motions=[
 ("walk",["walk"],W,wuff,["walk"]),
 ("paw-swipe",["slash_right"],P,porc,["slash_right"]),
 ("pounce",["bash_left"],W,wuff,["bash_left"]),
 ("short-strike",["bash_right"],W,wuff,["bash_right"]),
 ("crouch",["block_begin","block","block_end"],W,wuff,["block_begin","block","block_end"]),
 ("hurt",["stun_begin","stun","stun_end"],W,wuff,["stun_begin","stun","stun_end"]),
 ("fall",["ko_begin","ko"],W,wuff,["ko_begin","ko"]),
 ("recover",["ko_end"],W,wuff,["ko_end"])]
jobs=[];bound_paths=[]
# Native bounds from every sampled pose. A single camera per motion,
# identical for new capuchin and native donor.
for label,ma,don,scene,da in motions:
    mf=seq(M,ma);df=seq(don,da);assert len(mf)==len(df),(label,len(mf),len(df))
    fi=sorted(set(sample(mf)+mf[::3]+[mf[-1]]+[f for f in mf if M.frames[f].events&8]))
    for which,sc,fs in [("m",monkey,fi),("d",scene,sample(df))]:
        bp=out/(label+"-"+which+"-bounds.txt");bound_paths.append(bp)
        jobs+=list(sc)+["forget"]
        for f in fs: jobs += [native.frame_order((f,1,1,0,0)),"measure"]
        jobs+=["bounds "+str(bp)]
# Exact previous V1 visual vs stand after new rig.
for name,sc,f in [("old",old,0),("new",monkey,0)]:
    bp=out/("rest-"+name+"-bounds.txt");bound_paths.append(bp)
    jobs+=pose(sc,f)+["measure","bounds "+str(bp)]
native.run(program,archive,jobs,(448,448))
def read_bounds(p):return [[float(x)for x in l.split()]for l in p.read_text().splitlines()]
font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",19)
small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",14)
render=[];tasks=[]
for label,ma,don,sc,da in motions:
    mf=seq(M,ma);df=seq(don,da)
    fi=sorted(set(sample(mf)+mf[::3]+[mf[-1]]+[f for f in mf if M.frames[f].events&8]))
    bb=[read_bounds(out/(label+"-"+x+"-bounds.txt"))for x in ("m","d")]
    pts=["point {} {} {}".format(*p)for b in bb for p in preview.corners([b])]
    for which,scene,fs in [("m",monkey,fi),("d",sc,sample(df))]:
        render+=scene+["forget",*pts,"aim 45 17 1.04"]
        for f in fs:
            p=out/(label+"-"+which+"-"+str(f));render += [native.frame_order((f,1,1,0,0)),"shot "+str(p)]
        tasks.append((label,which,fs))
# Stand/bind comparison in common camera for geometry preservation.
bb=[read_bounds(out/("rest-"+s+"-bounds.txt"))for s in ("old","new")];pts=["point {} {} {}".format(*p)for b in bb for p in preview.corners([b])]
for name,sc in [("old",old),("new",monkey)]:
    render+=pose(sc,0)+["forget",*pts,"aim 35 26 1.05","shot "+str(out/("rest-"+name))]
native.run(program,archive,render,(448,448),timeout=900)
pics={}
for label,which,fs in tasks:
    for f in fs:
        p=out/(label+"-"+which+"-"+str(f));pics[label,which,f]=native.picture(p)
for label,ma,don,sc,da in motions:
    mf=seq(M,ma);df=seq(don,da);ms=sample(mf);ds=sample(df);WID=448*len(ms)
    sheet=Image.new("RGB",(WID,960),(61,69,81));d=ImageDraw.Draw(sheet)
    d.text((12,5),f"CAPUCHIN - {label.upper()}   /  native retargeted poses",font=font,fill=(252,244,218))
    d.text((12,485),("WUFF"if don is W else "PORC")+" - original motion",font=font,fill=(250,250,250))
    for row,(which,fs) in enumerate([("m",ms),("d",ds)]):
        for i,f in enumerate(fs):
            im=pics[label,which,f];y=29+480*row;x=i*448
            sheet.paste(im,(x,y),im);d.text((x+12,y+448),f"Frame {f}",font=small,fill=(244,244,244))
    sheet.save(out/(label+"-native-comparison.png"))
    # Every third exact game pose with a stable camera; silent animation.
    fi=sorted(set(mf[::3]+[mf[-1]]+[f for f in mf if M.frames[f].events&8]))
    gif=[]
    for f in fi:
        im=Image.new("RGB",(448,448),(64,71,83))
        p=pics[label,"m",f];im.paste(p,(0,0),p);gif.append(im)
    durations=[max(34,round((fi[i+1]-f)*1000/60))if i<len(fi)-1 else (650 if label=="fall" else 90)for i,f in enumerate(fi)]
    gif[0].save(out/(label+".gif"),save_all=True,append_images=gif[1:],duration=durations,loop=0,optimize=True,disposal=2)
    if label=="walk":
        gif[0].save(out/"run-faster-native-cycle.gif",save_all=True,append_images=gif[1:],duration=[max(30,round(x*.67))for x in durations],loop=0,optimize=True,disposal=2)
rest=Image.new("RGB",(896,482),(64,71,83));d=ImageDraw.Draw(rest)
for i,name in enumerate(("old","new")):
    img=native.picture(out/("rest-"+name));rest.paste(img,(448*i,0),img)
    d.text((448*i+10,452),"APPROVED V1"if i==0 else "RETARGETED RIG - bind pose",font=small,fill=(250,250,250))
rest.save(out/"approved-skin-rest-comparison.png")
for p in bound_paths:p.unlink()
print("Native animation contact sheets and silent GIFs saved.")
