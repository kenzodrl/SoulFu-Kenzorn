#!/usr/bin/env bash
# Inputs: approved Windows datafile, four-panel source, clean scene, new SDF path.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
check() { printf '%s  %s\n' "$1" "$2" | sha256sum -c -; }
check 3b450d1aaada4b45d843b75d20d56a7262b6e7d1a56416ca2ee36a81c0b510fe "$1"
check c2f21ce881597b59a390dd386a523bc3c6ff41987ae5ec389b25dc3961bb0d32 "$2"
check d29373028daac5240f681c621ff8e10be9ae85f2cfc7e8a18ecf4767e4166eb1 "$3"
test ! -e "$4"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
sdp -u -n -i "$1" -o "$tmp/base" >"$tmp/unpack.log"
cp -r "$tmp/base" "$tmp/work"
python3 "$here/build_menu.py" "$tmp/base" "$tmp/work"
base64 -d "$here/dusk.webp.b64" > "$tmp/dusk.webp"
bash "$here/textures.sh" "$2" "$3" "$tmp/work" "$tmp/dusk.webp"
scripts=(WMAIN WSCREEN WBUBBLE WSPAWN WLEAVE WLOAD WLOADER WNETMAP WSETTING WCONTROL WCLOSER WMONEY WHISCORE)
for n in "${scripts[@]}"; do rm -f "$tmp/work/$n.RUN"; done
ssc -c -i "$tmp/work" >"$tmp/compile.log" 2>&1 || { cat "$tmp/compile.log"; exit 1; }
cat "$tmp/compile.log"
if grep -iq 'ERROR' "$tmp/compile.log"; then exit 1; fi
for n in WMAIN WSCREEN KZINTRO; do test -s "$tmp/work/$n.RUN"; done
cp -r "$tmp/base" "$tmp/stage"
cp "$tmp/work"/KZ* "$tmp/stage/"
for n in "${scripts[@]}"; do cp "$tmp/work/$n".{SRC,RUN} "$tmp/stage/"; done
sdp -p -n -i "$tmp/stage" -o "$tmp/menu.sdf" >"$tmp/pack.log"
sdp -u -n -i "$tmp/menu.sdf" -o "$tmp/check" >"$tmp/check.log"
diff -qr "$tmp/stage" "$tmp/check"
python3 "$here/verify.py" "$tmp/base" "$tmp/check"
cp "$tmp/menu.sdf" "$4"
