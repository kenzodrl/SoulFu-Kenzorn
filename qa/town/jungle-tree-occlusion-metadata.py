#!/usr/bin/env python3
"""Derive render-only tree ownership from existing native jungle SRFs.

Never rewrites an existing room. The authoring generators are executed in
memory with callbacks that record their emitted tree vertex positions;
positions are matched against the actual checked-in room. Only a vertex
ownership index and conservative three-band occluders are emitted.
"""
import argparse,hashlib,importlib.util,json,re,struct,sys,types
from pathlib import Path
import numpy as np
from sfpipe import srf

SLOTS_ROOM={11,12,13,14,15,16,17}
SLOTS_CITY={8,9,10,11,12,13,23}
TOWN=Path(__file__).resolve().parent
sys.path.insert(0,str(TOWN))

def captured_generator(path,slots):
    # Only high-level tree species / perimeter crown calls are recorded;
    # fallen trunks used as bridges, buildings, ferns and terrain are
    # deliberately outside tree ownership.
    text=path.read_text()
    capture=[];depth=0
    def record_tree(B,func,*args,**kwargs):
        nonlocal depth
        if depth:return func(*args,**kwargs)
        before={i:len(B.t[i])for i in slots}
        depth+=1
        try:ret=func(*args,**kwargs)
        finally:depth-=1
        ids=set()
        for i in slots:
            for tri in B.t[i][before[i]:]:
                ids.update(v for v,_ in tri)
        if len(ids)>=12:
            points={tuple(B.v[i])for i in ids}
            if len(points)>=12:capture.append((func.__name__,points))
        return ret
    # Calls only, not function definitions. Nested crowns inside one
    # tree are included in that whole tree, not separate groups.
    text=re.sub(r'(?<!def )\b(paint_tree|classic_portal_tree|rim_tree|canopy|rim_crown)\(',lambda m:"record_tree(B,"+m.group(1)+",",text)
    module=types.ModuleType("captured_"+path.stem.replace("-","_"))
    module.__dict__["record_tree"]=record_tree
    exec(compile(text,str(path),"exec"),module.__dict__)
    return module,capture

def mask_from_capture(actual,capture,slots,frame):
    # Restrict membership to actual vertices used by foliage/bark slot
    # triangles. Shared ground anchors cannot hide any terrain strip.
    # The final rooted portals are architectural geometry, not
    # ordinary tree groups. Protect every vertex referenced by a new
    # frame triangle, even if that triangle reused an old vertex.
    # The city shares the vine material in slot 13, so protect using
    # exact triangle-index partition, not texture name alone.
    cut={int(k):int(v)for k,v in frame["frame_slot_triangle_base"].items()}
    frame_floor=int(frame["frame_vertex_floor"])
    protected=set(range(frame_floor,len(actual.verts)))
    for sl,base in cut.items():
        assert 0<=base<=len(actual.tris[sl]),(frame["stem"],sl,base)
        if len(actual.tris[sl])>base:
            protected.update(int(i)for i in actual.tris[sl][base:,:,0].reshape(-1))
    permitted=set()
    for sl in slots:
        original=actual.tris[sl][:cut.get(sl,len(actual.tris[sl]))]
        if len(original):permitted.update(int(i)for i in original[:,:,0].reshape(-1))
    permitted.difference_update(protected)
    position={tuple(actual.verts[i]):i for i in sorted(permitted)}
    groups=[];stats=[]
    for name,points in capture:
        ids={position[p]for p in points if p in position}
        ratio=len(ids)/len(points)
        if len(ids)<12 or ratio<.82:
            stats.append((name,len(ids),len(points),round(ratio,3),"skipped"));continue
        # A tiny understory plant or low laying decoration doesn't block
        # the camera; standalone above-head crowns do.
        q=actual.verts[list(ids)]/256.
        if q[:,2].max()-q[:,2].min()<.7:continue
        # Merge any meaningful identical/shared surface. A lone shared
        # root coordinate doesn't combine distinct adjacent trees.
        match=[i for i,g in enumerate(groups) if len(g&ids)>=min(8,max(3,int(len(ids)*.08)))]
        if match:
            for i in reversed(match):ids|=groups.pop(i)
        groups.append(ids);stats.append((name,len(ids),len(points),round(ratio,3),"matched"))
    # Ownership is one byte per exact authored SRF vertex.
    owner=np.zeros(len(actual.verts),np.uint8);out=[];details=[]
    assert len(groups)<255
    for g in groups:
        ids=np.array(sorted(i for i in g if owner[i]==0),np.int64)
        if len(ids)<12:continue
        points=actual.verts[ids].astype(float)/256.
        low,high=points[:,2].min(),points[:,2].max()
        if high-low<.65:continue
        group_id=len(out)+1;owner[ids]=group_id
        bands=[]
        for k in range(3):
            lo=low+(high-low)*k/3.;hi=low+(high-low)*(k+1)/3.
            ix=np.flatnonzero((points[:,2]>=lo-.85)&(points[:,2]<=hi+.85))
            if len(ix)<3:
                # A continuous triangle may cross the band even if
                # only its corners are above and below. Use neighbours.
                ix=np.argsort(np.abs(points[:,2]-(lo+hi)/2))[:min(8,len(points))]
            p=points[ix];j=ids[ix]
            anchors=[int(j[np.argmin(p[:,0])]),int(j[np.argmax(p[:,0])]),
                     int(j[np.argmin(p[:,1])]),int(j[np.argmax(p[:,1])])]
            center=actual.verts[anchors,:2].mean(axis=0)/256.
            radius=float(np.hypot(*(p[:,:2]-center).T).max())
            # z intervals use real authored vertices; room rotation
            # only rotates XY, so these anchors remain valid.
            zl=int(j[np.argmin(p[:,2])]);zh=int(j[np.argmax(p[:,2])])
            rad=min(65535,max(1,int(np.ceil(radius*256))))
            bands.append((*anchors,zl,zh,rad))
        out.append(bands)
        c=points.mean(axis=0)
        details.append(dict(id=group_id,vertices=len(ids),center=[round(float(z),3)for z in c],
                            zmin=round(float(low),3),zmax=round(float(high),3)))
    assert len(out)>0,(actual.title,"no tree metadata")
    matched=[q[3]for q in stats if q[-1]=="matched"]
    assert len(matched)>0 and sum(matched)/len(matched)>.93,(actual.title,stats)
    # Do not mark unrelated room textures. Validate all tree faces in
    # the actual mesh: only complete, known groups can be hidden.
    full=partial=0
    for sl in slots:
        if not len(actual.tris[sl]):continue
        o=owner[actual.tris[sl][:,:,0]]
        full+=int(np.sum(np.all(o>0,axis=1)))
        partial+=int(np.sum(np.any(o>0,axis=1)&~np.all(o>0,axis=1)))
    assert full>100,(actual.title,full)
    assert not np.any(owner[list(protected)]),("portal frame vertex marked",actual.title)
    protected_faces=0
    for sl,base in cut.items():
        appended=actual.tris[sl][base:]
        if len(appended):
            assert not np.any(owner[appended[:,:,0]]),("frame triangle marked",actual.title,sl)
            protected_faces+=len(appended)
    raw=b'JTO1'+struct.pack(">HBB",len(owner),len(out),0)
    raw+=b''.join(struct.pack(">7H",*b)for tree in out for b in tree)+owner.tobytes()
    return raw,dict(groups=len(out),owned_vertices=int(np.count_nonzero(owner)),full_tree_faces=full,partial_faces=partial,matched_capture_count=len(matched),mean_match=round(sum(matched)/len(matched),4),tree_candidates=details,unmatched_captures=[q for q in stats if q[-1]=='skipped'],protected_vertices=len(protected),protected_frame_faces=protected_faces,frame_vertex_floor=frame_floor,frame_slot_triangle_base=cut)

