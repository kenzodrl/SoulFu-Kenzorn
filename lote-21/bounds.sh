#!/usr/bin/env bash
# Build the pinned original decoder, using the same DEVTOOL setting as
# Makefile.mingw64. Isolate the four 4 MiB regions from common.c so that
# a large LOD table cannot silently overlap the next region.
set -euo pipefail
s="$1/source"
assets="${2:-$1/datadir}"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
{
  grep -E '^#define (ABS\(|JOINT_COLLISION_SCALE |X |Y |Z |ACTION_MAX |MAX_DDD_TEXTURE |MAX_DDD_SHADOW_TEXTURE |DDD_SCALE_WEIGHT |DDD_EXTERNAL_BONE_FRAMES |BONE_FRAME_ENTRY_SIZE |repeat\()' "$s/soulfu.h"
  sed -n '/^static inline unsigned char\* rdy_read_ptr(/,/^}/p' "$s/soulfu.h"
  sed -n '/^void cross_product(/,/^}/p; /^#define dot_product(/p' "$s/common.c"
  sed -n '/^float vector_length(/,/^}/p' "$s/common.c"
  sed '/^void ddd_magic_update_thing(/,$d' "$s/dcodeddd.c"
  sed -n '/^unsigned char render_pregenerate_normals(/,/^}/p; /^void render_crunch_bone(/,/^void render_crunch_all(/p' "$s/render.c" | sed '/^void render_crunch_all(/d'
} > "$tmp/stock.c"
gcc -O1 -g -fsanitize=address -fno-omit-frame-pointer -fno-strict-aliasing -no-pie -I"$tmp" lote-21/bounds.c -lm -o "$tmp/check"
ASAN_OPTIONS=detect_leaks=0 "$tmp/check" "$assets"/KZ*.DDD
