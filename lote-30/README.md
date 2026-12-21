# Lot 30: class specialization baseline

This first change is measurement only. Start from the approved 0.29.0 build.
No playable source, tuning, menu, save, or Tinker behavior is changed.

At each of levels 1, 5 and 10, measure all eight classes with three matched
starts, solo and with a Soldier. Native starting equipment is retained with one
exception: all Wizard trials use Magic Missile. Allocate the same earned point
budget within the tier. Enemies are one Skulton, two Skultons, or a red dragon,
respectively. The terrain is the same dry town fixture. No class is credited
with individual damage in a duo: only party kills and damage are observable.

The next tuning pass needs both this evidence and role-specific fixtures.
Compare a Healer's team support and a Mystic's utility separately rather than
using their basic-attack results as evidence for a blanket damage buff.
Any change should have a matched before/after test and leave the Gnome baseline
intact unless a reproducible balance issue warrants changing it.

## Focused second pass

Pushes to `lote-30-targeted-classes` run only the level-10 starter control,
advanced weapons, two matched support arms, and the existing Gnome wheel test.
A manual run keeps the full Windows suite. Neither mode alters the playable
executable or game data. The focused package is labelled as QA-only.

The upgrade comparison keeps the same stats, arena, seed, party and starter
Soldier partner. One upgraded primary is equipped per class (great sword,
Iceball, mace, Sniper, ice bow, great sword, war hammer, poison short sword).
A Sniper begins with one batch; the end-to-end Tinker shortcut runs in its own
fixture to avoid injecting refills into the battle. The support arms repeat
the same Healer or Mystic build and Soldier partner with help disabled/enabled.
Healer's Kiss runs the native item callback, spends HP and emits a real heart. Mystic's Deflect uses the
normal enchantment script with the target supplied by the test. The report
separates casts, actually restored ally HP, damage, survival and clears.

## Gnome late-game acceptance

The level-10, INT 50 Gnome should stay effective with inventions alone. No
mana training, borrowed spells, hats, or forced damage in the first fixture.
Gonne remains a useful starter and fallback. Sniper should win at long range
against hard single targets; Bazooka should justify limited shots against
groups. These are specialization goals, not a flat increase for every case.

Pushes to `lote-30-targeted-gnome` run nine matched trials against a moving
red dragon and nine against two Skultons. All three weapons get the same
native build, HP, arena, enemies, input policy and seeds. Start with normal
basic reserve or a full specialized reserve; costs and damage are logged.
The short fixture is a diagnostic, not a full campaign or a mouse aim test.

### Gnome tuning candidate (0.30.0)

Sniper penetration steps up once every five INT after 30, up to four steps.
Bazooka gains half a tile of blast coverage per five INT after 35, and one
extra damage per step only when at least two targets are eligible. The
Gonne, base ammo caps, reload shortcut, team exclusion and fire resistance
still use their existing behavior. The workshop asserts the damage envelopes
and unchanged reserves. The candidate tests the same budget split at INT 35
and 50, so the impact checks isolate the damage rule and the moving encounters
show the practical tradeoff of investing less in DEX.
