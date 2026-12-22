#!/usr/bin/env bash
# Run from the Kenzorn checkout, after building the patched upstream data.
set -euo pipefail
tree=${1:-source-tree}
sdp="$tree/sdp/sdp"
ssc="$tree/ssc/ssc"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
"$sdp" -u -n -i "$tree/datafile.sdf" -o "$tmp/before"
python3 lote-17/english.py "$tmp/before" --prepare
cp -r native-menu "$tmp/menu"
cp qa/VERSION "$tmp/menu/VERSION"
for asset in panels scene dusk; do
    base64 -d "native-menu/$asset.webp.b64" > "$tmp/$asset.webp"
done
(cd "$tmp" && sha256sum -c - <<'HASHES'
c2f21ce881597b59a390dd386a523bc3c6ff41987ae5ec389b25dc3961bb0d32  panels.webp
4052c51d16c402bd5da0bc3081342c3ecd98ec32751b033bc8819b842ad4bb67  scene.webp
eb6971015fadec8dd7c007b44de8953309776544d097d65240fd82f092e91d74  dusk.webp
HASHES
)
cp -r "$tmp/before" "$tmp/work"
python3 "$tmp/menu/build_menu.py" "$tmp/before" "$tmp/work"
bash "$tmp/menu/textures.sh" "$tmp/panels.webp" "$tmp/scene.webp" "$tmp/work" "$tmp/dusk.webp"
rm "$tmp/work"/*.RUN
"$ssc" -c -i "$tmp/work" > "$tmp/compile.log" 2>&1 || { tail -80 "$tmp/compile.log"; exit 1; }
if grep -i 'ERROR:' "$tmp/compile.log"; then exit 1; fi
# The upstream compiler may reorder unrelated bytecode. Keep unchanged files verbatim.
cp -r "$tmp/before" "$tmp/stage"
cp "$tmp/work"/KZ{INTRO,BACK,SKIN}.{SRC,RUN} "$tmp/work"/KZ*.JPG "$tmp/stage/"
for name in WMAIN WSCREEN WBUBBLE WSPAWN WLEAVE WLOAD WLOADER WNETMAP WSETTING WCONTROL WCLOSER WMONEY WHISCORE; do
    cp "$tmp/work/$name".{SRC,RUN} "$tmp/stage/"
done
"$sdp" -p -n -i "$tmp/stage" -o "$tmp/complete.sdf"
"$sdp" -u -n -i "$tmp/complete.sdf" -o "$tmp/after"
diff -qr "$tmp/stage" "$tmp/after"
python3 "$tmp/menu/verify.py" "$tmp/before" "$tmp/after"
python3 lote-6/tests.py "$tmp/after"
python3 lote-8/tests.py "$tmp/after"
python3 lote-9/tests.py "$tmp/after"
python3 lote-12/tests.py "$tmp/after"
python3 lote-14/books.py "$tmp/after" --check
python3 lote-15/tests.py "$tmp/after"
python3 lote-15-balance/check.py "$tmp/after"
python3 lote-16/audio.py "$tmp/after"
python3 lote-16/scores.py "$tmp/after"
python3 lote-17/english.py "$tmp/after" --catalog "$tree/english-catalog.json"
python3 lote-17/ui.py "$tmp/after" "$tree/ui-catalog.json"
python3 qa/check_data.py "$tmp/after"
python3 world/audit.py "$tmp/after"
mv "$tmp/complete.sdf" "$tree/datafile.sdf"
