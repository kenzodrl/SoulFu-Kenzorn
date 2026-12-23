#!/usr/bin/env bash
set -euo pipefail
cd source-tree
test -s soulfu.exe && test -s resource.res
# Build a separate executable with frame-level instrumentation. Never package it.
python3 - <<'PY'
from pathlib import Path
p = Path('source/runsrc.c')
s = p.read_text()
anchor = '        opcode = *address;'
i = s.index(anchor, s.index('signed char run_script('))
probe = r'''        if(kz_qa_vm_trace && kz_qa_vm_budget > 0) {
            fprintf(kz_qa_vm_trace,"PRIEST_VM base=%p opaddr=%p obj=%p inthead=%u top=%llx prev=%llx\\n",
                (void*)file_start,(void*)address,(void*)current_object_data,int_stack_head,
                int_stack_head?(unsigned long long)int_stack[int_stack_head-1]:0,
                int_stack_head>1?(unsigned long long)int_stack[int_stack_head-2]:0);
            fflush(kz_qa_vm_trace);
            kz_qa_vm_budget--;
        }
'''
probe=probe.replace('\\\\n','\\n')
s = s[:i]+probe+s[i:]
# Counts the sounds that scripts start (trace.log of split.h).
assert s.count('play_sound(0, call_address,') == 2
import re
s = re.sub(r'(?m)^( +)(play_sound\(0, call_address, .*\);)', r'\1{ qa_heard(j,opcode,i); \2 }', s)
Path('source/runsrc-priest-probe.c').write_text('static void qa_heard(unsigned volume, unsigned pan, unsigned pitch);\nstatic FILE *kz_qa_vm_trace;\nstatic unsigned int kz_qa_vm_budget;\n'+s)
# The QA scripts inject the mouse state frame by frame. SDL's periodic
# physical hardware resync would otherwise release the simulated held mouse,
# causing a frame-phase-dependent false failure during native drag tests.
# This is a private test copy only; the packaged game retains its normal resync.
p=Path('source/input.c')
t=p.read_text()
anchor='if((main_video_frame & 15) == 8)'
assert t.count(anchor)==1
Path('source/input-qa.c').write_text(t.replace(anchor,anchor[:-1]+' && !getenv("KZ_NAV_SCRIPT"))',1))
PY
sed -e 's/^#include "input.c"/#include "input-qa.c"/' -e 's/^#include "runsrc.c"/#include "runsrc-priest-probe.c"/' -e '/^#include "runsrc-priest-probe.c"/a #include "../../qa/probe.h"' \
    -e '/^      character_draw_all_prime();/a\      if(qa_portrait_anchor>=0) character_draw_on_pass[qa_portrait_anchor]=255;' \
    -e '/^    kz_split_begin_frame();/i\    qa_frame();' \
    -e 's/^#include "gameseed.c"/#define time(x) (getenv("KZ_NAV_SEED") ? (time_t)atoi(getenv("KZ_NAV_SEED")) : time(x))\n#include "gameseed.c"\n#undef time/' \
    -e '/^    input_read();/a\    qa_tick();' source/soulfu.c > source/probe.c
# Packaged game deliberately has no test switch. Only private probe uses
# the old name in its private sandbox HOME for regression compatibility.
sed -i 's/\.soulfu-town-preview/.soulfu/g' source/probe.c
test "$(grep -c 'qa_tick();' source/probe.c)" = 1
test "$(grep -c 'qa_frame();' source/probe.c)" = 1
test "$(grep -c 'KZ_NAV_SEED' source/probe.c)" = 1
test "$(grep -c 'character_draw_on_pass\[qa_portrait_anchor\]' source/probe.c)" = 1
make -f Makefile.mingw64 TARGET=probe.exe SRC=source/probe.c probe.exe
if grep -aq KZ_TEST_PROFILE soulfu.exe; then exit 1; fi
grep -aq KZ_TEST_PROFILE probe.exe
# Items above ID 255 for -ItemFocusOnly. A separate data file, never packaged.
bash ../qa/item-ids/build.sh . qa-items.sdf
