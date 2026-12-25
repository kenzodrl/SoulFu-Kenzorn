#!/usr/bin/env python3
"""Actual native gameplay-style visual staging, not an AI/combat test."""
from pathlib import Path
import sys,json,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from sfpipe import ddd,sdf,native,preview
program,archive,out=sys.argv[1:];out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
source=sdf.open_source(archive);m=ddd.decode(source.read("JGTATU.DDD"),"armadillo")
report=json.loads((out/"armadillo-roll-report.json").read_text());dist=np.r_[0,np.cumsum(report["rolling_step_distances"])]
font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",17)
small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",15)
def frames(a):return preview.clip_frames(m,a)
def scene():return ["clear","slot 0 JGTATU JGTATUT JGTATUT - - 16777215"]
def sample(seq):return sorted(set(list(seq[::2])+[seq[-1]]))
def gif(images,path,duration):
    # The room background and camera are fixed; delta frames keep proof compact.
    palette=images[0].convert("RGB").quantize(colors=256)
    p=[x.convert("RGB").quantize(palette=palette,dither=Image.Dither.NONE)for x in images]
    p[0].save(path,save_all=True,append_images=p[1:],duration=duration,loop=0,optimize=True,disposal=1)
# In-place native view of the uninterrupted fold->walk->open sequence.
curl=frames("special_0");walk=frames("walk");release=frames("special_1");attack=frames("bash_left");stand=frames("stand")[0]
seq=[(f,"CURL UP")for f in sample(curl)]+[(f,"ROLLING LOCOMOTION")for f in sample(walk)]+[(walk[0],"ROLLING LOCOMOTION")]+[(f,"OPEN")for f in sample(release)]
seq += [(stand,"STAND")]
orders=scene()+["forget"]
for f,_ in seq:orders += [native.frame_order((f,1,1,0,0)),"measure"]
bounds=out/"locomotion-bounds.txt";orders+=["bounds "+str(bounds)]
native.run(program,archive,orders,(448,448))
pts=["point {} {} {}".format(*p)for p in preview.corners([[[float(x)for x in l.split()]for l in bounds.read_text().splitlines()]])]
orders=[];shots=[]
for name,yaw,pitch in [("side",90,10),("3-4",35,25)]:
    orders+=scene()+["forget",*pts,f"aim {yaw} {pitch} 1.02"]
    for i,(f,label) in enumerate(seq):
        p=out/f"loc-{name}-{i}";orders += [native.frame_order((f,1,1,0,0)),"shot "+str(p)];shots.append((name,i,p))
native.run(program,archive,orders,(448,420))
pics={(tag,i):native.picture(p)for tag,i,p in shots}
for name in ("side","3-4"):
    ims=[]
    for i,(f,label) in enumerate(seq):
        im=Image.new("RGB",(448,455),(62,70,82));p=pics[name,i];im.paste(p,(0,28),p);ImageDraw.Draw(im).text((8,5),label,font=font,fill="white");ims.append(im)
    gif(ims,out/f"rolling-locomotion-{name}.gif",[50]*(len(ims)-1)+[400])
    # Folded shell from 4 quarter turns, without camera orbit.
    idx=[len(sample(curl))+i for i in (0,4,9,13)]
    board=Image.new("RGB",(448*4,455),(62,70,82))
    for j,i in enumerate(idx):board.paste(ims[i],(j*448,0))
    board.save(out/f"rolling-locomotion-{name}-poses.png")
# Staging on real native CELLR006 flat stone floor, native Soldier static.
# One true turn of circumference 7.73; the scripted proof travels the
# integrated support radius each frame and performs a gentle heading bend.
end=1.55
def path(s):
    u=float(s/dist[-1]);x=-1.75*(1-u)**2;y=end-dist[-1]*(1-u);yaw=math.degrees(math.atan2(3.5*(1-u),dist[-1]))
    return x,y,yaw
