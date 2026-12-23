"""Visual edit of the town without Blender: the paths become paved, and the
lawn is lit smoothly. Nothing that a character can feel changes.

  python3 examples/room_pilot.py edit/TOWN000/TOWN000.glb

Shows how any program can edit a room: a GLB is a JSON text and a block of
numbers, and the texture and flags of a slot are properties of a material.
"""
import json
import struct
import sys

path = sys.argv[1]
with open(path, 'rb') as f:
    raw = f.read()
size = struct.unpack_from('<I', raw, 12)[0]
doc, rest = json.loads(raw[20:20 + size]), raw[20 + size:]

slots = {m['extras']['sf_slot']: m['extras'] for m in doc['materials']
         if 'sf_slot' in m.get('extras', {})}
slots[10]['sf_texture'] = 'FLOOR'
slots[8]['sf_flags'] += ' SMOOTH'

text = json.dumps(doc, separators=(',', ':')).encode()
text += b' ' * (-len(text) % 4)
with open(path, 'wb') as f:
    f.write(struct.pack('<4sII', b'glTF', 2, 20 + len(text) + len(rest)))
    f.write(struct.pack('<I4s', len(text), b'JSON') + text + rest)
