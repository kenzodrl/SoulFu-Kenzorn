# Forest combat tuning (provisional)
Base: exact integrated campaign 16866a768422efc87b4d0b90848355ebbdc72107. No main, Rust, maps, actors, models, classes, original region scripts, save schema, items, treasure rolls, campaign or audio asset changes.
## Density and common mobs
13 normal rooms; 96 authored candidate enemies, expected 87.33 spawns (6.72/room) from their existing authored chances. Adjacent regions: Sewers 6.46/room; Caves 9.85/room. Original CRANDOM mean HP/XPgive per creature (excludes direct monsters/summons) from independent native-table audit: Sewers (1p 6.40/5.05; 2p 6.88/6.47; 4p 11.91/9.89), Caves (1p 9.11/8.46; 2p 10.09/10.05; 4p 12.05/11.77). Raw original mob damage varies by subtype/weapons, commonly 1; Forest attacks are distinct and unchanged (frog 2+1 poison, most 3, plant4, golem5).
HP: preserve original solo byte HP/subtype RNG, then apply round(base×1.00/1.15/1.30/1.45) for 1/2/3/4 actual local heroes. Approximate expected total HP 943.4/1080.5/1240.0/1362.9 (72.57/83.12/95.39/104.84 per room); not linear scaling. Golem 20/23/26/29, still no XP; only in the three existing quest rooms.
| Actor | Prior XPgive | New XPgive | Base solo HP |
|---|---:|---:|---:|
| Frog |8|5|9|
| Dragonfly |8|6|9|
| Capuchin |3|6|9|
| Armadillo |3|6|10|
| Shadow Jaguar |3–4|7|11–12|
| Centipede |9|7|12|
| Carnivorous plant |10|8|14|
| Quest golem |0|0|20|
Prior native TreasureSetup: floor(experience×difficulty^1.5×0.50), including actual subtype difficulty roll. Weighted normal-region base XPgive 542.30 -> 536.67 (-1.04%), not a new reward economy. All original TreasureSetup calls and drop RNG are retained, then only expgive corrected. Native GiveExperience is untouched: team half=floor(expgive/2), killer receives the remaining plus team half; native hero INT scaling still applies. Native terminal/death code alone pays once.
## Bosses
Jaguar 64 fixed -> 52/66/80/94 HP, XPgive46 ->75. Guardian 38/50/62/74 ->55/70/85/100 HP; XPgive110 ->90. Combined bosses 156 ->165 base XP; common+boss expected 698.30 ->701.67 (+0.48%). Existing damage, animation contact frames, AI selectors, rewards and native terminal permissions retain exact values.
Jaguar: one real damaging hit during an armed bite/crouch/leap interrupts it and begins 220 native ticks of composure. Subsequent hits still reduce HP, but do not cancel again until timer expiry. Zero/friendly damage does not consume the window. Explicit no-knockout/petrify prevents repeated native hard control; poison damage remains unchanged. No additional invulnerability or damage reduction. Lethal damage always begins existing native terminal sequence. Hit feedback reuses the inherited original hit sound code, no new audio.
## Scope/verification
FORESTBL.SRC only implements party count/HP scaling; no new native API or save fields. Existing actor scripts are dedicated to Forest. No changed models, spawn counts/positions/probability, doors/quest/loot/campaign. Native same-fixture baseline comparison uses the exact prior actor scripts, actual 1/2/3/4 local heroes. Native actual common and boss XP payouts, stagger, original attacks, quest and generated CDOOR path. Controlled mixed combat is representative, not a human full campaign or physical controller balance test. Tuning is provisional pending user playtesting.
