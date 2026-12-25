"""Native prototype only: actual forest terrain, real actor and particle loop.
The test fixture does not write a room or a save. GIFs are silent motor frames.
"""
from pathlib import Path
import sys,subprocess,hashlib
from PIL import Image,ImageDraw,ImageFont
from sfpipe import native,sdf,ddd
out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=True)
archive=str(Path(sys.argv[2]).resolve());program=str(Path(sys.argv[3]).resolve())
base="e1c6526bfdc6d9aa1fdc74de90302680849d2b26"
approved="d0811e24d4a87af9b59704c8adb8a1a20f335b39"
subprocess.run(["git","diff","--exit-code",base,"HEAD","--","datadir/*.SRF","datadir/MAPGEN.SRC","datadir/PPSNBALL.SRC","datadir/PDUST.SRC","datadir/STANDARD.SRC","datadir/CELTRAP.SRC","source/"],check=True)
src=sdf.open_source(archive)
for name in ("JGFROG.DDD","JGFROGT.JPG"):
    raw=src.read(name)
    assert raw==subprocess.check_output(["git","show",f"{approved}:datadir/{name}"])
    print(name,hashlib.sha256(raw).hexdigest())
frog=ddd.decode(src.read("JGFROG.DDD"));ddd.check(frog)
magic=[f for f in frog.frames if f.action==ddd.action_number("magic")]
assert len(magic)==32 and [i for i,f in enumerate(magic)if f.events&8]==[18]
room="room JUNGLE00 WALLSET0 0 0 17 4 1 3 all"
native.run(program,archive,[room,f"frogspittest {out}/native-frog-spit-tests.txt"],(480,360))
print((out/"native-frog-spit-tests.txt").read_text())
orders=[];ticks=list(range(0,67,3))
for tag,mode in (("hit",0),("miss",2)):
    orders +=[room,f"frogspitinit {mode}"]
    for t in ticks:
        stem=out/f"frog-spit-{tag}-{t:03}"
        if t:orders +=["frogspitstep 3"]
        orders +=[f"frogspitstate {stem}.txt",f"frogspitview {stem}"]
native.run(program,archive,orders,(720,540),timeout=900)
font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",20)
small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",16)
for tag,mode in (("hit",0),("miss",2)):
    images=[];status=[]
    for t in ticks:
        stem=out/f"frog-spit-{tag}-{t:03}"
        im=native.picture(stem).convert("RGB")
        row=Path(str(stem)+".txt").read_text().split()
        tm,action,frame,cool,shots,first,live,hp,poison=map(int,row[:9])
        xy=list(map(float,row[9:]))
        assert tm==t
        if live:label="SPIT IN FLIGHT"
        elif shots and hp<50:label="HIT | POISON ACTIVE" if poison else "HIT"
        elif shots and tag=="miss":label="MISS | NO POISON"
        else:label="VISIBLE ANTICIPATION"
        whole=Image.new("RGB",(720,606),(50,62,54));whole.paste(im,(0,34))
        d=ImageDraw.Draw(whole)
        d.text((10,5),f"POISON FROG | {label}",font=font,fill=(236,245,218))
        d.text((10,581),f"Native tick {t:02}   Hero HP {hp}/50   Poison {poison}   Live projectiles {live}",font=small,fill=(223,232,220))
        images.append(whole);status.append((t,shots,first,live,hp,poison,xy))
    assert any(x[3] for x in status),"projectile not captured"
    if tag=="hit":assert any(x[4]<50 and x[5]>0 for x in status)
    else:assert status[-1][4]==50 and status[-1][5]==0 and status[-1][6][1]>2
    images[0].save(out/f"native-frog-spit-{tag}.gif",save_all=True,append_images=images[1:],duration=[50]*(len(images)-1)+[800],loop=0,optimize=True,disposal=2)
    pick=[0,12,18,24,30,42]
    board=Image.new("RGB",(720*3,606*2),(50,62,54))
    for i,t in enumerate(pick):
        j=ticks.index(t);board.paste(images[j],((i%3)*720,(i//3)*606))
    board.save(out/f"native-frog-spit-{tag}-phases.png")
print("PASS real actor, original approved DDD, native poison projectile and real-time scenes in JUNGLE00.")
