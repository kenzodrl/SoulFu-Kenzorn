# Lote 47 — throwing weapon feedback (v0.36.3)

Branch from the validated v0.36.1 main. No merge until Kenzo approves in-game.

- Throwing Axe and Great Throwing Axe draw their native equipped RDY geometry and material resources, not a flat projectile icon.
- Spear and War Spear begin the throwing animation at 30 held game ticks (~0.5 s); release after that cannot start another attack. Short release is a thrust. The thrust samples further along the attached weapon bone, without increasing raw damage or hit radius.
- Spears use the same RDY geometry and materials; a single impact ends damage, then they fall, linger on the floor, disappear and return to the equipped hand after a short delay. The ranged cooldown is shared as before; room/death/inventory changes still clear gesture state. No ammunition or permanent item loss.
- The OS-ID16 representation and current item IDs/register/loot probabilities remain unchanged. Existing saves stay KZS2.
- QA: hold 29 vs 30 ticks, release isolation, single frame event, spear landing/vanish/recall, exact equipped model/texture identity and unit-scale orientation, live strength-ranged trials and full regression on Windows. Visual approval remains manual.

## v0.36.3 manual feedback
- Axes use a fixed forward spin plane, straight outward flight (0.98 speed, 23 ticks), a slower single-axis spin, and 82% of the equipped mesh scale in flight. Original mesh/materials, damage and cooldown remain.
- Spear pose uses actual initial heading and angular interpolation, with damped forward motion and gravity after impact. Pitch changes by no more than 8 degrees per tick, including on landing. The recall and hand visibility remain unchanged.
- Regression verifies constant axis, rotation limits, landing pitch, and actual long-hold moving combat.
