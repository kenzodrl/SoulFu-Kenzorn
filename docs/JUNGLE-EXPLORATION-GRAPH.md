# Forest exploration graph — native preview, city as optional destination
Base: 22c0d0ba627e01c59003dcff52132657b75cd02a (already consolidated Forest and first sound pack).
No main, Rust, playable package or audio changes. This supersedes the old
city-first linear layout for **new campaigns only**.

## Logical structure

- The first room after Sewers is one of the existing ordinary Forest rooms,
  never the city. Six shuffled pre-Jaguar templates form a fork/merge circuit.
- A native leaf reached in five door crossings from Sewers is the Verdant Ruins
  city, connected only to a room on the alternative branch. The exact approved
  south/bridge wall (13) is required. Its unused north wall (55) is visually
  sealed by the existing foliage portal system. Its return is the same real
  door. The main route to the boss and ultimately to Caves bypasses the city.
- Both pre-Jaguar paths merge before the existing boss room. The Jaguar remains
  a two-door cut vertex, followed by seven shuffled normal rooms with a
  guaranteed second fork/merge circuit. One core golem is always on each
  alternate post-Jaguar route; the third is shuffled among remaining positions.
- When available, another native internal edge links the two post-Jaguar
  branches, producing a third circuit. Never links across a boss cut or adds
  a second entry to the city. Both boss indices are in forward progression
  order, preserving their existing terminal gate logic.
- The existing Guardian, Compassion shrine, Grotto, and Caves exit remain
  sequential mandatory gates. All 18 approved SRFs remain exact.

## Spatial generation and fallback

The native generator first embeds room positions on two joined, bent circuit
shapes. Room identities, facing, bend, branch orientation and spacing are
seeded. It reserves each required wall in actual native connection order,
including the last merge and the city-specific bridge, and uses the engine's
real wall-normal selection, native `map_add_room` / `map_connect_rooms` and
hallway overlap checks. Geometry is quantized exactly as the native map records.
Each edge is tested again after all rooms have been placed. The original Caves room-add loop now also rejects only a candidate whose footprint cuts the existing Forest Grotto-to-Caves link, since native hallway testing cannot anticipate later room placements. Failed attempts roll
back the new region completely. Wider, deterministic fallback embeddings
preserve both loops and the city leaf, rather than reverting to a spine.

The temple core, boss gates, city logic, quests, difficulty, audio, room assets,
door logic and original area levels/IDs are unmodified. No save schema change.
Generating a new campaign uses this topology; loading KZS1/KZS2 or an already
generated KZS3 (including the original two-door city) keeps the saved graph.

## Rust port
Retain the ordered graph topology and exact template IDs, native-ish wall
compatibility/quantization and geometric overlap rules, city wall ID 13, two
boss cuts and bounded rollback. Keep the save loader's preserved graphs. The
new generator is confined to source/kz_forest_campaign.h and a narrow candidate check in source/map.c for the existing Grotto-to-Caves hallway; no other production source or data files changed.

## Evidence
Private native C renderer exports actual map_room_data (centre, rotation,
wall selection, peers) and the same native-transformed SRF minimap triangles
and exterior-wall vertices used by the engine, with native room_find_wall_center
endpoints. PNG visualizations keep one spatial scale and true north-up
positions; they are annotated views of native map data, not concepts or
fabricated room layouts. Actual room transit, city leaf and reciprocal return,
boss/core gates, dry respawn, existing legacy/new saves and 256 focused seeds
plus 12 full campaigns and fallback are tested by a dedicated native CI.
