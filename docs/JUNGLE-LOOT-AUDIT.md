# Native SoulFu prop / chest / trap audit — campaign placement baseline

Stable revision `b4200c468fd7827a417732d53d755213fcda123b`. All 145 unique native SRF files were decoded, including every object group and original spawn chance. The actual full campaign at `MAPGEN.Setup` (`START_LEVEL 0`) places **145 cells with 143 unique SRFs**: TOWN006 and CELLR004 appear twice; CAVES018 and CAVES019 are unused. Failed procedural floor generation is cleared before retries, not counted as additional rooms. Area uses actual MAPGEN assignment (TOWNST0 belongs to Cellar). No campaign change here.

For each cell, raw counts list every candidate record in every alternative object group, not simultaneous objects. Native `room_spawn_all` selects one group (`object_group % num_group`) and spawns a record with random byte ≤ floor((detail & 0xF0)*255/240). Expected count uses the alternative-group mean (equiprobable approximation; tiny modulo-bias possible for the one 3-group template), and inclusive probability (threshold+1)/256. This is the initial spawn expectation, not openings, repeat drops, or a guarantee for a given seed. CSV includes cell index, exact resource SHA, raw, average candidate slots in a selected group, and expected spawn for each type.

Common chest = CCHEST native initial subtype 0/4 (normal, native trap/mimic chance), 1/5 (untrapped), 2/6 (trapped/mimic). Special = subtype7 or 14–15, same original behavior; no random subtype3 occurs in this set. Recognized direct PTRAP types 1 arrow, 2 flame and 6 Gronnade. Controller traps 0 spawn, 3 morph, 4 statue, 5 barrel, 7 portal, 8 countdown depend on additional encounter actors or future room logic. CRANDOM is monster table selection (RANDMON contains no container actors), separately counted in CSV, never counted as extra chests. Static models, decorative chairs, statues and other scripted objects are not loot-container equivalents. Native CCRATE/CBARREL RANDOM.Goodies is conditional behavior after destruction, not a second authored box.

## All effective campaign cells by area
|Area or room type|Effective cells|Crates raw → expected (mean)|Barrels|Common chests|Special chests|Direct traps|Controller traps|
|---|---:|---:|---:|---:|---:|---:|---:|
|Town / Castle / Arena|11|9 → 9.00 (0.82)|6 → 6.00 (0.55)|13 → 6.63 (0.60)|0 → 0.00 (0.00)|0 → 0.00 (0.00)|0 → 0.00 (0.00)|
|Cellar|15|75 → 75.00 (5.00)|66 → 66.00 (4.40)|27 → 27.00 (1.80)|3 → 3.00 (0.20)|0 → 0.00 (0.00)|5 → 5.00 (0.33)|
|Sewers|20|54 → 34.50 (1.73)|45 → 31.00 (1.55)|109 → 53.43 (2.67)|6 → 4.00 (0.20)|9 → 3.38 (0.17)|16 → 12.00 (0.60)|
|Caves|22|36 → 34.50 (1.57)|46 → 43.50 (1.98)|79 → 52.50 (2.39)|6 → 6.00 (0.27)|10 → 4.69 (0.21)|12 → 11.50 (0.52)|
|Upper Dungeon|24|26 → 26.00 (1.08)|18 → 18.00 (0.75)|95 → 72.32 (3.01)|13 → 13.00 (0.54)|14 → 7.70 (0.32)|24 → 20.41 (0.85)|
|Lower Dungeon|19|17 → 17.00 (0.89)|15 → 15.00 (0.79)|82 → 59.69 (3.14)|8 → 8.00 (0.42)|37 → 29.36 (1.55)|12 → 10.14 (0.53)|
|D'warven Mines|17|59 → 59.00 (3.47)|42 → 42.00 (2.47)|65 → 50.59 (2.98)|8 → 8.00 (0.47)|8 → 2.16 (0.13)|7 → 7.00 (0.41)|
|Abyss I|17|43 → 21.50 (1.26)|49 → 24.50 (1.44)|148 → 59.21 (3.48)|6 → 5.50 (0.32)|27 → 3.84 (0.23)|25 → 9.95 (0.59)|
|Total|145|319 → 276.50 (1.91)|287 → 246.00 (1.70)|618 → 381.37 (2.63)|50 → 47.50 (0.33)|105 → 51.13 (0.35)|101 → 76.00 (0.52)|

