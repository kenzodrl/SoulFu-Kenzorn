#!/usr/bin/env python3
"""Build a private copy of the game for Linux, with the asset preview.

    python3 native/build.py OUT [--original] [--upstream FOLDER]

OUT/source-tree gets the patched game: datadir, datafile.sdf, soulfu,
sfpreview, and sfplay, the game with the test driver of qa/nav.h (see play.py). The patch steps are read from .github/workflows/windows-build.yml,
so this never becomes a second list of patches to maintain. Nothing is written
outside OUT, except the temporary file that one of those steps puts in /tmp.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
FETCH = 'Checkout original SoulFu source and tools'
FIRST = 'Apply SoulFu Kenzorn gameplay improvements'
GROUPED = 'Make script compilation a single grouped target'
MENU = 'Rebuild native menu and test packaged scripts'
# Checks of generated campaigns, the ones that the Windows test runs.
CAMPAIGN = '''#define SF_KENZORN
#include "../../qa/world.h"
#include "../../lote-26/keyroute.h"
#include "../../qa/maps.h"
'''
SKIP = {'Prepare Windows libraries', 'Build Windows executable and game data'}


def steps(workflow):
    """(name, script, folder) of every `run:` step of the first job."""
    out = []
    lines = workflow.read_text().split('\n')
    block = None
    for line in lines:
        name = re.match(r'      - name: (.*)', line)
        if name:
            out.append({'name': name[1], 'run': '', 'cwd': '.'})
            block = None
        elif re.match(r'  \S', line) and out:
            break
        elif not out:
            continue
        elif block is not None and (line.startswith(' ' * 10)
                                    or not line.strip()):
            out[-1]['run'] += line[10:] + '\n'
        else:
            block = None
            run = re.match(r'        run: (.*)', line)
            where = re.match(r'        working-directory: (.*)', line)
            if run and run[1].strip() == '|':
                block = True
            elif run:
                out[-1]['run'] = run[1] + '\n'
            elif where:
                out[-1]['cwd'] = where[1].strip()
    return out


def sh(script, cwd, log, **env):
    done = subprocess.run(['bash', '-c', 'set -euo pipefail\n' + script],
                          cwd=cwd, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True,
                          env={**os.environ, **env})
    with open(log, 'a') as out:
        out.write(done.stdout)
    if done.returncode:
        sys.exit(f'{done.stdout[-3000:]}\nstep failed, see {log}')


def add_preview(tree, log):
    """sfpreview: the game with native/preview.c called before the menu."""
    source = (tree / 'source/soulfu.c').read_text()
    for old, new in (('#include "runsrc.c"\n',
                      '#include "runsrc.c"\n#include "sfpipe-preview.c"\n'),
                     ('\n  obj_setup();\n',
                      '\n  obj_setup();\n  sf_preview();\n')):
        if source.count(old) != 1:
            sys.exit(f'source/soulfu.c changed: {old.strip()!r} not found once')
        source = source.replace(old, new)
    (tree / 'source/sfpipe-main.c').write_text(source)
    extra = CAMPAIGN if 'kz_town_light' in source else ''
    (tree / 'source/sfpipe-preview.c').write_text(
        extra + (HERE / 'preview.c').read_text())
    sh('make TARGET=sfpreview SRC=source/sfpipe-main.c FLAGS=-O1 sfpreview',
       tree, log)


def more_words():
    """qa/nav.h with the words of npc_play.h, for the private copy only."""
    source = (REPO / 'qa/nav.h').read_text()
    for old, new in (
            ('static int qa_nav_term(const char *t) {\n',
             'static int sf_npc_term(const char *t, int *out);\n'
             'static int sf_npc_word(const char *word, const char *rest);\n'
             'static void sf_npc_watch(void);\n'
             'static int qa_nav_term(const char *t) {\n'),
            ('    qa_nav_fail("unknown term",t);\n',
             '    if(sf_npc_term(t,&a)) return a;\n'
             '    qa_nav_fail("unknown term",t);\n'),
            ('    if(wait>0) { wait--; return; }\n',
             '    sf_npc_watch();\n    if(wait>0) { wait--; return; }\n'),
            ('        if(!strcmp(word,"mark")) {\n',
             '        if(!strcmp(word,"mark")) {\n'
             '            memset(sf_npc_far,0,sizeof sf_npc_far);\n'),
            ('        qa_nav_fail("unknown command",line);\n',
             '        if(sf_npc_word(word,rest)) continue;\n'
             '        qa_nav_fail("unknown command",line);\n')):
        if source.count(old) != 1:
            sys.exit(f'qa/nav.h changed: {old.strip()!r} not found once')
        source = source.replace(old, new)
    source = source.replace('static int qa_nav_line,', 'static float '
                            'sf_npc_far[MAX_CHARACTER];\n'
                            'static int qa_nav_line,', 1)
    return source + '\n' + (HERE / 'npc_play.h').read_text()


def add_play(tree, log):
    """sfplay: the game driven by a text script, made like qa/probe.sh."""
    (tree.parent / 'qa/nav.h').write_text(more_words())
    script = (tree.parent / 'qa/probe.sh').read_text()
    a, b = script.find('python3 - <<'), script.find('make -f ')
    if not 0 < a < b:
        sys.exit('qa/probe.sh changed: the steps before "make" were not found')
    sh(script[a:b] + 'make TARGET=sfplay SRC=source/probe.c FLAGS=-O1 sfplay',
       tree, log)


def main():
    ask = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ask.add_argument('out', type=Path)
    ask.add_argument('--original', action='store_true',
                     help='the game before Kenzorn')
    ask.add_argument('--upstream', type=Path,
                     help='a clone of the original game to copy, not download')
    ask.add_argument('--preview-only', action='store_true',
                     help='only rebuild sfpreview and sfplay')
    args = ask.parse_args()
    out = args.out.resolve()
    log = out / 'build.log'
    tree = out / 'source-tree'
    if args.preview_only:
        add_preview(tree, log)
        if not args.original:
            add_play(tree, log)
        return
    if REPO == out or (out.exists() and any(out.iterdir())):
        sys.exit(f'{out}: choose a new or empty folder')
    out.mkdir(parents=True, exist_ok=True)
    found = steps(REPO / '.github/workflows/windows-build.yml')
    names = [s['name'] for s in found]
    for name in (FETCH, FIRST, GROUPED, MENU):
        if name not in names:
            sys.exit(f'windows-build.yml has no step "{name}" any more')

    subprocess.run(f'git -C "{REPO}" ls-files -z | '
                   f'tar -C "{REPO}" --null -T - -c | tar -C "{out}" -x',
                   shell=True, check=True)
    fetch = found[names.index(FETCH)]
    if args.upstream:
        pin = re.search(r'git checkout ([0-9a-f]{40})', fetch['run'])[1]
        subprocess.run(['cp', '-a', args.upstream, tree], check=True)
        sh(f'git reset -q --hard {pin}; git clean -qfdx', tree, log)
    else:
        sh(fetch['run'], out, log)
    temp = out / 'temp'
    temp.mkdir()
    todo = found[names.index(FIRST):names.index(GROUPED)]
    if args.original:
        todo = []
    for step in todo + [found[names.index(GROUPED)]]:
        if step['run'] and step['name'] not in SKIP:
            print(step['name'], flush=True)
            sh(step['run'], out / step['cwd'], log, RUNNER_TEMP=str(temp))
    print('Compile', flush=True)
    sh('make soulfu data', tree, log)
    if not args.original:
        print(MENU, flush=True)
        step = found[names.index(MENU)]
        sh(step['run'], out / step['cwd'], log, RUNNER_TEMP=str(temp))
    add_preview(tree, log)
    if not args.original:
        add_play(tree, log)
    print(f'ready: {tree}/datafile.sdf and {tree}/sfpreview')


if __name__ == '__main__':
    main()
