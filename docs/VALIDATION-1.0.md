# SoulFu Kenzorn 1.0 validation plan

This is a development checklist. Use the last verified build and digest in [DEVELOPMENT-STATE.md](DEVELOPMENT-STATE.md). Keep the original engine, English UI, classic art and original notices. Keep distribution and stable-branch promotion separate from testing.

## Reproducible checks

The Windows workflow produces the portable archive, source-derived catalogs, test executable and diagnostics as separate artifacts. Each run starts with an isolated profile. A failed run is ineligible for handoff. Rebuild the affected branch and preserve the failure log.

| Evidence | Coverage | Limits |
| --- | --- | --- |
| Build job and archive manifest | C compilation, data compiler, SRC/RUN pairs, literal references, book bounds, Tinker cases, score instruments, wallet limits and hashes | Asset validity alone cannot show whether the game plays well. |
| Portable executable on Windows Server 2022 | Extract the inner ZIP, verify all twelve checksums and commit, keep the real window open 20 seconds, request close and expect code 0 | Startup only. |
| Separate instrumented executable using the same SDF | Twenty processes exercise new game, the Abyss, retreat and two returns, combat and co-op, wheel, workshop, gallery, reload, travel, area resume, pets, requests, G'nome, recovery, rejection, camera, remapped profile and SDL dummy mixer | Input, XP, some rolls, actor placement and timed callbacks are controlled. |
| Separate combat profile | New game and 195 moving trials in an isolated copy of the portable directory | Same instrumented executable and scripted inputs. No human play. |
| Windows diagnostics | Retain per-process logs, captures and integrated.json. Check the commit and phase markers including eight class results, four players, workshop, book pages, rewards and 17 non-silent score starts. | Read the logs and inspect frames. A nonzero buffer says nothing about subjective sound quality. |
| Local artifact verification | Compare SHA-256, PE architecture and dependencies, unpack SDF and check all 187 decoded Ogg streams and post-build catalogs | Different graphics and sound devices need hands-on coverage. |

## Pending before a 1.0 decision

Record the commit, machine, player count, profile, class, seed or saved route, steps and actual result for each session. Reproduce defects on a fresh profile and retain a screenshot or save when useful. Add a targeted regression before marking a fixed failure closed.

1. On Windows 11, extract the exact delivered ZIP to a standard user folder. Exercise keyboard, mouse, fullscreen, scaling, focus changes, exit, restart, a current-format save and backup recovery. Do not require historical save import.
2. Play with one to four physical pads. Check movement during camera rotation and zoom, dead zones, unplugging, rebinding, restoring only one player, profile persistence and shared-camera contention. Include a controller with a different axis layout. With Tinker in either Special slot, tap while aiming and tap at rest. Move through all 16 icons at half and full deflection. Center to cancel, try a locked item and confirm movement after release. Pause or unplug while holding. Open two wheels together and release only one. Check ownership and visibility at different aspect ratios.
3. Compare all eight classes on matched routes with similar loot. Log time and XP to levels 4, 5, 8 and 10, damage dealt and taken, deaths, healing, helper uptime and boss clears. Repeat uncontrolled runs. Include a run without medals, one with all available medals and a detour through an unfinished room. Confirm no repeat XP from mapping or backtracking, even after reload. A scripted level cap is insufficient to establish parity.
4. For G'nome compare INT-first and DEX-first routes. Log time to 30 INT, actual ammo use, accuracy, reload, failed crafts, inventory losses and Copter uptime against late enemies. Check mount transitions and death. Use the [workshop recipes](CLASS-BALANCE.md) under pressure. Test switching hats after a level loss, four lights, multi-user scans, ammunition exhaustion, close-range blasts and enemy resistances.
5. Play from town to the intended ending. Check mandatory objectives, one-way routes, keys, respawn, blocked exits, room changes and backtracking with companions. Inspect both type-6 walls. CDOOR converts a boss subtype to a wooden door, but the room loader currently assigns explicit subtypes only for types 3 and 4. Scripted door fixtures do not certify the campaign.
6. Complete both merchant requests with different party members, buy and sell at capacity and try repeat delivery after a return to town. Review reward pacing, shop prices, pet capacity and all visible prompts at several UI scales.
7. Listen on physical audio outputs through score transitions, a long battle, overlapping weapons and quiet menus. Check the Caves flute replacement against the desired sound. Read the remaining English flavor text, signs and books in context. The separate catalogs are preparation for future localization.
8. Review the town gate from both sides, all seven underground palettes, lava and headlamp combinations, license notices, remaining known faults and the signed-off build digest before any public release. Keep main and archive refs pinned during development.

