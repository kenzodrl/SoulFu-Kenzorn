"""Compile the shipped script's chance statements as a small arithmetic model."""
from pathlib import Path
import re,sys,itertools
root=Path(sys.argv[1])
read=lambda name:(root/(name+'.SRC')).read_text(encoding='latin1')
assert 'SystemSet(SYS_PAYINGCUSTOMER, 0, 0, TRUE)' in read('WSTART')
s=read('ITINKER')
assert s.count('ChanceOfWorking(expression, self.int, self.class, self.level)')==2
assert 'damage = expression' in s and 'child.hitsmax > 16' in s
assert read('IGONNE').count('dex = KZHandling(self)')==2
def model(source,head):
    src=source[source.index(head):].splitlines()
    body=['def calc('+src[0].split('(')[1].replace('int ','')+':']
    for line in src[1:]:
        row=line.split('//')[0].rstrip()
        if not row or row.startswith('  int '): continue
        if not row.startswith(' '):break
        row=row.replace('&&',' and ').replace('CLASS_GNOME','3')
        body.append(row+(':' if row.strip().startswith('if(') else ''))
    env={'__builtins__':{}}
    exec(compile('\n'.join(body),'shipped chance table','exec'),env)
    return env['calc']
chance=model(s,'int ChanceOfWorking(')
thresholds=[0,15,20,20,25,25,25,25,30]
checks=0
for actor,rank,slot in itertools.product(range(8),range(1,11),range(1,9)):
    previous=0
    for iq in range(51):
        actual=chance(slot,iq,actor,rank)
        assert previous<=actual<=100 and (actual>0)==(iq>=thresholds[slot])
        if slot>=5:assert actual<=90
        ordinary=chance(slot,iq,0,rank)
        if actor!=3 or slot<5:assert actual==ordinary
        if actor==3 and slot>=5 and iq>=thresholds[slot]:
            assert actual==min(90,ordinary+10+5*(rank>=5)+5*(rank>=8))
        previous=actual
        checks+=1
for rank,rate in [(1,35),(5,40),(8,45),(10,45)]:
    assert sum(5*d<=chance(8,30,3,rank) for d in range(1,21))*5==rate
assert chance(8,30,0,10)==25 and chance(8,29,3,10)==0
print('Tinker',checks,'class/rank/recipe/INT cases. Copter at INT 30: 25% base, Gnome 35/40/45%.')
# Reconstruct all 5^5 starting rolls from the CPLAYER assignments only.
s=read('CPLAYER')
assert 'if(self.hitsmax < 5)' in s
for n,kind in enumerate('SOLDIER WIZARD HEALER GNOME ELF MYSTIC DWARF HUBBIN'.split()):
    block=s.split('// Stats based on class...')[1].split('  if(self.class == CLASS_'+kind+')')[1].split('  if(self.class ==')[0].split('// Keep extreme')[0]
    rows=[line.strip().replace('self.','').replace('int ','iq ') for line in block.splitlines() if re.match(r'    self[.](hitsmax|manamax|str|dex|int) = ',line)]
    code=compile('\n'.join(rows),'class stats','exec')
    results=[]
    for t in itertools.product(range(5),repeat=5):
        env=dict(zip(['hitsmax','manamax','str','dex','iq'],t))
        exec(code,{'__builtins__':{}},env)
        h,m,a,d,i=[env[k] for k in ('hitsmax','manamax','str','dex','iq')]
        assert max(5,h)<=18 and m>=0 and min(a,d,i)>0
        results.append((h,i))
    health,iq=zip(*results)
    print(kind,'HP floor',min(health),'->',max(5,min(health)),'INT',min(iq),max(iq),'XP / 100',2*(35+min(iq)),2*(35+max(iq)))
    if n==3:assert min(iq)==15 and max(iq)==19 and 30-min(iq)<=15
