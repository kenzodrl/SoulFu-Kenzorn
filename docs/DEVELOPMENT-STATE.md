# SoulFu: Kenzorn — development state

## Verified baseline (2026-12-19)
- Source branch: lote-6.2-consolidation.
- Verified build commit: 4b9ad122f24b18b46df718ea1b692361d19e7d3e.
- CI run: https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50488859457 — all steps successful.
- Artifact: 17309494531, expires 2027-01-18. Windows x64 portable package.
- Static stabilization checks, compilation and ZIP integrity passed. Runtime gameplay not verified.

## Development policy
Use this baseline for subsequent work; retain archives and avoid force pushes. Do not promote untested changes to main. Old save compatibility is not required, but new saves must work reliably. Preserve original visual identity. No routine owner approvals or manual compilation required.

## Next gates
1. Establish repeatable runtime smoke testing (startup, menu, new game, clean exit) and retain logs.
2. Audit existing gameplay changes and regression coverage before expanding combat and movement.
3. Implement bounded changes with automated checks, compile, inspect artifacts, document results.
4. Promote only after validation; preserve rollback references.

Update this file with actual evidence after each development cycle. Do not equate successful compilation with functional gameplay validation.

## 7.1 audit and 7.2 integration (2026-12-19)

- 7.0 run 50489551719 started the 6.2 baseline. 7.1 commit 42873b33 / run 50527171169 built and started its own package, artifact 17325622381. All nine hashes and build ID checked again offline. The 1,840-file SDF had 256 scripts and no KZ menu. The workflow carried the gameplay and stability fixes through 6.2 but omitted the separate native-menu assembly.
- 6.1 diverged from ca4df0f5 with a workflow change and save61/kz_store.h declarations only. No storage implementation or call sites reached 7.1. The historical TODO lives in the pinned engine checkout under notes/Master To Do List.txt.
- 7.2 integrates native-menu after stabilization. Offline verification passed on the extracted 7.1 baseline (1,866 files, 259 script pairs, 20 tiles, 192 jump + 12 save simulations). Windows CI checks the portable first, then exercises the same SDF using a separate test binary, a fresh profile and synthetic inputs. Button callbacks bypass pointer hit testing. Windows results below.
- v0.7.2 be29a90f, [run 50527818881](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50527818881), portable 17325427995, diagnostics 17325722208. Both jobs passed. Verified the ZIP locally and inspected the captured menu, character and town screens. Stock EXE survived 20 s and closed with code 0. Test EXE opened Settings and Controls, selected a Soldier, moved over 1 unit, performed action 13, saved 502984 bytes and requested overwrite confirmation. A second process loaded slot 1 and matched name/class/HP with HUD active. No target damage, physical mouse or joystick verified.
- First run on a machine without a joystick selected no device. The probe supplied keyboard bindings, hiding that usability issue. Next cycle should use the shipped bindings, guard against interrupted writes and exercise corrupt saves. Keep main and the two archived branches unchanged.

## 7.3 verified development baseline (2026-12-19)

Branch lote-7.3-save-recovery. Keep SAVE*.DAT separate. KZ1-1.DAT through KZ1-12.DAT use a fixed 508008-byte little-endian snapshot with CRC-32, bounded room and actor indices, resource checks and a staged load. Save to a sibling temporary file, flush, sync, reread, rotate the previous verified snapshot to .bak and replace. Bad primary files never rotate into backups. The loader can use a valid backup without overwriting the damaged primary. This protects against accidental damage, not hostile input or simultaneous sessions. The stored gameplay fields follow the original engine. The first-run keyboard default only changes the embedded CONFIG.DAT.

- Commit 894ba04ff88e2c00a583dddec90ddfc7e4ef89b0, [run 50528338770](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50528338770), portable 17326290386, diagnostics 17325338948. Inner ZIP SHA-256 b99d6ffd4ea0c1a0b9dfdbdd818fcba6780631a8ba40c8007c939b7ccb0f648d. Both jobs passed. Rechecked the ZIP, x64 format, 12 manifest entries and unpacked SDF locally. No diagnostic executable in the portable.
- Windows Server 2022: production startup and normal shutdown passed. Four isolated test processes confirmed the shipped keyboard bindings, gameplay from 7.2, overwrite and previous snapshot, ordinary load, recovery after truncating the primary to three bytes, and refusal when the backup was also modified. Recovery screenshot shows the Backup label. Native store unit tests passed with address/undefined behavior sanitizers, including failed replacement. Power loss, additional classes, multiple local players and a complete campaign remain unverified. This is the Lote 8 starting point.

## Lote 8.0 — companion navigation (2026-12-19)
Branch lote-8-companion-navigation. Apply lote-8/companions.py before compilation. Follow now uses bounded formation rows instead of multiplying the raw actor index, ignores a shared missing-target sentinel, and tries the leader when the formation route fails. Both heart routines restore destination and waypoint history. Squires honor orders before seeking supplies. The new guard checks the first six units of a grounded ally's proposed route at half-unit intervals, including lava resistance and deep water. Movement is held and retried if unsafe. It does not solve every dead end or predict landing trajectories.

The Windows probe creates test-only actors in town after normal reload. Automated callback coverage does not validate every class, enemy, joystick, transport or room. New saves stay separate from legacy SAVE*.DAT.

- v0.8.0 51a95e4384957b640b57a0ff5e8aedf8169ce74b, [run 50528860314](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50528860314), portable 17325698879, diagnostics 17326261255. Both jobs passed. Inner ZIP b2b0873774d3ff5216df0c402efa67be5619dada64943a0ad1e99be1fdc316d7. Local recheck passed after SDF extraction. Actual Squire AIScript held position while injured, retained the rally target, recovered from a missing door and chose a nearby heart (both coordinate deltas zero). Formation bounds for all 128 indices, 8 headings, pit and fluid handling, and failed-path restoration were simulated. Live hazard traversal, sustained battles and exhaustive spell combinations remain open.

