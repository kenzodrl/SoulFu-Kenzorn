"""Focused native proof after ordinary room physics ticks, no runtime changes."""
from pathlib import Path
import json,math,os,sys
import numpy as np
from sfpipe import native,room_preview,sdf
root=Path(sys.argv[1]).resolve();root.mkdir(exist_ok=True,parents=True)
source=sdf.open_source(Path(sys.argv[2]));program=os.environ["SFPIPE_PREVIEW"]
M=json.loads(Path("qa/town/jungle-region-manifest.json").read_text())
cases={"JUNGLE00":"CELBARR.RUN","JUNGLE03":"CELCLAY.RUN","ELFTWN0":"CELCLAY.RUN"}
mins={"CELCRATE.RUN":.09,"CELBARR.RUN":.10995,"CELCLAY.RUN":.09,"CELURN.RUN":.07995}
orig={"CELCRATE.RUN":.13335,"CELBARR.RUN":.236,"CELCLAY.RUN":.13335,"CELURN.RUN":.236}
report=[]
for stem,name in cases.items():
 s=next(x for x in M["rooms"]if x["stem"]==stem);o=next(q for q in s["props"]if q["name"]==name)
 x,y,z=o["pos"];folder=root/stem;folder.mkdir(exist_ok=True);p=folder/(stem+"-settled")
 first=room_preview.orders(source,stem+".SRF",p,{},ticks=0)[0]
 L=math.hypot(x,y) or 1;ux,uy=-x/L,-y/L
 camera=(x+ux*12-uy*3,y+uy*12+ux*3,z+8.8,x,y,z+1.3)
 low=(x+ux*7-uy*3,y+uy*7+ux*3,z+3.3,x,y,z+.8)
 orders=[first,f"heights {p}.map"]
 for tick,step in [(0,0),(18,18),(96,78),(180,84)]:
  if step:orders.append(f"tick {step}")
  orders += [f"state {p}-{tick}.state","eye "+" ".join(f"{v:.3f}" for v in camera),f"view {p}-{tick}"]
  if tick in (18,96,180):orders += ["eye "+" ".join(f"{v:.3f}" for v in low),f"view {p}-{tick}-low"]
 native.run(program,source.path,orders,(1024,768))
 hm=np.fromfile(p.with_suffix(".map"),'<i2').reshape(1024,1024);p.with_suffix(".map").unlink()
 def floor(x,y):
  ix=int((x+.125)*4+512)&1023;iy=int((y+.125)*4+512)&1023
  return float(hm[iy,ix])*.00244140625
 ident=None;data=[]
 for tick in (0,18,96,180):
  chars=[]
  for line in Path(f"{p}-{tick}.state").read_text().splitlines():
   q=line.split()
   if q[:1]==["character"] and q[1]+".RUN"==name:chars.append((int(q[-1]),tuple(float(v)for v in q[3:6])))
  if ident is None:ident=min(chars,key=lambda q:math.dist(q[1][:2],o["pos"][:2]))[0]
  at=next(q[1]for q in chars if q[0]==ident);h=floor(*at[:2]);gap=at[2]-h;data.append(dict(ticks=tick,position=at,native_floor=h,actor_floor_gap=gap,bottom_estimate=gap+mins[name]))
  print(stem,name,tick,"native actor-ground",round(gap,4),"model bottom estimate",round(gap+mins[name],4),flush=True)
 for path in folder.glob("*.raw"):native.picture(path.with_suffix("")).convert("RGB").save(path.with_suffix(".png"))
 report.append(dict(room=stem,actor=name,placement=o["pos"],original_model_bottom_Z=orig[name],new_model_bottom_Z=mins[name],samples=data))
(root/"grounding-proof.json").write_text(json.dumps(report,indent=2))
