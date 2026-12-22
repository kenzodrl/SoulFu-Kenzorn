# Priest / Elf target cursor (v0.36.5)

Reuse Enchant-style world cursor with native LITESPRK particles and proportional directional movement/snap, separate transient state per local player. No wizard orb, resource registry, save format, cost or effect scaling changes.

- Elf: hold mapped Tame, steer with movement direction, release over an eligible animal to start the original 36-tick tame channel. Cancel with another press. Existing eligibility, distance, damage interruption, hesitation, two-step peaceful replacement, companion growth remain. Cursor may choose behind the elf explicitly; no attacking the animal is required.
- Priest: tap the mapped Rite to aim the last selected Rite, or hold to open the existing wheel then release to choose. Move the world cursor and press/release Rite to confirm; another action cancels. Ally-only Ward/Bless/Cleanse (self included; Cleanse requires poison), hostile-only Holy Bolt (original projectile now aimed at the selected creature); Sanctuary and Consecration show a ground cursor for placement within a short radius. No mana spent before a successful valid cast. Healing budget, damage, duration and cooldown stay unchanged.
- Aim is cancelled by damage, pause, inventory, death/actor generation, room change, device disconnect or losing the mapped skill. Actual controller feel must be manually validated.
- Separate draft PR #12 includes the previously validated weapon visual fixes. No merge before manual approval of weapons and both classes.
