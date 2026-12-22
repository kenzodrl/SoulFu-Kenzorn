# Class balance and Tinker design

Lot 15.2 is the balance cycle. The first available package number is 0.15.3, since 0.15.2 already delivered the camera. The original engine, starting equipment, class names, optional badges and level 10 cap stay in use. As of v0.22 the eight classic inventions and eight workshop plans share the same wheel.

## Baseline and intervention

The upstream switch used by the full rules started false in the engine. Without enabling those rules the menu could present just two classes, with two points per level and a stat cap of 20. Kenzorn initializes the full classic rules before the first menu. Every class can gain five points per level, capped at 50 per stat. Level losses still remove the same point budget.

A raw award of 100 previously gave a character with INT 5 just 60 XP, versus 116 at INT 19. The new award for a friendly CPLAYER is the nearest integer to base XP times (35 + min(INT,50)) / 50. As of 0.19, the Diligence medal has no XP modifier. No XP carry over a level or extra points on releveling. The floor of five starting HP only affects low rolls. Results below are calculated before equipment effects.

| Class | Initial HP before → after | INT | XP per 100 before → after | Role kept |
| --- | --- | --- | --- | --- |
| Soldier | 5–13 → 5–13 | 5–9 | 60–76 → 80–88 | Sword, shield and one extra helper |
| Wizard | 3–7 → 5–7 | 15–19 | 100–116 → 100–108 | Spell selection and mana |
| Healer | 8–16 → 8–16 | 6–10 | 64–80 → 82–90 | Healing and defense |
| G'nome | 7–11 → 7–11 | 15–19 | 100–116 → 100–108 | Firearms, crafting and vehicles |
| Elf | 2–10 → 5–10 | 8–12 | 72–88 → 86–94 | Bow and DEX |
| Mystic | 4–8 → 5–8 | 10–14 | 80–96 → 90–98 | Sword and spell utility |
| Dwarf | 10–18 → 10–18 | 5–9 | 60–76 → 80–88 | Heavy melee and armor |
| Hubbin | 5–9 → 5–9 | 6–14 | 64–96 → 82–98 | Hide and poison |

These are mechanical comparisons. Campaign damage output, time to clear, deaths and the value of team support need repeated playthroughs with comparable loot and routes.

## G'nome

The original Gonne relies on DEX for handling while Tinker needs INT. The Copter used a fixed 10 HP and required 30 INT for only 5 of 20 successful rolls. Failure requested 16 damage, exceeding any starting HP roll and exposing the inventory to loss. This is a plausible cost of a high-INT build. It does not prove a late-game win-rate gap.

- Gonne aim and reload use one additional effective DEX per two INT above 15, at most ten. The ordinary 50 cap, ammo and projectile damage stay intact.
- Vehicle success gets 10 percentage points, another five at level 5 and five at level 8. All thresholds remain mandatory and the 90% cap remains. At INT 30 the Copter succeeds on 7, 8 or 9 faces of the d20. Failure damage for G'nome vehicles is halved. Other classes keep their original odds.
- The G'nome Copter starts with 12 HP at 30 INT and gains one per five additional INT, up to 16. Mount controls and dismount reset are retained. At level four 15 earned points can reach 30 INT even from 15. This path spends most points on INT.

## Level 10 allocation examples

These calculations use a possible G'nome start of 9 HP, 7 DEX and 17 INT. Five of 45 points go to health, leaving 40 for DEX and INT. The comparison isolates the handling bonus at the same final stats. The timer is the long reload on an odd ammo count. Animation, hit probability and enemy armor still affect actual damage per second.

| DEX | INT | Long reload without bonus → with bonus, ticks | Copter success on d20 | Copter HP |
| --- | --- | --- | --- | --- |
| 47 | 17 | 5 → 4 | Locked | — |
| 34 | 30 | 26 → 15 | 45% | 12 |
| 29 | 35 | 34 → 18 | 55% | 13 |
| 24 | 40 | 42 → 26 | 70% | 14 |
| 14 | 50 | 58 → 42 | 90% | 16 |

