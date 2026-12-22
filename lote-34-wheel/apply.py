"""Install the Priest-only skill wheel after all shared UI and item patches."""
from pathlib import Path
import base64, hashlib, json, math, shutil, sys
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
      '        if(!player_device_controls_active[i]) kz_priest_abort(i);\n'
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
# Preserve the original SoulFu inventory heart frame and reuse only the
# neutral lock badge. The six spell glyphs have their own cartoony artwork.
for dest, original in {'IPRITES':'IKISS', 'KPLOCK':'MPLOCK'}.items():
    shutil.copyfile(data/f'={original}.PCX', data/f'={dest}.PCX')
glyphs = json.loads((here/'cartoon-assets.json').read_text())
glyphs += json.loads((here/'wheel-trim.json').read_text())
sizes = {'=KPBOLT.PCX':32, '=KPSANC.PCX':32, '=KPWARD.PCX':64,
         '=KPCLNS.PCX':32, '=KPBLES.PCX':32, '=KPCONS.PCX':32,
         '=KPFRAME.PCX':128, '=KPFOCUS.PCX':64}
assert len(glyphs) == len(sizes) and {g['name'] for g in glyphs} == set(sizes)
for glyph in glyphs:
    raw = base64.b64decode(glyph['base64'], validate=True)
    n = sizes[glyph['name']]
    assert glyph['size'] == n and len(raw) == 128+n*n+769
    assert hashlib.sha256(raw).hexdigest() == glyph['sha256']
    assert raw[:4] == bytes((10,5,1,8)) and raw[65] == 1
    assert raw[8] == raw[10] == n-1 and raw[66] == n
    assert raw[-769:-765] == bytes((12,255,0,255))
    assert raw[128] == 0 and max(raw[128:-769]) < 192
    (data/glyph['name']).write_bytes(raw)

# Native indexed texture: dark outline, gold band, ivory glints, transparent center.
# The diameter at the main band in world units matches Sanctuary's 4-unit radius.
h = bytearray(128)
h[:4] = bytes((10,5,1,8))
h[8] = h[10] = 63
h[12] = h[14] = 72
h[65:69] = bytes((1,64,0,1))
pixels = bytearray()
for y in range(64):
    for x in range(64):
        dx, dy = x-31.5, y-31.5
        r = math.hypot(dx,dy)
        v = 0
        if 24.4 <= r <= 30.8:
            v = 1
        if 25.3 <= r <= 29.6:
            v = 2
        if 26.1 <= r <= 28.2:
            v = 3
        if 25.2 <= r <= 30.7 and abs(math.sin(4*math.atan2(dy,dx))) < .24:
            v = 4
        if 20.2 <= r <= 21.1:
            v = 2
        pixels.append(v)
palette = bytes.fromhex("ff00ff 432330 d88c37 ffd16e fff4ba") + bytes(251*3)
(data/'=KPSRING.PCX').write_bytes(h + pixels + bytes((12,)) + palette)

# Prioritize an explicit, class-specific quick equip path before generic
# DirectUsage. These two skills have to go into a mapped slot, not cast from the bag.
p=data/'WSTATUS.SRC'
sub(p, 'int RowIcon(int icon_index, float x, float y)',
    """int PriestQuickEquip(int actor, int source, int item, int action)
  int self, slot
  self = FindSelf()
  if(self.stat09h == 217)
    self.stat08l = 5
    self.stat08h = actor.class
  if(source < 224 || source >= 240)
    return FALSE
  if(item != ITEM_PRIEST_RITES && item != ITEM_PRAY)
    return FALSE
  if(!actor)
    return FALSE
  if(actor.class != CLASS_HEALER)
    return FALSE
  slot = 245
  if(item == ITEM_PRAY)
    if(actor.eqspec2 == ITEM_PRIEST_RITES || actor.eqspec1 == ITEM_NONE)
      slot = 244
  if(item == ITEM_PRIEST_RITES && actor.eqspec2 != ITEM_NONE && actor.eqspec1 == ITEM_NONE)
    slot = 244
  if(action == PLAYER_DEVICE_BUTTON_SPECIAL1)
    slot = 244
  if(action == PLAYER_DEVICE_BUTTON_SPECIAL2)
    slot = 245
  icon_from = 65535
  if(self.stat09h == 217)
    self.stat08l = 6
    self.stat09l = slot
  IconSwap(source,slot)
  if(self.stat09h == 217)
    self.stat08l = 7
  return TRUE

int RowIcon(int icon_index, float x, float y)""")
s=p.read_text('latin1')
needle='              // Try to do the direct usage for this item...\n'
assert s.count(needle)==2
pieces=s.split(needle)
p.write_text(pieces[0]+
    needle+pieces[1]+
    '              if(PriestQuickEquip(binding,icon_index,item_type,255))\n'
    '                return item_type\n'+needle+pieces[2], 'latin1')

# Consume controller quick-equip in Refresh before RowIcon paints or handles
# mouse input. Keep the original bag coordinate layout and all shop semantics.
sub(p, '    compare_item = ITEM_NONE\n    compare_hands = 0\n    // Title bar',
    """    if(self.stat09h == 217)
      self.stat08l = 1
    if(joy_mode && gem3 && !shop_on && joy_hit < 4)
      if(self.stat09h == 217)
        self.stat08l = 2
      if(!SystemGet(SYS_LOCALPLAYERINPUT, player, PLAYER_DEVICE_BUTTON_ITEMS_DOWN))
        if(self.stat09h == 217)
          self.stat08l = 3
        if(joy_y >= 5 && joy_y <= 7 && joy_x <= 5)
          icon_index = 224 + joy_x + ((joy_y-5)*6)
          if(joy_y == 7)
            if(joy_x == 0 || joy_x == 5)
              icon_index = 255
            else
              icon_index--
          if(self.stat09h == 217)
            self.stat08l = 4
            self.stat09l = icon_index
          if(icon_index >= 224 && icon_index < 240 && icon_drag != icon_index)
            temp = FileReadByte(binding, icon_index)
            if(PriestQuickEquip(binding,icon_index,temp,joy_hit))
              joy_hit = 255

    compare_item = ITEM_NONE
    compare_hands = 0
    // Title bar""")
