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
      mouse_shop = WindowYesBox(mouse_shop, 10.0, 10.0)
      if(camera_preset == 250)
        SystemSet(SYS_PLAYERDEVICE, player, PLAYER_DEVICE_BUTTON_MOVE_UP, 25)
        SystemSet(SYS_PLAYERDEVICE, player, PLAYER_DEVICE_BUTTON_MOVE_DOWN, 28)
        SystemSet(SYS_PLAYERDEVICE, player, PLAYER_DEVICE_BUTTON_MOVE_LEFT, 24)
        SystemSet(SYS_PLAYERDEVICE, player, PLAYER_DEVICE_BUTTON_MOVE_RIGHT, 27)
        ButtonSound()
      camera_preset = ButtonImage(camera_preset, 11.0, 10.0, 7.0, 1.0, "R-Stick")
    else
      camera_preset = 0
      mouse_shop = WindowYesBox(mouse_shop, 17.0, 10.0)
      WindowImage(0.0, 0.0, 0.0, 0.0, NULL, NULL, 0)'''
assert src.count(old) == 1
path.write_text(src.replace(old, new), encoding='latin1')

# A zero in an old record means unbound. Only the row the user clicked
# should be waiting for the next input. Preserve its old value until then.
src = path.read_text(encoding='latin1')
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
src = src[:start] + joy + src[stop:]
assert src.count('pad_listen = 0') == 5
path.write_text(src, encoding='latin1')
