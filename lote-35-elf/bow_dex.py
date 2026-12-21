"""Switch all Bow and Long Bow arrows to Dexterity, before generating the preview."""
from pathlib import Path
import sys

def main(data):
    path = data / "PARROW.SRC"
    src = path.read_bytes()
    old = b"damage = damage + (owner.str/10)"
    new = b"damage = damage + (owner.dex/10)"
    if src.count(old) != 1 or src.count(new):
        raise ValueError("Unexpected bow damage formula")
    result = src.replace(old, new, 1)
    if result.count(new) != 1 or result.replace(new, old, 1) != src:
        raise ValueError("Bow migration touched unrelated code")
    path.write_bytes(result)

if __name__ == "__main__":
    main(Path(sys.argv[1]))