## First integrated baseline, 20 December 2026

[Run 50576432361](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50576432361) built v0.17.0 at 519c009f. The verified ZIP is 12,118,981 bytes. See the master for the full hash. Both jobs passed. The diagnostic JSON lists 41 conditions matching 60 log entries. The portable startup process and all twelve test processes produced empty standard error files.

| Area | Evidence | Next check |
| --- | --- | --- |
| Travel and saves | 32 generated graphs of 136–144 rooms, seed replay, 0 → 2 → 0, slot 2 reload, invalid file rejection and backup recovery. Wooden lock and shutter events passed in a temporary fixture. | Review the dark rectangular threshold and transparent arch visible in returned.bmp in motion. Confirm mandatory routes without forced collisions. |
| Classes | Eight spawn and defense checks, XP levels 1–10 with injected badges and 40 reload timer cases. G'nome reached INT 30 at level 4 with 14 purchases from INT 16. A selected d20 roll of 7 built the Copter. | Compare actual campaign performance and random craft failures. |
| Town and books | Full bag and sale boundaries, request and reward limits, repeat prevention, slot 3 reload, five book openings. Captures show the tab clear of both merchant labels and the updated G'nome and spell pages. | Check local co-op interactions and more resolutions. |
| Camera | Virtual SDL P1–P4, independent move/rotate/zoom, P2 custom mapping on restart, P3 reset only. | Check physical devices on Windows 11. |
| Audio | Output from all 17 score openings. With the same dummy setup the largest peak fell from 32767 to 31408. All seven peaks below the curve threshold matched the earlier run. | Listen to complete tracks and check effects in extended battles. |

A local comparison to v0.15.2 preserved the full set of 1,866 data entry names. The 248 unchanged script sources also matched their baseline compiled bodies after normalizing the compiler's four repeated relocation words at function calls. The original controller configuration, room geometry, models, textures and Ogg files matched byte for byte. Local negative controls in temporary copies rejected changes to the Copter guide, Missile mana cost, joystick name, shop reward, Caves instrument and Tinker odds.

## Workshop and progression, 20 December 2026

[Windows run 50602470709](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50602470709) verified the first workshop package. [Windows run 50603087666](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50603087666) tested the integrated v0.19.0 build at c4601bab. Its 12,128,052-byte portable ZIP contains the playable executable and no diagnostic binary. The Windows runner confirmed normal startup and shutdown. The separate executable completed thirteen processes with empty standard error and 47 conditions matching 66 log entries.

| Test | Controlled outcome |
| --- | --- |
| Eight classes | Level 1 to 10 with no medal requirement and 45 spendable points in total. The C harness also tested 117,504 combinations of class, badge state, INT and level. |
| Traversal | At level 5 and INT 15, enter a revealed room 2 from room 0. XP increases from 1500 to 1524 and Diligence from 40 to 41. Travel back, repeat the trip and return. XP and Diligence hold at 1524 and 41. A second process restores the saved room and visited flag. |
| Loot and town | A failed unlock pays nothing. One chest key gives access to a single 15 XP award. The requests give 60 and 120 XP at INT 15, with repeat attempts blocked and state restored from slot 3. |
| Workshop | Level and INT checks, stack costs, six exclusive designs, unequip, re-equip, quest state, slot 4 save/reload, active lamp and scanner targets. Two nearby marks, then no extra mark from a spent chest, friendly actor or distant target. A live trap generates a signal and an inactive trap does not. |
| Weapons | Sniper removes 10 HP from its target, none from the neighbor. Bazooka costs three rounds, rejects an underfunded shot and removes seven HP from each of two nearby targets on a simulated wall hit. The ally, owner and distant enemy retain their original HP. No general DPS estimate follows from these fixtures. |
| Other coverage | 40 Gonne timing cases, controlled Copter build and climb, five books, 32 generated maps, save recovery, remapping and independent camera settings, and 17 non-silent music starts on the dummy mixer. |