At 35 INT the handling bonus reaches its cap. Higher INT pays for reliability and durability, while DEX continues to improve reload. In a playtest, compare the 30 and 35 INT routes at equal HP and ammo before tuning either. A failed Copter attempt at 8 current HP or less can still roll four inventory slots for item loss. Account for that risk when testing, even at high level. The d20 percentages count accepted faces assuming a fair die and an available helper slot. They are not observed win rates.

## Quick Refill

With the Gonne, Sniper or Bazooka in the right hand, hold Tinker with no recipe selected, tap the right-hand attack, then release Tinker. This selects the equipped weapon's ammunition without needing to aim the wheel. It is not a new recipe: ordinary Gonne ammo is still a bag item; the other guns keep their separate reserves, caps and requirements. Flamer uses heat, not this shortcut. Release without aiming or pressing attack to cancel as before. The shortcut is local to each player and uses their existing button mappings.

## One-press Tinker wheel

Assign Tinker to either Special slot. Aim with the left stick and tap the assigned button once to make the selected invention. To see the choices first, hold that same button, aim, then release. Center the stick before releasing to cancel. A blocked plan also closes immediately. The right stick retains its camera binding.

With a keyboard, hold Tinker and move the mouse toward an icon. Release Tinker to choose it. The movement keys also work. Left and right cycle through all 16 icons, up goes straight to Ammo, and down clears the choice. An unmoved pointer cannot commit a plan on opening.

Count clockwise from Ammo at the top. Arsenal occupies sectors 1 to 6, headgear 7 to 12, and vehicles 13 to 16. The wheel stays in screen space as the camera rotates. A lock marks insufficient INT or level. A check marks a learned plan or an owned gun. A star marks the worn hat.

Since 0.20.0, assembling a hat requires only the listed INT and a successful d20 roll. The chance is 70% at the threshold, plus five percentage points per extra INT up to 95%. The 50 INT cap keeps the Crown at 70%. A failed attempt spends nothing and preserves the current hat. Once a plan succeeds, it belongs to this character. Select it again to equip it or remove it for free with no further roll. One hat works at a time. A hat grants no armor and remains active while INT meets its threshold. Standard helmets remain unavailable to G'nomes.

| Sector | Recipe | INT | Level | Effect |
| ---: | --- | ---: | ---: | --- |
| 1 | Ammo | 15 | Any | Make ten rounds. |
| 2 | Gonne | 20 | Any | Build the classic hand cannon. |
| 3 | Gronnade | 20 | Any | Prepare a thrown explosive. |
| 4 | Flamer | 25 | Any | Build the flame weapon. |
| 5 | Sniper | 30 | 6 | Six precision cartridges per batch, maximum twelve. A fast, narrow single-target shot consumes one. |
| 6 | Bazooka | 35 | 8 | Three rune rockets per batch, maximum six. A slower shot with a seven-unit fire burst consumes one. |
| 7 | Lamp | 20 | Any | Warm light falls off over 12 units. Overlapping lamps use the strongest contribution. |
| 8 | Scanner | 25 | Any | Within 24 units, mark unopened chests, trapped chests, mimics, active floor traps and hidden hostiles. Does not unlock, disarm or remove invisibility. |
| 9 | Sights | 30 | Any | Add five handling points to the Gonne family, capped at 50. |
| 10 | Engineer | 35 | Any | Add ten percentage points to eligible vehicle rolls, capped at 90%. Existing thresholds apply. |
| 11 | Pilot | 40 | Any | Raise the Copter's requested climb height from 1.50 to 1.90 above its current position, subject to the ceiling. |
| 12 | Crown | 50 | Any | Repair 1 HP on one eligible owned vehicle within ten units every 312 frames. Repairs cost nothing. |
| 13 | Tanke | 25 | Any | Build the siege vehicle. |
| 14 | Hedgehog | 25 | Any | Build the spiked kart. |
| 15 | Copter | 30 | Any | Build the flying vehicle. |
| 16 | Recon | 25 | Any | Build the rapid-fire vehicle. |

