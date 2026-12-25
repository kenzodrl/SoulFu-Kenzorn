from pathlib import Path
from sfpipe import native
root=Path('../forest-build/source-tree').resolve();out=Path('forest-review').resolve();out.mkdir(exist_ok=True)
native.run(root/'sfpreview',root/'datafile.sdf',['room CELLR003 WALLSET0 0 0 17 0 1 1 all',f'foresticons 0 {out}/inventory-original',f'foresticons 1 {out}/inventory-forest'],(900,640),timeout=180)
for n in ['inventory-original','inventory-forest']:
 p=out/n;native.picture(p).save(p.with_suffix('.png'))
