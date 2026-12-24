"""Exercise shop script decisions with controlled capacity and spawn results."""
from pathlib import Path
from types import SimpleNamespace as Obj
import sys,re
root=Path(sys.argv[1])
s=(root/'WSTATUS.SRC').read_text(encoding='latin1')
defs=(root/'DEFINE.TXT').read_text(encoding='latin1')
cap=int(re.search(r'#define MAX_MONEY\s+(\d+)',defs).group(1))
assert cap==1000
for which in ['one','two']:
    # Keep the actual statement indentation for success/failure and price tests.
    start=s.index('          if(ChildCount(binding)',s.index('// Trying to buy pet type '+which+'...'))
    end=s.index('        if(button7 == 255)' if which=='two' else '      else\n        // We\'re selling keys',start)
    lines=[]
    for row in s[start:end].splitlines():
        row=row[10:].split('//')[0].rstrip()
        if not row: continue
        if row.strip().startswith('if(') or row.strip()=='else': row+=':'
        lines.append(row)
    program=compile('\n'.join(lines),'pet purchase','exec')
    for funds in [0,199,200,201,1000]:
        for count in [0,1]:
            for available in [False,True]:
                events=[]
                customer=Obj(team=2,x=0,y=0,z=0,money=funds,spin=32,eqcol23=0)
                pet=Obj()
                def spawn(*args):
                    events.append('spawn')
                    assert customer.money==funds
                    return pet if available else None
                ctx=dict(self=Obj(binding=1),binding=customer,shop_pet_one_file=1,shop_pet_two_file=1,
                      shop_pet_one_price=20,shop_pet_two_price=20,CHARACTER=1,ChildCount=lambda _:count,
                      MaxHelpers=lambda *_:1,RollDice=lambda *_:1,SetSpawnTeam=lambda _:None,SetSpawnOwner=lambda _:None,
                      SetSpawnSubtype=lambda _:None,Spawn=spawn,ButtonSound=lambda:events.append('ok'),BuzzerSound=lambda:events.append('no'))
                exec(program,ctx)
                possible=funds>=200 and count==0
                ok=possible and available
                assert customer.money==funds-200*ok
                assert events==(['spawn'] if possible else [])+(['ok'] if ok else ['no'])
                if ok: assert pet.level==1 and pet.aitimer==1 and pet.spin==32
test=s.split('// Do we have enough money for the transaction?')[1].split('BuzzerSound()')[0].strip().splitlines()[0]
rule=compile(test[3:-1].replace('||','or'),'sale ceiling','eval')
for wallet in range(cap+1):
    for delta in [-500,-100,-5,-1,0,1,5,100,500]:
        assert eval(rule,dict(binding=Obj(money=wallet),amount_owed=delta,MAX_MONEY=cap))==(not 0<=wallet-delta<=cap)
# This test runs both before and after the appended death patch. Check
# exactly the behavior belonging to the current stage in the build.
if 'LoseLevels(' in s:
    body=s.split('              if(price < best_price && price > 0)')[1].split('              j++')[0]
    assert body.strip().split()==['best_slot','=','j','best_price','=','price']
    for k in range(16):
        bag=[99]*16
        bag[k]=1
        ctx=dict(best_price=65535,best_slot=255)
        for j,price in enumerate(bag):
            ctx.update(j=j,price=price)
            if 0<price<ctx['best_price']: exec('\n'.join(x.strip() for x in body.splitlines()),ctx)
        assert ctx['best_slot']==k
    print('40 pet purchase cases, 9009 wallet boundaries and 16 full inventory positions passed')
else:
    assert 'if(binding.hits == 0)\n                ExperienceFunction(self.binding, EXPERIENCE_RESET_PROGRESS, 0, FALSE)' in s
    print('40 pet purchase cases, 9009 wallet boundaries and XP-only death policy passed')
