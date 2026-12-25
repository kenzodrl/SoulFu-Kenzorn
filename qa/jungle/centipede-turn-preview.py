#!/usr/bin/env python3
"""Room-floor native capture. Cameras fixed for full movement; not orbit.
Both movements are controlled trajectories rather than gameplay behavior.
"""
from pathlib import Path
import sys,json
from PIL import Image,ImageDraw,ImageFont
from sfpipe import ddd,sdf,native,preview
program,archive,out=sys.argv[1:];out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(archive)
font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",17)
small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",14)
views={"top":"eye 4 -0.4 21 4 -1 0","3-4":"eye 15 -15 19 4 -1 0"}
# CAVES000 is an existing native cavern room; its central floor slot
# is a flat z=0 plane. No map data or actual actor script is altered.
orders=["room CAVES000 WALLSET0 0 0 1 0 3 0 all","roommodel 1"]
tasks=[]
for deg,short in [(90,"90"),(180,"18")]:
    for tag,eye in views.items():
        for mode in ["R","C"]:
            name="JCT"+short+mode;m=ddd.decode(src.read(name+".DDD"),name);fs=preview.clip_frames(m,"walk")
            orders+=["clear","slot 0 "+name+" JGCENTT JGCENTT - - 16777215",eye]
            for i,f in enumerate(fs):
                stem=out/f"{deg}-{tag}-{mode}-{i}";orders += [native.frame_order((f,1,1,0,0)),"view "+str(stem)];tasks.append((deg,tag,mode,i,stem))
native.run(program,archive,orders,(432,336),timeout=1200)
pics={(d,t,m,i):native.picture(p)for d,t,m,i,p in tasks}
for deg,short in [(90,"90"),(180,"18")]:
    n=len(preview.clip_frames(ddd.decode(src.read("JCT"+short+"C.DDD"),"turn"),"walk"))
    for tag in views:
        images=[];one=[]
        for i in range(n):
            im=Image.new("RGB",(864,374),(31,40,42));d=ImageDraw.Draw(im)
            for k,(mode,label)in enumerate([("R","NORMAL / RIGID HEADING"),("C","HEAD-LED SEGMENTED CURVE")]):
                p=pics[deg,tag,mode,i].convert("RGB");im.paste(p,(k*432,32));d.text((k*432+10,7),label,font=font,fill="white")
            d.text((9,356),f"{deg}° controlled native path | fixed camera | frame {i+1}/{n}",font=small,fill="white")
            images.append(im);p=pics[deg,tag,"C",i].convert("RGB");one.append(p)
        durations=[100]*(n-1)+[650]
        # Fixed global palette and delta frames retain the static native background
        # without repeatedly encoding the entire cave floor.
        def savegif(seq,path):
            palette=seq[0].quantize(colors=256)
            qq=[x.quantize(palette=palette,dither=Image.Dither.NONE)for x in seq]
            qq[0].save(path,save_all=True,append_images=qq[1:],duration=durations,loop=0,optimize=True,disposal=1)
        savegif(images,out/f"turn-{deg}-{tag}-comparison.gif")
        savegif(one,out/f"turn-{deg}-{tag}-segmented.gif")
        # Choose phase samples, include middle of curve and exit.
        sheet=Image.new("RGB",(864,374*3),(31,40,42))
        for j,t in enumerate([round((n-1)*.27),round((n-1)*.50),round((n-1)*.73)]):sheet.paste(images[t],(0,j*374))
        sheet.save(out/f"turn-{deg}-{tag}-comparison.png")
print("Native room trajectory comparison complete.")
