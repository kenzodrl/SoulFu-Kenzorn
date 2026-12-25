# Desert — 22 approved-direction native graybox rooms
First eight layouts retain their exact original geometry, door flags, minimap, path and object bytes; only the MPPAVE raceway material is replaced by the original cave stone MPFL00A at slot 9. Nine additional common rooms (three new dead-end branches, multiple alternate paths and higher/lower circuits), two boss arena layouts, one provisional Faith city-oasis single-access leaf, one provisional Faith shrine leaf and a transition room. This phase remains geometry only, not a campaign. No actors, loot, traps, quest, MAPGEN changes, new sound, art, playable package or code changes. Native SRF data only; Python authoring is offline.

| Room | Type | Example | Doors | Dimensions (native feet) | Height range |
| --- | --- | --- | ---: | --- | --- |
| DESERT00 | common | 01 Cânion sinuoso | 2 | 56 × 95 | 0.0 to +12.1 |
| DESERT01 | common | 02 Bifurcação T | 3 | 95 × 75 | -0.1 to +12.7 |
| DESERT02 | common | 03 Cruzamento assimétrico | 4 | 107 × 99 | -0.1 to +14.2 |
| DESERT03 | common | 04 Poço seco oval | 3 | 86 × 78 | -5.5 to +13.1 |
| DESERT04 | common | 05 Ruína em terraços | 4 | 102 × 75 | -0.1 to +11.8 |
| DESERT05 | common | 06 Circuito da ilha | 3 | 88 × 79 | -0.2 to +12.1 |
| DESERT06 | common | 07 Beco sem saída | 1 | 47 × 45 | 0.0 to +8.1 |
| DESERT07 | common | 08 Desfiladeiro multinível | 4 | 120 × 87 | -4.4 to +9.9 |
| DESERT08 | common | 09 Beco em arco | 1 | 50 × 53 | 0.0 to +12.8 |
| DESERT09 | common | 10 Beco rebaixado | 1 | 67 × 61 | -5.5 to +9.1 |
| DESERT10 | common | 11 Nicho elevado | 1 | 60 × 39 | -0.0 to +11.5 |
| DESERT11 | common | 12 Cânion de rotas gêmeas | 3 | 77 × 96 | 0.0 to +14.1 |
| DESERT12 | common | 13 Labirinto de duas mesas | 4 | 121 × 89 | -0.2 to +13.6 |
| DESERT13 | common | 14 Corredor diagonal alto | 2 | 97 × 97 | 0.0 to +13.1 |
| DESERT14 | common | 15 Encruzilhada de cinco braços | 5 | 111 × 90 | -0.1 to +13.0 |
| DESERT15 | common | 16 Ravina em dois níveis | 3 | 100 × 88 | -4.9 to +9.6 |
| DESERT16 | common | 17 Passagem em L | 2 | 55 × 52 | 0.0 to +10.5 |
| DESBOSS0 | boss | 18 Arena em desníveis | 2 | 106 × 84 | -0.3 to +10.2 |
| DESBOSS1 | boss | 19 Arena aberta | 2 | 117 × 104 | -0.3 to +9.5 |
| DESTOWN0 | town | 20 Cidade-oásis (Faith) | 1 | 120 × 111 | -0.3 to +9.3 |
| DESSHRN0 | shrine | 21 Santuário Faith | 1 | 47 × 40 | 0.0 to +8.2 |
| DESEXIT0 | transition | 22 Transição de região | 2 | 59 × 87 | -0.1 to +9.5 |

Total 22 rooms, 17 common, 54 actual native flag-5 open passage spans. Common rooms with internal route loops: DESERT05 (1), DESERT11 (1), DESERT12 (2), DESERT15 (1). Actual path heights are sampled by the native engine; the first 8 already verified in previous CI and are byte-checked against approved SHA after reverting sole texture name. Both arena/city room roles are placeholders only, not registered campaign flags. Oasis is an elevated central civic layout with two outer wings and one entrance; water, city buildings and Faith mission are future design.

All footprints are actual SRF boundaries and exact minimap triangulation. See `qa/desert/basic-layout-manifest.json`; renders and proofs use actual native preview. 22-layout overview uses one scale for every room (native foot units), and orange door spans are sourced from native wall flags. New 9 common and five special room sheets use real top and perspective engine screenshots.

## Vertical challenge refinement (five new layouts only)
The first green 22-room revision is fb066c0 / CI 51806747393; only DESERT08, DESERT09, DESERT10, DESERT15 and DESBOSS0 receive new interior surfaces. Exact 22 footprints and native door flag segments remain. Seventeen prior shapes and 8 originally approved geometries are preserved. The focal workflow reuses unchanged native frames from the earlier validated run and renders only five modified rooms.

`IJUMP.SRC`: ordinary native vertical impulse `0.65+min(DEX,50)*0.0025`, human double jump for DEX>29. `source/soulfu.h`: gravity -0.05 per game tick. `source/charact.c`: `CLIMB_HEIGHT=1.75`, so platform height must exceed jump apex plus terrain climb allowance, not apex alone. The original CCRATE has native pushable flag, height 3 and character-platform collision; its usable stand height is ~2.9. Actual private PLAYER fixture measures DEX2/DEX50 single, DEX50 double and attempts climbs and jumps through normal native collision. Stair barriers are 14 native feet (4.2672m), 22 steps of 14/22 feet (0.194m each); optional ledges 8 native feet (2.4384m), with one crate of 3 feet (0.9144m) as step. No gameplay is authored in the rooms: crate/PLAYER appear solely in native test screenshots; future optional placement will use the standard pushable breakable. High dex double-jump may bypass the optional crate, but not a 14-foot mandatory cliff. Terrain/step floors are physically partitioned at exact edges and joined by real vertical mesh faces; no overlapping floor planes or hidden new mechanics.

Native measurements (CI 51807946727): DEX2 3.965 ft, DEX50 5.625 ft, DEX50 double 11.225 ft, native crate stand 2.900 ft. Both crate shelves landed at planned height using DEX2 single; direct DEX50 single failed, and all three 14-foot barriers rejected DEX50 double. All three stairs were physically walked to 13.999 ft without a jump. The arena north stair was then moved back to leave its final six-foot door approach flat. The final run rerenders/tests only the changed arena and reuses the other four exact verified vertical scene/physics outputs.

Visual correction after 9cb048c: only the five new vertical room face windings are corrected to face the low walkable side; all prior triangle-coordinate/UV triples, walls, heights, routes, flag metadata and native collision grid hashes are asserted unchanged. The private PLAYER visual fixture uses the original tunic/armor and colors after physics testing. No style or texture changes, no gameplay edits. Focal CI rerenders these five only; original 22-room and 9+5 layout boards remain valid geometry evidence.
