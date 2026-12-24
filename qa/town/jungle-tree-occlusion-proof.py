#!/usr/bin/env python3
"""Native, fixed-camera before/after evidence: no gameplay simulation tests."""
import argparse,hashlib,json,math,struct
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from sfpipe import sdf,srf,native,room_preview

def bands(room,raw):
    assert raw[:4]==b'JTO1'
    n,g,_=struct.unpack_from('>HBB',raw,4)
    assert n==len(room.verts) and len(raw)==8+42*g+n
    v=room.verts/256.;out=[]
    for i in range(g):
        cur=[]
        for k in range(3):
            ids=struct.unpack_from('>7H',raw,8+42*i+14*k)
            q=v[list(ids[:4])];center=q[:,:2].mean(0)
            cur.append((*center,float(v[ids[4],2]-.65),float(v[ids[5],2]+.65),ids[6]/256.+.38))
        out.append(cur)
    return out

def hit(e,t,b):
    cx,cy,zl,zh,r=b;dx,dy,dz=t-e
    px,py=e[0]-cx,e[1]-cy
    a=dx*dx+dy*dy;bb=px*dx+py*dy;c=px*px+py*py-r*r
    lo,hi=.015,.975
    if a<.00001:
        if c>0:return False
    else:
        disc=bb*bb-a*c
        if disc<0:return False
        q=math.sqrt(disc)
        lo=max(lo,(-bb-q)/a);hi=min(hi,(-bb+q)/a)
    if hi<lo:return False
    if abs(dz)<.00001:
        if e[2]<zl or e[2]>zh:return False
    else:
        a,b=(zl-e[2])/dz,(zh-e[2])/dz
        lo=max(lo,min(a,b));hi=min(hi,max(a,b))
    return hi>=lo

def ground(room,x,y,city=False):
    slots=(0,1,2,3,4,5,6,17,18,22,25,26,27,28,29)if city else(0,4,6,7,8,9,10,19,20,22,26,27,28)
    ps=np.concatenate([room.verts[room.tris[i][:,:,0]]/256. for i in slots if len(room.tris[i])])
    a=ps[:,0];u=ps[:,1,:2]-a[:,:2];v=ps[:,2,:2]-a[:,:2];d=np.array([x,y])-a[:,:2]
    den=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    with np.errstate(invalid='ignore',divide='ignore'):
        f=(d[:,0]*v[:,1]-d[:,1]*v[:,0])/den;g=(u[:,0]*d[:,1]-u[:,1]*d[:,0])/den
    ok=(f>=0)&(g>=0)&(f+g<=1)&(den>1e-7)
    if not ok.any():return 1.
    z=a[:,2]+f*(ps[:,1,2]-a[:,2])+g*(ps[:,2,2]-a[:,2])
    z=z[ok];z=z[z<18]
    return float(z.max())if len(z)else 1.

