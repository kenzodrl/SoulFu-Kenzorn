"""Native long hover pursuit + dive evidence against an actual stationary local hero."""
from pathlib import Path
import sys
from sfpipe import sdf,native,room_preview
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
src=sdf.open_source(root/'datafile.sdf')
first=room_preview.orders(src,'JUNGBOS1.SRF',out/'room',{},ticks=0)[0]
native.run(root/'sfpreview',src.path,[first,f'integrationdragon {out}/native-dragon-long-chase.txt'],(64,48),timeout=900)
print((out/'native-dragon-long-chase.txt').read_text())
