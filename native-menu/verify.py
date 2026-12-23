from pathlib import Path
from refresh import submenus,version
import sys,re
before,after=map(Path,sys.argv[1:])
def files(folder):
    return {p.name:p.read_bytes() for p in folder.iterdir()}
a,b=files(before),files(after)
assert len(a)==2075 and {'KZBAG.SRC','KZBAG.RUN','KZPRITES.SRC','KZPBOLT.SRC','KZPSANC.SRC','=IPRITES.PCX','=KPBOLT.PCX','=KPSANC.PCX','=KPSRING.PCX','=KPFRAME.PCX','=KPFOCUS.PCX','=KPWGLO.PCX','=KPBGLO.PCX','KZPGLOW.SRC','KZPGLOW.RUN','=KPWARD.PCX','=KPCLNS.PCX','=KPBLES.PCX','=KPCONS.PCX','=KPLOCK.PCX','KZPRIEST.SRC','KZPRIEST.RUN','KZGEAR.SRC','KZGEAR.RUN','KZSNIPER.DDD','KZBAZOOK.DDD','=KZACID.PCX','=KZREC.PCX','TOWN004.SRF','KZWILDBW.DDD','KZWILD.PCX','=IWILD.PCX','KZTAME.SRC','KZTAME.RUN','=ITAME.PCX','=IDRUID.PCX','=IDBEAR.PCX','=IDHUMAN.PCX','=IDSWIPE.PCX','=IDSLAM.PCX','KZDRUID.SRC','KZDRUID.RUN','KZDWOLF.DDD','KZDSPID.DDD','KZDBEAR.DDD','KZBEAR.PCX','=KDWWOLF.PCX','=KDWSPID.PCX','=KDWBEAR.PCX','=KDWBAT.PCX','=KDWDRAC.PCX','KZDBAT.DDD','KZDDRACO.DDD','KZDWEB.SRC','KZDWEB.RUN','KZDFIRE.SRC','KZDFIRE.RUN','KZDAIR.SRC','KZDAIR.RUN','KZDBEARF.SRC','KZDBEARF.RUN','KZDSHIFT.SRC','KZDSHIFT.RUN','=KWFRAME.PCX'}<=a.keys() and a.keys()<=b.keys()
assert {'KZDWFBOD.DDD','KZDBTBOD.DDD','KZWLFUR.PCX','KZWLMANE.PCX','KZSPBARK.PCX','KZSPGOLD.PCX','KZBTSLAT.PCX','KZBTGOLD.PCX','KZDRJADE.PCX','KZDRIVRY.PCX','KZWLJWL.DDD','KZSPJWL.DDD','KZBTJWL.DDD','KZDRJWL.DDD','KZJEWEL.PCX','CVILLAGE.SRC','CVILLAGE.RUN','KZAPRON.DDD','KZAPRON.PCX','KZSTRAWH.DDD','KZSTRAW.PCX'}<=a.keys()
assert {n for n in a if a[n]!=b[n]}=={n+'.'+ext for n in ['WMAIN','WSCREEN','WBUBBLE']+submenus for ext in ('SRC','RUN')}
assert {'KZBANNER.JPG','KZCAP.JPG','KZLEAF.JPG','KZPATH.JPG','KZPLAST.JPG','KZPOND.JPG','KZROOF1.JPG','KZROOF2.JPG','KZTREE.JPG','KZTRUNK.JPG','KZWINDOW.JPG'}<=a.keys()
assert {n+'.'+e for n in ('CNKGRDN','CNKSMTH','CNKMARK','CNKELF','CNKELDR','CNKFARM','CNKTRAV','CNKGRDS','KZNPC','KZTALK','KZFLAG') for e in ('SRC','RUN')}<=a.keys()
assert b'FILE:=KZACID.RGB' in b['WSTATUS.RUN']
tiles={'KZ'+group+str(i)+'.JPG' for group,count in [('A',2),('B',2),('M',8),('D',8)] for i in range(count)}
assert b.keys()-a.keys()==tiles|{n+'.'+e for n in ('KZINTRO','KZBACK','KZSKIN') for e in ('SRC','RUN')}
code=b['WMAIN.RUN']+b['KZINTRO.RUN']+b['KZBACK.RUN']
for tile in tiles:
    assert ('FILE:'+tile[:-4]+'.RGB').encode() in code
assert b'FILE:KZINTRO.RUN' in b['WSCREEN.RUN']
main=b['WMAIN.SRC'].decode('latin1')
actions=a['WMAIN.SRC'].decode('latin1').split('  // Button actions')[1].split('  // Title bar')[0]
assert actions in re.sub(r'^ +Spawn\(WINDOW, .*"FILE:KZBACK.RUN"\)\n','',main,flags=re.M)
assert b'FILE:WBUBBLE.RUN' in code and ('SoulFu: Kenzorn v'+version).encode() in code
assert b'v0.5.0' not in code
bubble=b['WBUBBLE.SRC']
assert bubble.split(b'Refresh()')[0]==a['WBUBBLE.SRC'].split(b'Refresh()')[0]
for tag in [b'Window3DModel(',b'Window3DPosition(',b'StringLanguage(259 + message)',b'RollDice(']:
    assert [l for l in bubble.splitlines() if tag in l]==[l for l in a['WBUBBLE.SRC'].splitlines() if tag in l]
for name in submenus:
    assert b'KZSKIN.Panel(' in b[name+'.SRC']
    assert b'KZSKIN.PANEL' in b[name+'.RUN']
    for tag in (b'Window3DModel(',b'Window3DPosition(',b'ModelSetup('):
        assert [l for l in a[name+'.SRC'].splitlines() if tag in l]==[l for l in b[name+'.SRC'].splitlines() if tag in l]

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
print(f'Verified {sum(a[n]==b[n] for n in a)} unchanged files, 26 replacements, 26 additions, 8 actions and six viewport calculations.')
assert all(token not in main for token in ['kzclassic','"Languages"','SYS_KEYPRESSED, 58','KZSKIN.Rect','FILE:=FRANCE','TitleBar('])
assert main.count('KZSKIN.Caption(')==5
for label in ('Kenzorn Lead: Kenzo Luckmann', 'Original SoulFu: Aaron Bishop', 'Original Game Copyright 2007'):
    assert label in main and label.encode() in b['WMAIN.RUN']
assert main.index('Kenzo Luckmann') < main.index('Aaron Bishop')
assert 'www.AaronBishopGames.com' not in main
network=b['WNETMAP.SRC'].decode('latin1')
assert '-Aaron' not in network and 'aaronbishop.com' not in network
assert 'off in this build.' in network
assert all(main.count('FILE:KZM%d.RGB'%i)==1 for i in range(8))
assert 'FILE:=FRANCE' not in str(b['WMAIN.RUN'])
assert b'shade = 6425609' in b['KZSKIN.SRC']
assert b'5699333' not in b['KZSKIN.SRC']
assert b'(u*333.0)' in bubble and b'(u*28.0)' in bubble
for n in ['WMONEY','WSETTING','WLEAVE','WCLOSER']:
    assert b'KZSKIN.ACTION' in b[n+'.RUN']
print('Checked five live footer lines, menu texture count, language navigation, ledge coordinates and button palette.')
