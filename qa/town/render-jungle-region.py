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
    extra={
        "JUNGLE00":[("oblique","11,-23,9,0,-36,3.6")],
        "JUNGLE04":[("north","0,34,12,-.5,53,3.5"),("shore","0,27,24,0,45,2")],
        "JUNGLE05":[("aerial","0,-1,99,15,1,0")],
        "ELFTWN0":[("arrival","-6,-41,11,-6,-53,4"),("northtrail","13,40,17,13,52,11")],
        "JUNGCAV0":[("rockoblique","10,17,11,0,32,4"),("forestentry","0,-15,11,0,-31,3.6")],
    }
    for label,camera in extra.get(stem,[]):cmd+=["--camera",label+"="+camera]
    with open(out/"details.json","w")as f:subprocess.run(cmd,stdout=f,check=True)
    print(stem,spec["title"],"actual native preview saved",flush=True)
