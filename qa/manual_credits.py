"""Add a Kenzorn credit panel to a copy of the historical SoulFu manual."""
from pathlib import Path
import sys

ANCHOR = b'<b><font size="5">Credits</font></b>'
CREDITS = (
    b'<section aria-labelledby="kenzorn-credits">\n'
    b'  <h2 id="kenzorn-credits">SoulFu: Kenzorn Credits</h2>\n'
    b'  <p><strong>Kenzo Luckmann</strong>: Kenzorn project lead.</p>\n'
    b'  <p>Kenzorn builds on the original SoulFu by <strong>Aaron Bishop</strong> and '
    b'the work of the SoulFu: Back From The Dead community.</p>\n'
    b'</section>\n\n'
)


def add(source):
    assert source.count(ANCHOR) == 1 and b'id="kenzorn-credits"' not in source
    newline = b"\r\n" if b"\r\n" in source else b"\n"
    panel = CREDITS.replace(b"\n", newline)
    output = source.replace(ANCHOR, panel + ANCHOR, 1)
    assert output.replace(panel, b"", 1) == source
    assert b"<b>Aaron Bishop</b>" in output
    return output


if __name__ == "__main__":
    original, target = map(Path, sys.argv[1:])
    target.write_bytes(add(original.read_bytes()))
    print("Verified separate Kenzorn credits and byte-identical original manual content.")
