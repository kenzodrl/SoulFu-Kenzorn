#!/usr/bin/env python3
"""Build-time only: native movement/root event bytes; no geometric edits.
The existing approved DDD pose joints/fronts/mesh/UV remain immutable.
"""
from pathlib import Path
import argparse,copy,json,hashlib
import numpy as np
from sfpipe import ddd
STEPS=[0.1848545478613135,0.19384155227841032,0.2089421096608921,0.22101728169982388,0.22884898407175755,0.23796146796675446,0.24821438982548505,0.2510619777045903,0.2462811744346324,0.23933703635589235,0.2336450709348877,0.2240584316085354,0.21187347688614735,0.20475885004781408,0.19872113876049088,0.1897293649967841,0.18653439359228835,0.1861493233692898,0.18323536008017893,0.18683325912214385,0.1937065402250583,0.19469414612347324,0.20108328214367893,0.2128428524017036,0.21843016780515165,0.22700695940765372,0.23818079300540815,0.24211762373298998,0.24106067669067058,0.23990512216183527,0.23632322737630732,0.22556077091227344,0.21075546231476291,0.19797078426265838,0.19221988738355764,0.18806387890004295]
def action(m,name):
    a=ddd.ACTIONS.index(name);st,n=next((st,n)for q,st,n in m.runs()if q==a);return list(range(st,st+n))
def sha(b):return hashlib.sha256(b).hexdigest()
def patch(raw,name):
    m=ddd.decode(raw,name);before=copy.deepcopy(m);edits=[]
    if name=="JGJAGUAR":
        f=m.frames[action(m,"bash_right")[9]];f.events|=8;edits.append("bite contact 9")
        # Complete native state transitions from existing approved poses.
        # No new pose is constructed; original frame records unchanged.
        for dest,src,reverse in [("stun","stun_begin",False),("stun_end","stun_begin",True),("ko_stun","ko",False),("ko_end","ko_begin",True)]:
            fs=action(m,src);fs=fs[::-1]if reverse else fs[-1:]
            for i in fs:
                f=copy.deepcopy(m.frames[i]);f.action=ddd.ACTIONS.index(dest);f.events=0;f.offset[:]=0;m.frames.append(f)
        edits.append("append hold/recovery aliases of approved poses")
    if name=="JGTATU":
        fs=action(m,"walk");assert len(fs)==36
        # dex=10 in actor, native root velocity multiplies (1+0.02*dex).
        # Actual circumference support-radius distribution.
        for i,fidx in enumerate(fs):m.frames[fidx].offset[1]=round(STEPS[i]*256/1.20)
        m.frames[fs[-1]].events|=2
        # Short roll attack moves during the existing visual impact,
        # no animation pose changed. ~1.4 world units total at dex 10.
        fa=action(m,"bash_left")
        for t,i in enumerate(fa):
            if 12<=t<=25:
                m.frames[i].offset[1]=round((0.10+0.035*np.sin(np.pi*(t-12)/13))*256/1.20)
        edits.append("walk native root movement, final-cycle marker, short rolling attack root movement")
    data=ddd.encode(m);q=ddd.decode(data,name);ddd.check(q,name)
    for x,y in zip(before.frames,q.frames):assert x.action==y.action and np.array_equal(x.joints,y.joints)and np.array_equal(x.fronts,y.fronts)
    for x,y in zip(before.shapes,q.shapes):
        for k in ("verts","uvs","binds","weights","bone_joints","bone_ids","joint_sizes"):assert np.array_equal(getattr(x,k),getattr(y,k))
        for a,b in zip(x.layers,y.layers):assert np.array_equal(a.tris,b.tris) and a.flags==b.flags and a.mode==b.mode and a.alpha==b.alpha
    return data,{"name":name,"original_sha":sha(raw),"result_sha":sha(data),"original_poses_preserved":len(before.frames),"frames":len(q.frames),"edits":edits}
def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    reports=[]
    for name in ("JGJAGUAR","JGTATU"):
        data,report=patch((a.source/(name+".DDD")).read_bytes(),name);(a.out/(name+".DDD")).write_bytes(data);reports.append(report)
    (a.out/"root-motion-report.json").write_text(json.dumps(reports,indent=2));print(json.dumps(reports,indent=2))
if __name__=="__main__":main()
