"""Restore player mana at respawn and tune only the Wizard's native regeneration."""
from pathlib import Path
import sys

def replace_once(path, old, new):
    text = path.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise SystemExit(f"{path}: expected exactly one mana patch anchor")
    path.write_text(text.replace(old, new), encoding="utf-8")

root = Path(sys.argv[1])
replace_once(
    root / "WSTATUS.SRC",
    "              binding.hits = binding.hitsmax\n              binding.hitstap = 0\n",
    "              binding.hits = binding.hitsmax\n              binding.hitstap = 0\n"
    "              binding.manatap = 0\n              binding.mana = binding.manamax\n",
)
replace_once(
    root / "MREGEN.SRC",
    "  int self\n  self = FindSelf()\n  if(self.class == CLASS_WIZARD)\n    self.tetimer = (1800-(self.int*15))\n",
    "  int self, intellect\n  self = FindSelf()\n  if(self.class == CLASS_WIZARD)\n"
    "    // At 16 ms per tick: 7.68s at INT 0, down to 2.88s at INT 50.\n"
    "    intellect = self.int\n    if(intellect > 50)\n      intellect = 50\n"
    "    self.tetimer = 480-(intellect*6)\n",
)
