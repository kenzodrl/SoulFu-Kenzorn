"""Native proof of the unchanged PTRAP render, with no local-player simulation.
trapreveal sets only alpha endpoints from the real PTRAP.Event script, then
renders the existing live particles with the game's own renderer.
"""
import os,sys,json
from pathlib import Path
from PIL import Image,ImageChops
import numpy as np
from sfpipe import native
archive=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
preview=os.environ["SFPIPE_PREVIEW"]
def view(name):return f"view {out/name}"
def state(name):return f"state {out/(name+'.state')}"
commands=["room LOWERBS0 WALLSET0 0 0 17 0 5 5 all","tick 1",state("native"),"eye 5 -12 24 1.355 -26.129 1","trapreveal 0",state("hidden"),view("hidden"),"trapreveal 1",state("revealed"),view("revealed"),"eye 12 -19 18 1.355 -26.129 1",view("revealed-close"),"trapreveal 0",state("hidden-again"),view("hidden-close")]
native.run(preview,archive,commands,size=(1000,750))
for name in ("hidden","revealed","hidden-close","revealed-close"):
 native.picture(out/name).save(out/(name+".png"))
def records(name):
 lines=(out/(name+".state")).read_text().splitlines()
 traps=[l.split() for l in lines if l.startswith("trap PTRAP ")]
 # Native state: trap PTRAP at x y z subtype type team team alpha alpha
 assert traps,(name,"no trap particles spawned")
 return traps
a,b,c,d=(records(n) for n in ("native","hidden","revealed","hidden-again"))
assert any(int(t[7])==1 and int(t[9])==1 for t in a),a
assert all(int(t[-1])==0 for t in a+b+d),(a,b,d)
assert all(int(t[-1])==50 for t in c),c
assert [t[:-1] for t in a]==[t[:-1] for t in b]==[t[:-1] for t in c]==[t[:-1] for t in d]
im1=np.asarray(Image.open(out/"hidden.png").convert("RGB"),np.int32);im2=np.asarray(Image.open(out/"revealed.png").convert("RGB"),np.int32)
delta=np.abs(im2-im1);changed=np.any(delta>1,axis=-1)
assert changed.sum()>60,"native trap visibility did not produce visible pixels"
assert (im2[:,:,0]-im1[:,:,0]>2).sum()>30,"expected native red particle contribution"
summary={"room":"LOWERBS0","arrows":[t for t in c if int(t[7])==1],"traps":len(c),"pixels_changed":int(changed.sum()),"max_delta":int(delta.max()),"proof":"Native same live trap positions, subtype/team unchanged, alpha 0/50 only."}
(out/"proof.json").write_text(json.dumps(summary,indent=2))
print(json.dumps(summary))
