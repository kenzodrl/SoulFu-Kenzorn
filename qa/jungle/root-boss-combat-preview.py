"""Native boss gameplay: staged start only, actual engine simulation and terminal quest gateway."""
from pathlib import Path
import subprocess,sys,hashlib,json
import numpy as np
from PIL import Image
from sfpipe import ddd,native
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
oldraw=subprocess.check_output(["git","show","79b9b0b2ef98302cd2b6fede216735bedeaa709c:datadir/JROOTBOS.DDD"])
newraw=Path("datadir/JROOTBOS.DDD").read_bytes()
assert hashlib.sha256(oldraw).hexdigest()=="13f96ff16f9b8541ac97d0a51dc7b814f21c8bf5a49fc3e5936ef1b9c15f447c"
old=ddd.decode(oldraw);new=ddd.decode(newraw);ddd.check(new)
assert len(new.frames)==len(old.frames)==456
for i,f in enumerate(old.frames):
    z=new.frames[i]
    assert z.action==f.action and z.base==f.base and np.array_equal(z.fronts,f.fronts) and np.array_equal(z.joints,f.joints)
    assert z.events=={116:8,168:8,437:8,304:4,401:2}.get(i,0)
    assert tuple(z.offset)==(0,12 if 25<=i<73 else 0)
    f.events=z.events;f.offset=z.offset
assert ddd.encode(old)==newraw
print("Exact approved mesh/UV/456 poses; only five event bytes and 48 gait offsets added.")
errors=[];results={}
cases=[(n,k,"capture" if n==1 else "hit")for n in (1,2,4)for k in (1,2,3)]
cases +=[(1,k,m)for k in (1,2,3)for m in ("dodge","interrupt","neutral")]
cases +=[(1,3,"jump"),(1,1,"walk"),(1,1,"cycle"),(1,1,"death"),(1,1,"stagger"),(4,1,"stagger")]
for n,k,m in cases:
    stem=out/f"root-{n}-{k}-{m}"
    try:
        native.run(root/"sfpreview",root/"datafile.sdf",[f"bosstrial {n} {k} {m} {stem}"],(640,480),timeout=180)
    except Exception as e:
        errors.append([n,k,m,str(e)]);print(errors[-1],flush=True)
    f=stem.with_suffix(".csv")
    if f.exists():
        lines=f.read_text().splitlines()
        if lines and lines[-1].startswith("RESULT"):results[stem.name]=lines[-1];print(lines[-1],flush=True)
for n,k,m in cases:
    if m not in ("capture","death","walk"):continue
    stem=f"root-{n}-{k}-{m}"
    ims=[]
    for p in sorted(out.glob(stem+"-*.raw")):
        im=native.picture(p.with_suffix("")).convert("RGB");im.thumbnail((480,360));ims.append(im.quantize(colors=160))
    if ims:
        ims[0].save(out/(stem+".gif"),save_all=True,append_images=ims[1:],duration=[133 if m=="walk" else 67]*(len(ims)-1)+[700],loop=0,optimize=True,disposal=2)
(out/"boss-results.json").write_text(json.dumps(results,indent=2))
(out/"boss-errors.json").write_text(json.dumps(errors,indent=2))
assert not errors,errors
assert len(results)==len(cases)
