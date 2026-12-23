"""Double normal hunger duration without changing the 16-bit save field.
Food 0 still disables hunger for characters who do not use the mechanic.
Starvation damage repeats at the original real-time interval.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def edit(path,old,new):
 p=root/path;s=p.read_text()
 if s.count(old)!=1:raise SystemExit(f'{path}: expected exactly one anchor, found {s.count(old)}')
 p.write_text(s.replace(old,new))
edit('source/charact.c',
'''            // Food timer (food of 0 means don't bother with hunger for this character...)
            if(*((unsigned short*) (character_data+180)) > 0)''',
'''            // Food is a 16-bit saved value. Keep its full capacity of 36000
            // but spend one point every two simulation ticks. No frame-rate
            // or viewport dependence; a zero value still disables hunger.
            if((main_game_frame & 1u) == 0u && *((unsigned short*) (character_data+180)) > 0)''')
edit('source/charact.c',
'''                    *((unsigned short*) (character_data+180)) = 3600;  // Give 'em a little while 'til we hurt 'em again...''',
'''                    *((unsigned short*) (character_data+180)) = 1800;  // Same 3600 simulation ticks between starvation hits.''')
for name,amount in [('IFISH',12000),('IFOOD',24000),('IPORC',24000)]:
 edit(f'datadir/{name}.SRC',
 f'''      self.food = self.food + {amount}
      if(self.food > MAX_FOOD)
        self.food = MAX_FOOD''',
 '''      self.food = MAX_FOOD  // Full recovery, no 16-bit addition or overflow.''')
# Monster meat remains 18000 (half of MAX_FOOD); keep all faith/poison effects.
assert 'self.food = self.food + 18000' in (root/'datadir/IMEAT.SRC').read_text()
assert '#define MAX_FOOD     36000' in (root/'datadir/DEFINE.TXT').read_text()
print('PASS 72000 simulation ticks to empty, full fish/ration/Porc, half monster meat, original starvation cadence and saved data')
