from pathlib import Path
from sfpipe import native
root=Path('../stage/source-tree').resolve();out=Path('proof').resolve()
def run(cmd,size):
 native.run(root/'sfpreview',root/'datafile.sdf',cmd,size,timeout=360)
 for raw in out.glob('*.raw'):
  native.picture(raw.with_suffix('')).save(raw.with_suffix('.png'))
room='room CELLR003 WALLSET0 0 0 17 0 1 1 all'
run([room]+[f'fit {j} {out}/fit{j}' for j in [0,30,1,13,2,3,4,5,6,7,17,37,8,9,39]],(480,480))
cmd=[]
for i,(base,n,tex) in enumerate(zip('DAGGER GSWORD BAXE MACE KZSPEAR LBOW HATCHET SHIELD'.split(),'DVFANG DVKHOP DVAXE DVMAUL DVFORK DVBOW DVHATCH DVAEGIS'.split(),['STEEL =SWORD LITESWIP SHADDAGR','STEEL =SWORD LITESWIP SHADSWRD','STEEL =PICK LITESWIP RED','DSTEEL =MACE LITESWIP SHADSWRD','STEEL WHITE WHITE WHITE','WOODSHIN =PICK =HAMMER =ARROW','STEEL =PICK LITESWIP ORANGE','STEEL DWHITE DSTEEL =SHIELD0'])):
 old=f'slot 0 {base} {tex} 16777215';new=f'slot 0 {n} DVALLOY DVALLOY DVALLOY DVALLOY 16777215'
 cmd+=['clear','frames 1 0 0 0 0' if i==5 else 'frames 0 0 0 0 0',old,'measure',new,'measure','aim -36 6 0.82' if i==5 else 'aim 180 8 0.78',f'shot {out}/new{i}',old,f'shot {out}/old{i}']
 if i==7:cmd+=[new,'aim 23 10 0.78',f'shot {out}/back']
 if i==5:
  for a in [0,1,2]:cmd+=['clear',new,f'frames {a} 0 0 0 0','measure',['aim 180 65 0.82','aim -36 6 0.82','aim 180 6 0.82'][a],f'shot {out}/bow{a}']
run(cmd,(316,316))
run([room,f'icons 1 {out}/inventory'],(900,640))
run([room]+[f'vfx {k} {t} {out}/v{k}-{t:02d}' for k in range(5) for t in range(24)],(414,306))
