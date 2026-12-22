#!/usr/bin/env bash
# The whole way once: export, edit, import into a test tree, look, play.
#   bash examples/demo.sh BUILD OUT
# BUILD is a folder made by native/build.py. OUT must not exist. Edits one
# texture, the mesh of the Long Bow and the walk of the Tranch.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
game=$(realpath "$1")/source-tree
[[ ! -e $2 ]] || { echo "$2 exists" >&2; exit 2; }
mkdir -p "$2"; cd "$2"
tool() { python3 "$here/sfassets.py" "$@"; }
in_blender() {
    blender -b --factory-startup --disable-autoexec --python-exit-code 3 \
        --python "$here/blender/bridge.py" -- "$@" | grep '^edited'
}
export SFPIPE_PREVIEW=$game/sfpreview

tool stage new stage "$game/datafile.sdf"
tool export "$game/datafile.sdf" edit LBOW TRANCH DYELLOW --blend > export.json

python3 "$here/examples/repaint.py" edit/textures/DYELLOW.png
in_blender run "$PWD/edit/LBOW/LBOW.blend" "$here/examples/bow_spikes.py"
in_blender run "$PWD/edit/TRANCH/TRANCH.blend" "$here/examples/hop.py"

for file in textures/DYELLOW.png LBOW/LBOW.blend TRANCH/TRANCH.blend; do
    tool import "edit/$file" --stage stage --out result > /dev/null
done
tool stage status stage > changes.json
tool stage package stage

look() {
    tool preview "$1" pictures --source stage/datafile.sdf \
        --before "$game/datafile.sdf" "${@:2}" > /dev/null
}
look LBOW
look CTRANCH --motion walk
python3 "$here/native/play.py" "$game/sfplay" stage/datafile.sdf play \
    --compare "$game/datafile.sdf"
echo "pictures: $PWD/pictures and $PWD/play/compare.png"
