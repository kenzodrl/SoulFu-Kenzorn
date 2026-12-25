# Desert — eight first-pass native graybox rooms
Purpose: approve the topology and volumetry before designing city, architecture, textures or gameplay. Isolated preview, no MapGen integration, no mobs, loot, quest or new assets other than eight native SRF rooms. All materials temporary from the game (sand, cave stone, paving, black). No music or sound changes. Native Game Editor data only; the Python script is an offline authoring tool, never used in the game runtime.

| Room | Example | Doors | Dimensions (feet) | Native terrain range |
| --- | --- | ---: | --- | --- |
| DESERT00 | 01 Cânion sinuoso | 2 | 56 × 95 | 0.0 to +12.1 |
| DESERT01 | 02 Bifurcação T | 3 | 95 × 75 | -0.1 to +12.7 |
| DESERT02 | 03 Cruzamento assimétrico | 4 | 107 × 99 | -0.1 to +14.2 |
| DESERT03 | 04 Poço seco oval | 3 | 86 × 78 | -5.5 to +13.1 |
| DESERT04 | 05 Ruína em terraços | 4 | 102 × 75 | -0.1 to +11.8 |
| DESERT05 | 06 Circuito da ilha | 3 | 88 × 79 | -0.2 to +12.1 |
| DESERT06 | 07 Beco sem saída | 1 | 47 × 45 | 0.0 to +8.1 |
| DESERT07 | 08 Desfiladeiro multinível | 4 | 120 × 87 | -4.4 to +9.9 |

All footprints are actual nonconvex SRF boundaries and exact minimap ear triangulation; all doors carry the original flag 5 and use a compact temporary black recess aligned with the native wall segment. Native waypoint paths are connected. Room 06 provides two routes around a raised massif and a true internal loop; room 07 is a one-door branch. Room 05 includes eight broad 0.625-foot stair risers and an elevated terrace, room 04 includes a dry bowl and ramped internal platform, and room 08 supports separated elevation zones. This is not a campaign graph: the approved eventual design will use more loops/branches/optional dead-ends than the forest while preserving native connection constraints. The future desert city, oasis, palms, bosses, treasure and ecology are not yet designed.

See `qa/desert/basic-layout-manifest.json` for exact SHA256 of each authored room, doors and their inward direction, contour data from specs, intended routes, dimensions and terrain statistics. `qa/desert/render-basic-layouts.py` uses actual runtime preview and native collision maps rather than mock visuals.
