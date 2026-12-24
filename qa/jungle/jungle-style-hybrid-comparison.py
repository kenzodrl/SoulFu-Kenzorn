#!/usr/bin/env python3
"""Review boards: original runtime ModelSetup vs authored jungle DDDs.
No models edited, comparison views all use original stand frames and a
common camera based on the union of measured posed geometry per board.
"""
import sys,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from sfpipe import sdf,ddd,native,preview

program,archive,out=sys.argv[1:]
source=sdf.open_source(archive);out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
boards=[
 ("capuchin",[("Capuchin - V1","JGMONOLD","JGMONOLD","JGMONT0",0),("Capuchin - V2","JGMONFLA","JGMONFLA","JGMONT2",0),("Capuchin - HYBRID","JGMONKEY","JGMONKEY","JGMONKT",0),
               ("Great Rat","CRAT","RAT",None,0),
               ("Wuff","CWUFF","WUFFANIM",None,0),
               ("Gremlin","CGREMF","GREMF",None,0)]),
 ("dragonfly",[("Dragonfly - V1","JGDFLOLD","JGDFLOLD","JGDFLT0",0),("Dragonfly - V2","JGDFLFLA","JGDFLFLA","JGDFLT2",0),("Dragonfly - HYBRID","JGDRAGON","JGDRAGON","JGDRAGT",0),
                ("Grub Bug","CGRUBBUG","GRUBBUG",None,0),
                ("Tranch","CTRANCH","TRANCH",None,0),
                ("Giant Bat","CBAT","BATANIM",None,0)]),
 ("armadillo",[("Armadillo - V1","JGTATOLD","JGTATOLD","JGTATU0",0),("Armadillo - V2","JGTATFLA","JGTATFLA","JGTATU2",0),("Armadillo - HYBRID","JGTATU","JGTATU","JGTATUT",0),
                ("Wuff","CWUFF","WUFFANIM",None,0),
                ("Stone Lurker","CLURKER","LURKER",None,0),
                ("Grub Mum","CGRUBMUM","GRUBMUM",None,0)])
]
def scene(entry):
    label,name,model,t,subtype=entry
    m=ddd.decode(source.read(model+".DDD"),model)
    rest=preview.rest_frame(m)
    if t:
        slots=[t,t,t if model in ("JGDRAGON","JGDFLOLD","JGDFLFLA") else "-","-"]
        orders=["clear","slot 0 "+model+" "+" ".join(slots)+" 16777215"]
    else:
        orders=["clear","byte 78 1","byte 240 "+str(subtype),"setup "+name]
    orders+=[native.frame_order((rest,1,1,0,0))]
    return orders,rest
reports=[]
for stem,entries in boards:
    # Each entry has the same camera look-at, zoom, resolution and native
    # world units. Using a joint bounds avoids normalized model sizes.
    orders=[];paths=[];sc=[]
    for i,e in enumerate(entries):
        o,r=scene(e);sc.append((o,r));p=out/(stem+"-"+str(i)+"-bounds.txt");paths.append(p)
        orders+=o+["measure","bounds "+str(p)]
    native.run(program,archive,orders,(768,768))
    bounds=[[[float(v)for v in l.split()]for l in p.read_text().splitlines()]for p in paths]
    common=[p for b in bounds for p in preview.corners([b])];pts=["point {} {} {}".format(*p)for p in common]
    orders=[];rendered=[];close=[]
    # 3/4 elevated enough to show insect wings, consistent for all panels.
    for i,(o,rest) in enumerate(sc):
        p=out/(stem+"-"+str(i)+"-3-4");rendered.append(p)
        orders+=o+["forget",*pts,"aim 35 26 1.10","shot "+str(p)]
        q=out/(stem+"-"+str(i)+"-detail");close.append(q)
        orders+=o+["measure","aim 35 26 1","shot "+str(q)]
    native.run(program,archive,orders,(768,768))
    # Real screenshots placed side by side, never resized independently.
    sheet=Image.new("RGB",(2304,1604),(64,71,83));d=ImageDraw.Draw(sheet)
    try:
        f=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",27)
        sub=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",18)
    except OSError:f=sub=ImageFont.load_default()
    for i,(e,p) in enumerate(zip(entries,rendered)):
        img=native.picture(p);img.save(str(p)+".png")
        x=(i%3)*768;y=(i//3)*802
        sheet.paste(img,(x,y),img)
        d.rectangle((x,y+766,x+767,y+801),fill=(44,50,60))
        d.text((x+14,y+768),e[0],font=f,fill=(250,242,216)if i==2 else (240,243,249))
    d.line((767,0,767,1603),fill=(100,108,125),width=2)
    d.line((1535,0,1535,1603),fill=(100,108,125),width=2)
    d.line((0,801,2303,801),fill=(100,108,125),width=2)
    sheet.save(out/(stem+"-comparison.png"))
    # Supplemental equally detailed native shots; labeled as independent zoom.
    detail=Image.new("RGB",(2304,1644),(64,71,83));dd=ImageDraw.Draw(detail)
    dd.text((16,7),"DETAIL VIEWS - independently framed, not scale matched",font=f,fill=(250,242,216))
    for i,(e,p) in enumerate(zip(entries,close)):
        img=native.picture(p);img.save(str(p)+".png")
        x=(i%3)*768;y=40+(i//3)*802
        detail.paste(img,(x,y),img)
        dd.rectangle((x,y+766,x+767,y+801),fill=(44,50,60));dd.text((x+14,y+768),e[0],font=f,fill=(250,242,216)if i==0 else (240,243,249))
    detail.save(out/(stem+"-comparison-details.png"))
    # Tight before/after pair, with one exact camera bounding both shapes.
    pts2=["point {} {} {}".format(*p)for p in preview.corners(bounds[:3])]
    orders=[];rs=[]
    for i,(o,rest) in enumerate(sc[:3]):
        p=out/(stem+"-pair-"+str(i));rs.append(p)
        orders+=o+["forget",*pts2,"aim 35 26 1.04","shot "+str(p)]
    native.run(program,archive,orders,(768,768))
    pair=Image.new("RGB",(2304,802),(64,71,83));pd=ImageDraw.Draw(pair)
    for i,p in enumerate(rs):
        img=native.picture(p);img.save(str(p)+".png");pair.paste(img,(i*768,0),img)
        pd.text((i*768+14,770),["V1 - sculpted","V2 - painted","HYBRID - revised"][i],font=f,fill=(250,242,216))
    pair.save(out/(stem+"-three-versions.png"))
    reports.append({"board":stem,"camera":{"yaw":35,"pitch":26,"zoom":1.10,"bounds":common},"models":[{"label":e[0],"source":e[1],"base":e[2],"stand_frame":r,"native_bounds":b}for e,(_,r),b in zip(entries,sc,bounds)]})
    for p in paths:p.unlink()
(out/"comparison-report.json").write_text(json.dumps(reports,indent=2))
