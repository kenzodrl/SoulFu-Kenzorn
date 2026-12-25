"""Sovereign Jaguar micro-polish: four exact source Wuff fur tips and two dorsal neck vertices.
No animation, attack timing, body/paw-contact geometry, or texture alterations."""
from pathlib import Path
from sfpipe import ddd
import numpy as np,hashlib,sys,json
BASE_SHA='dbd8b657b7646fe4772d183bf320cb8084f0e9f52d092675034c669e6b695fd7'
PAWS=[(479,[370,451,450,371]),(475,[332,346,348,347]),(480,[455,453,457]),(478,[397,392,391])]
NUCA=[(352,[350,351,356]),(366,[360,365,362])]
def build(raw):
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
    # The actual dorsal tips are original Wuff vertex 252/257, each a
    # three-face pointed cap; collapse only these two shoulder-neck crests.
    for tip,base in NUCA:
        old=p[tip].copy();center=p[base].mean(0)
        p[tip]=center+(old-center)*.03
        # All base vertices use precisely the same neck/torso bone family.
        main=int(s.binds[tip,0]);w=[]
        for i in base:
            a,b=map(int,s.binds[i]);v=int(s.weights[i])&127
            assert main in (a,b)
            w.append(v if main==a else 127-v)
        s.weights[tip]=int(round(np.mean(w)))
        changes[str(tip)]={'old':old.tolist(),'new':p[tip].tolist(),'base':base,'weight':int(s.weights[tip])}
    s.verts=np.rint(p/m.unit).astype(np.int16)
    ddd.check(m,'micro-polished Jaguar')
    return ddd.encode(m),{'changes':changes,'upper_contour_faces':0}
if __name__=='__main__':
    raw=Path(sys.argv[1]).read_bytes()
    data,report=build(raw)
    Path(sys.argv[2]).write_bytes(data)
    print(json.dumps(report,indent=2))