def main():
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--out",type=Path,required=True);args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    report=[]
    manifest={x["stem"]:x for x in json.loads((TOWN/"jungle-region-manifest.json").read_text())["rooms"]}
    for city in (True,False):
        if city:
            module,cap=captured_generator(TOWN/"verdant-ruins-design.py",SLOTS_CITY)
            entries=[("ELFTWN0",0,module,None,cap,SLOTS_CITY)]
        else:
            mod_a,cap_a=captured_generator(TOWN/"jungle-varied-design.py",SLOTS_ROOM)
            mod_b,cap_b=captured_generator(TOWN/"jungle-region-design.py",SLOTS_ROOM)
            entries=[(cfg["stem"],i+1,mod_a,i,cap_a,SLOTS_ROOM)for i,cfg in enumerate(mod_a.SPECS)]
            for i,cfg in enumerate(mod_b.SPECS):
                if cfg["stem"] in ("JUNGBOS0","JUNGBOS1","JUNGSHRN","JUNGCAV0"):
                    entries.append((cfg["stem"],14+len(entries)-13,mod_b,i,cap_b,SLOTS_ROOM))
        for name,idx,module,k,cap,slots in entries:
            raw=(args.data/(name+".SRF")).read_bytes()
            frame=manifest[name]
            assert hashlib.sha256(raw).hexdigest()==frame["sha"],("final SRF changed",name)
            actual=srf.decode(raw,name+".SRF");cap.clear()
            if city:module.create_jungle(actual,srf)
            else:module.create_region_room(actual,srf,k)
            result,info=mask_from_capture(actual,cap,slots,frame)
            target=f"JNGOCC{idx:02d}.DAT"
            (args.out/target).write_bytes(result)
            info.update(room=name,title=actual.title.rstrip(b'\0').decode("ascii"),metadata=target,room_sha256=hashlib.sha256(raw).hexdigest(),metadata_sha256=hashlib.sha256(result).hexdigest())
            report.append(info)
            print(name,info["groups"],info["owned_vertices"],info["mean_match"],len(info["unmatched_captures"]),info["protected_frame_faces"],flush=True)
    assert len(report)==18 and len({x["metadata"]for x in report})==18
    (args.out/"jungle-tree-occlusion.json").write_text(json.dumps(report,indent=2))
if __name__=="__main__":main()
