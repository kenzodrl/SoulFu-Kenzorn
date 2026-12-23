"""Prove the authored NPCs preserve every approved model and their appearance."""
from pathlib import Path
import json,sys,numpy as np
from sfpipe import sdf,srf,roomworld,assembly
a,b=map(sdf.open_source,sys.argv[1:3]);name='TOWN000.SRF'
ra,rb=(srf.decode(x.read(name),name) for x in (a,b))
assert set(srf.compare(ra,rb)['gameplay'])=={'objects'}
assert np.array_equal(roomworld.heightmap(ra,roomworld.assemble(a,ra,name)[0]),
                      roomworld.heightmap(rb,roomworld.assemble(b,rb,name)[0]))
roleids=['CNKGRDN','CNKSMTH','CNKMARK','CNKELF','CNKELDR','CNKFARM','CNKTRAV','CNKGRDS']
expected=json.loads((Path(__file__).parent/'approved-looks.json').read_text())
w=assembly.open_world(b);count=0
for g0,g1 in zip(ra.groups,rb.groups):
    assert [t.pack() for t in g0 if t.name!='CVILLAGE.RUN']==[t.pack() for t in g1 if t.name not in {r+'.RUN' for r in roleids}]
    assert sorted(t.name for t in g1 if t.name.startswith('CNK'))==sorted(r+'.RUN' for r in roleids)
    count+=sum(t.name in {r+'.RUN' for r in roleids} for t in g1)
assert count==8
for i,k in enumerate(roleids):
    actual=assembly.character(w,k,byte_223=0)['pieces']
    assert {p['part']:p for p in actual}=={p['part']:p for p in expected[str(i)]['pieces']},k
    assert k+'.SRC' in b and k+'.RUN' in b
    print('PASS exact approved model/texture/tint for',k)
assert all(n in b for n in ('KZNPC.SRC','KZTALK.SRC','KZFLAG.SRC','CVILLAGE.SRC'))
print('PASS unchanged collision and architecture, 8 authored NPCs, no duplicate provisional records, all other objects identical')
