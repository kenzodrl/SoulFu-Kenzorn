"""Show the 8-bit limit of v0.36.0 with its own expressions.

Runs on the tree just before apply.py. If this stops failing the way it
describes, the expansion has been applied twice or is no longer needed.
"""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

root = Path(sys.argv[1])
item = (root/'source/item.c').read_text(errors='surrogateescape')
run = (root/'source/runsrc.c').read_text(errors='surrogateescape')
define = re.search(r'^#define MAX_ITEM_TYPE \d+', item, re.M)[0]
registry = {m for m in re.findall(r'j = (\(j%MAX_ITEM_TYPE\));', run)}
assert registry == {'(j%MAX_ITEM_TYPE)'}, registry
store = '(*((unsigned char*) arg_address)) = (unsigned char) i;'
assert store in run
code = '''#include <stdio.h>
%s
static int registry(int j){ return %s; }
static int slot(int i){ unsigned char cell[4]={0},*arg_address=cell; %s return *arg_address; }
int main(void){
    const int id[]={0,1,255,256,257,511,512,1024};
    for(int n=0;n<8;n++)printf("%%d %%d %%d\\n",id[n],registry(id[n]),slot(id[n]));
}
''' % (define, registry.pop(), store)
with tempfile.TemporaryDirectory() as tmp:
    (Path(tmp)/'before.c').write_text(code)
    subprocess.run(['gcc', '-std=gnu11', '-Wall', '-o', tmp+'/before', tmp+'/before.c'], check=True)
    rows = [tuple(map(int, r.split())) for r in subprocess.check_output([tmp+'/before'], text=True).splitlines()]
got = {i: (r, s) for i, r, s in rows}
for i in (0, 1, 255):
    assert got[i] == (i, i)
for new, old in ((256, 0), (257, 1), (511, 255), (512, 0), (1024, 0)):
    assert got[new] == (old, old), (new, got[new])
    print(f'v0.36.0: item {new} becomes item {old} in the registry and in a slot')
