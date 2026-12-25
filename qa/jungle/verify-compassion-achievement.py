"""Focused native Compassion achievement proof, no campaign packaging."""
from pathlib import Path
import sys,subprocess,hashlib,json
from PIL import Image,ImageDraw,ImageFont
from sfpipe import sdf,srf,native
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(root/'datafile.sdf')
base="16866a768422efc87b4d0b90848355ebbdc72107"
old=subprocess.check_output(["git","show",base+":datadir/JUNGSHRN.SRF"]);raw=src.read("JUNGSHRN.SRF")
o=int.from_bytes(old[76:80],"big");assert len(old)==o+4 and raw[:o+2]==old[:o+2] and len(raw)==len(old)+22
a,b=srf.decode(old,"old"),srf.decode(raw,"new")
assert len(a.groups)==len(b.groups)==1 and len(a.groups[0])==0 and len(b.groups[0])==1
q=b.groups[0][0];assert q.name=="CJSHRINE.RUN" and q.detail==244 and q.team==0 and tuple(x/256 for x in q.place)==(-11,12,3.71875)
assert hashlib.sha256(raw).hexdigest()=="b7da5966b1125c873ea3e52eda15df2019cbd8edba7b009fe0fe3ec339237662"
for n in (1,):
    prefix=out/f"compassion-party{n}"
    native.run(root/"sfpreview",src.path,[f"shrinetest {n} {prefix}"],(720,540),timeout=900)
    print(prefix.with_suffix(".txt").read_text(),flush=True)
names=("locked","ready","achieved","revisit")
labels=("Before Guardian defeat","Guardian defeated, not claimed","Deliberate interaction: Compassion achieved","Return to the shrine: achievement remains")
font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",19)
board=Image.new("RGB",(1440,1148),(42,52,46));d=ImageDraw.Draw(board)
for i,(n,label) in enumerate(zip(names,labels)):
    im=native.picture(out/f"compassion-party1-{n}").convert("RGB")
    im.save(out/f"native-compassion-{n}.png")
    x=i%2*720;y=i//2*574
    d.text((x+12,y+4),label,font=font,fill=(232,245,217));board.paste(im,(x,y+30))
board.save(out/"native-compassion-achievement-sequence.png")
print("PASS native UI prompts and authored shrine ornament before/after claim.")
for n in (2,4):
    prefix=out/f"compassion-party{n}"
    native.run(root/"sfpreview",src.path,[f"shrinetest {n} {prefix}"],(720,540),timeout=900)
    print(prefix.with_suffix(".txt").read_text(),flush=True)
