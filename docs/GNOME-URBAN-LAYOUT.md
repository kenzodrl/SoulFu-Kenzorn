# Gnome city — connected inventor borough layout (preview)
This is a successor of the first independent Gnome city preview, not a main-branch merge.
Original SoulFu design/creator: Aaron Bishop. Kenzorn lead: Kenzo Luckmann.

## Land use
- Continuous expanded 18.5-foot kart course, real four original CKART objects, original PRACE camera logic and real campaign door.
- ~98-foot central island diameter, two canal crossings; lower market at z 2.8, top terrace at z 8.3 by a walkable 20-foot ramp and two stair flights.
- 25 matching timber-frame/workshop modules: six lower market houses, seven upper terrace houses, twelve homes in four outer boroughs along the racetrack, including the kart pit workshop. Continuous shared timber front galleries. Copper/gears, tools, crystals, and signage distinguish roles instead of disparate roofs.
- Ground-level Gnome shop door proximity reuses the original town-door purchase method for CAVESTN0 kinds 4-7 only; original item lists, voices, selection controls, costs unchanged.
- Five original primary inventor roles and six additional neutral Gnome inhabitants. Native map bounds safely fit under rotated heightmap reach.
- Repeatable source: qa/town/gnome-layout-design.py. Run with tools/asset-pipeline on PYTHONPATH and a CAVESTN0.SRF from prior native version (the original head/wall chain/object records are used; geometry is rebuilt).
- The earlier single-hut preview remains archived in preview/town-gnome-city. The Dwarf town and main are untouched.