## Lote 9.0 — special behaviors (2026-12-19)
Branch lote-9-special-behaviors. Porc allies share standard orders. Hostile Porcs recheck remembered targets. Tranch exits immediately after a failed route and clears active bump damage on dismount. Wuff stops residual steering, charge and breath on dismount. Carrion accepts Jump in all four slots, retains the empty Special 1 fallback and restores gravity on interruption. Test-only callbacks run after backup recovery.

- v0.9.0 e13bce01f522f26dd33f3da5b828c502531d4d41, [run 50529228976](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50529228976), portable 17326601231, diagnostics 17325989145. Both jobs and local ZIP/SDF rechecks passed. Inner ZIP SHA-256 0fe030d9805d40ba3bdc384299f238bc8c1102aa4416b321ced658f48276628b. In the native Windows test process Wuff cancelled crouch and breath, Tranch cleared collision damage, allied Porc kept Stand after wall contact, and Carrion started and stopped flight in all four Jump slots and the empty Special 1 fallback. These are engine callbacks, not full rider collision trajectories.

## Lote 10.0 — controllers and vehicles (2026-12-19)
Branch lote-10-input-vehicles. Preserve SDL instance identity across index changes and read remapping input only from the selected pad. Limit enumeration to the engine arrays. UI button indices 1–19 are physical, 20–29 are the D-pad, triggers and right stick. Ignore extra physical buttons instead of aliasing these. The Gonne now permits a small vertical component (0.15 for 1.5 horizontal speed). Rowboat releases its destination on dismount and drops hover when levitation ends. Verification includes two SDL virtual controllers, vehicle events and engine aiming. Physical controller models and moving riders on water remain separate test needs.

- Initial run 50529607489 caught an idle trigger being interpreted as the right stick. Reproduced with SDL virtual devices locally. Read the game controller axis bindings when available and keep legacy axes on unmapped joysticks. Windows repeated the original isolation check and additionally verified the controller axis layout, reversal, hot unplug and eventual button release.
- v0.10.0 56bdee676d320a7ae8f9aaa10c640919b9a46623, [run 50530232159](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50530232159), portable 17326363897, diagnostics 17326741693. Both jobs passed. Rechecked ZIP SHA-256 3fe032095d780ab6040057cc002cf45acce85dec31b4feb7eb15cd5c6e0af15d, manifest, PE x64 and extracted SDF. Runtime passed Rowboat and Tanke dismount callbacks plus lower, level and upper autoaim targets. Firing from a moving vehicle and real hardware remain unverified.

## Lote 11 — first daylight pilot and world inventory (2026-12-19)
Branch lote-11-town-pilot. Limit daylight changes to the opaque geometry of TOWN000. Keep texture sources, alpha passes, character models, UI, water and outlines unchanged. Compare the room before characters are drawn in the diagnostic executable. Measure each of 256 input intensities. The diagnostic also traverses actual room links from room zero, lists models, animation entries and spawn statistics, and checks the 14 requested creature variants. This is the beginning of the Lote 12 and 13 audit.

- v0.11.0 a2666c5eeb9a0838522af2493cdb4a6302ca4e09, [run 50530568301](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50530568301), portable 17326587860, diagnostics 17326688672. Windows and local archive/SDF checks passed. Inner SHA-256 8117b5961a4f5f61e81425ce0d94adf217c1704f8c5bdcf084351ec35943d473. All 256 input levels are monotone with channel displacement at most 15 before texture modulation. Compared the same camera view of reference.bmp and pilot.bmp at 1024×768. 627851 pixels differed. Building edges, ground detail and the HUD remained legible in the pilot and town captures. Keep the experiment local to this room. Materials, decals and shadows still need separate work.
- All 14 test spawns had a valid model, HP and positive collision dimensions. The Spork Wraithe uses subtype 192 and the Shaman uses 64. The two Ogre variants showed just 3 base frames, the Copter 2. The expected swim actions were absent from Snake, Whelp, Kitten and Lizzerman. These tables do not prove combat, loot or visual quality. Watcher, Ogre and Copter reported zero base XP in this sample.
- In this one generated campaign all 141 rooms were reachable by graph search from the initial town, with 150 reciprocal connections. This held after both restore paths. Geometry, locks and other seeds are not implied. 142 unique SRF literals in MAPGEN map to 146 available rooms. BOSS000 has two potential exits, 22 waypoints and Dragon placements. CAVES018 and CAVES019 each have four candidate walls, zero waypoints and 13 stalagmites. TRACK000 has no door candidates and contains karts. All four remain outside the literal references. Keep them for review. PFLUFF appears under 53 RUN and two SRC object names. Both extensions are handled by the loader. MINESST0 and ABYSSBS0 are absent. ABYSSST0 exists and is referenced. No new campaign transitions enabled.

## Lote 12 — first creature behaviors (2026-12-19)
Branch lote-12-creature-behaviors. Hostile Lumpkins retreat for 35 ticks after a lethal hit within 18 units if they can move and six units of sampled ground are safe. Hostile Watchers can use a short electric counter and a forward ranged arc. Only the blue Spork variant of the Wraithe family gets the ranged discharge. The scripts use the existing beam, impact and deflection path, with a visible spark, delayed release, team checks, a 32-unit range and 100-tick cooldown. No additional boss encounter activated. Keep this balance provisional pending encounter tests.
