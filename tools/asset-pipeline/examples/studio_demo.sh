#!/usr/bin/env bash
# Materials, sky, scenery, light and effects, the whole way: check, build,
# look, measure, patch and undo.
#   bash examples/studio_demo.sh BUILD OUT
# BUILD is a folder made by native/build.py. OUT must not exist. Nothing of
# this is part of the game: the town is a copy in a test tree.
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
tree=$(realpath "$1")/source-tree
game=$tree/datafile.sdf
[[ ! -e $2 ]] || { echo "$2 exists" >&2; exit 2; }
mkdir -p "$2"; cd "$2"
studio() { python3 "$here/studio.py" "$@"; }
export SFPIPE_PREVIEW=$tree/sfpreview
examples=$here/examples
finish() { for job in "$@"; do wait "$job"; done; }
same() { (cd "$1/tree" && sha256sum -- *) | sort -k2; }
studio doctor "$game" > doctor.json

# ---- materials: who uses a texture, then a copy with a name of its own
studio material uses MPFL07A.JPG MPWL05A.JPG --source "$game" > uses.json
studio stage new town "$game" > /dev/null
if studio material replace "$examples/materials/planks.json" --stage town \
    --instead MPFL05A.JPG 2> refused.txt; then
    echo 'a shared texture was replaced without permission' >&2; exit 1
fi
grep -q 'E_PERMIT.*--allow shared' refused.txt
studio material build "$examples"/materials/{stone,planks}.json --stage town \
    --out manifests > build-materials.json
# The square around the well gets cobbles, the floor of two houses planks.
studio material apply "$examples/materials/stone.json" --stage town \
    --room TOWN000 --slot 10 --area 0,0,24 > apply-stone.json
studio material apply "$examples/materials/planks.json" --stage town \
    --room TOWN000 --slot 7 --area 2,-36,29 > apply-planks.json
studio stage package town
studio patch make materials.patch.json "$game" town/datafile.sdf \
    --title 'Cobbles and planks in a copy of the town (test)' > /dev/null

# ---- the sky and what stands in front of it
studio stage new outside "$game" > /dev/null
studio sky export --source "$game" --out sky-of-the-game > sky-of-the-game.json
studio sky build "$examples/skies/valley.json" --stage outside > sky.json
studio sky build "$examples/skies/treeline.json" --stage outside > scenery.json
studio stage package outside
studio patch make sky.patch.json "$game" outside/datafile.sdf \
    --title 'A valley and a wood around the town (test)' > /dev/null

# ---- effects: definitions, scripts, pictures and one placed in the town
studio stage new magic "$game" > /dev/null
studio effect audit --source "$game" > effects-of-the-game.json
studio effect build "$examples"/effects/*.json --stage magic --out manifests \
    > build-effects.json
studio effect place "$examples/effects/leaves.json" --stage magic \
    --room TOWN000 --at 17,12 --at 40,30 > place.json
studio stage package magic
studio patch make effects.patch.json "$game" magic/datafile.sdf \
    --title 'Experimental effects, and leaves in the town (test)' > /dev/null

# ---- pictures from the engine; every command fails when a check does
jobs=()
studio preview TOWN000 pictures/floor --source town/datafile.sdf \
    --before "$game" --size 640 --camera square=0,-46,32,2,-8,0 \
    > preview-floor.json & jobs+=($!)
studio material preview "$examples/materials/sandstone.json" --source "$game" \
    --room TOWN000 --slot 4 --out pictures/wall --size 640 \
    --camera "well=0,-15,11,0,0,1" > preview-wall.json & jobs+=($!)
studio material preview "$examples/materials/violet_spots.json" \
    --source "$game" --model CMUSHI --instead =MUSHI.PCX \
    --out pictures/mushroom > preview-mushroom.json & jobs+=($!)
finish "${jobs[@]}"; jobs=()
studio sky preview "$examples/skies/valley.json" --source "$game" \
    --out pictures/sky --size 400 > preview-sky.json & jobs+=($!)
studio sky preview "$examples/skies/treeline.json" --source "$game" \
    --out pictures/wood --size 400 > preview-wood.json & jobs+=($!)
studio light explain "$game" TOWN000 > light.json
studio light preview "$game" TOWN000 --sun 1,0.4,-0.45,0.08 \
    --lamp 0,0,9,30,170 --lamp 45,28,7,22,130 --out pictures/light \
    --size 640 > preview-light.json & jobs+=($!)
finish "${jobs[@]}"; jobs=()
for file in "$examples"/effects/*.json; do
    name=$(basename "$file" .json)
    studio effect preview "$file" --source "$game" --out "effects/$name" \
        > "effect-$name.json" & jobs+=($!)
    [[ $(jobs -r | wc -l) -lt 2 ]] || wait -n
done
finish "${jobs[@]}"

# ---- what it costs
studio budget town/datafile.sdf --before "$game" > budget-town.json
studio budget outside/datafile.sdf --before "$game" > budget-outside.json
for one in town outside magic; do
    studio budget "$one/datafile.sdf" --before "$game" --bench TOWN000 \
        --out bench > "bench-$one.json"
done

# ---- patches: applied, undone, and every byte is that of the game again
studio stage new other "$game" > /dev/null
same other > game.txt
for one in materials:town sky:outside effects:magic; do
    file=${one%:*}.patch.json; stage=${one#*:}
    studio patch check "$file" "$game" > "check-${one%:*}.json"
    allow=(); [[ $one != effects:* ]] || allow=(--allow objects)
    studio patch apply "$file" other "${allow[@]}" > /dev/null
    # RUN files hold addresses of the compiler, two are never equal.
    diff <(same "$stage" | grep -v '\.RUN$') <(same other | grep -v '\.RUN$')
    studio patch revert "$file" other > /dev/null
    diff game.txt <(same other)
done
echo "undone: the test tree has the bytes of the game again"
python3 "$examples/studio_gallery.py" . gallery
echo "gallery: $PWD/gallery/index.html"
