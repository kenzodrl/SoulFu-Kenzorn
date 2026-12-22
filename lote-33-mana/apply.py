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
regen=root / "MREGEN.SRC"
replace_once(
    regen,
    "int Event()\n  int self\n  self = FindSelf()\n",
    "int Event()\n  int self, intellect, interval\n  self = FindSelf()\n"
    "  intellect = self.int\n"
    "  if(self.class == CLASS_WIZARD)\n"
    "    if(intellect > 50)\n"
    "      intellect = 50\n"
    "    interval = intellect * 6\n"
    "    interval = 480 - interval\n"
    "  else\n"
    "    interval = intellect * 10\n"
    "    interval = 1800 - interval\n"
    "  self.tetimer = interval\n",
)
replace_once(regen, "  PlayerManaTimer()\n", "")
