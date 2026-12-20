"""Set the shipped controller camera bindings to the right stick.

CONFIG.DAT stores separate joystick bindings for each local player. This runs
on the packaged default only and never edits a player's external configuration.
"""
from pathlib import Path
import sys

data = Path(sys.argv[1])
cfg = data / "CONFIG.DAT"
raw = bytearray(cfg.read_bytes())
if len(raw) < 380:
    raise ValueError("Unexpected CONFIG.DAT size")

# WCONTROL stores joystick camera bindings at offsets 24..27 in each
# 32-byte player record. SDL right-stick U/D/L/R map to 25/28/24/27.
for player in range(4):
    start = 256 + 32 * player + 24
    raw[start:start + 4] = bytes((25, 28, 24, 27))
cfg.write_bytes(raw)
assert all(cfg.read_bytes()[280 + 32*p:284 + 32*p] == bytes((25,28,24,27))
           for p in range(4))
print("Default camera bindings: right stick for all local players")
