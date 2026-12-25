"""Sovereign Jaguar micro-polish: four exact source Wuff fur tips and two dorsal neck vertices.
No animation, attack timing, body/paw-contact geometry, or texture alterations."""
from pathlib import Path
from sfpipe import ddd
import numpy as np,hashlib,sys,json
BASE_SHA='dbd8b657b7646fe4772d183bf320cb8084f0e9f52d092675034c669e6b695fd7'
PAWS=[(479,[370,451,450,371]),(475,[332,346,348,347]),(480,[455,453,457]),(478,[397,392,391])]
NUCA=[355,363]
def build(raw,restore_top=False):
    assert hashlib.sha256(raw).hexdigest()==BASE_SHA
    m=ddd.decode(raw,'approved-jaguar');s=m.shapes[0];p=s.verts.astype(float)*m.unit
    changes={}
    for tip,base in PAWS:
        old=p[tip].copy()
        center=p[base].mean(0)
        # Original Wuff layer-1 fur pyramids: cap the same existing pocket
        # with a small rounded 3% convexity, not a hole or altered paw.
        p[tip]=center+(old-center)*.03
        main=int(s.binds[tip,0]);w=[]
        for i in base:
            a,b=map(int,s.binds[i]);v=int(s.weights[i])&127
            assert main in (a,b)
            w.append(v if main==a else 127-v)
        s.weights[tip]=int(round(np.mean(w)))
        changes[str(tip)]={'old':old.tolist(),'new':p[tip].tolist(),'base':base,'weight':int(s.weights[tip])}
    # The two dorsal transition crests are slightly lower, not the ears/head.
    # Their original Wuff-bound neighbouring vertices and all poses remain.
    for i in NUCA:
        old=p[i].copy();p[i,2]-=.16
        changes[str(i)]={'old':old.tolist(),'new':p[i].tolist()}
    s.verts=np.rint(p/m.unit).astype(np.int16)
    count=0
    if restore_top:
        # E uses NOCULL+NO_LINE on the neck to avoid the old underside box.
        # Restore the native contour solely on the outward dorsal strip,
        # never on the lower/ventral closure or other face.
        l0,l1=s.layers[:2];f=l1.tris.copy();sel=[]
        for j,t in enumerate(f):
            ids=t[:,0];v=p[ids]
            if min(v[:,2])>=3.66 and min(v[:,1])>=1.85 and max(v[:,1])<=3.31 and max(abs(v[:,0]))<1.15:
                sel.append(j)
        assert 1<=len(sel)<=28
        mask=np.ones(len(f),bool);mask[sel]=False
        l0.tris=np.concatenate((l0.tris,f[sel]));l1.tris=f[mask];count=len(sel)
    ddd.check(m,'micro-polished Jaguar')
    return ddd.encode(m),{'changes':changes,'upper_contour_faces':count}
if __name__=='__main__':
    raw=Path(sys.argv[1]).read_bytes()
    data,report=build(raw,sys.argv[3]=='B')
    Path(sys.argv[2]).write_bytes(data)
    print(json.dumps(report,indent=2))
