"""Install the Priest-only skill wheel after all shared UI and item patches."""
from pathlib import Path
import base64, hashlib, json, shutil, sys
here = Path(__file__).parent
root = Path(sys.argv[1])
data, src = root/'datadir', root/'source'

def sub(path, old, new):
    s = path.read_text('latin1')
    assert s.count(old) == 1, (path, old, s.count(old))
    path.write_text(s.replace(old, new), 'latin1')

for name in ('gesture','native'):
    shutil.copyfile(here/(name+'.h'), src/('kz_priest_'+name+'.h'))
for p in (src/'runsrc.c',data/'DEFINE.TXT'):
    s=p.read_text('latin1')
    assert 'SYS_PRIESTWHEEL' not in s
    assert not any(x.lstrip().startswith('#define SYS_') and len(x.split())>2 and
                   x.split()[2]=='245' for x in s.splitlines())
    sub(p,'#define SYS_MODELCHECKHACK','#define SYS_PRIESTWHEEL            245\n#define SYS_MODELCHECKHACK')
sub(src/'runsrc.c',
    '                    case SYS_TINKERWHEEL:\n                        i = kz_wheel_read(j,k);',
    '                    case SYS_PRIESTWHEEL:\n                        i = kz_priest_read(j,k);\n'
    '                        break;\n                    case SYS_TINKERWHEEL:\n                        i = kz_wheel_read(j,k);')
p=src/'charact.c'
sub(p,'#include "kz_wheel.h"\nvoid character_local_player_control',
      '#include "kz_wheel.h"\n#include "kz_priest_native.h"\nvoid character_local_player_control')
sub(p,'        character = local_player_character[i];\n        if(kz_wheels[i].open',
      '        character = local_player_character[i];\n'
      '        kz_priest_sync(i,character,character < MAX_CHARACTER && main_character_on[character] &&\n'
      '                       main_character_data[character][82] && main_character_data[character][204]==KZ_PRIEST_CLASS);\n'
      '        if(!player_device_controls_active[i]) kz_priest_cancel(kz_priest_state+i);\n'
      '        if(kz_wheels[i].open')
sub(p,'int on_dial=kz_wheel_input(i,character_data);',
      'int on_dial=kz_wheel_input(i,character_data);\n'
      '                    if(kz_priest_init[i]) on_dial |= kz_priest_input(i,character_data);')
sub(data/'DEFINE.TXT','// 5 is unused\n#define ITEM_HIDE', '#define ITEM_PRIEST_RITES     5\n#define ITEM_HIDE')
sub(data/'ITEMREG.SRC','  // 5 is unused\n  RegisterItem(ITEM_HIDE',
    '  RegisterItem(ITEM_PRIEST_RITES,    "FILE:KZPRITES.RUN","FILE:=IPRITES.RGB", NULL, -1, ITEM_FLAG_ITEM | ITEM_FLAG_SPECIAL, 0, 0, 0, 0, 0)\n  RegisterItem(ITEM_HIDE')
sub(data/'CPLAYER.SRC','    self.item01 = ITEM_KISS\n    self.item02 = ITEM_HEAL\n    self.item03 = ITEM_HEAL\n    self.item04 = ITEM_HEAL\n    self.item05 = ITEM_FOOD\n',
                       '    self.item01 = ITEM_TALK\n    self.item02 = ITEM_HEAL\n    self.item03 = ITEM_HEAL\n    self.item04 = ITEM_HEAL\n    self.item05 = ITEM_FOOD\n')
sub(data/'CPLAYER.SRC','  self.eqspec2 = ITEM_TALK\n  self.item00 = ITEM_PRAY',
    '  self.eqspec2 = ITEM_TALK\n  if(self.class == CLASS_HEALER)\n    self.eqspec2 = ITEM_PRIEST_RITES\n  self.item00 = ITEM_PRAY')
sub(data/'WSTATUS.SRC','        KZWHEEL.Draw(self, binding, player)\n',
    '        KZWHEEL.Draw(self, binding, player)\n'
    '    if(binding.class == CLASS_HEALER && !gem0 && !gem3)\n'
    '      KZPRITES.Draw(self, binding)\n')
shutil.copyfile(here/'wheel.src', data/'KZPRITES.SRC')
shutil.copyfile(here/'bolt.src', data/'KZPBOLT.SRC')
shutil.copyfile(here/'sanc.src', data/'KZPSANC.SRC')
assets=json.loads((here/'assets.json').read_text())
assert {a['name'] for a in assets}=={'=KPBOLT.PCX','=KPSANC.PCX','=KPWARD.PCX','=KPCLNS.PCX','=KPBLES.PCX','=KPCONS.PCX','=KPLOCK.PCX'}
def resize_glyph(raw):
    # The renderer rejects 48x48 textures even when the SDF decodes them.
    # Keep the hand-drawn indexed colors and the transparent first pixel.
    def u16(offset):
        return int.from_bytes(raw[offset:offset+2], 'little')
    assert u16(4) == u16(6) == 0 and u16(8) == u16(10) == 47
    assert raw[65] == 1 and u16(66) == 48
    rows, pos = [], 128
    for _ in range(48):
        row = []
        while len(row) < 48:
            assert pos < len(raw)-769
            tag = raw[pos]
            pos += 1
            if tag >= 192:
                assert tag > 192 and pos < len(raw)-769
                row.extend([raw[pos]] * (tag & 63))
                pos += 1
            else:
                row.append(tag)
        assert len(row) == 48
        rows.append(row)
    assert pos == len(raw)-769 and rows[0][0] == 0
    assert len({v for row in rows for v in row}) > 2
    header = bytearray(raw[:128])
    for off, value in ((8,63),(10,63),(66,64),(70,64),(72,64)):
        header[off:off+2] = value.to_bytes(2, 'little')
    pixels = bytearray()
    for y in range(64):
        for x in range(64):
            v = rows[y*48//64][x*48//64]
            if v >= 192:
                pixels.append(193)
            pixels.append(v)
    return bytes(header) + pixels + raw[-769:]

for icon in assets:
    raw=base64.b64decode(icon['base64'],validate=True)
    assert hashlib.sha256(raw).hexdigest()==icon['sha256']
    assert raw[:4]==b'\x0a\x05\x01\x08' and raw[-769:-765]==b'\x0c\xff\x00\xff'
    assert not (data/icon['name']).exists()
    (data/icon['name']).write_bytes(resize_glyph(raw))

# Power-of-two native icon with a gold cross, independent from wheel glyphs.
p = [[0]*32 for _ in range(32)]
for y in range(3,29):
    for x in range(4,28):
        d = abs(x-16)+abs(y-15)
        if d <= 14:
            p[y][x] = 1 if d >= 13 else 2
        if ((14 <= x <= 17 and 7 <= y <= 24) or (8 <= x <= 23 and 12 <= y <= 15)) and d <= 12:
            p[y][x] = 3 if x == 14 or y == 12 else 4
h = bytearray(128)
h[:4] = bytes((10,5,1,8))
h[8] = h[10] = 31
h[12] = h[14] = 72
h[65:69] = bytes((1,32,0,1))
palette = bytes.fromhex("ff00ff 333040 49304f d6a948 ffe8a0") + bytes(251*3)
(data/'=IPRITES.PCX').write_bytes(h + bytes(v for row in p for v in row) + bytes((12,)) + palette)
