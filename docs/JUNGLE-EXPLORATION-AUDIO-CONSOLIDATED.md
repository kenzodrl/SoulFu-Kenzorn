# Forest exploration and supplied effects — consolidated preview

The exact approved redesigned graph (`092935269a3750fb187479fd82dd952a6bb17e95`)
is the base. The eight user-supplied boss OGG resources, five SSC files and
sound-pack documentation from `df8d917a0a0e58c5d71905bca2d3ee82676ce851` are
transplanted by their exact Git blobs, keeping the four first-pack effects.
The isolated preview now contains **12 supplied sound effects**.

- The new campaign's optional city leaf at five crossings, southern bridge,
  two guaranteed circuits, possible third circuit and both boss cuts are
  byte-identical to the approved native exploration graph.
- The existing 18 room templates, boss/core/shrine progression, shop, save
  schemas, combat behavior and music are unchanged. Earlier KZS3 graphs
  retain their original topology, while KZS1/2 saves do not acquire Forest.
- New and prior SFX remain local cosmetic events, at their accepted native
  triggers; no per-player duplications or additional random state.
- The full predecessors have already been validated: graph run 51783342163
  (256 focused seeds, 12 complete worlds, 3 fallbacks), SFX run 51783549444
  (33 scenarios, all 12 assets native-decoded). The merge CI uses exact source
  and SHA-256 comparisons rather than repeating those full suites.
- One canonical C/SSC private native renderer build verifies a representative
  real seed 142 native CDOOR route, city/save/re-entry, both boss gates, three
  cores, terminal reward saves and original Caves exit while tracing effects;
  prior KZS1/2/3 save compatibility and a short contact smoke cover all 12.
  Technical verification only: headless SDL does not imply a listening test.
- No main or Rust merge, no package or new drop changes. Port both documented
  changes to Rust after approval: topology from JUNGLE-EXPLORATION-GRAPH.md,
  and once-only sound transitions from FOREST-BOSS-SFX-SECOND-PACK.md and
  FOREST-MONSTER-SFX-FIRST-PACK.md.