timeline=[]
def add(f,p,label,ms=50):timeline.append((f,*p,label,ms))
p0=path(0);p1=path(dist[-1])
add(stand,p0,"IDLE",275)
for f in sample(curl):add(f,p0,"CURL UP")
for k in range(0,36,2):add(walk[k],path(dist[k]),"ROLL TOWARD PLAYER")
add(walk[0],p1,"ROLL TOWARD PLAYER")
for f in sample(release):add(f,p1,"OPEN / PREPARE")
add(stand,p1,"READY",240)
for f in sample(attack):
    t=attack.index(f)
    # The already approved attack is held intact. Only harness world
    # path moves during the impact then recoils, no actual hit or damage.
    advance=1.65*math.sin(math.pi*min(1.,max(0.,(t-11)/23.))) if 11<=t<=34 else 0.
    add(f,(0,end+advance,0),"ATTACK: SHORT ROLL")
add(stand,p1,"RECOVER",650)
hero=ddd.decode(source.read("PLAYER.DDD"),"soldier");hero_st=next(i for i,f in enumerate(hero.frames)if f.action==1)
# Real native floor and model placement; no player input or gameplay.
orders=["room CELLR006 WALLSET0 0 0 1 0 1 1 all","roommodel 1","clear","byte 78 2","byte 204 0","setup CPLAYER",native.frame_order((hero_st,0,0,0,0)),"place 0 5 0 180","saveactor"]+scene()
views={"3-4":"eye 12 -12 16 0 -0.3 0","top":"eye 0 -0.65 19 0 -0.3 0","close":"eye 8 -4 10 0 2.8 0"}
shots=[]
for tag,eye in views.items():
    orders += [eye]
    indices=range(len(timeline)) if tag!="close" else [i for i,t in enumerate(timeline)if t[-2] in ("OPEN / PREPARE","READY","ATTACK: SHORT ROLL","RECOVER")]
    for i in indices:
        f,x,y,yaw,label,ms=timeline[i];p=out/f"scene-{tag}-{i}"
        orders += [native.frame_order((f,1,1,0,0)),f"place {x} {y} 0 {yaw}","view "+str(p)];shots.append((tag,i,p))
native.run(program,archive,orders,(576,432),timeout=1200)
for tag in views:
    ims=[];delays=[];phase={}
    for a,i,p in shots:
        if a!=tag:continue
        f,x,y,yaw,label,ms=timeline[i];im=Image.new("RGB",(576,464),(32,41,43));pic=native.picture(p);im.paste(pic,(0,32));d=ImageDraw.Draw(im);d.text((9,5),label,font=font,fill="white");d.text((390,6),"NATIVE VISUAL PROOF",font=small,fill=(224,224,224));ims.append(im);delays.append(ms)
        if label not in phase:phase[label]=len(ims)-1
        if label=="ROLL TOWARD PLAYER" and i%6==0:phase["ROLL DETAIL"]=len(ims)-1
        if label=="ATTACK: SHORT ROLL" and attack.index(f)==22:phase["ATTACK CONTACT"]=len(ims)-1
    gif(ims,out/f"approach-player-{tag}.gif",delays)
    names=[k for k in ("CURL UP","ROLL DETAIL","OPEN / PREPARE","ATTACK CONTACT","RECOVER")if k in phase]
    board=Image.new("RGB",(576*len(names),464),(32,41,43))
    for i,n in enumerate(names):board.paste(ims[phase[n]],(576*i,0))
    board.save(out/f"approach-player-{tag}-poses.png")
(out/"armadillo-approach-proof.json").write_text(json.dumps({"room":"CELLR006","floor":"native flat z=0","hero":"CPLAYER native Soldier","trajectory":"controlled visual staging; not AI or damage","roll_distance":float(dist[-1]),"frame_count":len(timeline),"attack_existing":True},indent=2))
print("Native armadillo rolling approach and short attack visual proof finished.")
