# Class balance and Tinker design

Lot 15.2 is the balance cycle. The first available package number is 0.15.3, since 0.15.2 already delivered the camera. The original engine, starting equipment, class names, badges, level 10 cap and eight Tinker directions stay in use.

## Baseline and intervention

The upstream switch used by the full rules started false in the engine. Without enabling those rules the menu could present just two classes, with two points per level and a stat cap of 20. Kenzorn initializes the full classic rules before the first menu. Every class can gain five points per level, capped at 50 per stat. Level losses still remove the same point budget.

A raw award of 100 previously gave a character with INT 5 just 60 XP, versus 116 at INT 19. The new award for a friendly CPLAYER is the nearest integer to base XP times (35 + min(INT,50)) / 50. The Diligence adjustment still applies first. No XP carry over a level or extra points on releveling. The floor of five starting HP only affects low rolls. Results below are calculated before gates and equipment effects.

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

## Inventions proposed for a later prototype

Use the current Tinker item. A center hold with no direction for 0.6 seconds would preview a utility layer. Releasing at center cancels. Up and down after the hold choose the tools, leaving all eight normal recipes intact. Display availability and actual cost before confirmation. Consume a charge only after a valid effect is created. No recipe grants permanent progression.

| Tool | Gate | Cost and duration | Boundaries |
| --- | --- | --- | --- |
| Treasure Detector | Level 5, INT 25 | Two rounds, one pulse, 30 s cooldown | Point toward the nearest unopened chest within 25 units of this room for 3 s. No exact map marker, loot creation, key bypass or charge for an empty scan. |
| Mechanical Lantern | Level 3, INT 20 | One round per 45 s, 10 s restart delay | Warm light follows the player within eight units. One per owner, no damage, no secret reveal. Extinguish on water immersion, owner loss or room change. |

Before implementation verify input conflict with analog drift and ordinary neutral release. Cover missing ammo, simultaneous use, inventory, item economy, save/reload and cleanup on death. Evaluate four lights in a dark room with the classic rendering path. The designs are not selectable in this build.
