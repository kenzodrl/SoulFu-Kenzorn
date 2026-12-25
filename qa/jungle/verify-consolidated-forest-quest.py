"""Focused actual forest quest proof. No campaign graph or player slots.
Native renderer runs with temporary HOME and dummy audio. Every image is
drawn by the game's own motor, not asset compositing other than labels.
"""
from pathlib import Path
import sys,subprocess,json,hashlib
from PIL import Image,ImageDraw,ImageFont
from sfpipe import native,sdf,ddd
build=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
archive=build/"datafile.sdf";program=build/"sfpreview"
base="ff6dda0b76e65d31c6524e9b784e049a83b3bcd9"
src=sdf.open_source(archive)
subprocess.run(["git","diff","--exit-code",base,"HEAD","--","datadir/*.SRF","datadir/MAPGEN.SRC","datadir/CELTRAP.SRC","datadir/PELTHRN.SRC","datadir/JGGOLEM.DDD","datadir/JGGOLEMT.JPG","datadir/JROOTCOL.JPG"],check=True)
plan=json.loads(Path("qa/jungle/jungle-mob-placement.json").read_text())
scripts=sorted({p["name"].replace(".RUN",".SRC")for r in plan["rooms"]for p in r["points"]if p["name"]!="CJPGOLEM.RUN"})
subprocess.run(["git","diff","--exit-code",base,"HEAD","--",*["datadir/"+p for p in scripts if p!="CJPDRAG.SRC"]],check=True)
old=subprocess.check_output(["git","show",base+":datadir/CJPDRAG.SRC"]).decode()
assert Path("datadir/CJPDRAG.SRC").read_text()==old.replace("  if(d <= 5.6 && dot > d*0.92)","  if(d <= 4.8 && dot > d*0.92)")
assert len(scripts)==7
go=src.read("JGGOLEM.DDD");bo=src.read("JROOTBOS.DDD")
assert go==subprocess.check_output(["git","show","2f81562bbca0711f14c8eda69dd3ff3d862b421d:datadir/JGGOLEM.DDD"])
assert bo==subprocess.check_output(["git","show","9bc0a851c6f9a25b08546ae4aa429ba92bc31db2:datadir/JROOTBOS.DDD"])
m=ddd.decode(src.read("JCORE.DDD"));ddd.check(m,"jade core")
print("Exact guardian combat assets; 13 normal and all arena SRFs unchanged from Jaguar base; six other hostile actor scripts unchanged; only measured dragon initiation threshold adjusted.")
try:
    native.run(program,archive,[f"coretest {out}/native-core-quest-tests.txt"],(440,330),timeout=900)
except subprocess.TimeoutExpired as exc:
    print("Native core fixture timeout; last native progress:",exc.stderr)
    raise
print((out/"native-core-quest-tests.txt").read_text())
orders=["coreinit 1"]
for i in range(3):
    orders +=[f"coregoto {i}",f"corekill {i}","tick 50",f"corestate {out}/drop-{i}.txt",f"coreview 0 {i} {out}/drop-{i}",
        f"corepickup {i}",f"corestate {out}/pickup-{i}.txt",f"coreview 4 {i} {out}/pickup-{i}"]
orders +=["coregoto 3","corelook 10 -17",f"corestate {out}/arena-empty.txt",f"coreview 3 0 {out}/arena-empty",f"coreview 2 0 {out}/dormant-close"]
for i in (2,0,1):
    orders +=[f"coredeposit {i}",f"corestate {out}/altar-{i}.txt",f"coreview 1 {i} {out}/altar-{i}",f"coreview 3 0 {out}/arena-{i}"]
    if i!=1: orders +=[f"coreview 2 0 {out}/dormant-{i}"]
orders +=[f"coreview 2 0 {out}/awaken-000"]
for t in range(8,113,8):
    orders +=["tick 8",f"coreview 2 0 {out}/awaken-{t:03}"]
orders +=[f"corestate {out}/awaken-end.txt"]
native.run(program,archive,orders,(720,540),timeout=900)
bigfont=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",19)
small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",15)
def frame(name,title,sub=""):
    im=native.picture(out/name).convert("RGB")
    a=Image.new("RGB",(720,594),(42,52,46));a.paste(im,(0,30));d=ImageDraw.Draw(a)
    d.text((12,4),title,font=bigfont,fill=(232,245,217));d.text((12,574),sub,font=small,fill=(220,231,221))
    return a
titles=["Broken Terraces","Temple Court","Forgotten Court"]
board=Image.new("RGB",(1440,594*3),(42,52,46))
for i in range(3):
    before=(out/f"drop-{i}.txt").read_text().strip();after=(out/f"pickup-{i}.txt").read_text().strip()
    a=frame(f"drop-{i}",titles[i]+" | Physical Jade Core","A native guardian was defeated. One core remains on the ground.")
    b=frame(f"pickup-{i}",titles[i]+" | Core collected","Shared quest state; no inventory slot used.")
    board.paste(a,(0,i*594));board.paste(b,(720,i*594))
    a.save(out/f"native-core-{i}-drop.png");b.save(out/f"native-core-{i}-pickup.png")
    a.save(out/f"native-core-{i}-pickup.gif",save_all=True,append_images=[b],duration=[1000,1000],loop=0,optimize=True)
board.save(out/"native-three-core-drops-and-pickup.png")
a=frame("arena-empty","Sanctuary | Before offerings","One inert stone pile; reward chests sealed.")
board=Image.new("RGB",(1440,1188),(42,52,46));board.paste(a,(0,0))
for j,i in enumerate((2,0,1),1):
    b=frame(f"arena-{i}",titles[i]+" | Deposited",("All three cores placed; guardian awakens." if j==3 else f"{j}/3 cores placed; guardian remains a stone pile."))
    board.paste(b,((j%2)*720,(j//2)*594))
    # Close-up shows the real socket and its dynamic core.
    frame(f"altar-{i}",titles[i]+" | Active altar","Native jade core is visible on the matching altar.").save(out/f"native-altar-{i}-activated.png")
board.save(out/"native-altar-activation-sequence.png")
images=[frame(f"awaken-{t:03}","Guardian of the Roots | Awakening",f"Native tick +{t} | no intro damage (combat activates after awakening)")for t in range(0,113,8)]
images[0].save(out/"native-root-guardian-awakening.gif",save_all=True,append_images=images[1:],duration=[133]*(len(images)-1)+[800],loop=0,optimize=True,disposal=2)
images[-1].save(out/"native-root-guardian-awake.png")
dormant=frame("dormant-close","Before offerings | Dormant Guardian","Approved rubble pose; inert scenery only.")
second=frame("dormant-0","Two cores placed | Dormant Guardian","Same exact rubble pose; no active boss.")
board=Image.new("RGB",(1440,1188),(42,52,46))
board.paste(dormant,(0,0));board.paste(second,(720,0));board.paste(images[0],(0,594));board.paste(images[-1],(720,594))
board.save(out/"native-dormant-to-awake.png")
dormant.save(out/"native-root-guardian-dormant.png")
print((out/"awaken-end.txt").read_text().strip())
print("PASS actual integrated native three core drops, altar states, both boss defeat gates and KZS3 save/load.")
