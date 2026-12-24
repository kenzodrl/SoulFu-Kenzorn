# The Verdant Ruins — Elf/Druid city, independent visual concept

Fictional jungle/ancient earthwork-inspired design. It is not intended as a literal historic reconstruction. New native SRF only, based on stable main; no previous wooden settlement textures or geometry in this branch, no integration or playable output.

- Irregular valley with continuous sinuous river, real native water surface, south stone trail gate and ancient bridge, a central level respite/court before the high stepped living-tree shrine.
- Reinhabited stone ruins rather than wooden houses: two connected ground-market complexes, elevated western archery precinct, asymmetrical northeast Druid sanctuary with stair access and raised stone causeways. Carved masonry, recessed black openings of future trading places, aged moss stone and overgrown roots.
- Natural northeast onward trail reserves a second distinct physical wall approach and gate. Both routes are ordinary stone paths intended for future native room links; this design does not add map graph, door scripts, shop stock, NPCs, quest logic or other gameplay. When region integration is approved, choose actual native wall segments at the south boundary around (-6,-54) and north boundary around (12,55), leaving these walkable routes. No teleporter.
- Room-specific native materials only (23 referenced JPGs), existing shared game assets unchanged. Forest trunks and understory sample actual quantized terrain for support; vines and fig roots attach visibly to stone.
- Native renderer uses exterior flags for ELFTWN0 only, because there is not yet a MAPGEN room entry. All captures are native game-engine visual previews.

Source generator: `qa/town/verdant-ruins-design.py`. Renderer-only workflow; no Windows/gameplay build.

Refined native concept adds layered weathered masonry courses, stepped carved pilasters, asymmetric surviving upper chambers, monumental sacred crown, stair cheek stones, perimeter jungle planting and contrasting stone/moss materials. The room's water still uses the original native water shader and all original physics; only the draw RGB constants for the exact copied room title `The Verdant Ruins` receive a muted rainforest tint. All other rooms retain original draw RGB values. This branch-only native C change is exclusively a rendering choice.