## All effective campaign cells by room type
|Area or room type|Effective cells|Crates raw → expected (mean)|Barrels|Common chests|Special chests|Direct traps|Controller traps|
|---|---:|---:|---:|---:|---:|---:|---:|
|Normal|107|255 → 217.50 (2.03)|232 → 192.00 (1.79)|522 → 307.29 (2.87)|4 → 3.50 (0.03)|100 → 46.13 (0.43)|79 → 55.50 (0.52)|
|Boss|14|38 → 33.00 (2.36)|25 → 24.00 (1.71)|54 → 46.21 (3.30)|42 → 40.00 (2.86)|1 → 1.00 (0.07)|15 → 14.50 (1.04)|
|City|3|6 → 6.00 (2.00)|4 → 4.00 (1.33)|1 → 1.00 (0.33)|4 → 4.00 (1.33)|0 → 0.00 (0.00)|0 → 0.00 (0.00)|
|Transition|7|17 → 17.00 (2.43)|24 → 24.00 (3.43)|20 → 12.25 (1.75)|0 → 0.00 (0.00)|0 → 0.00 (0.00)|6 → 5.00 (0.71)|
|Virtue|5|0 → 0.00 (0.00)|0 → 0.00 (0.00)|9 → 9.00 (1.80)|0 → 0.00 (0.00)|4 → 4.00 (0.80)|1 → 1.00 (0.20)|
|Castle|8|3 → 3.00 (0.38)|2 → 2.00 (0.25)|12 → 5.63 (0.70)|0 → 0.00 (0.00)|0 → 0.00 (0.00)|0 → 0.00 (0.00)|
|Arena|1|0 → 0.00 (0.00)|0 → 0.00 (0.00)|0 → 0.00 (0.00)|0 → 0.00 (0.00)|0 → 0.00 (0.00)|0 → 0.00 (0.00)|
|Total|145|319 → 276.50 (1.91)|287 → 246.00 (1.70)|618 → 381.37 (2.63)|50 → 47.50 (0.33)|105 → 51.13 (0.35)|101 → 76.00 (0.52)|

## Examples and interpretation

- Castle TOWN006 has six potential common chests with native detail 0x70 each (46.875% probability); it occurs twice, contributing 12 candidate records, expected 5.625 chests. TOWN000 has one guaranteed common chest; TOWNST0 has three guaranteed common chests and is technically assigned to Cellar. Castle rooms contain concentrated treasure, not identical chest counts.
- Cellar has 15 effective cells in its area: 30 guaranteed total chests, including castle-to-cellar transition. Its 11 normal cells have 17 guaranteed chests (one CELLR004 duplicate), the two bosses have four each, and CELLRST0 has two.
- SEWER008 has 12 potential chest records in one group (~5.23 expected). MINESVR0 has nine guaranteed common chests; ABYSS009 has groups of six and nine, one rich alternative. LOWER004 has eight guaranteed normal chests. Some rooms have zero.
- Across all 145 cells the mean is 2.63 common and 0.33 special chests; normal combat cells alone average 2.87 common, 0.033 special. Boss reward rooms are deliberately richer (3.30 common and 2.86 special per cell). Apply these category-specific values to the 18 forest rooms; do not place three identical chests in every room or add mechanics to empty arenas. Controller traps are not interchangeable with direct hazard traps.

Raw counts in the 145-SRF template catalogue (not actual campaign multiplicity): 315 CCRATE, 284 CBARREL, 661 CCHEST, 206 PTRAP, 817 CRANDOM. The CSV records campaign multiplicity exactly.
