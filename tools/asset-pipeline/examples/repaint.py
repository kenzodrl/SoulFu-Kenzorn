"""Real change of a texture: yellow becomes red, the size stays.

  python3 examples/repaint.py edit/textures/DYELLOW.png
"""
import sys

from PIL import Image

path = sys.argv[1]
with Image.open(path) as image:
    r, g, b, a = image.convert('RGBA').split()
g = g.point(lambda v: int(v * 0.45))
Image.merge('RGBA', (r, g, b, a)).save(path)
