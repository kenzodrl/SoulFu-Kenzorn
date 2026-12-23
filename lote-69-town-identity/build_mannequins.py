"""Compile two neutral, no-talk native equipment display NPCs without replacing the shared runtime."""
from pathlib import Path
import sys
from sfpipe import npc,npc_game,npc_script,staging,patch
stage=staging.Stage(sys.argv[1])
source=stage.source()
game=npc.Game(source)
defs=[npc.load(Path(__file__).parent/n,game) for n in ('mannequin-leather.json','mannequin-chain.json')]
files={d['id']+'.SRC':npc_script.write(d) for d in defs}
assert all(n not in source for n in files)
overlay=patch.Overlay(source,files)
for name,raw in files.items():npc_game.check_script(name,raw,overlay)
runs=npc_game.compile_scripts(overlay,sorted(files),npc_game.compiler(sys.argv[2]))
stage.apply_all(files,'Two stand-only native armour displays, no existing resident changed')
for name,raw in runs.items():stage.apply_built(name,raw)
print('PASS two native noninteractive display scripts compiled',sorted(runs))
