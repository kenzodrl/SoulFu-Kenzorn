# Campaign progression audit — v0.37.6 / Lot 53 candidate

Baseline: 3b0b5c9de852940717f2f8ed4f357a33e00e3522, validated Windows run 51168505740. No changes to economy, loot, combat, menus or asset pipeline. This is a focused candidate, not a separate portable release.

## Confirmed XP defect

The ninth player class (Druid, ID 8) fell outside the eight-class test in the native experience function. It used the older helper/monster INT curve instead of the player curve. With starting INT 2–6, a 100-base XP award was 48–64 instead of 74–82. Corrected the player class range to 0–8, retaining the CPLAYER guard and unchanged non-player curve. All eight previous classes are unchanged. No migration of XP earned before the correction.

Reproduced locally by applying the exact XP portions of lote-15-balance/apply.py and lote-19/progress.py to upstream ac6840327d61d279305f12a135e84678626677c8. The expanded production-function harness fails on the baseline and passes 132,192 combinations (nine classes, 32 badge configurations, 51 INT values, nine level transitions), plus direct/team awards and non-player guard checks, with UBSan. Windows smoke compile is the next gate. Full regression required before main promotion.

## Form progression as calculated from the shipped data

Starting STR 13–17, five points per level and no mana requirement. With every earned point invested in STR, Wolf is available at creation, Spider level 2–3, Bear 3–4, Bat 5–6 and Draco 7–8. Actual leveling and competing HP/DEX choices may delay these. None of the requirements are changed.

## Multiplayer difficulty and campaign evidence

In the exact shipped MAPGEN.SRC, the room difficulty is recorded at map generation: Cellar: 0/64/128/192 by party size; elsewhere: d50 + 42 per additional configured player (1–50, 43–92, 85–134, 127–176). In the pinned underlying native room_spawn_all and room_restock_monsters functions, the difficulty argument is passed through but not used in the spawn probability, subtype or restocking logic. The shipped CDRAGON.SRC uses variant-specific base HP + 2d6, and does not use local-player count. Standard treasure and RANDOM.SRC multiply money by configured player count. STANDARD.GiveExperience distributes roughly half XP to each opposing actor eligible for XP, with the remaining half to the killer; first room exploration pays each living local hero once, shared visited flags. This explains why a duo can substantially outperform solo without necessarily having proportionately larger hostile HP. Fixed encounter probes do not certify the whole campaign. Do not implement a party-size multiplier before measuring full runs and agreeing on difficulty targets.

Recommended future matched campaign checkpoints: start/Cellar, Sewers, Caves, Upper/Lower Dungeon, Mines and twin-dragon arena. Record level, elapsed playtime, STR/DEX/INT, deaths, HP/mana/ammo use, companion uptime, kill attribution, hostile count/HP and clears. For each paired solo/duo run use the same seed and controlled comparable loadouts; test a 4-player sample separately. Use real room transitions and no injected progression. This remains an audit and proposed measurement plan, not a completed campaign playthrough.
