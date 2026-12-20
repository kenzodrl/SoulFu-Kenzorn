"""Add an opt-in camera preset for existing profiles. Leave other bindings alone."""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / 'WCONTROL.SRC'
src = path.read_text(encoding='latin1')
assert 'stat02l' not in src
src = '#define camera_preset self.stat02l\n' + src
assert src.count('  player = self.z') == 1
src = src.replace('  player = self.z', '  player = self.z\n  camera_preset = 0')
old = '''    mouse_shop = WindowYesBox(mouse_shop, 17.0, 10.0)'''
new = '''    if((device>>8) > 1)
      mouse_shop = WindowYesBox(mouse_shop, 10.35, 10.0)
      if(camera_preset == 250)
        SystemSet(SYS_PLAYERDEVICE, player, PLAYER_DEVICE_BUTTON_MOVE_UP, 25)
        SystemSet(SYS_PLAYERDEVICE, player, PLAYER_DEVICE_BUTTON_MOVE_DOWN, 28)
        SystemSet(SYS_PLAYERDEVICE, player, PLAYER_DEVICE_BUTTON_MOVE_LEFT, 24)
        SystemSet(SYS_PLAYERDEVICE, player, PLAYER_DEVICE_BUTTON_MOVE_RIGHT, 27)
        ButtonSound()
      camera_preset = ButtonImage(camera_preset, 11.8, 10.0, 8.2, 1.0, "R-Stick")
    else
      camera_preset = 0
      mouse_shop = WindowYesBox(mouse_shop, 19.0, 10.0)
      WindowImage(0.0, 0.0, 0.0, 0.0, NULL, NULL, 0)'''
assert src.count(old) == 1
src = src.replace(old, new)

# A zero in an old record means unbound. Only the row the user clicked
# should be waiting for the next input. Preserve its old value until then.
assert 'stat03l' not in src
src = '#define pad_listen self.stat03l\n' + src
src = src.replace('  camera_preset = 0\n  device =', '  camera_preset = 0\n  pad_listen = 0\n  device =')
src = src.replace('    device = i << 8\n', '    device = i << 8\n    pad_listen = 0\n    camera_preset = 0\n')
src = src.replace('      if(camera_preset == 250)\n', '      if(camera_preset == 250)\n        pad_listen = 0\n')
src = src.replace('  if(i != (old_device >> 8))\n', '  if(i != (old_device >> 8))\n    pad_listen = 0\n    camera_preset = 0\n')
start = src.index('    // Joystick device...')
stop = src.index('    // Keyboard device...',start)
joy = src[start:stop]
assert joy.count('SystemSet(SYS_PLAYERDEVICE, player, i, 0)') == 1
joy = joy.replace('SystemSet(SYS_PLAYERDEVICE, player, i, 0)', 'pad_listen = i+1')
assert joy.count('      if(current == 0)\n        lastkey') == 1
joy = joy.replace('      if(current == 0)\n        lastkey', '      if(pad_listen == (i+1))\n        current = 0\n        lastkey')
joy = joy.replace('          current = lastkey\n', '          pad_listen = 0\n          current = lastkey\n')
joy = joy.replace('        StringAppend(String(0), "???", 16)',
                  '''        if(pad_listen == (i+1))
          StringAppend(String(0), "???", 16)
        else
          StringAppend(String(0), "None", 16)''')
src = src[:start] + joy + src[stop:]
assert src.count('pad_listen = 0') == 5
# Center the four wider panels. Limit only their local scale so the panels
# remain separate even at 4:3 with the largest font setting.
src = src.replace('int    i, self, joystick_count, old_device', 'int    i, self, joystick_count, old_device, prior_scale')
src = src.replace('  // Title bar', '''  prior_scale = SystemGet(SYS_WINDOWSCALE, 0, 0)
  if(prior_scale > 2040)
    SystemSet(SYS_WINDOWSCALE, 0, 0, 2040)
  // Title bar''')
src = src.replace('WindowBorder(FALSE, -9.0, -5.5, 18, 11, BORDER_FULL)', 'WindowBorder(FALSE, -10.0, -5.5, 20, 11, BORDER_FULL)')
src = src.replace('WindowMiniList(9.0, 0.0, 9,', 'WindowMiniList(9.0, 0.0, 11,')
src = src.replace('WindowImage(9.0, i+1, 9.0,', 'WindowImage(9.0, i+1, 11.0,')
src = src.replace('  SaveBindings()\n', '  SaveBindings()\n  if(prior_scale > 2040)\n    SystemSet(SYS_WINDOWSCALE, 0, 0, prior_scale)\n')
assert src.count('prior_scale') == 5 and '"None"' in src
path.write_text(src, encoding='latin1')