Building a weapon requires one empty bag slot. Building it grants the first batch. Repeat the recipe with that weapon in the bag or right hand to refill its own reserve even with a full bag. A character keeps their own ammunition when trading a gun. The Gonne still uses classic stacks. The Flamer uses heat. Monitor refill opportunities between encounters before changing caps.

The 0.21 workshop uses six purpose-built hat meshes, four distinctive handheld weapons, a Flamer reservoir, pressure-powered vehicles and original recipe icons. The player head and face stay in their existing slots. Test the fitted designs in motion, with multiple local players and with four active lights.

## XP and exploration in 0.19

Any class can reach level 10 using XP alone. The starting town provides no exploration XP. The first actual visit to each other room grants 8 base XP to each living local player below level 5, or 24 plus three per depth from level 5. The party shares visited rooms. Revealing a room by magic preserves the first visit bonus. Re-entry grants no repeat bonus and leaving unfinished rooms no longer costs Diligence.

A successful chest unlock gives the opener 15 base XP from level 5. Finishing Mira's request gives 60 base XP, Bram's gives 120, once per character. INT scales the base awards. Badges remain optional shrine and high score goals. Compare matched routes with repeat visits and with a straight path, logging level, INT, base XP and actual XP before each award. An award at the next threshold may be truncated.

## Integrated diagnostic results

[Windows run 50576432361](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50576432361) exercised the production IGONNE script in the instrumented engine. At level 10 and DEX 10, the G'nome long reload was 64 ticks at INT 15, 53 at 30 and 48 at 35 and 50. The seven other classes retained 64 ticks under those conditions. The cap case at DEX 47 and INT 50 yielded zero additional reload delay for the G'nome. This artificial boundary case does not remove the shot animation. Confirm sustained rate and ammo use before changing weapon damage.

With each class's starting kit, the same 3-point bash hit removed 2 HP from the Soldier, Healer and D'warf and 3 HP from the Wizard, G'nome, Elf, Mystic and Hubbin. This compares initial defenses against one hit type. It does not estimate outgoing damage or survival at level 10.

In the 0.19.1 [Windows rig tests](VALIDATION-1.0.md), Sights saved eight reload ticks on the controlled DEX 10 and INT 35 setup, and the bonus stopped below level 6. Engineer allowed the selected d20 roll of 12 on a level 7, INT 35 Copter. The mounted Pilot and Crown callbacks passed their height and repair checks. These measurements establish the active effects. The encounter tests above remain necessary.

The [0.21.0 Windows check](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50633297614) confirmed that lowering level to 5 no longer cancels Sights while INT is sufficient. Crown still restored one HP with both bag rounds intact. Treat the older level gates and shared weapon costs as historical. The new assembly and reload rules are listed above.

## Level 10 stationary target samples

The following stationary results are the historical v0.23.0 reference.

In [Windows run 50668366773](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50668366773), the diagnostic game simulated 13 loadouts against two enemies with three fixed offsets into the random number table. Each sample used the same tick budget and one target with 200 HP. Damage is the change in HP in up to 300 simulation ticks. A value of 200 is capped. Ranges show the minimum and maximum over the three seeds.

The fixture spent 45 points per character, five on HP and the rest on attributes or mana. Paired G'nome builds share starting rolls, strength and combined DEX + INT per seed. They have no hat. Missile replaces the Wizard's random initial spell. The fixture pins both actors at 2.9 units for melee or ten units for ranged attacks. It taps one attack every third tick. Weapon delays, animation, armor, collisions and costs run in the engine. It supplies ammunition at the start and skips ordinary enemy decision-making.

