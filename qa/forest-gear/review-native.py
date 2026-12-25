"""Compare two data archives in one build of the repository renderer."""
from pathlib import Path
import json
from sfpipe import native, sdf

out = Path('forest-review').resolve()
root = Path('../forest-build/source-tree').resolve()
catalog = json.loads(Path('qa/forest-gear/catalog.json').read_text())[3:11]
origtex=[
'STEEL =SWORD LITESWIP SHADDAGR',
'STEEL =SWORD LITESWIP SHADSWRD',
'STEEL =PICK LITESWIP RED',
'DSTEEL =MACE LITESWIP SHADSWRD',
'STEEL WHITE WHITE WHITE',
'WOODSHIN =PICK =HAMMER =ARROW',
'STEEL =PICK LITESWIP ORANGE',
'STEEL DWHITE DSTEEL =SHIELD0'
]
room = 'room CELLR003 WALLSET0 0 0 17 0 1 1 all'
archives = {'before': root/'datafile.sdf', 'after': root/'review.sdf'}
for phase, archive in archives.items():
    packed = sdf.Archive(archive)
    for name in (out/'files.txt').read_text().splitlines():
        path = Path(name) if phase == 'after' else root/name
        assert packed.read(path.name) == path.read_bytes(), name

def run(phase, orders, size):
    native.run(root/'sfpreview', archives[phase], orders, size, timeout=300)
    for raw in out.glob('*.raw'):
        im = native.picture(raw.with_suffix(''))
        assert im.getbbox(), raw.name
        im.save(raw.with_suffix('.png'))

def slot(name, tex):
    return f'slot 0 {name} {tex} 16777215'

# Gather positions without taking extra shots. Use the same set of points for both archives.
for phase in archives:
    orders = []
    for i,(new,old,_) in enumerate(catalog):
        orders += ['clear', slot(new, ' '.join([new]*4)), 'frames 0 0 0 0 0',
                   f'dump {out}/{phase}-{i}.txt']
    run(phase,orders,(300,300))

# One shared target and distance for all three versions in each family.
for phase in archives:
    orders = []
    for i,(new,old,_) in enumerate(catalog):
        new_slot = slot(new, ' '.join([new]*4))
        old_slot = slot(old, origtex[i])
        orders += ['clear','frames 0 0 0 0 0',old_slot,'measure',new_slot]
        for variant in archives:
            points = (out/f'{variant}-{i}.txt').read_text().splitlines()[1:]
            orders += ['point '+p for p in points if p.strip()]
        orders += ['aim 180 8 0.81',f'shot {out}/{phase}-model{i}']
        if phase == 'after':
            orders += [old_slot, f'shot {out}/original-model{i}']
        if i == 7:
            orders += [new_slot,'aim 145 15 0.81',f'shot {out}/{phase}-angle']
    run(phase,orders,(600,600))
    poses = [2,3,4,5,6,37,8,39,7,9]
    run(phase,[room]+[f'fgear {v} {out}/{phase}-held{v}' for v in poses],(560,560))
    orders = [room]
    if phase == 'before':
        orders.append(f'foresticons 0 {out}/original-inventory')
    orders.append(f'foresticons 1 {out}/{phase}-inventory')
    run(phase,orders,(900,640))
