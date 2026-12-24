"""Native heightmaps for the whole forest; verify physical prop footprint samples."""
from pathlib import Path
import math,json,os,sys
import numpy as np
from sfpipe import native,room_preview,sdf
root=Path(sys.argv[1]).resolve();root.mkdir(exist_ok=True,parents=True);source=sdf.open_source(Path(sys.argv[2]));program=os.environ["SFPIPE_PREVIEW"];M=json.loads(Path("qa/town/jungle-region-manifest.json").read_text())
orders=[]
for s in M["rooms"]:
    stem=s["stem"];p=root/stem;qu=room_preview.orders(source,stem+".SRF",p,{},ticks=0)[0].split();qu[5]="13" if stem=="JUNGLE05" else "7"
    orders+=[" ".join(qu),f"heights {p}.map",f"state {p}-0.state","tick 96",f"state {p}-96.state"]
native.run(program,source.path,orders,(64,48),timeout=900)
report=[]
for s in M["rooms"]:
    stem=s["stem"];hm=np.fromfile(root/(stem+".map"),'<i2').reshape(1024,1024)
    def floor(x,y):return float(hm[int((y+.125)*4+512)&1023,int((x+.125)*4+512)&1023])*.00244140625
    def chars(t):
        ret=[]
        for line in (root/f"{stem}-{t}.state").read_text().splitlines():
            w=line.split()
            if w[:1]==["character"] and w[1].startswith("CEL"):ret.append((w[1]+".RUN",int(w[-1]),tuple(float(v)for v in w[3:6])))
        return ret
    start,end=chars(0),chars(96)
    for i,o in enumerate(s["props"]):
        x,y,z=o["pos"];r=1.75 if o["name"] in ("CELCRATE.RUN","CELCLAY.RUN")else 1.6
        center=floor(x,y)
        # Native collision samples a circumference at the actor boxsize; a dense
        # disk plus margin makes the placement robust to the quarter-unit raster.
        samples=[floor(x+dx/4,y+dy/4)for dx in range(-9,10)for dy in range(-9,10)if math.hypot(dx/4,dy/4)<=r+.23]
        high=max(samples);low=min(samples);c=next((a for a in start if a[0]==o["name"]and math.dist(a[2][:2],o["pos"][:2])<.20),None);b=next((a for a in end if c and a[1]==c[1] and a[0]==c[0]),None)
        report.append(dict(stem=stem,index=i,name=o["name"],position=o["pos"],native_center=center,disk_high=high,disk_low=low,disk_rise=high-center,disk_span=high-low,initial=c[2]if c else None,settled=b[2]if b else None,settled_gap=b[2][2]-floor(*b[2][:2])if b else None))
(root/"support.json").write_text(json.dumps(report,indent=2))
for a in report:
    if a["disk_rise"]>.20 or a["settled_gap"]is not None and a["settled_gap"]>.20:print(a["stem"],a["index"],a["name"],"native disk rise",round(a["disk_rise"],3),"settled gap",a["settled_gap"],flush=True)
print(len(report),"actual authored props sampled across native collision footprints")
