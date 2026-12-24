"""Exact native object placement, geometry preservation and density verification."""
from pathlib import Path
import hashlib,json,subprocess,tempfile,math
import numpy as np
from sfpipe import srf,sdf,roomworld
M=json.loads(Path("qa/town/jungle-region-manifest.json").read_text())
A=sdf.open_source(Path(__import__('sys').argv[1]))
count={};normal=[];reserved=[];theme_count={};all_rooms=0
for s in M["rooms"]:
    stem=s["stem"];path="datadir/"+stem+".SRF";before=subprocess.check_output(["git","show",s["placement_base_ref"]+":"+path]);after=Path(path).read_bytes()
    assert hashlib.sha256(before).hexdigest()==s["placement_base_sha"] and hashlib.sha256(after).hexdigest()==s["sha"] and A.read(stem+".SRF")==after,stem
    p=int.from_bytes(before[76:80],"big");assert before[:p+2]==after[:p+2] and before[p+4:]==after[p+4:len(before)],stem
    a=srf.decode(before,stem);b=srf.decode(after,stem)
    # Special chest subtype 7 is exclusively a boss arena reward.
    native_special=[o for group in b.groups for o in group if o.name in ("CCHEST.RUN","CELCHEST.RUN") and (o.detail&15)==7]
    assert len(native_special)==(3 if s["role"]=="boss-arena" else 0),(stem,native_special)
    old=subprocess.check_output(["git","show","5420e89edabdadfdcebb061279df598067015377:"+path]);diff=[(i,x,y) for i,(x,y) in enumerate(zip(old,after)) if x!=y];assert len(old)==len(after) and (diff==[(684093,103,100)] if stem=="JUNGLE05" else not diff),(stem,diff[:5])
    props=s.get("props",[]);res=s.get("reserved_traps",[]);assert len(b.groups)==1 and len(b.groups[0])==len(a.groups[0])+len(props),stem
    assert [o.pack() for o in b.groups[0][:len(a.groups[0])]]==[o.pack() for o in a.groups[0]],stem
    assert all(o.name!="PTRAP.RUN" for o in b.groups[0][len(a.groups[0]):]),(stem,"old traps not allowed")
    for o,q in zip(b.groups[0][len(a.groups[0]):],props):
        assert o.name==q["name"] and o.detail==q["detail"] and o.team==q["team"] and o.facing==q["facing"],stem
        assert all(abs(x/256-y)<.004 for x,y in zip(o.place,q["pos"])),stem
        assert o.name in A.names(),(stem,o.name,"native actor compiled")
        assert o.team==0 and q["gate_distance"]>=9.0-.001 and q["edge_distance"]>=4-.001,stem
        assert q["main_path_distance"]>=(4.0-.001 if stem=="ELFTWN0" else 4.35-.001) or (stem=="JUNGLE05" and q.get("optional_island_reward") and q["main_path_distance"]>=2.3),stem
        assert q["height_span"]<=.821 and q["pos"][2]>b.water["level"]+.2,stem
        count[o.name]=count.get(o.name,0)+1
        if o.name=="CELTRAP.RUN":
            assert q["kind"]=="themed-trap" and q["detail"]=={"vine":244,"spore":245,"thorn":246}[q["theme"]] and q["gate_distance"]>=14.5 and q["main_path_distance"]>=10.5,stem
            theme_count[q["theme"]]=theme_count.get(q["theme"],0)+1
    for i,q in enumerate(props):
        for p_ in props[i+1:]:
            assert math.dist(q["pos"][:2],p_["pos"][:2])>=3.899,(stem,"overlap")
    for q in res:
        assert q["not_spawned"] and q["gate_distance"]>=14.5 and q["main_path_distance"]>=9.5,stem
        reserved.append(q)
    if s["role"]=="normal":normal+=props
    if s["role"]=="shrine":assert not props and not res
    if s["role"]=="city":assert not res
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"from.SRF";q=Path(td)/"to.SRF";p.write_bytes(before)
        subprocess.run(["node","qa/town/jungle-placement-author.mjs",str(p),str(q),stem,"qa/town/jungle-region-manifest.json","qa/town/jungle-placement-plan.json"],check=True,stdout=subprocess.DEVNULL)
        assert q.read_bytes()==after,stem
    roomworld.check_loaded(A,b,stem)
    all_rooms+=1
    print(stem,len(props),"native props",len(res),"reserved themed traps, exact original geometry and prior records")
expect=lambda x:(int((x["detail"]&240)*255/240)+1)/256
breakables=[x for x in normal if x["kind"]=="breakable"];chests=[x for x in normal if x["kind"]=="chest"];special=[x for x in normal if x["kind"]=="special"]
assert len(breakables)==39 and len(chests)==50 and len(special)==0
assert sum(x["name"] in ("CELCRATE.RUN","CELCLAY.RUN") for x in breakables)==21
assert abs(sum(map(expect,chests))-44.08984375)<1e-9 and sum(map(expect,special))==0
assert len(reserved)==0 and all_rooms==18 and theme_count=={'vine':2,'spore':2,'thorn':2},theme_count
print("13 normals: 39 native breakables; 50 common chest candidates, expected 44.08984375; zero special chests outside two boss rooms (three each); six actual themed trap actors, zero old trap actors; all 18 geometry exact.",count)
