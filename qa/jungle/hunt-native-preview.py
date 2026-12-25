#!/usr/bin/env python3
"""Native actor simulation, not a fake damage simulator.
Uses disposable sfpreview hunt fixture with actual room/object VM updates."""
from pathlib import Path
import sys,json,re
from PIL import Image,ImageDraw
from sfpipe import native
program,archive,out=sys.argv[1:];out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
errors=[]
for name in ("CJPJAG","CJPMONK","CJPTATU"):
    for players,mode in [(1,"hit"),(2,"hit"),(4,"hit"),(1,"neutral"),(1,"dodge"),(1,"interrupt"),(1,"capture")]:
        stem=out/f"{name}-{players}-{mode}"
        try:native.run(program,archive,["room JUNGLE00 WALLSET0 0 0 1 4 3 2 all",f"hunt {name} {players} {mode} {stem}"],(512,400),timeout=180)
        except Exception as e:errors.append([name,players,mode,str(e)]);print(errors[-1],flush=True)
try:native.run(program,archive,["room CELLR006 WALLSET0 0 0 1 0 1 1 all","huntspeed "+str(out/"speed.txt")],(384,320))
except Exception as e:errors.append(["speed",str(e)]);print(errors[-1],flush=True)
(out/"hunt-errors.json").write_text(json.dumps(errors,indent=2))
summary={}
for p in sorted(out.glob("*.csv")):
    lines=p.read_text().splitlines();
    if not lines or not lines[-1].startswith("RESULT"):continue
    summary[p.stem]=lines[-1]
(out/"hunt-results.json").write_text(json.dumps(summary,indent=2))
for name in ("CJPJAG","CJPMONK","CJPTATU"):
    ims=[]
    for path in sorted(out.glob(f"{name}-1-capture-*.raw")):
        p=path.with_suffix("");im=native.picture(p).convert("RGB");ims.append(im)
    if ims:
        pal=ims[0].quantize(colors=256);q=[x.quantize(palette=pal,dither=Image.Dither.NONE)for x in ims]
        q[0].save(out/f"{name}-native-encounter.gif",save_all=True,append_images=q[1:],duration=83,loop=0,optimize=True,disposal=1)
print(json.dumps(summary,indent=2))

assert not errors,errors
