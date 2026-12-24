# Town polish after player feedback
- Reverse the winding of exactly 320 culled stone arch fascia, trim and vault triangles across the castle and arena gates; the geometry positions, UV-to-vertex mapping, room objects, portals and collision flags are unchanged. Stone surfaces now face the player and the vault faces down.
- Use native SoulFu gold-trimmed brown window, original light ASCII font, yellow speaker/selected choice, larger adaptive scale instead of a stretched book-font bubble. Preserve local player routing and selection actions.
- Large-room optional volumetric edges use an unordered pair hash with the legacy edge order and last-check semantics. Static and differential tests verify exact geometry and edge behavior; no small-room change.
- Targeted Windows smoke and native merchant, geometry, dialogue and close camera tests continue; main remains unchanged.