def cases(room,bs,name,entry=None):
    targets=[]
    for group in room.groups[:1]:
        for thing in group:
            if thing.name in ('CSNAKE.RUN','CGRUBBUG.RUN','CTRANCH.RUN','CBAT.RUN'):
                x,y,z=np.array(thing.place)/256.;targets.append(np.array([x,y,z+1.2]))
    for p in room.waypoints/256.:
        x,y=p;targets.append(np.array([float(x),float(y),ground(room,x,y,name=='ELFTWN0')+1.5]))
    blocked=[];clear=[]
    for j,t in enumerate(targets):
        for ang in np.linspace(0,2*math.pi,24,endpoint=False):
            e=t+np.array([math.cos(ang)*27.,math.sin(ang)*27.,21.])
            h=[k for k,b in enumerate(bs)if any(hit(e,t,q)for q in b)]
            if not h:clear.append((j,e,t,h))
            elif 1<=len(h)<=7:
                # Prefer a foreground tree genuinely crossing the
                # center ray; avoid looking only into an exterior cliff.
                score=0.
                for k in h:
                    for q in bs[k]:
                        if hit(e,t,q):
                            d=np.hypot(e[0]-q[0],e[1]-q[1])
                            score=max(score,q[4]/max(3.,d))
                blocked.append((score,j,e,t,h))
    assert blocked,(name,"no obstructed camera")
    # Main pair and one different angle that has no obstruction.
    blocked.sort(key=lambda q:(-q[0],len(q[4])))
    _,j,e,t,h=blocked[0]
    result=[("blocked",e,t,h)]
    if clear:
        same=[q for q in clear if q[0]==j]
        _,e,t,h=(same or clear)[0]
        result.append(("clear",e,t,h))
    if entry:
        vals=[float(v)for v in entry.split(",")]
        e=np.asarray(vals[:3]);t=np.asarray(vals[3:])
        h=[k for k,b in enumerate(bs)if any(hit(e,t,q)for q in b)]
        result.append(("gate",e,t,h))
    if name=="ELFTWN0":
        for label,vals in (("gate-north", (13,40,17,13,52,11)),("gate-north-offset",(17,43,16,13,52,10.5))):
            e=np.asarray(vals[:3],float);t=np.asarray(vals[3:],float)
            h=[k for k,b in enumerate(bs)if any(hit(e,t,q)for q in b)]
            result.append((label,e,t,h))
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("source");p.add_argument("out");p.add_argument("program");a=p.parse_args()
    out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    src=sdf.open_source(a.source);report=[]
    manifest={x["stem"]:x for x in json.loads((Path(__file__).parent/"jungle-region-manifest.json").read_text())["rooms"]}
    for name,meta in [('ELFTWN0','JNGOCC00'),('JUNGLE00','JNGOCC01'),('JUNGLE08','JNGOCC09')]:
        room=srf.decode(src.read(name+'.SRF'),name);bs=bands(room,src.read(meta+'.DAT'))
        stem=out/name
        orders=room_preview.orders(src,name+'.SRF',stem,{},0,44)
        orders=[q for q in orders if not q.startswith('heights ')]
        used=cases(room,bs,name,manifest[name].get('entry'))
        for label,e,t,h in used:
            at=out/(name+'-'+label)
            eye="eye "+" ".join(f'{v:.3f}'for v in (*e,*t))
            orders += [eye,"treeocclusion 0","view "+str(at)+"-before","treeocclusion 1",
                       "view "+str(at)+"-after","treeocclusionstate "+str(at)+".txt"]
        native.run(a.program,src.path,orders,(1024,768))
        for label,e,t,h in used:
            at=out/(name+'-'+label)
            before=native.picture(str(at)+"-before").convert("RGB")
            after=native.picture(str(at)+"-after").convert("RGB")
            before.save(str(at)+"-before.png");after.save(str(at)+"-after.png")
            total,hidden=map(int,Path(str(at)+".txt").read_text().split())
            diff=np.abs(np.asarray(before).astype(np.int16)-np.asarray(after).astype(np.int16)).max(2)
            changed=float((diff>8).mean())
            assert total==len(bs),(name,total,len(bs))
            if label=="blocked":
                assert 0<hidden<total and changed>.001,(name,label,hidden,total,changed)
            elif label=="clear":
                assert hidden==0 and changed<.002,(name,label,hidden,changed)
            elif label.startswith("gate"):
                assert hidden==len(h),(name,label,hidden,len(h))
                if not h:assert changed<.002,(name,label,hidden,changed)
            report.append(dict(room=name,view=label,tree_groups=total,hidden=hidden,changed_pixels=round(changed,6),expected_groups=len(h),eye=e.tolist(),target=t.tolist()))
            pair=Image.new("RGB",(before.width*2,before.height+34),(40,48,57))
            pair.paste(before,(0,34));pair.paste(after,(before.width,34))
            d=ImageDraw.Draw(pair);d.text((8,8),"BEFORE - native opaque trees",fill="white");d.text((before.width+8,8),f"AFTER - {hidden}/{total} tree groups hidden",fill="white")
            pair.save(str(at)+"-pair.png")
    (out/"occlusion-proof.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
