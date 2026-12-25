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
