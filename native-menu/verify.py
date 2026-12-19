from pathlib import Path
import sys,re
before,after=map(Path,sys.argv[1:])
def files(folder):
    return {p.name:p.read_bytes() for p in folder.iterdir()}
a,b=files(before),files(after)
assert len(a)==1840 and a.keys()<=b.keys()
assert {n for n in a if a[n]!=b[n]}=={n+'.'+ext for n in ('WMAIN','WSCREEN') for ext in ('SRC','RUN')}
tiles={'KZ'+group+str(i)+'.JPG' for group,count in [('A',2),('B',2),('M',8)] for i in range(count)}
assert b.keys()-a.keys()==tiles|{'KZINTRO.SRC','KZINTRO.RUN'}
code=b['WMAIN.RUN']+b['KZINTRO.RUN']
for tile in tiles:
    assert ('FILE:'+tile[:-4]+'.RGB').encode() in code
assert b'FILE:KZINTRO.RUN' in b['WSCREEN.RUN']
main=b['WMAIN.SRC'].decode('latin1')
actions=a['WMAIN.SRC'].decode('latin1').split('  // Button actions')[1].split('  // Title bar')[0]
assert actions in main
buttons=re.findall(r'button(\d) = KZButton\(button\1, u, u \* (-?\d+).0, kzfocus == (\d)\)',main)
assert [item[0] for item in buttons]==list('18234567')
for width,height in [(640,480),(800,600),(1280,720),(1920,1080),(2560,1440),(3440,1440)]:
    scale=min(int(300*width/height)/820,300/492)*height/300
    rects=[]
    for i,(_,y,focus) in enumerate(buttons):
        assert int(focus)==i+1 and int(y)==25*i-94
        left,top=width/2-91*scale,height/2+int(y)*scale
        right,bottom=left+189*scale,top+22*scale
        assert 0<=left<right<=width and 0<=top<bottom<=height
        if rects: assert top>rects[-1][3]
        rects.append((left,top,right,bottom))
print('Verified 1836 unchanged files, 4 replacements, 14 additions, 8 actions and six viewport calculations.')
