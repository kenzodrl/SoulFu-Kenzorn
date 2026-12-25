from pathlib import Path
from sfpipe import native
root=Path('../forest-build/source-tree').resolve();out=Path('forest-review').resolve()
p=out/'armor-inventory-painted'
native.run(root/'sfpreview',root/'datafile.sdf',['room CELLR003 WALLSET0 0 0 17 0 1 1 all',f'foresticons 1 {p}'],(900,640),timeout=180)
native.picture(p).save(p.with_suffix('.png'))
