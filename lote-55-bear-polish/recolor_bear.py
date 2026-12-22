"""Opaque 64x64 fur atlas. Keep alpha and all 13 material swatch indices."""
from PIL import Image
from pathlib import Path
import sys
p=Path(sys.argv[1]); im=Image.open(p).convert('RGBA')
# Walnut / chestnut, warm cream muzzle, ink-black details, olive leaf.
palette=[(116,76,51),(151,105,74),(75,46,34),(99,61,43),(194,149,101),(40,28,24),(73,47,37),(71,83,30),(126,147,58),(51,33,23),(174,130,66),(26,20,17),(238,209,151)]
assert im.size==(64,64)
for y in range(64):
 for x in range(64):
  k=min(12,4*(y//16)+x//16)
  im.putpixel((x,y),(*palette[k],255))
im.save(p)
