# Sovereign Jaguar — isolated native combat prototype
Base: approved forest room bytes 6d0e01a8 and Jaguar visual/motion c085c07.
No MAPGEN, room object record, stock Wuff script, campaign, loot, or main edits.
The scripted actor CSOVJAG uses the real 302-frame original Wuff animation rig plus a locally appended 28-tick bite action.
Only two damaging states are present, both use native DamageTarget.

| Attack | Raw damage | Native action | Range/area | Warning/contact/recovery (60 ticks/s) |
| --- | --- | --- | --- | --- |
| Quick bite | 5 edge | SLASH_LEFT local, frames 302–329 (28 ticks) | 4.4 center-to-center, frontal cone dot > .65; nearest eligible hero only | 14 ticks to single closure contact; 34 ticks recovery |
| Predatory leap | 7 bash | BLOCK_BEGIN / BLOCK, then BASH_LEFT | target distance >5 and ≤10; fixed aim from start; actual landing radius 4.0 | 36 tick crouch and ring, physical jump, one landing check per eligible grounded hero; 66 tick recovery |

Raw damage is subject to the original game's native defenses/invulnerability; values are provisional for forest progression. Wuff reference strength is approximately 14–16 for Dire Wuff and 27–31 for Hot Dog (original subtype difficulty 1.7 multiplier), bump raw damage strength >>3. Jaguar prototype HP64/STR28/DEX17, stronger than these Wuffs; balance after campaign integration.
Bite evasion: leave frontal cone/range before contact. Leap evasion: leave marked area while crouching or jump above actual ground impact; native terrain limits line of sight. No continuous contact damage, fire/ice breath, summons or damage from roar. Intro gate actor CJAGGAT is a separate preview-only invisible neutral trigger, one spawn; no forced controller movement. Jaguar appears in north approach, original roar 60 ticks, crouch, physical jump inward, harmless landing, recovery, only then combat. Two players can activate the same one-shot. Real encounter placement, persistent gating/rewards and campaign integration are not performed here.
Final natural neck model changes exactly 20 local ventral throat vertices (all other original vertex coordinates, UVs, binds, weights, head, jaws, feet and 302 keyframes unchanged), truly joins truncated body and rear skull rings, adds 4 triangles net (1613 total), restores the throat through 129 locally double-sided/outlined-exempt faces. Native profile shows projection reduced from ~2.96 to ~2.14 units. Actual contour correction and body sculpture are both present; original PCX unchanged. Invisible gate uses the same native alpha-zero shadow and geometry suppression as the approved thematic traps; feature scoped to CELTRAP/CJAGGAT. Refer to the native before/after profiles.
