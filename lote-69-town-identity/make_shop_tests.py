from pathlib import Path
import sys
start=Path(sys.argv[1]).read_text().split('set hero:0+85')[0]
out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
for k,item in enumerate([34,56,64,232]):
 script=start+f'''set bag:0 0
set herow:0+188 950
shopmeet 0 {k}
wait 35
expect win:WSTATUS+23 = 1
tap 0 START
until win:WSTATUS+43 = 1
expect win:WSTATUS+44 = 8
shot shop-open
tap 0 A
wait 8
tap 0 A
wait 8
expect herow:0+188 < 950
expect bag:0:{item} = 1
shot purchased
pass actual map counter {k} opens and sells correct item {item}
quit
'''
 (out/f'shop-{k}.txt').write_text(script)
# Native door command uses qa_passage and must transition to real linked room.
