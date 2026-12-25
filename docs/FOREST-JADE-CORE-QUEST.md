# Forest Jade Cores — isolated native prototype

Base: `08a361312382a5b95fe9a840761d1dadc9a5bdad`. No SRF geometry, authored object records, map generator/campaign graph, seven other preview mobs or approved guardian models/textures changed.

## Shared state and save contract

- `KzForestQuest` (`source/forestquest.h`): four explicit bytes, stages [Terraces, Temple, Forgotten] = 0 alive / 1 defeated and core present / 2 core collected / 3 deposited; `awakened` = 0/1. It is per campaign; `map_clear` resets it.
- No item slots, key counts, enemy object-record bits, virtue flags, door bits or twin boss bits used. The three exact room marker records are owned by the explicit stage; a dropped uncollected core is restored at its authored guardian anchor on room re-entry. The immediate kill drops it physically at the defeated guardian (dry anchor fallback for pits/water).
- KZS3 (511212 bytes) adds the four bytes immediately after KZS2's unchanged prefix through camera, then the CRC32. KZS1 (508008) and KZS2 (511208) retain their exact original CRC validation, migrate with zero quest state, and preserve original slot bytes as .v1/.v2 before any first successful rewrite; reading does not write. New CRC covers quest state. Active quest saves require one of each of the four authored rooms.
- `SYS_FORESTCORE=249` native SSC API: Get(id,0): core 0–2 stage, 3 awakened, 4 current quest-room id (255 nonquest), 5 arena bool, 6 reward permission (always false in this awakening-only prototype). Set(id,op,actor): op 1 dead guardian, 2 physical core pickup, 3 matching altar deposit, 4 awaken (id3). The C gateway checks exact caller script, room, id, strict sequential state and actual living local hero within supported ground reach. Awakening needs all three deposits and exactly one native boss actor. No arbitrary quest writes.

## Runtime

- Only guaranteed `CJPGOLEM` records in JUNGLE01 Broken Terraces, JUNGLE03 Temple Court, JUNGLE10 Forgotten Court become hostile. 20 HP, slow native collision-resolved gait, 5 bash damage on approved frame17; no bump damage. No random bag/reward drops. Re-entry suppression/restoration uses explicit state, not native random object indices.
- Physical `JCORE.DDD` facets use the existing approved golem jade atlas. `CJCORE` detects all 1–4 actual local heroes, atomically consumes the unique stage, and supplies English feedback.
- JUNGBOS1 dynamic altars are at exact authored coordinates N (0,24), SW (-21.650635,-13.5), SE (21.650635,-13.5), rotated with the native room. Their existing geometry is untouched. Approaching the matching altar with a carried core consumes only that core and displays it above the altar; other altars do nothing. The third triggers one approved `JROOTBOS` awakening action EXTRA (96 frames); after leaving, one idle boss is restored, never a second intro. No boss before completion. It has no collision, damage, combat or defeat in this prototype.
- All six original arena chests remain physically present but sealed, including direct calls to the shared unlock path; only future actual boss defeat may authorize reward access. Other room chests unchanged.

## Rust port later

No Rust work in this branch. Port the small state/type and pure transition predicates in forestquest.h, native authenticated SSC gateway in forestquest_engine.h and opcode 249, exact named-room spawn hooks in room.c, campaign reset in map.c, KZS3 read/write/legacy migration and CRC in store.h/engine.h, hidden socket render guard in charact.c. Keep the SSC scripts/resources and byte-format/legacy compatibility tests as contract. Future boss combat must add explicit defeated state and reward permission; no current operation can grant it. The four-room native test map is deliberately staging only; actual campaign graph and package integration remain separate.
