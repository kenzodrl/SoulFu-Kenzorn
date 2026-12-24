"""Capture only actual native scene frames, one overview and detail per room."""
import os,sys,json,subprocess
from pathlib import Path
root=Path(sys.argv[1]);batch=sys.argv[2];source=sys.argv[3]
m=json.loads((Path(__file__).with_name("jungle-region-manifest.json")).read_text())
for spec in m["rooms"]:
    if spec["batch"]!=batch:continue
    stem=spec["stem"];out=root/stem;out.mkdir(parents=True,exist_ok=True)
    cmd=[sys.executable,"tools/asset-pipeline/sfassets.py","preview",stem,str(out),"--source",source,"--ticks","92" if stem=="ELFTWN0" else "36","--size","1152","--camera","overview="+spec["overview"],"--camera","landmark="+spec["landmark"]]
    if spec.get("entry"):cmd+=["--camera","entry="+spec["entry"]]
    with open(out/"details.json","w")as f:subprocess.run(cmd,stdout=f,check=True)
    print(stem,spec["title"],"actual native preview saved",flush=True)
