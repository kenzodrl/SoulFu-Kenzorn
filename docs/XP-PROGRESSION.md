# XP progression after the death hotfix

The nine playable classes need 10% more XP per level for levels 1–3 and 15% more for levels 4–9. Existing XP grants, INT scaling, pets, drops, gold and the level-10 cap remain unchanged. The increase is 14.65% from a fresh level 1 to level 10, before deaths.

| Transition | Previous requirement | New requirement |
|---|---:|---:|
| 1→2 | 100 | 110 |
| 2→3 | 150 | 165 |
| 3→4 | 450 | 495 |
| 4→5 | 800 | 920 |
| 5→6 | 1000 | 1150 |
| 6→7 | 1500 | 1725 |
| 7→8 | 1700 | 1955 |
| 8→9 | 2000 | 2300 |
| 9→10 | 2300 | 2645 |
| Total | 10000 | 11465 |

The storage encoding retains the established cumulative level bases. The requirement and progress displayed for the current level are calculated from its new goal. This preserves the current level, exact XP progress, allocated stats, inventory and save formats when opening an earlier Kenzorn save. Death clears only within-level XP. Score calculation converts stored XP to genuine cumulative earned XP, including the new requirements, so levelling up cannot lower the score. Existing historical scores are unchanged. Old game builds can interpret an in-progress save using their old XP requirements, so use a separate test folder and keep a backup before switching builds.
