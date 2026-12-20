# SoulFu Kenzorn 1.0 validation plan

This is a development checklist. Use the last verified build and digest in [DEVELOPMENT-STATE.md](DEVELOPMENT-STATE.md). Keep the original engine, English UI, classic art and original notices. Keep distribution and stable-branch promotion separate from testing.

## Reproducible checks

The Windows workflow produces the portable archive, source-derived catalogs, test executable and diagnostics as separate artifacts. Each run starts with an isolated profile. A failed run is ineligible for handoff. Rebuild the affected branch and preserve the failure log.

| Evidence | Coverage | Limits |
| --- | --- | --- |
| Build job and archive manifest | C compilation, data compiler, SRC/RUN pairs, literal references, book bounds, Tinker cases, score instruments, wallet limits and hashes | Asset validity alone cannot show whether the game plays well. |
| Portable executable on Windows Server 2022 | Extract the inner ZIP, verify all twelve checksums and commit, keep the real window open 20 seconds, request close and expect code 0 | Startup only. |
| Separate instrumented executable using the same SDF | Twelve processes exercise new game, reload, travel, area resume, pets, requests, G'nome, recovery, rejection, camera, remapped profile and SDL dummy mixer | Input, XP, some rolls, actor placement and timed callbacks are controlled. |
| Windows diagnostics | Retain per-process logs, captures and integrated.json. Check the commit and phase markers including eight class results, four players, book pages, rewards and 17 non-silent score starts. | Read the logs and inspect frames. A nonzero buffer says nothing about subjective sound quality. |
| Local artifact verification | Compare SHA-256, PE architecture and dependencies, unpack SDF and check all 187 decoded Ogg streams and post-build catalogs | Different graphics and sound devices need hands-on coverage. |

## Pending before a 1.0 decision

Record the commit, machine, player count, profile, class, seed or saved route, steps and actual result for each session. Reproduce defects on a fresh profile and retain a screenshot or save when useful. Add a targeted regression before marking a fixed failure closed.

1. On Windows 11, extract the exact delivered ZIP to a standard user folder. Exercise keyboard, mouse, fullscreen, scaling, focus changes, exit, restart, a current-format save and backup recovery. Do not require historical save import.
2. Play with one to four physical pads. Check movement during camera rotation and zoom, dead zones, unplugging, rebinding, restoring only one player, profile persistence and shared-camera contention. Include a controller with a different axis layout.
3. Compare all eight classes on matched routes with similar loot. Log time and XP to levels 4, 5, 8 and 10, damage dealt and taken, deaths, healing, helper uptime and boss clears. Repeat uncontrolled runs. Log badge acquisition in normal play. A scripted level cap is insufficient to establish parity.
4. For G'nome compare INT-first and DEX-first routes. Log time to 30 INT, actual ammo use, accuracy, reload, failed crafts, inventory losses and Copter uptime against late enemies. Check mount transitions and death. Prototype the two utility designs in [CLASS-BALANCE.md](CLASS-BALANCE.md) separately before considering them playable.
5. Play from town to the intended ending. Check mandatory objectives, one-way routes, keys, respawn, blocked exits, room changes and backtracking with companions. The original CDOOR spawn treats boss doors as wooden doors. Decide the intended boss rule before claiming a dedicated boss lock. Scripted door fixtures do not certify the campaign.
6. Complete both merchant requests with different party members, buy and sell at capacity and try repeat delivery after a return to town. Review reward pacing, shop prices, pet capacity and all visible prompts at several UI scales.
7. Listen on physical audio outputs through score transitions, a long battle, overlapping weapons and quiet menus. Check the Caves flute replacement against the desired sound. Read the remaining English flavor text, signs and books in context. The separate catalogs are preparation for future localization.
8. Review artwork beyond the town lighting pilot, license notices, remaining known faults and the signed-off build digest before any public release. Keep main and archive refs pinned during development.
