# Native Jungle encounter study

Four new independent room templates in the approved jungle visual language; no campaign graph changes, no playable distribution, no new enemy scripts or region balance system.

| Room | Encounter space | Genuine native passage walls | Existing encounter examples |
| --- | --- | --- | --- |
| JUNGLE00 | Canopy path and broad natural clearing with separate rocks/roots | 3 | 5 |
| JUNGLE01 | Interrupted ruin walls and raised terrace reached by stairs | 3 | 5 |
| JUNGLE02 | Curved river, dry shore fighting pads, continuous bridge + optional stepping stones | 2 | 4 |
| JUNGLE03 | Compact former temple, broken columns, accessible ritual platform | 3 | 5 |

All examples use existing enemy RUNs (snake, grub, spider, bat), with native room placement records. Region-level random selection, balancing, route refinement and real linkage are deferred. No new treasure or stock. The current independent city ELFTWN0 binary is preserved exactly. Each room's actual geometry references the approved ELR material files without new shared textures.

Native black silhouettes: for these five exact room titles, the normal model-outline setting also activates the engine's existing exterior room-outline pass (backface extrusion at 1.25× original thickness). Explicit outlines-off remains respected, and all other room titles stay on the original path. This is a purely rendering change with no collision mesh modification. Water tint already used on city also applies to exact river-room title; original native water geometry, alpha, animation and physics unchanged.

`qa/town/jungle-normal-design.py` reproduces the four SRF files from a classic room template. Workflow only verifies native assets/loaded room assembly and renders actual game screenshots.

Native fixed example object records use full spawn chance and subtype 0/1; the actual motor state is checked after rendering. The genuine standard door-model slots 1–3 retain classic NOHEIGHT/NOLINE flags, and authored stone masses have separate material layers. Rock shoulders anchor the visible native passage arches in terrain. Preview uses outdoor normal-room flags, not town flag; campaign region definition remains deferred.
