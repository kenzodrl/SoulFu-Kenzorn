#!/usr/bin/env bash
# Adds the QA fixture items to a copy of the final game data. Diagnostic only.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
tree=$1
out=$2
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
"$tree/sdp/sdp" -u -n -i "$tree/datafile.sdf" -o "$tmp/data" >/dev/null
# The fixtures must never reach the shipped data.
if ls "$tmp/data" | grep '^KZQA'; then echo 'QA items in the game data'; exit 1; fi
cp -r "$tmp/data" "$tmp/work"
rm "$tmp/work"/*.RUN
cp "$here"/KZQA*.SRC "$tmp/work/"
# Register them where a production item would be, at the end of ITEMREG.Setup.
python3 - "$tmp/work/ITEMREG.SRC" <<'PY'
import re, sys
raw = open(sys.argv[1], 'rb').read()
last = list(re.finditer(rb'(?m)^  RegisterItem\(ITEM_SPELL_ICE_BRAND,[^\r\n]*(\r?\n)', raw))
assert len(last) == 1
at = last[0]
open(sys.argv[1], 'wb').write(raw[:at.end()]+b'  KZQAITM.Setup()'+at[1]+raw[at.end():])
PY
# A shipped room with a real metal box, set to item 4095 as the editor would.
python3 - "$tmp/data" <<'PY'
import pathlib, sys
data = pathlib.Path(sys.argv[1])
room = bytearray((data/'CELLR007.SRF').read_bytes())
assert room[35] == 45 and room[31] == 0
room[35], room[31] = 4095 & 255, 4095 >> 8
(data/'KZQAROOM.SRF').write_bytes(room)
PY
"$tree/ssc/ssc" -c -i "$tmp/work" > "$tmp/compile.log" 2>&1 || { grep -i error "$tmp/compile.log"; exit 1; }
if grep -i 'ERROR:' "$tmp/compile.log"; then exit 1; fi
cp "$tmp/work"/KZQA*.RUN "$tmp/work"/KZQA*.SRC "$tmp/work"/ITEMREG.* "$tmp/data/"
"$tree/sdp/sdp" -p -n -i "$tmp/data" -o "$out" >/dev/null
"$tree/sdp/sdp" -u -n -i "$out" -o "$tmp/check" >/dev/null
test -s "$tmp/check/KZQAITM.RUN" && test -s "$tmp/check/KZQAUSE.RUN" && test -s "$tmp/check/KZQALOOT.RUN"
cmp "$tmp/check/KZQAROOM.SRF" "$tmp/data/KZQAROOM.SRF"
