"""Keep currency and the inventory intact when a shop cannot finish a sale."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/'WSTATUS.SRC'
s=p.read_text(encoding='latin1')
def replace(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
replace('              if(price < best_price && price > 0)\n                best_slot = j',
        '              if(price < best_price && price > 0)\n                best_slot = j\n                best_price = price')
replace('      if(amount_owed > binding.money)\n        // Nope...',
        '      if(amount_owed > binding.money || (binding.money-amount_owed) > MAX_MONEY)\n        // Do not discard the sale proceeds that would exceed the wallet.')
for which in ('one','two'):
    debit='binding.money = binding.money - shop_pet_'+which+'_price*10'
    replace('              ButtonSound()\n              '+debit+'\n','')
    start=s.index('              child = Spawn(CHARACTER, binding.x, binding.y, binding.z, shop_pet_'+which+'_file)')
    end=s.index('            else\n              BuzzerSound()',start)
    old=s[start:end]
    assert old.count('              if(child)\n')==1 and old.endswith('                child.level = 1\n')
    replace(old,old.replace('              if(child)\n','              if(child)\n                '+debit+'\n                ButtonSound()\n')+'              else\n                BuzzerSound()\n')
p.write_text(s,encoding='latin1')
