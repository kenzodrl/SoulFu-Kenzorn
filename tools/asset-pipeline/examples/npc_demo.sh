#!/usr/bin/env bash
# Five residents and objects, the whole way: check, build, place, look, play,
# patch and undo.
#   bash examples/npc_demo.sh BUILD OUT
# BUILD is a folder made by native/build.py. OUT must not exist. Nothing of
# this is part of the game: the town is a copy in a test tree.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
game=$(realpath "$1")/source-tree
[[ ! -e $2 ]] || { echo "$2 exists" >&2; exit 2; }
mkdir -p "$2"; cd "$2"
tool() { python3 "$here/sfassets.py" "$@"; }
export SFPIPE_PREVIEW=$game/sfpreview
all=("$here"/examples/npc/*.json)

# A quest that hands out something is refused until somebody allows it.
if tool npc check "${all[@]}" --source "$game/datafile.sdf" 2> refused.txt; then
    echo 'a reward passed without permission' >&2; exit 1
fi
grep -q 'E_PERMIT.*--allow items' refused.txt

tool stage new stage "$game/datafile.sdf"
tool npc build "${all[@]}" --stage stage --allow items --out scripts > build.json
tool npc place "${all[@]}" --stage stage --allow items > place.json
tool stage status stage > changes.json
tool stage package stage

# Pictures from the engine, and one of them in Blender; then somebody plays.
jobs=()
for file in "${all[@]}"; do
    name=$(basename "$file" .json)
    blender=(); [[ $name != guard ]] || blender=(--blender)
    tool npc preview "$file" --stage stage --allow items "${blender[@]}" \
        --out "pictures/$name" > "preview-$name.json" & jobs+=($!)
done
for job in "${jobs[@]}"; do wait "$job"; done
jobs=()
for file in "${all[@]}"; do
    name=$(basename "$file" .json)
    tool npc play "$file" --stage stage --allow items --out "play/$name" \
        > "play-$name.json" & jobs+=($!)
    [[ $(jobs -r | wc -l) -lt 3 ]] || wait -n
done
for job in "${jobs[@]}"; do wait "$job"; done

# One file with everything: made, tried, applied, compiled again and undone.
tool patch make npcs.patch.json "$game/datafile.sdf" stage/datafile.sdf \
    --title 'Five residents and objects in a copy of the town (test)'
tool patch check npcs.patch.json "$game/datafile.sdf" > check.json
tool stage new other "$game/datafile.sdf"
if tool patch apply npcs.patch.json other --allow objects 2>> refused.txt; then
    echo 'the patch passed without permission' >&2; exit 1
fi
tool patch apply npcs.patch.json other --allow items,objects > /dev/null
tool npc compile --stage other > compile.json
tool stage status other > /dev/null       # refuses a tree that is not whole
same() { (cd "$1/tree" && sha256sum -- *) | sort -k2; }
# The compiler writes addresses of its own memory into a RUN, so two of them
# are never equal, also for the scripts of the game. Everything else is.
diff <(same stage | grep -v '\.RUN$') <(same other | grep -v '\.RUN$')
tool patch revert npcs.patch.json other > /dev/null
tool stage new clean "$game/datafile.sdf"
diff <(same clean) <(same other)
rm -r clean
echo "undone: the test tree has the bytes of the game again"
echo "pictures: $PWD/pictures and $PWD/play"