| Class | Attack | DEX | INT | Skulton HP lost | Red dragon HP lost | Cost against Skulton / Dragon |
| --- | --- | --- | --- | --- | --- | --- |
| Soldier | Short sword | 30–34 | 5–9 | 56–70 | 15 | — |
| Wizard | Missile | 18–22 | 35–39 | 15–24 | 6–10 | 8–10 / 8–10 MP |
| Healer | Hammer | 26–30 | 6–10 | 80–94 | 13–15 | — |
| G'nome | Gonne | 34–37 | 30 | 22–23 | 18–25 | 10 / 10 rounds |
| G'nome | Gonne | 14–17 | 50 | 18–20 | 13–19 | 8 / 8 rounds |
| G'nome | Sniper | 34–37 | 30 | 44–57 | 7 | 7 / 7 cartridges |
| G'nome | Sniper | 14–17 | 50 | 24–34 | 4–5 | 4–5 / 4–5 cartridges |
| G'nome | Bazooka | 29–32 | 35 | 15–20 | 4 | 4 / 4 rockets |
| G'nome | Bazooka | 14–17 | 50 | 15 | 3 | 3 / 3 rockets |
| Elf | Magic bow | 50 | 8–12 | 11–13 | 14 | 14 / 14 arrows |
| Mystic | Short sword | 30–34 | 10–14 | 45–57 | 15 | — |
| Dwarf | Pick axe | 25–29 | 5–9 | 40–48 | 22–33 | — |
| Hubbin | Poison dagger | 35–39 | 7–14 | 31–42 | 16 | — |

Cost measures the net resource change during the sample. The test does not measure the cost of acquiring ammunition or equipment. Enemy motion, sustained pressure, area damage to groups, healing, vehicles, class utility and travel all need separate comparisons. Keep v0.22.0 combat tuning for this release.

### What the samples tell us

- Against the Skulton, the Sniper removed 44–57 HP with 30 INT and 24–34 with 50 INT. The first build spent seven cartridges and the second spent four or five. The handling bonus caps at ten points before the hat bonus. Extra INT cannot fully offset the DEX traded away in this pair.
- The subtype-zero red dragon has 10 edge defense and 8 fire defense. Those values absorb the Sniper's 7–9 edge damage and the Bazooka's six fire damage. Each still inflicts a one-point wound on this target. The Gonne rolls a wound of one to three, and fired more often. At 30 INT it took 18–25 HP from the dragon, versus seven for the Sniper. At 35 INT the Bazooka removed four HP. This comparison covers a single enemy. A blast can affect several targets.
- Both arena dragons use that subtype. The benchmark gave a separate dragon 200 HP and pinned it in place. The encounter test used the actual two guardians and supplied lethal hits. Measure real pursuit, groups and alternative damage types before deciding whether armor penetration or ammunition budgets need changes.

The 78 FIELD rows matched byte for byte in both [the preliminary run](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50666709315) and the final run. That checks reproducibility for the same three inputs.

## Moving encounter baseline

