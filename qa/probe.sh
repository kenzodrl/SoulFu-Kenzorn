#!/usr/bin/env bash
set -euo pipefail
cd source-tree
test -s soulfu.exe && test -s resource.res
# Build a separate executable with frame-level instrumentation. Never package it.
sed -e '/^#include "runsrc.c"/a #include "../../qa/probe.h"' \
    -e '/^      character_draw_all_prime();/a\      if(qa_portrait_anchor>=0) character_draw_on_pass[qa_portrait_anchor]=255;' \
    -e '/^    input_read();/a\    qa_tick();' source/soulfu.c > source/probe.c
test "$(grep -c 'qa_tick();' source/probe.c)" = 1
test "$(grep -c 'character_draw_on_pass\[qa_portrait_anchor\]' source/probe.c)" = 1
make -f Makefile.mingw64 TARGET=probe.exe SRC=source/probe.c probe.exe
if grep -aq KZ_TEST_PROFILE soulfu.exe; then exit 1; fi
grep -aq KZ_TEST_PROFILE probe.exe