Remaining field checks include item selection by physical pad, sustained weapon handling, muzzle and blast readability, assist balance, direct effect measurements for Sights, Engineer, Pilot and Crown, a full campaign and audio listening. The dark shape at the town gate remains visible in the return capture. The v0.17.0 results above are historical.

## Weapon and workshop regression, 20 December 2026

[Windows run 50604070827](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50604070827) verified v0.19.1 at 989777e7. The previous outstanding callback measurements are complete. The playable executable opened and closed normally on Windows Server 2022. The instrumented build completed 13 processes with 49 conditions and 69 matches. Standard error was empty. Progression, traversal, chest and merchant XP, save recovery, camera, books, sound and the earlier workshop checks passed again.

| Fixture | Measured result |
| --- | --- |
| Sights | Long Gonne reload at DEX 10 and INT 35 changed from 48 to 40 ticks. Dropping to level 5 restored the 48-tick delay. |
| Engineer | At level 7 with INT 35 and a selected d20 roll of 12, Tinker built a 13 HP Copter. The roll exceeds the ordinary threshold and falls within the equipped bonus. |
| Pilot | One climb input changed the requested height above current position from 1.50 to 1.90. This is a target height, not a measured speed. |
| Crown | A damaged owned machine in range went from 12 to 13 HP for one round. A distant machine, one with a different owner and a full-health machine consumed nothing. |
| Meshes | The actor's right-hand slot pointed to the expected KZSNIPER and KZBAZOOK models. Each three-pose model passed independent checks on vertex indices, triangle winding, enclosed volume, joint transforms and local build equivalence. Both weapons were visible in frontal captures, with different barrel widths. The scope needs side-view inspection in motion. |

Continue with hardware, multiplayer, campaign and listening checks. Use the latest package hash in the master. Avoid inferring balance across a whole campaign from controlled contact and weapon tests.

## Free assembly, dedicated reserves and art, 20 December 2026

Use the [current recipes](CLASS-BALANCE.md) for this build. The level and shared-ammunition rules of the 0.19 sessions above are historical.

