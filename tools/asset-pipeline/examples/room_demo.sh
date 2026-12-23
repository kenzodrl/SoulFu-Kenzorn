#!/usr/bin/env bash
# A room, the whole way: export, edit, check, import, look, patch, undo, play.
#   bash examples/room_demo.sh BUILD OUT
# BUILD is a folder made by native/build.py. OUT must not exist. The edit is
# examples/room_pilot.py: other paving, and smooth light on the lawn.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
game=$(realpath "$1")/source-tree
[[ ! -e $2 ]] || { echo "$2 exists" >&2; exit 2; }
mkdir -p "$2"; cd "$2"
tool() { python3 "$here/sfassets.py" "$@"; }
hash_of() { sha256sum "$1" | cut -d' ' -f1; }
export SFPIPE_PREVIEW=$game/sfpreview

# Without an edit the same bytes come back, also through a .blend.
tool export "$game/datafile.sdf" edit TOWN000.SRF --sky --blend > export.json
first=$(hash_of edit/TOWN000/TOWN000.native.SRF)
for kind in glb blend; do
    tool import "edit/TOWN000/TOWN000.$kind" --source "$game/datafile.sdf" \
        --out "same-$kind" > /dev/null
    [[ $(hash_of "same-$kind/TOWN000.SRF") == "$first" ]]
done
rm -r same-glb same-blend
cp -r edit/TOWN000 untouched

# The edit goes into a test tree; the original is never written.
tool stage new stage "$game/datafile.sdf"
python3 "$here/examples/room_pilot.py" edit/TOWN000/TOWN000.glb
tool import edit/TOWN000/TOWN000.glb --source "$game/datafile.sdf" --dry-run \
    > dry-run.json
tool import edit/TOWN000/TOWN000.glb --stage stage --out result > /dev/null
tool stage status stage > changes.json
tool stage package stage

# Same camera, seed and moment; exit code 1 when the room plays differently.
tool preview TOWN000 pictures --source stage/datafile.sdf \
    --before "$game/datafile.sdf" --size 800 --campaigns \
    --camera path=48,-52,16,8,0,0 \
    --camera town=17,-90,72,17,12,0 --camera lawn=30,-20,14,-10,20,0 \
    > preview.json

# One file with the edit: made, tried, applied and undone.
tool patch make pilot.patch.json "$game/datafile.sdf" stage/datafile.sdf \
    TOWN000.SRF --title 'Town: paved paths and a smooth lawn (test)'
tool patch check pilot.patch.json "$game/datafile.sdf"
tool stage new other "$game/datafile.sdf"
tool patch apply pilot.patch.json other > /dev/null
[[ $(hash_of other/tree/TOWN000.SRF) == $(hash_of result/TOWN000.SRF) ]]
tool patch revert pilot.patch.json other > /dev/null
[[ $(hash_of other/tree/TOWN000.SRF) == "$first" ]]
echo "undone, TOWN000.SRF is $first again"

python3 "$here/native/play.py" "$game/sfplay" stage/datafile.sdf play \
    "$here/native/walk.txt" --compare "$game/datafile.sdf"
cmp play/old/probe.log play/new/probe.log
echo "pictures: $PWD/pictures and $PWD/play/compare.png"
