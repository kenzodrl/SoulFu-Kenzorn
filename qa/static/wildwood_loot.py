"""Check the exact authored chest selector against all room tiers and subtypes."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

data = Path(sys.argv[1]) / 'datadir'
chest = (data/'CCHEST.SRC').read_text('latin1')
defines = (data/'DEFINE.TXT').read_text('latin1')
func = chest[chest.index('int WildwoodTreasure('):chest.index('\nint UnlockEffect(')].strip()
lines = func.splitlines()
assert len(lines) == 6 and lines[0].endswith('(int area, int subtype, int item, int roll)')
out = [lines[0] + ' {']
for line in lines[1:]:
    body = line.strip()
    assert re.fullmatch(r'(if\([a-zA-Z0-9 _&|=()<>!+\-]+\)|return [a-zA-Z_]+)', body)
    out.append(line + (';' if body.startswith('return ') else ''))
out.append('}')
defs = []
for name in ('AREA_UPPER','AREA_LOWER','ITEM_LONG_BOW','ITEM_WILDWOOD_BOW','ITEM_LAST'):
    defs.append(re.search(rf'^#define {name}\s+\d+\b', defines, re.M).group())
call = '    item = WildwoodTreasure(area, subtype, item, roll)\n    if(GiveItemToCharacter(target, item))'
assert chest.count(call) == 1
assert chest.index('        item = metal_box_item') < chest.index(call)
assert '    if(area == AREA_LOWER && (subtype == 0 || subtype == 2))\n      roll = RollDice(1, 16)' in chest

harness = r'''
#include <assert.h>
#include <stdio.h>
int main(void)
{
    unsigned visited=0;
    for(int area=0;area<10;area++)
        for(int subtype=0;subtype<4;subtype++)
            for(int original=0;original<=ITEM_LAST;original++)
                for(int roll=0;roll<=16;roll++)
                {
                    int upper = area==AREA_UPPER && subtype==3 &&
                        original>=ITEM_LONG_BOW && original<=ITEM_LONG_BOW+3;
                    int lower = area==AREA_LOWER && (subtype==0 || subtype==2) && roll==1;
                    int expected = upper || lower ? ITEM_WILDWOOD_BOW : original;
                    assert(WildwoodTreasure(area,subtype,original,roll)==expected);
                    visited++;
                }
    printf("PASS Wildwood chest routing for %u authored combinations\n",visited);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp)/'loot.c'
    binary = Path(tmp)/'loot'
    source.write_text('\n'.join(defs + out) + '\n' + harness)
    subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror',str(source),'-o',str(binary)],check=True)
    subprocess.run([str(binary)],check=True)