The first moving measurements use the v0.23.0 weapon rules in [Windows run 50697723583](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50697723583) at [e92a7780](https://github.com/kenzodrl/SoulFu-Kenzorn/commit/e92a77805ffec048d05fcdc16d7d5588b94e0a21). See the [195 raw trials](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50697723583/artifacts/17395191735). The motion test runs outside the integrated profile, with its own new game and reload. The same 13 level-10 builds used in the stationary test now face a Skulton, three Skultons or one red dragon. There are five matched random starting offsets per build and layout. The checks compare starting enemy HP, both hands of every enemy, and the paired G'nome stat budgets. The test restores ammunition and health between trials.

The character follows the nearest original target and tries one primary attack every three ticks when in range. Each trial lasts up to 375 ticks (six simulated seconds). Enemy movement, behavior, knockback, defenses, costs and attacks run in the game. No lethal hits are supplied by this test. Damage is the observed loss of HP among the initial enemies. Other actors and summoned helpers are not counted as targets. Combat takes place on a dry strip in a disposable copy of town. All 195 samples recorded enemy displacement. The player moved more than a quarter of a world unit in 193 samples and took damage in 126.

| Class | Attack | Solo clears | Group damage, median | Group deaths | Dragon damage, median | Dragon deaths |
| --- | --- | --- | --- | --- | --- | --- |
| Soldier | Short sword | 5/5 | 56 | 0/5 | 3 | 1/5 |
| Wizard | Missile | 4/5 | 37 | 2/5 | 2 | 2/5 |
| Healer | Hammer | 5/5 | 63 | 0/5 | 1 | 0/5 |
| G'nome | Gonne / 30 INT | 5/5 | 28 | 3/5 | 11 | 0/5 |
| G'nome | Gonne / 50 INT | 2/5 | 17 | 3/5 | 5 | 0/5 |
| G'nome | Sniper / 30 INT | 5/5 | 9 | 4/5 | 2 | 1/5 |
| G'nome | Sniper / 50 INT | 2/5 | 16 | 5/5 | 2 | 1/5 |
| G'nome | Bazooka / 35 INT | 1/5 | 30 | 3/5 | 2 | 1/5 |
| G'nome | Bazooka / 50 INT | 0/5 | 25 | 4/5 | 2 | 2/5 |
| Elf | Magic bow | 5/5 | 55 | 1/5 | 11 | 0/5 |
| Mystic | Short sword | 5/5 | 42 | 3/5 | 1 | 4/5 |
| Dwarf | Pick axe | 5/5 | 37 | 0/5 | 1 | 0/5 |
| Hubbin | Poison dagger | 5/5 | 24 | 2/5 | 2 | 4/5 |

The hammer's result against skeletons reflects their specific weakness to bash damage. The test does not evaluate the Healer's support role. The Bazooka hit multiple enemies in all ten group trials, across both stat paths. The Sniper cleared all five solo trials at INT 30. No build cleared a red dragon in this short window. The benchmark omits deliberate dodging, off-hand tactics, healing, gear hunting, mounts and vehicles. Five trials per combination are insufficient to estimate win rates in a campaign.

## Late weapon resistance

The v0.27.0 change applies to individual hits. The Sniper ignores up to five points of edge defense above four. Each Bazooka impact ignores up to three points of fire defense above four for each target it reaches. Neither changes the enemy's stored stats. Negative resistances and values up to four get no bonus. Very high defenses can still absorb the entire primary hit. The separate wound still applies. Ammo, reload times, unlocks and the six hats keep their previous rules.

The [moving encounters](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50699659206/artifacts/17396041838) from [Windows run 50699659206](https://github.com/kenzodrl/SoulFu-Kenzorn/actions/runs/50699659206) repeat the 195 moving trials above. The first two damage columns show median HP lost by a moving red dragon over five starts each, with a maximum of 375 ticks. Ammunition is the median actually spent. The last column gives the range on a separate stationary 200 HP dragon over three starts at up to 300 ticks. The fixtures use different starting positions, time limits and enemy behavior.

| Weapon | INT | Moving before | Moving v0.27 | Rounds spent | Stationary v0.27 |
| --- | --- | --- | --- | --- | --- |
| Gonne | 30 | 11 | 11 | 6 | 18–25 |
| Gonne | 50 | 5 | 5 | 6 | 13–19 |
| Sniper | 30 | 2 | 8 | 4 | 26–29 |
| Sniper | 50 | 2 | 9 | 4 | 13–19 |
| Bazooka | 35 | 2 | 4 | 3 | 8 |
| Bazooka | 50 | 2 | 4 | 2 | 6 |

Damage increased in all 20 moving dragon trials with workshop weapons. Round consumption and death outcomes matched each paired start. The other 175 moving records matched in every field. The 12 affected stationary trials also improved, and the remaining 66 matched the pre-change build. Four impact fixtures exercise dragon defenses, the lower threshold, very high defenses, and signed weaknesses. The dual-target blast left its owner, ally and distant enemy unharmed.

The Gonne at INT 30 still dealt more median damage to this dragon than the Sniper. The Bazooka's main benefit remains multi-target damage. Follow-up play should cover positioning, sustained fire, support skills, ammo recovery and the full twin fight. These short, matched samples do not establish class parity.
