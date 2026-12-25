from sfpipe import native
from PIL import Image
from pathlib import Path
root=Path('../stage/source-tree').resolve()
out=Path('proof').resolve();out.mkdir(exist_ok=True)
native.run(root/'sfpreview',root/'datafile.sdf',[f'room DESBOSS1 WALLSET0 0 0 17 128 0 0 all',f'scorpstage {out}/scene'],(490,324),timeout=400)
frames=[native.picture(q.with_suffix('')).convert('RGB') for q in sorted(out.glob('scene-*.raw'))]
assert len(frames)==87,len(frames)
frames[0].save(out/'first.png')
frames[35].save(out/'pinch.png')
frames[65].save(out/'sting.png')
frames=[f.quantize(colors=96,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE) for f in frames]
frames[0].save(out/'Escorpiao-agil.gif',save_all=True,append_images=frames[1:],duration=33,loop=0,optimize=True)
(out/'speed.txt').write_text('Visual stage only. Old 60Hz approach: 5.4 units in 128 ticks, 2.53125 units/s. New: 5.4 units in 64 ticks, 5.0625 units/s. DDD and all attacks unchanged. Apply speed and cadence in native gameplay integration.\n')
