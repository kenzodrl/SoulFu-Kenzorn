"""Static audit of the patched tree: no item slot is handled as one byte."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
source, data = root/'source', root/'datadir'
def text(p): return p.read_bytes().decode('latin-1').replace('\r\n', '\n')
def code(p): return re.sub(r'//[^\n]*', '', text(p))

limit = int(re.search(r'^#define MAX_ITEM_TYPE +(\d+)', text(source/'item.c'), re.M)[1])
define = text(data/'DEFINE.TXT')
last = int(re.search(r'^#define ITEM_LAST +(\d+)', define, re.M)[1])
assert last == limit-1 == 4095, (last, limit)

# Every script property that sits on an item slot goes through the accessor.
props = [(n, t, int(o)) for n, t, o in re.findall(r'^#proper +(\w+) +(\w) +(\d+)', define, re.M)]
assert len(props) <= 256, len(props)
worn = [*range(224, 240), *range(242, 249)]
item = [p for p in props if p[1] == 'E']
assert sorted({o for _, _, o in item} & set(worn)) == worn, item
# Same offsets, other meaning: vehicle angles, and words of windows that hold
# no items.
other = {'kartrol', 'kartpit', 'xtra00w', 'xtra01w', 'xtra02w', 'xtra03w'}
for name, kind, offset in props:
    if offset in worn and name not in other:
        assert kind == 'E', (name, kind, offset)
    assert kind == 'E' or not 616 <= offset < 648, (name, offset)

# No raw byte access to a slot in the scripts. PSHOP clears bytes 146..155 of
# its window with the raw call, and STANDARD reads the actor's name at 144.
raw = []
slot = re.compile(r'File(?:Read|Write)Byte\(([^,\n]+), *([^,\n)]*?\b(?:22[4-9]|23\d|24[2-8]|14[0-5])\b[^,\n)]*)')
for p in sorted(data.glob('*.SRC')):
    for m in slot.finditer(code(p)):
        raw.append((p.stem, m[1].strip(), m[2].strip()))
assert sorted(set(raw)) == [('PSHOP', 'wstatus_data', '140+i'), ('STANDARD', 'self', '144')], raw
shop = code(data/'PSHOP.SRC')
assert re.search(r'if\(i ?< ?6\)\n\s+SystemSet\(SYS_ITEMSLOT, wstatus_data, 140\+i, ITEM_NONE\)\n\s+else\n\s+FileWriteByte\(wstatus_data, 140\+i, 0\)', shop), 'PSHOP clear loop'

# Same for the engine, where items.h is the only place that knows the layout.
bare = re.compile(r'(?:character_data|data|actor|self)\w*(?:\[[^\]]+\])?\[ *(?:22[4-9]|23\d|24[2-8]) *\]')
for p in sorted([*source.glob('*.c'), *source.glob('*.h')]):
    if p.name in ('kz_items.h', 'store.h', 'probe.c', 'runsrc-priest-probe.c'):
        continue
    body = code(p)
    assert 'MAX_ITEM_TYPE)' not in body or '%MAX_ITEM_TYPE' not in body, p.name
    assert not bare.search(body), (p.name, bare.search(body)[0])
    assert 'global_item_index = (unsigned char)' not in body, p.name
# Loot table and metal boxes: 16-bit IDs within the limit, one reader each.
table = (data/'RANDITEM.DAT').read_bytes()
assert len(table) == 384 and all(table[i] | table[i+192] << 8 <= limit-1 for i in range(192)), 'RANDITEM.DAT'
for p in sorted(data.glob('*.SRF')):
    room = p.read_bytes()
    assert room[35] | room[31] << 8 <= limit-1, p.name
readers = {p.stem for p in data.glob('*.SRC') if 'RANDITEM.DAT' in code(p)}
assert readers == {'RANDOM', 'WRAND'}, readers
assert code(data/'RANDOM.SRC').count('RANDITEM.DAT') == 2 and code(source/'room.c').count('srf_file[35] | (srf_file[31]<<8)') == 1
# No script builds or strips a variant with a byte mask on an ID that may be new.
for name in ('RANDOM', 'WRAND', 'IBRAND', 'IDCHANT', 'ILEVITAT'):
    assert not re.search(r'type *& *(?:248|252|\(255)|item *& *(?:248|252)|type *\| *(?:\(|WEAPON|ARMOR)', code(data/f'{name}.SRC')), name
assert not list(data.glob('KZQA*')), 'QA items in the game data'
# "return A op B" without parentheses compiles to "return A".
for name in ('RANDOM', 'WRAND', 'IBRAND', 'IDCHANT', 'ILEVITAT', 'CCHEST', 'GENERIC'):
    for line in re.findall(r'^\s+return +(.+?)\s*$', code(data/f'{name}.SRC'), re.M):
        flat = re.sub(r'"[^"]*"', 's', line)
        while re.search(r'\([^()]*\)', flat):
            flat = re.sub(r'\([^()]*\)', '', flat)
        assert not re.search(r'\w\s*[-+*/%|&<>=!]', flat), (name, line)
print(f'Item audit passed: limit {last}, {len(item)} item properties, {len(props)} of 256 properties, no raw slot access')
