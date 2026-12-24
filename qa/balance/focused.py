"""Validate matched level-10 gear and role trials and print observed effects."""
from itertools import product
from pathlib import Path
from statistics import median
import sys

from analyze import CLASSES, MATCH

GEAR=(160,245,208,132,59,160,224,149)
ROLES=("Healer","Mystic")

def load(root, phase, mode, names):
    rows={}
    content=(root/f"{phase}.log").read_text(encoding="utf-8-sig")
    for line in content.splitlines():
        if not line.startswith("PROGRESSION "):
            continue
        parts=dict(p.split("=",1) for p in line.split()[1:])
        cls=parts.pop("class")
        foe=parts.pop("foe")
        row={k:float(v) if k in ("walk","p2_walk","enemy_move") else int(v) for k,v in parts.items()}
        row["foe"]=foe
        pair=row["support"] if mode==2 else row["party"]-1
        key=cls,row["seed"],pair
        if key in rows or row["mode"]!=mode or row["level"]!=10 or row["enemies"]!=1:
            raise ValueError(f"Unexpected or repeated trial: {phase} {key}")
        if not (1<=row["ticks"]<=375 and 0<=row["first"]<=row["ticks"]
                and 0<=row["first_cast"]<=row["ticks"] and 0<=row["kills"]<=1
                and bool(row["casts"])==bool(row["first_cast"])):
            raise ValueError(f"Invalid ticks or event evidence: {phase} {key}")
        if (mode==2 and row["party"]!=2) or (mode!=2 and row["support"]):
            raise ValueError(f"Invalid party or support mode: {phase} {key}")
        if not row["support"] and row["casts"]:
            raise ValueError(f"Control cast a support ability: {phase} {key}")
        rows[key]=row
    expected=set(product(names, range(3), (0,1)))
    if rows.keys()!=expected:
        raise ValueError(f"Missing or unexpected {phase} rows: {expected ^ rows.keys()}")
    if not any("COMPLETE"==line for line in content.splitlines()):
        raise ValueError(f"{phase} did not finish")
    return rows

def compare(a,b, fields, key):
    diff=[k for k in fields if a[k]!=b[k]]
    if diff:
        raise ValueError(f"Mismatched start for {key}: {diff}")

def report(root):
    start=load(root,"progress10",0,CLASSES)
    late=load(root,"lategear",1,CLASSES)
    role=load(root,"duoroles",2,ROLES)
    for key,r in start.items():
        n=CLASSES.index(key[0])
        compare(r,late[key],("str","dex","int","mana","enemy_hp","foe","party"),key)
        if late[key]["weapon"]!=GEAR[n] or late[key]["weapon"]==r["weapon"]:
            raise ValueError(f"Advanced equipment missing: {key}")
    for cls,seed in product(ROLES,range(3)):
        compare(role[cls,seed,0],role[cls,seed,1],MATCH,(cls,seed))
    lines=[
        "# Lote 30: level-10 gear and duo roles",
        "",
        f"Commit: `{(root/'BUILD-COMMIT.txt').read_text().strip()}`.",
        "Three matched starts per group, moving red dragon, at most 375 ticks.",
        "Team damage and clears; in duos only P1's weapon changes in the gear comparison.",
        "Kiss emits a heart, so a cast is not automatically a heal. Deflect cast counts only when mana was spent and the ally flag set.",
        "These are fixtures, not campaign playtests. Gnome receives one Sniper batch here; the real quick-refill sequence runs separately.",
        "",
        "| Class | Solo median damage initial → upgraded | Duo median damage initial → upgraded | Solo clears initial → upgraded | Duo clears initial → upgraded |",
        "|---|---:|---:|---:|---:|",
    ]
    def med(rows, field):
        return median(r[field] for r in rows)
    for cls in CLASSES:
        values=[]
        for field in ("damage","kills"):
            for party in (0,1):
                groups=[[rs[cls,i,party] for i in range(3)] for rs in (start,late)]
                f=(lambda v:sum(r[field] for r in v)) if field=="kills" else (lambda v:med(v,field))
                values.append(" → ".join(str(f(g)) for g in groups))
        lines.append("| "+ " | ".join([cls,*values])+" |")
    lines.extend(["", "| Role | Casts in 3 enabled trials | Median ally healing off → on | Median ally HP lost off → on | Ally survival off → on | Team clears off → on |",
                  "|---|---:|---:|---:|---:|---:|"])
    for cls in ROLES:
        groups=[[role[cls,i,s] for i in range(3)] for s in (0,1)]
        casts=sum(r["casts"] for r in groups[1])
        effects=[lambda g:med(g,"p2_healed"),lambda g:med(g,"p2_hurt"),
                 lambda g:sum(r["p2_hp"]>0 for r in g),lambda g:sum(r["kills"] for r in g)]
        values=[" → ".join(str(f(g)) for g in groups) for f in effects]
        lines.append("| "+" | ".join([cls,str(casts),*values])+" |")
        if not casts:
            lines.append(f"<!-- No verified {cls} cast in this fixture; do not infer that support is ineffective. -->")
    return "\n".join(lines)+"\n"

if __name__=="__main__":
    root=Path(sys.argv[1])
    (root/"summary.md").write_text(report(root),encoding="utf-8")
