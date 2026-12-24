"""Check native renderer states for every room captured in an assigned batch."""
from pathlib import Path
import sys,json
root=Path(sys.argv[1]);batch=sys.argv[2]
m=json.loads((Path(__file__).with_name("jungle-region-manifest.json")).read_text())
rooms=[s for s in m["rooms"]if s["batch"]==batch]
for spec in rooms:
    stem=spec["stem"];p=root/stem/(stem+"-game.state");lines=p.read_text().splitlines()
    assert "skybox 2" in lines,(stem,"jungle skybox")
    chars=[l.split()for l in lines if l.startswith("character ")]
    door=[l for l in chars if l[1]=="CDOOR"];enemies=[l for l in chars if l[1] in ("CSNAKE","CGRUBBUG","CTRANCH","CBAT","CROACHIE")]
    assert len(door)==spec["gate"],(stem,door)
    assert all(abs(float(l[5])-.20)<1.0 for l in door),(stem,door)
    assert len(enemies)==len(spec["spawns"]),(stem,enemies)
    for l in enemies:
        i=int(l[-1]);assert i<len(spec["spawns"]),(stem,l)
        assert abs(float(l[5])-spec["spawns"][i])<1.0,(stem,l,spec["spawns"][i])
        if "actors" in spec:
            a=spec["actors"][i];assert l[1]+".RUN"==a[0] and abs(float(l[3])-a[1])<.15 and abs(float(l[4])-a[2])<.15,(stem,l,a)
    assert (root/stem/(stem+"-game-overview.png")).exists() and (root/stem/(stem+"-game-landmark.png")).exists(),stem
    if spec.get("entry"):assert (root/stem/(stem+"-game-entry.png")).exists(),stem
    print(stem,spec["title"],len(door),"native ground doors",len(enemies),"retained actors")
