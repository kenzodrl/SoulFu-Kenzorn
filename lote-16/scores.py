"""Audit score records and samples following the original sound.c parser."""
from pathlib import Path
import sys,struct
root=Path(sys.argv[1])
scores=list(root.glob('*.MUS'))
assert len(scores)==17
total=slots=restored=0
for score in scores:
    b=score.read_bytes()
    n=int(b[:16].split()[0])
    assert 0<n<=256
    slots+=n
    instruments=[]
    for i in range(n):
        name=b[16*(i+1):16*(i+1)+8].split(b'\0',1)[0].decode('ascii')
        assert name and (root/(name+'.OGG')).is_file(),(score,name)
        instruments.append(name)
    first=16*(n+2)
    k=int(b[first-16:first].split()[0])
    assert k>0 and len(b)==first+k*8
    total+=k
    previous=-1
    for t,d,index,volume,pitch,pan in struct.iter_unpack('>HHBBBB',b[first:]):
        assert index<n and pitch<=24,(score,index,pitch)
        assert t>=previous,(score,t,previous)
        previous=t
        if score.stem=='CAVES' and index==1 and volume:
            assert instruments[index]=='-FLUTEB'
            restored+=1
assert restored==18
s=(root/'PGONNE.SRC').read_text('latin1')
assert 'PlaySound("FILE:-LOCK.RAW", 460, 220)' in s and '225 + RollDice(1, 50), 208)' in s
print('Scores:',len(scores),'tracks,',slots,'instrument slots,',total,'notes,',restored,'Caves notes restored')
