#!/usr/bin/env python3
"""Disposable native centipede turning preview: no AI or production actions.
Two trajectories: normal rigid heading, and head-led centerline following.
Both use identical existing walk poses and speed. Only proof aliases add
world-positioned native frames; canonical JGCENTI.DDD remains untouched.
"""
from pathlib import Path
import argparse,copy,math,json,hashlib
import numpy as np
from sfpipe import ddd
RADIUS=4.5
STEP=.36
def path(s,angle):
    length=RADIUS*angle
    if s<0:return np.array([0.,s]),0.
    if s>length:
        end=np.array([RADIUS*(1-math.cos(angle)),RADIUS*math.sin(angle)])
        return end+(s-length)*np.array([math.sin(angle),math.cos(angle)]),angle
    theta=s/RADIUS
    return np.array([RADIUS*(1-math.cos(theta)),RADIUS*math.sin(theta)]),theta
def matrix(theta):
    c,s=math.cos(theta),math.sin(theta);return np.array([[c,s,0],[-s,c,0],[0,0,1.]])
def generate(raw,angle,curve):
    m=ddd.decode(raw,"centipede");q=copy.deepcopy(m);shape=m.shapes[0];assert len(shape.bone_ids)==61
    start,n=next((st,n)for a,st,n in m.runs()if ddd.action_name(a)=="walk");assert n==32
    rest=m.frames[0].joints*m.unit
    y=[]
    for i in range(8):y.append(float(rest[shape.bone_joints[1+7*i],1].mean()))
    # bone 0 unused. Eight shell + six leg links per segment. Last four
    # bones are head feelers and mandibles, rigidly attached to head plate.
    segment=[0]+[i for i in range(8)for _ in range(7)]+[0]*4
    travel=RADIUS*angle+7.8;count=int(math.ceil(travel/STEP))+1
    svals=np.linspace(-3.9,RADIUS*angle+3.9,count)
    q.frames=[copy.deepcopy(m.frames[0])]
    traces=[]
    for t,s in enumerate(svals):
        frame=copy.deepcopy(m.frames[start+(6*t)%n]);j=frame.joints*m.unit;g=frame.fronts/32767.
        out=j.copy();front=g.copy()
        for b,(a,c) in enumerate(shape.bone_joints):
            yc=y[segment[b]] if curve else 0.
            pos,theta=path(s+yc,angle);M=matrix(theta);center=np.array([0,yc,0.])
            offset=np.array([pos[0],pos[1],0.])
            out[[a,c]]=(j[[a,c]]-center)@M.T+offset;front[b]=g[b]@M.T
        quant=np.rint(out/m.unit)
        assert np.abs(quant).max()<32767
        frame.joints=quant.astype(np.int16);frame.fronts=np.rint(np.clip(front,-1,1)*32767).astype(np.int16)
        frame.events=0;q.frames.append(frame)
        traces.append({"frame":t+1,"root_path_s":float(s),"head_heading_deg":math.degrees(path(s+y[0] if curve else s,angle)[1]),"tail_heading_deg":math.degrees(path(s+y[-1] if curve else s,angle)[1])})
    data=ddd.encode(q);check=ddd.decode(data,"turn");ddd.check(check,"turn")
    assert np.array_equal(check.shapes[0].verts,m.shapes[0].verts) and np.array_equal(check.shapes[0].uvs,m.shapes[0].uvs)
    return data,traces
def main():
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);raw=(a.data/"JGCENTI.DDD").read_bytes()
    report={"canonical_sha256":hashlib.sha256(raw).hexdigest(),"radius":RADIUS,"step":STEP,"gait_ticks_per_sample":6,"preview_only":True,"trajectory":[]}
    for degrees,prefix in [(90,"90"),(180,"18")]:
        for curved,mode in [(False,"R"),(True,"C")]:
            name="JCT"+prefix+mode;data,traces=generate(raw,math.radians(degrees),curved);(a.out/(name+".DDD")).write_bytes(data)
            report["trajectory"].append({"alias":name,"turn_degrees":degrees,"curved":curved,"frames":len(traces),"head_tail_max_delta":max(abs(x["head_heading_deg"]-x["tail_heading_deg"])for x in traces),"trace":traces})
    (a.out/"centipede-turn-report.json").write_text(json.dumps(report,indent=2))
if __name__=="__main__":main()
