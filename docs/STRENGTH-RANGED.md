# Strength ranged toolkit, v0.36.0 candidate

Four non-enchanted, reusable equipment items (no mana or ammunition). Throwing Axe and Spear unlock at STR 20; Great Throwing Axe and War Spear at STR 40. Tap the spear to thrust and hold the attack button for at least 12 ticks then release to throw. One shared throwing cooldown prevents dual-wield bypass. The existing bow requirements and scaling are unchanged.

Legacy item IDs 4, 30, 31, 32 are reassigned with the project owner's approval. Old saves may reinterpret these retired items; modern Priests must not lose the War Spear through legacy Kiss migration. Treasure levels 3–4 and 5–6 receive the corresponding tiers, preserving the spell-orb positions and each other original treasure family.

The tests cover the native registry, gestures, cooldown and model restoration, save migration protection, 40 moving encounters and the existing regression suite. Final tuning depends on measured live results; dedicated ranged classes should remain stronger at distance.