- [0.20.0](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50613797259) introduced free hats and free Crown repairs. With controlled d20 rolls, a level 1 G'nome met each threshold by INT alone, a failed initial roll preserved existing gear, and a learned design could be taken off without a roll. Two independent reserves for the same player survived a save and load. An empty gun could not draw on the other gun or on normal ammunition.
- The verified Windows package for v0.21.0 corresponds to [8552333b](https://github.com/kenzodrl/SoulFu-Kenzorn/commit/8552333b272c4f889fbfeafb5e7b12ae4d2c99c2) and [run 50633297614](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50633297614). The build uses the pinned SoulFu decoder with the Windows DEVTOOL geometry path and separate 4 MiB test regions. It checks decoding, normal generation and bone and vertex preparation at 16 levels of detail. All 18 mechanical models fit. The Tinker script selects a different graphic for each of the eight original and eight workshop recipes.

- The instrumented Windows engine completed 14 processes, 54 conditions and 92 matches on the same data as the shipping build. The uninstrumented package passed Windows startup and clean close. No stderr output or ERROR entries were found in the session logs. Evidence archive 17369570790.
- The diagnostic camera moves closer and positions the pointer outside the subject. The gallery saves 20 distinct frames in two angles and checks 21 model assignments against actual RDY pointers. All 26 original PCX assets have unique content within each category and the radial and projectile images retain the transparency key. The deployed Flamer emitter retains its original two joint positions within 0.0002 engine units after scale conversion. The improved Gonne is shorter than the Bazooka.
- Flight now tests the real collision callback after positioning a descending G'nome over the Copter. It verifies both rider and mount IDs, the selected seat bone and all three character scale axes. The old probe assigned only the IDs and animation, which distorted the rider in its captures. The updated capture shows an upright rider. Production collision code is unchanged.
- Six hats passed at level 1 with controlled INT. Sights still gave the 40 tick reload at level 5 in the DEX 10 and INT 35 setup. Engineer created a 13 HP Copter at INT 35 on a selected 12, Pilot changed the climb target from 1.50 to 1.90 and Crown brought a damaged vehicle to 13 HP with both bag rounds intact. The scanner signaled a chest, trap and hidden hostile and excluded an ally, spent traps and distant targets.
- The Sniper and Bazooka retained their single-target and splash checks. Existing gear accepted separate refills with a full bag. Each gun refused to fire without its matching reserve. Controlled progression to level 10 passed for all eight classes without required medals. All four camera profiles accepted synthetic right-stick input and the custom mapping survived reload. A dummy audio sink exercised all 17 scores. Keep listening on hardware and campaign checks open.

## One-press wheel, 20 December 2026

Windows [run 50663901983](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50663901983) at [6af2f3f3](https://github.com/kenzodrl/SoulFu-Kenzorn/commit/6af2f3f3996a04203c1a1c15f0dd317220526553) tested v0.22.0. The portable executable passed the startup and shutdown check. A second executable used the packaged data for scripted interaction tests. Its 15 processes finished with 58 conditions and 105 log matches. The test executable and profiles are excluded from the portable ZIP.

| Wheel interaction | Observed result |
| --- | --- |
| Release at center after pointing, or point at the locked Bazooka | Closed without changing the hat or weapon reserves. |
| Scanner and Sniper | Equipped the learned Scanner and built the Sniper with six cartridges. No rockets were added. |
| Mouse and movement keys | Highlighted Lamp and Ammo respectively. Re-centering the pointer or pressing down cleared the selection before release. |
| SDL virtual controller, Special 2 | At half stick travel the eighth sector selected the worn Scanner. Release removed it. |
| Quick tap and neutral tap | A press and release in the same simulation step equipped the Scanner. A neutral tap left it on. Both closed the wheel. |
| Return to movement | The character traveled 3.261 units with the wheel closed after nine press/release pairs. |

Only the half-tilt trial passed through a virtual SDL pad in this wheel session. Other wheel trials injected input state in the diagnostic engine. The separate camera test exercised four virtual pads and manual remapping. The coverage does not certify physical input, simultaneous co-op play, latency, Windows 11 or campaign balance.

## Abyss campaign and cooperative checks, 20 December 2026

Tested v0.23.0 at [39eb01ab](https://github.com/kenzodrl/SoulFu-Kenzorn/commit/39eb01ab54ca908c83f6dcadfe5790315b6c2396) and [run 50668366773](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50668366773). The startup check opens the portable executable and requests a normal close. Interaction evidence comes from the separate Windows diagnostic binary and the packaged SDF. 67 conditions produced 191 matches in 17 completed processes with empty standard error.

| Check | Result | Boundary |
| --- | --- | --- |
| Generated worlds | 32 distinct seed inputs and one replay, 137–145 rooms. Each contained one terminal BOSS000 connected to another room on the same floor. | Graph reachability does not prove natural unlocks or walkable terrain. |
| Route | 44 edges from town across floors 0–7. Door collision callbacks handled room changes. | The fixture supplied facing and position, seven keys and eight switch landing events. It directly opened eight shutters on the way down and one on re-entry. |
| Twins | The test put the character on the switch and supplied a landing event. The trap released two original pit dragons. The counter progressed from zero to one to two. The shutter was open after victory. | Controlled lethal damage. No measure of natural time to win. |
| Persistence | After the party left, the native slot 5 snapshot held both markers. Re-entry showed a cleared room, no living dragons and an open exit. | This checks a staged snapshot and live revisit. A new process still needs to reach the arena after a town save. |
| Town | The arriving character was 10.92 units inward, z 1.69 above the coordinate origin. Water was at z -0.98. | One direction in the engine. Two entrances covered offline. |
| Shared screen | Two SDL controllers displayed separate selections. Releasing one retained the other. After a simulated disconnect, the surviving pad retained ownership. | Scripted controller events, with the two characters and skill slots supplied. |
| Combat | 78 samples of up to 300 ticks (4.8 seconds of simulation each) measured HP changes via real weapon callbacks and simulation updates. | Stationary targets and supplied level-10 builds. No ranking of whole classes. |

### Follow-up for door coverage

Read the outbound LOCK and ROUTE entries together. In this run, rooms 68, 90, 94, 114, 123, 124, 127 and 136 had shutters without a live CBUTTON. The second visit to 136 also needed assistance. Room numbers belong to this seed. Absence of a button does not imply a broken door. Use the room name and group for a repeatable test.

The packaged MAPGEN script references 143 layouts. Of those, 62 room files have potential shutter walls and contain 78 object groups. Inspection of those groups found 51 with PSHUTTER only, 25 with CBUTTON only, one with both and one with PSPAWN only. PSHUTTER checks hostile actors and nonpersistent traps. PSPAWN manages waves. Test their normal callbacks before changing room content. These counts say nothing about reachability of individual switches or the number of keys a party can obtain.

## Town saves and the Abyss

Lot 24 tested [53ac0421](https://github.com/kenzodrl/SoulFu-Kenzorn/commit/53ac0421b825101d901976791c5a1bc9faa48eb9) in [run 50695707124](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50695707124). The game version remains 0.23.0. The Windows test job used a disposable profile. [Windows diagnostics](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50695707124/artifacts/17393569444) include 20 complete processes, 78 evidence conditions and 206 matches. The 1,938 packaged entries agree with the released game after normalizing compiler relocation fields in RUN files. All 261 script sources are byte-identical. The Windows executable has identical machine code. Its byte differences were limited to the PE timestamp, checksum and temporary paths in debugging information. The 78 combat records also match the previous run.

| Process | Trip | Links | Keys supplied | Switch contacts | Shutter controllers |
| --- | --- | --- | --- | --- | --- |
| abyss | Town to Abyss | 44 | 7 | 8 | 8 |
| retreat | Town to Abyss | 44 | 7 | 8 | 8 |
| retreat | Back to town | 44 | 0 | 4 | 9 |
| rematch | Town to Abyss | 44 | 0 | 8 | 8 |
| rematch | Back to town | 44 | 0 | 4 | 9 |
| cleared | Town to Abyss | 44 | 0 | 8 | 8 |
| Total | Six trips | 264 | 14 | 40 | 50 |

Six trips in a single world used 47 distinct links. Each of the four descents followed the same 44 links. The two return routes shared 41 of those links and followed three different ones. The short exit and immediate re-entry in the original abyss process add two more transitions outside the table. The script recorded shutter controllers in ABYSS000, ABYSS009, LOWER000, LOWER013, MINES012, MINESBS0, MINESBS1, UPPER000 during that process. No trip wrote the open state directly. A lock that did not respond to its script would fail the run.

- The original abyss process still verifies two dragon deaths, a slot 5 snapshot outside the room and a live revisit.
- In retreat, the party leaves after the dragon in object slot 7 falls. The test returns to town and invokes the engine's save writer in slot 2.
- In rematch, a fresh process selects slot 2 in the loader, returns to the arena and finds only the dragon in object slot 8. The party defeats it, returns to town and saves again.
- In cleared, a second fresh process reloads that save. The arena has both markers, no living dragons and an open gate.

The fixture supplies hero stats, contact position, facing, keys, lethal damage, switch landings and selected timer calls. It invokes trap and shutter scripts, so the original logic evaluates their conditions. It bypasses walking, looting, the pause-menu save button and normal combat timing. Terrain traversal, natural key availability, human play and physical controls still require separate checks. The two dark spikes are gone in the matched return view. At an oblique angle, partial-town.bmp shows a thin outline of the fading gate. Check the cutaway during live camera rotation and when mounted.

## v0.27.0 integrated validation

[Windows run 50699659206](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50699659206) tested [78f2ae27](https://github.com/kenzodrl/SoulFu-Kenzorn/commit/78f2ae27780735437ad667f4a77adfb16e8c6d73). The normal packaged program opened a real window on Windows Server 2022 and exited cleanly on request. The instrumented build completed 20 processes in the main profile, with 87 log conditions matching 282 events. The separate movement profile completed two processes. The checks found no standard error output or engine error markers. See the [diagnostic logs and captures](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50699659206/artifacts/17396003317), the [moving encounters](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50699659206/artifacts/17396041838) and the [comparison by loadout](CLASS-BALANCE.md#late-weapon-resistance).

### Locks and supplies

- Six trips through one generated world covered 264 transitions across 47 distinct links, plus the separate exit and re-entry after victory. The first descent and the separate retreat scenario each began from an independently loaded town save with zero keys. Both spent 70 supplied coins for seven keys through WSTATUS. An eighth attempt failed. The seven locks charged once each. The remaining legs on the saved route needed no purchases. Scripted contacts and timer calls triggered doors and switches. The route test sets the hero's health and level, positions the party at doors and switches, and supplies lethal hits. The combat measurements run separately.
- The other 32 worlds and the repeated first map were inspected as graphs. These are distinct from the seven-key session. Graph checks cover reachability, region selection and the costs of two routes to the arena. Six small native pathfinding fixtures include the maximum map size and competing paths. Locked wood and a locked chest produced a local hint, suppressed a repeated hint on immediate contact and accepted a key during the cooldown.

The purchase test closes keyboard selection with the inventory action and walks more than two world units. It checks for closed merchant and equipment panels, active player input and all seven purchased keys. Both fresh departures passed. The instrumented game also sampled cumulative enemy inventories on entering the rooms up to each numbered wooden door.

| Lock | Room | Visible hostiles so far | Coins carried | Keys carried |
| --- | --- | --- | --- | --- |
| 1 | 12 | 21 | 49 | 1 |
| 2 | 13 | 25 | 49 | 1 |
| 3 | 14 | 27 | 49 | 1 |
| 4 | 66 | 103 | 166 | 3 |
| 5 | 67 | 105 | 166 | 3 |
| 6 | 76 | 122 | 388 | 3 |
| 7 | 128 | 388 | 4592 | 15 |

These counts cover one route before the first guardian fight. They exclude later waves, optional rooms, chests, merchants, luck bonuses and quest rewards. No enemy inventory was transferred to the party by this measurement. Coins still require a return to town before they can buy keys. A real run from zero with normal movement, loot collection and shop visits is pending.

### Lighting and preservation

The first two builds looked up the wall set instead of the map area and failed to record the Abyss comparison. The corrected code selects the area stored by map_add_room. The selector recognized all seven areas, the neutral town and the final arena in all 32 maps and the replay. Host checks cover 59,904 combinations of palette, brightness, lava and elevation plus separate area-selection tests. In the matched 1024 × 768 room captures, 420,590 pixels differed. The maximum observed change in a channel was 15. The diagnostic build renders both views before drawing characters and the interface, without advancing simulation. This establishes an effect in the Abyss. Other rooms, displays and accessibility still need visual playtesting.

The extracted ZIP contains 12 hashed files and their manifest. The three PE binaries are x64. The probe is excluded. Against v0.23.0, the 1,938 SDF names, 146 rooms, models, camera configuration and Tinker wheel were preserved. Six script sources changed, covering the version label, three lock scripts and two weapon scripts. All 255 unchanged sources have matching compiled code after normalizing call addresses. All 187 clips decoded. The dummy mixer registered 17 non-silent score starts. Manual listening, real controllers and a full Windows 11 playthrough remain open.
