from pathlib import Path
import sys
start=Path(sys.argv[1]).read_text().split('set hero:0+85')[0]
out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
for k,item in enumerate([34,56,64,232]):
 script=start+f'''set bag:0 0
set herow:0+188 950
shopmeet 0 {k}
wait 35
expect win:WSTATUS+23 = 1
tap 0 START
until win:WSTATUS+43 = 1
expect win:WSTATUS+44 = 8
shot shop-open
tap 0 A
wait 8
tap 0 A
wait 8
expect herow:0+188 < 950
expect bag:0:{item} = 1
shot purchased
pass actual map counter {k} opens and sells correct item {item}
quit
'''
 (out/f'shop-{k}.txt').write_text(script)
# Native door command uses qa_passage and must transition to real linked room.

# Each helper test uses the real town map trigger and the original purchase
# routine, with no fabricated merchant or companion.
for kind,name in [(14,"CSQUIRE"),(15,"CKITTEN")]:
 for row in (0,1):
  script=start+f"""set herow:0+188 199
shopmeet 0 {kind}
wait 35
""" + ("expect win:WSTATUS+69 > 0\n" if kind==14 else "expect win:WSTATUS+23 = 1\n") + f"""tap 0 START
until win:WSTATUS+43 = 1
expect win:WSTATUS+44 = 8
{"tap 0 DOWN" if row else "wait 4"}
wait 8
expect win:WSTATUS+44 = {8+row}
tap 0 A
wait 8
expect herow:0+188 = 199
set herow:0+188 200
tap 0 A
wait 20
expect herow:0+188 = 0
innhelper 0 {name} {row}
shot inn-purchase
quit
"""
  (out/f"inn-{kind}-{row}.txt").write_text(script)
# Enter the gently stepped veranda under normal directional input.
(out/"inn-walk.txt").write_text(start+"""innapproach
wait 8
axis 0 1 -28000
wait 26
axis 0 1 0
wait 10
innwalkcheck
shot inn-walk
quit
""")

# Start on the genuine respawn plaza and verify a real boat plus normal
# directional movement from a dry shoreline into engine-native water.
(out/"town-public-space.txt").write_text(start+"""townrespawn
wait 40
lakeboat
set hero:0+87 20
lakeapproach
wait 8
mark
axis 0 1 -28000
wait 55
axis 0 1 0
wait 5
expect moved:0 > 200
lakeswimcheck
shot native-lake
quit
""")

# Merchants actually do their jobs, separate from the front-door triggers.
(out/"merchant-routines.txt").write_text(start+"""expect npcs:CNKSMTH = 1
expect npcs:CNKMARK = 1
expect npcs:CNKARMOR = 1
expect npcs:CNKELF = 1
expect npc:CNKSMTH+78 = 0
expect npc:CNKMARK+78 = 0
expect npc:CNKARMOR+78 = 0
expect npc:CNKELF+78 = 0
meet 0 CNKSMTH -35 -45
wait 14
until npc:CNKSMTH+65 = 11
until npcw:CNKSMTH+178 = 24
shot smith-contact
pass real smith hammer contact frame aligned with anvil
until far:CNKMARK > 80
meet 0 CNKMARK 0 0
wait 30
expect win:WSTATUS+23 = 0
shot market-worker
pass goods merchant moves and isn't the purchase trigger
meet 0 CNKELF -70 0
wait 10
expect npc:CNKELF+65 = 1
expect npcw:CNKELF+178 = 1
shot magic-reader
wait 100
expect npcw:CNKELF+178 = 1
expect far:CNKELF < 25
pass actual static reading pose
meet 0 CNKARMOR -70 0
wait 10
expect npc:CNKARMOR+65 != 18
shot armorer-inspects
pass armor seller no longer performs shield action
expect far:CNKGRDN < 25
expect far:CNKGRDS < 25
meet 0 CNKGRDN -50 0
shot castle-guard
meet 0 CNKGRDS -50 0
shot arena-guard
until far:CNKFARM > 1200
meet 0 CNKFARM -55 0
shot farmer-work
pass guards remain fixed and farmer walks into field
quit
""")
